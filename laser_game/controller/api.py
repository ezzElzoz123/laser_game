# -*- coding: utf-8 -*-

from __future__ import annotations

import json
import logging

from odoo import http
from odoo.http import request

from ..services.ble_gateway import BLEGateway
from ..services.game_engine import GameEngine, Team
from ..services.match_timer import MatchTimer
from ..services.packet_builder import StartGameConfig
from ..services.score_board import ScoreBoard

_logger = logging.getLogger(__name__)


gateway = BLEGateway()
engine = GameEngine()
scoreboard = ScoreBoard(engine)
timer = None


class LaserGameAPI(http.Controller):

    # -----------------------------------------------------
    # Devices
    # -----------------------------------------------------

    @http.route(
        "/laser/api/devices",
        auth="user",
        type="jsonrpc",
        methods=["POST"],
    )
    async def devices(self):

        devices = await gateway.scan()

        return [
            {
                "name": d.name,
                "address": d.address,
                "version": d.version,
            }
            for d in devices
        ]

    # -----------------------------------------------------
    # Connect
    # -----------------------------------------------------

    @http.route(
        "/laser/api/connect",
        auth="user",
        type="jsonrpc",
        methods=["POST"],
    )
    async def connect(self, address):

        devices = await gateway.scan()

        device = next(
            x for x in devices
            if x.address == address
        )

        await gateway.connect(device)

        return {
            "success": True,
        }

    # -----------------------------------------------------
    # Disconnect
    # -----------------------------------------------------

    @http.route(
        "/laser/api/disconnect",
        auth="user",
        type="jsonrpc",
        methods=["POST"],
    )
    async def disconnect(self):

        await gateway.disconnect()

        return {
            "success": True,
        }

    # -----------------------------------------------------
    # Start Match
    # -----------------------------------------------------

    @http.route(
        "/laser/api/start",
        auth="user",
        type="jsonrpc",
        methods=["POST"],
    )
    async def start(
        self,
        red_players,
        blue_players,
        minutes,
        hp,
    ):

        global timer

        engine.players.clear()

        for p in red_players:
            engine.add_player(
                p,
                Team.RED,
                hp,
            )

        for p in blue_players:
            engine.add_player(
                p,
                Team.BLUE,
                hp,
            )

        cfg = StartGameConfig(
            team=0,
            health=hp,
            countdown_minutes=minutes,
        )

        await gateway.start_game(
            red_players,
            cfg,
        )

        cfg.team = 1

        await gateway.start_game(
            blue_players,
            cfg,
        )

        engine.start()

        timer = MatchTimer(minutes)

        timer.start()

        return {
            "success": True,
        }

    # -----------------------------------------------------
    # Stop Match
    # -----------------------------------------------------

    @http.route(
        "/laser/api/stop",
        auth="user",
        type="jsonrpc",
        methods=["POST"],
    )
    async def stop(self):

        players = list(engine.players.keys())

        await gateway.stop_game(players)

        engine.stop()

        if timer:
            timer.stop()

        return {
            "success": True,
        }

    # -----------------------------------------------------
    # Dashboard
    # -----------------------------------------------------

    @http.route(
        "/laser/api/dashboard",
        auth="user",
        type="jsonrpc",
        methods=["POST"],
    )
    def dashboard(self):

        return scoreboard.dashboard()

    # -----------------------------------------------------
    # Player
    # -----------------------------------------------------

    @http.route(
        "/laser/api/player/<int:player_id>",
        auth="user",
        type="http",
    )
    def player(self, player_id):

        data = scoreboard.player_statistics(
            player_id
        )

        return request.make_json_response(
            data
        )

    # -----------------------------------------------------
    # Events
    # -----------------------------------------------------

    @http.route(
        "/laser/api/events",
        auth="user",
        type="http",
    )
    def events(self):

        data = [

            {
                "time": e.timestamp.isoformat(),
                "event": e.event,
                "attacker": e.attacker,
                "victim": e.victim,
                "message": e.message,
            }

            for e in engine.events

        ]

        return request.make_json_response(data)