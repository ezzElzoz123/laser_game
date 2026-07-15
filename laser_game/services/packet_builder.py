# -*- coding: utf-8 -*-

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List


START_BYTE = 0xAA
DEVICE_GROUP = 0x08

START_GAME_OPCODE = 0x1C
STOP_GAME_OPCODE = 0x11

BLE_PACKET_SIZE = 20


@dataclass(slots=True)
class StartGameConfig:
    team: int  # 0 = Red, 1 = Blue

    health: int = 5

    countdown_minutes: int = 10
    countdown_seconds: int = 0

    shooting_type: int = 1
    sensitivity_level: int = 1
    game_mode: int = 1
    night_mode: bool = False


class PacketBuilder:

    # -----------------------------
    # Public API
    # -----------------------------

    @classmethod
    def build_start_packet(
        cls,
        players: Iterable[int],
        config: StartGameConfig,
    ) -> bytes:

        packet = bytearray()

        packet.extend([
            START_BYTE,
            DEVICE_GROUP,
            START_GAME_OPCODE,
        ])

        packet.extend(cls.build_player_mask(players))

        packet.append(0x01)

        packet.append(config.health)

        packet.append(0x00)

        packet.append(0x02)

        packet.append(0x00)

        packet.append(cls.build_flags(config))

        packet.append(config.team)

        packet.append(config.countdown_minutes)

        packet.append(config.countdown_seconds)

        packet.extend([0x00, 0x00, 0x00])

        packet.append(cls.calculate_checksum(packet))

        return bytes(packet)

    @classmethod
    def build_stop_packet(
        cls,
        players: Iterable[int],
    ) -> bytes:

        packet = bytearray()

        packet.extend([
            START_BYTE,
            DEVICE_GROUP,
            STOP_GAME_OPCODE,
        ])

        packet.extend(cls.build_player_mask(players))

        packet.extend([0x00, 0x00])

        packet.append(cls.calculate_checksum(packet))

        return bytes(packet)

    @classmethod
    def split_packets(
        cls,
        payload: bytes,
        size: int = BLE_PACKET_SIZE,
    ) -> List[bytes]:

        return [
            payload[i:i + size]
            for i in range(0, len(payload), size)
        ]

    # -----------------------------
    # Helpers
    # -----------------------------

    @staticmethod
    def calculate_checksum(data: bytes | bytearray) -> int:
        return sum(data) & 0xFF

    @staticmethod
    def build_player_mask(players: Iterable[int]) -> bytes:
        """
        15 bytes
        120 players

        Player 1 -> bit0
        Player 2 -> bit1
        """

        mask = bytearray(15)

        for player in players:

            if player <= 0:
                continue

            index = player - 1

            byte_index = index // 8

            bit_index = index % 8

            if byte_index >= 15:
                continue

            mask[byte_index] |= 1 << bit_index

        return bytes(mask)

    @staticmethod
    def build_flags(config: StartGameConfig) -> int:

        flags = 0

        # Shooting

        if config.shooting_type == 1:
            flags |= 1 << 0

        elif config.shooting_type == 2:
            flags |= 1 << 1

        # Sensitivity

        if config.sensitivity_level == 2:
            flags |= 1 << 2

        elif config.sensitivity_level == 3:
            flags |= (1 << 2)
            flags |= (1 << 3)

        # Game Mode

        if config.game_mode == 1:
            flags |= 1 << 4

        elif config.game_mode == 2:
            flags |= 1 << 5

        elif config.game_mode == 3:
            flags |= (1 << 4)
            flags |= (1 << 5)

        elif config.game_mode == 4:
            flags |= 1 << 6

        if config.night_mode:
            flags |= 1 << 7

        return flags