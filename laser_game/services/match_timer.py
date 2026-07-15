# -*- coding: utf-8 -*-

from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from datetime import timedelta
from typing import Callable, List, Optional


@dataclass(slots=True)
class TimerEvent:
    event: str
    remaining_seconds: int


class MatchTimer:

    def __init__(
        self,
        minutes: int,
        seconds: int = 0,
        tick_interval: float = 1.0,
    ):

        self.initial_seconds = (minutes * 60) + seconds
        self.remaining_seconds = self.initial_seconds

        self.tick_interval = tick_interval

        self.running = False
        self.paused = False

        self._thread = None

        self._callbacks: List[Callable[[TimerEvent], None]] = []

    # ---------------------------------------------------

    def add_listener(
        self,
        callback: Callable[[TimerEvent], None],
    ):
        self._callbacks.append(callback)

    # ---------------------------------------------------

    def _emit(self, event: str):

        data = TimerEvent(
            event=event,
            remaining_seconds=self.remaining_seconds,
        )

        for callback in self._callbacks:
            callback(data)

    # ---------------------------------------------------

    def start(self):

        if self.running:
            return

        self.running = True
        self.paused = False

        self._emit("started")

        self._thread = threading.Thread(
            target=self._run,
            daemon=True,
        )

        self._thread.start()

    # ---------------------------------------------------

    def _run(self):

        while self.running:

            if self.paused:

                time.sleep(0.2)
                continue

            if self.remaining_seconds <= 0:

                self.running = False

                self._emit("finished")

                return

            time.sleep(self.tick_interval)

            self.remaining_seconds -= 1

            self._emit("tick")

    # ---------------------------------------------------

    def pause(self):

        if not self.running:
            return

        self.paused = True

        self._emit("paused")

    # ---------------------------------------------------

    def resume(self):

        if not self.running:
            return

        self.paused = False

        self._emit("resumed")

    # ---------------------------------------------------

    def stop(self):

        self.running = False

        self.remaining_seconds = 0

        self._emit("stopped")

    # ---------------------------------------------------

    def reset(self):

        self.running = False

        self.paused = False

        self.remaining_seconds = self.initial_seconds

        self._emit("reset")

    # ---------------------------------------------------

    def extend(self, seconds: int):

        self.remaining_seconds += seconds

        self._emit("extended")

    # ---------------------------------------------------

    def reduce(self, seconds: int):

        self.remaining_seconds -= seconds

        if self.remaining_seconds < 0:
            self.remaining_seconds = 0

        self._emit("reduced")

    # ---------------------------------------------------

    @property
    def elapsed_seconds(self):

        return self.initial_seconds - self.remaining_seconds

    # ---------------------------------------------------

    @property
    def progress(self):

        if self.initial_seconds == 0:
            return 100

        return round(
            (
                self.elapsed_seconds
                / self.initial_seconds
            ) * 100,
            2,
        )

    # ---------------------------------------------------

    @property
    def formatted(self):

        td = timedelta(seconds=self.remaining_seconds)

        total = int(td.total_seconds())

        minutes = total // 60

        seconds = total % 60

        return f"{minutes:02}:{seconds:02}"

    # ---------------------------------------------------

    def snapshot(self):

        return {

            "running": self.running,

            "paused": self.paused,

            "remaining_seconds": self.remaining_seconds,

            "elapsed_seconds": self.elapsed_seconds,

            "formatted": self.formatted,

            "progress": self.progress,

        }