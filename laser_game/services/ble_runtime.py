# -*- coding: utf-8 -*-

from __future__ import annotations

import asyncio
import logging
import threading
from typing import Callable, List, Optional

from .ble_gateway import BLEGateway, LaserDevice

_logger = logging.getLogger(__name__)


class BLERuntime:
    """
    Odoo's HTTP workers are plain synchronous code: every request runs,
    finishes and dies. `bleak`/BLE on the other hand needs ONE asyncio
    event loop that stays alive for as long as we want to stay connected
    to the receiver and keep receiving its notifications (hits/kills).

    This class starts a single background thread that owns exactly one
    long-lived event loop for the whole Odoo process (per worker), and
    exposes plain, blocking, thread-safe methods
    (scan/connect/disconnect/...) that any normal (synchronous) Odoo
    controller or model method can call directly - no ``async``/``await``
    needed on the caller's side.

    There is only one physical receiver, so there is only one instance
    of this class for the whole process: use ``BLERuntime.instance()``.
    """

    _instance: Optional["BLERuntime"] = None
    _instance_lock = threading.Lock()

    def __init__(self):

        self.gateway = BLEGateway()
        self.gateway.on_event = self._dispatch_event

        self._listeners: List[Callable] = []

        self._loop = asyncio.new_event_loop()

        self._thread = threading.Thread(
            target=self._run_loop,
            name="laser-ble-loop",
            daemon=True,
        )

        self._thread.start()

    # --------------------------------------------------
    # Singleton
    # --------------------------------------------------

    @classmethod
    def instance(cls) -> "BLERuntime":

        with cls._instance_lock:

            if cls._instance is None:
                cls._instance = cls()

            return cls._instance

    # --------------------------------------------------
    # Event loop plumbing
    # --------------------------------------------------

    def _run_loop(self):

        asyncio.set_event_loop(self._loop)

        self._loop.run_forever()

    def _run(self, coro, timeout=20):
        """
        Schedule `coro` on the background loop and block the CALLING
        thread (an Odoo worker thread) until it finishes. Any exception
        raised inside the coroutine is re-raised here.
        """

        future = asyncio.run_coroutine_threadsafe(coro, self._loop)

        return future.result(timeout=timeout)

    # --------------------------------------------------
    # Public, blocking, thread-safe API
    # --------------------------------------------------

    def scan(self, timeout=5) -> List[LaserDevice]:

        return self._run(
            self.gateway.scan(timeout=timeout),
            timeout=timeout + 10,
        )

    def connect(self, device: LaserDevice):

        return self._run(self.gateway.connect(device))

    def disconnect(self):

        return self._run(self.gateway.disconnect())

    def start_game(self, players, config):

        return self._run(self.gateway.start_game(players, config))

    def stop_game(self, players):

        return self._run(self.gateway.stop_game(players))

    @property
    def connected(self) -> bool:

        return self.gateway.connected

    @property
    def device(self) -> Optional[LaserDevice]:

        return self.gateway.device

    # --------------------------------------------------
    # Event fan-out (hits/kills coming from the receiver)
    # --------------------------------------------------

    def add_event_listener(self, callback: Callable):
        """
        `callback` is called with a single `event` argument from the BLE
        background thread (NOT an Odoo worker thread). If it needs to
        touch the database, it must open its own cursor/environment
        (see `laser.bridge._on_ble_event` for an example).
        """

        if callback not in self._listeners:
            self._listeners.append(callback)

    def remove_event_listener(self, callback: Callable):

        if callback in self._listeners:
            self._listeners.remove(callback)

    def _dispatch_event(self, event):

        for callback in list(self._listeners):

            try:
                callback(event)

            except Exception:
                _logger.exception(
                    "Error while dispatching BLE event to listener"
                )
