# -*- coding: utf-8 -*-

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional


HEADER = bytes([0xAA, 0x55])


class WeaponType(str, Enum):
    PISTOL = "pistol"
    SMG = "smg"
    RIFLE = "rifle"
    UNKNOWN = "unknown"


@dataclass(slots=True)
class PlayerEquipment:
    shield_level: int
    armor_level: int
    weapon: WeaponType


@dataclass(slots=True)
class HitEvent:

    victim: int

    attacker: int

    hp: int

    kill: bool

    equipment: PlayerEquipment


class PacketParser:

    def __init__(self):

        self._buffer = bytearray()

    # ----------------------------------------------------

    def feed(self, data: bytes):

        """
        Feed raw BLE notification.

        Returns list[HitEvent]
        """

        self._buffer.extend(data)

        events = []

        while True:

            frame = self._extract_frame()

            if frame is None:
                break

            event = self.parse_frame(frame)

            if event:
                events.append(event)

        return events

    # ----------------------------------------------------

    def _extract_frame(self) -> Optional[bytes]:

        if len(self._buffer) < 3:
            return None

        header = self._buffer.find(HEADER)

        if header == -1:
            self._buffer.clear()
            return None

        if header > 0:
            del self._buffer[:header]

        if len(self._buffer) < 3:
            return None

        payload_length = self._buffer[2]

        total_length = payload_length + 3

        if len(self._buffer) < total_length:
            return None

        frame = bytes(self._buffer[:total_length])

        del self._buffer[:total_length]

        return frame

    # ----------------------------------------------------

    @staticmethod
    def parse_frame(frame: bytes) -> Optional[HitEvent]:

        if not PacketParser.validate_checksum(frame):
            return None

        victim = int.from_bytes(
            frame[5:7],
            "little",
        )

        kill = frame[7] == 0x01

        hp = int.from_bytes(
            frame[8:10],
            "little",
        )

        attacker = frame[10]

        equipment = PacketParser.parse_equipment(
            frame[12]
        )

        return HitEvent(
            victim=victim,
            attacker=attacker,
            hp=hp,
            kill=kill,
            equipment=equipment,
        )

    # ----------------------------------------------------

    @staticmethod
    def validate_checksum(frame: bytes) -> bool:

        expected = frame[-1]

        actual = sum(frame[:-1]) & 0xFF

        return expected == actual

    # ----------------------------------------------------

    @staticmethod
    def parse_equipment(byte: int) -> PlayerEquipment:

        shield_bits = byte & 0b11

        armor_bits = (byte >> 2) & 0b11

        weapon_bits = (byte >> 4) & 0b111

        shield = PacketParser.decode_level(
            shield_bits
        )

        armor = PacketParser.decode_level(
            armor_bits
        )

        weapon = PacketParser.decode_weapon(
            weapon_bits
        )

        return PlayerEquipment(
            shield_level=shield,
            armor_level=armor,
            weapon=weapon,
        )

    # ----------------------------------------------------

    @staticmethod
    def decode_level(bits: int) -> int:

        if bits == 0:
            return 1

        if bits == 1:
            return 2

        return 3

    # ----------------------------------------------------

    @staticmethod
    def decode_weapon(bits: int) -> WeaponType:

        if bits & 0b001:
            return WeaponType.PISTOL

        if bits & 0b010:
            return WeaponType.SMG

        if bits & 0b100:
            return WeaponType.RIFLE

        return WeaponType.UNKNOWN