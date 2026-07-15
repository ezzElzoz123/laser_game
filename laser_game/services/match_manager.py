# -*- coding: utf-8 -*-

from __future__ import annotations

import logging

from .ble_gateway import BLEGateway
from .game_engine import GameEngine, Team
from .match_timer import MatchTimer
from .packet_builder import StartGameConfig
from .score_board import ScoreBoard

_logger = logging.getLogger(__name__)


class MatchManager:
    """
    Plain Python helper that wires the BLE gateway, the in-memory game
    engine and the scoreboard together for a single running match.

    This is intentionally NOT an Odoo model. Odoo (re)builds model
    instances as part of its registry lifecycle, so they must not carry
    long-lived, per-request mutable state (a BLE connection, a running
    timer thread, ...) - doing so previously crashed module installation
    on Odoo 19 (model instantiation signature changed) and would have been
    broken/unsafe on any version regardless.

    Instantiate one MatchManager per active match (e.g. keep it in a
    dict keyed by match id on the controller/orchestrator that owns the
    BLE bridge connection), and pass the Odoo `env` explicitly to the
    methods that need to read/write Odoo records.
    """

    def __init__(self):

        self.gateway = BLEGateway()
        self.engine = GameEngine()
        self.scoreboard = ScoreBoard(self.engine)

        self.timer = None

        # id of the laser.match currently loaded/running, used to resolve
        # BLE player numbers back to laser.player records and to persist
        # laser.event rows for the right match.
        self._match_id = None

        # Odoo environment captured from the match recordset passed to
        # load_match()/start_match(); used by the persistence helpers
        # below. Not set until a match has been loaded.
        self.env = None

    # ---------------------------------------------------------

    def load_match(self, match):

        self.engine.players.clear()

        self._match_id = match.id
        self.env = match.env

        for player in match.player_ids:

            team = (
                Team.RED
                if player.team_id.color == "red"
                else Team.BLUE
            )

            self.engine.add_player(
                player.number,
                team,
                hp=match.health,
            )

    # ---------------------------------------------------------

    async def connect_device(self, device):

        await self.gateway.connect(device)

        self.gateway.on_event = self.process_event

    # ---------------------------------------------------------

    def process_event(self, event):

        self.engine.process_hit(event)

        self._save_event(event)

        self._broadcast_dashboard()

    # ---------------------------------------------------------

    async def start_match(self, match):

        self.load_match(match)

        config = StartGameConfig(

            health=match.health,

            countdown_minutes=match.duration,

            team=0,

        )

        red = [
            p.number
            for p in match.player_ids
            if p.team_id.color == "red"
        ]

        blue = [
            p.number
            for p in match.player_ids
            if p.team_id.color == "blue"
        ]

        config.team = 0
        await self.gateway.start_game(
            red,
            config,
        )

        config.team = 1
        await self.gateway.start_game(
            blue,
            config,
        )

        self.engine.start()

        self.timer = MatchTimer(
            match.duration
        )

        self.timer.add_listener(
            self._timer_event
        )

        self.timer.start()

    # ---------------------------------------------------------

    async def stop_match(self):

        await self.gateway.stop_game(
            self.engine.players.keys()
        )

        self.engine.stop()

        if self.timer:
            self.timer.stop()

    # ---------------------------------------------------------

    def _timer_event(self, event):

        if event.event == "finished":

            self.engine.stop()

            if self._match_id:

                self.env["laser.match"].sudo().browse(
                    self._match_id
                ).action_finish()

            self._broadcast_dashboard()

    # ---------------------------------------------------------

    def _save_event(self, event):

        if not self._match_id:
            return

        players = self.env["laser.player"].sudo().search([
            ("match_id", "=", self._match_id),
            ("number", "in", [event.victim, event.attacker]),
        ])

        victim = players.filtered(
            lambda p: p.number == event.victim
        )[:1]

        attacker = players.filtered(
            lambda p: p.number == event.attacker
        )[:1]

        self.env["laser.event"].sudo().create({

            "match_id": self._match_id,

            "shooter_player_id": attacker.id if attacker else False,

            "target_player_id": victim.id if victim else False,

            "event_type": "kill" if event.kill else "hit",

            "health_after": event.hp,

        })

    # ---------------------------------------------------------

    def _broadcast_dashboard(self):

        payload = self.scoreboard.dashboard()

        self.env["bus.bus"]._sendone(

            "laser_dashboard",

            "dashboard_update",

            payload,

        )

    # ---------------------------------------------------------

    def dashboard(self):

        return self.scoreboard.dashboard()
