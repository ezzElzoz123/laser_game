# -*- coding: utf-8 -*-

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from typing import Callable, Optional

try:
    from bleak import BleakClient, BleakScanner
except ImportError:  # pragma: no cover
    # bleak (and a local BLE adapter) is only required on the machine that
    # actually talks to the laser-tag equipment (typically the "laser
    # bridge" host, not the Odoo server itself). We don't want a missing
    # optional dependency to break module installation/loading.
    BleakClient = None
    BleakScanner = None

from .packet_builder import PacketBuilder
from .packet_parser import PacketParser

_logger = logging.getLogger(__name__)


OLD_SERVICE = "00002000-0000-1000-8000-00805f9b34fb"
OLD_CHARACTERISTIC = "00002b00-0000-1000-8000-00805f9b34fb"

NEW_SERVICE = "0000fee0-0000-1000-8000-00805f9b34fb"
NEW_WRITE = "0000fee2-0000-1000-8000-00805f9b34fb"
NEW_NOTIFY = "0000fee4-0000-1000-8000-00805f9b34fb"


@dataclass(slots=True)
class LaserDevice:
    name: str
    address: str
    version: str


class BLEGateway:

    def __init__(self):

        self.client: Optional[BleakClient] = None

        self.device: Optional[LaserDevice] = None

        self.parser = PacketParser()

        self.connected = False

        self.on_event: Optional[Callable] = None

    # --------------------------------------------------

    async def scan(self, timeout=5):

        if BleakScanner is None:
            raise RuntimeError(
                "The 'bleak' package is not installed on this host. "
                "BLE scanning must run on the laser bridge machine."
            )

        devices = await BleakScanner.discover(timeout=timeout)

        result = []

        for dev in devices:

            if not dev.name:
                continue

            if dev.name.startswith("PJY"):

                result.append(
                    LaserDevice(
                        name=dev.name,
                        address=dev.address,
                        version="new",
                    )
                )

            elif dev.name.startswith("WYC"):

                result.append(
                    LaserDevice(
                        name=dev.name,
                        address=dev.address,
                        version="old",
                    )
                )

        return result

    # --------------------------------------------------

    async def connect(
        self,
        device: LaserDevice,
    ):

        self.device = device

        self.client = BleakClient(device.address)

        await self.client.connect()

        self.connected = True

        if device.version == "new":

            notify = NEW_NOTIFY

        else:

            notify = OLD_CHARACTERISTIC

        await self.client.start_notify(
            notify,
            self._notification,
        )

        _logger.info(
            "Connected to %s",
            device.name,
        )

    # --------------------------------------------------

    async def disconnect(self):

        if not self.client:
            return

        if self.device.version == "new":

            notify = NEW_NOTIFY

        else:

            notify = OLD_CHARACTERISTIC

        await self.client.stop_notify(
            notify
        )

        await self.client.disconnect()

        self.connected = False

        _logger.info("Disconnected")

    # --------------------------------------------------

    def _notification(
        self,
        sender,
        data,
    ):

        events = self.parser.feed(data)

        if not self.on_event:
            return

        for event in events:

            self.on_event(event)

    # --------------------------------------------------

    async def write(
        self,
        packet: bytes,
    ):

        if not self.connected:
            raise RuntimeError(
                "BLE not connected"
            )

        if self.device.version == "new":

            characteristic = NEW_WRITE

            service = NEW_SERVICE

        else:

            characteristic = OLD_CHARACTERISTIC

            service = OLD_SERVICE

        chunks = PacketBuilder.split_packets(packet)

        for chunk in chunks:

            await self.client.write_gatt_char(
                characteristic,
                chunk,
                response=True,
            )

            await asyncio.sleep(0.03)

    # --------------------------------------------------

    async def start_game(
        self,
        players,
        config,
    ):

        packet = PacketBuilder.build_start_packet(
            players,
            config,
        )

        await self.write(packet)

    # --------------------------------------------------

    async def stop_game(
        self,
        players,
    ):

        packet = PacketBuilder.build_stop_packet(
            players,
        )

        await self.write(packet)