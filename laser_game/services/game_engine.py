# -*- coding: utf-8 -*-

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional

from .packet_parser import HitEvent


class Team(str, Enum):
    RED = "red"
    BLUE = "blue"


class PlayerState(str, Enum):
    ALIVE = "alive"
    DEAD = "dead"


@dataclass(slots=True)
class Player:

    player_id: int

    team: Team

    max_hp: int = 100

    hp: int = 100

    kills: int = 0

    deaths: int = 0

    hits: int = 0

    friendly_fire: int = 0

    state: PlayerState = PlayerState.ALIVE

    last_hit: Optional[datetime] = None


@dataclass(slots=True)
class MatchEvent:

    timestamp: datetime

    event: str

    attacker: Optional[int]

    victim: Optional[int]

    message: str


class GameEngine:

    def __init__(self):

        self.players: Dict[int, Player] = {}

        self.events: List[MatchEvent] = []

        self.started = False

    # ---------------------------------------------------

    def start(self):

        self.started = True

        self.events.clear()

        for player in self.players.values():

            player.hp = player.max_hp

            player.kills = 0

            player.deaths = 0

            player.hits = 0

            player.friendly_fire = 0

            player.state = PlayerState.ALIVE

        self.log(
            "match_started",
            None,
            None,
            "Match Started",
        )

    # ---------------------------------------------------

    def stop(self):

        self.started = False

        self.log(
            "match_finished",
            None,
            None,
            "Match Finished",
        )

    # ---------------------------------------------------

    def add_player(
        self,
        player_id: int,
        team: Team,
        hp: int = 100,
    ):

        self.players[player_id] = Player(
            player_id=player_id,
            team=team,
            hp=hp,
            max_hp=hp,
        )

    # ---------------------------------------------------

    def process_hit(self, event: HitEvent):

        if not self.started:
            return

        if event.victim not in self.players:
            return

        victim = self.players[event.victim]

        attacker = None

        if event.attacker in self.players:

            attacker = self.players[event.attacker]

        victim.last_hit = datetime.now()

        victim.hp = event.hp

        if attacker:

            attacker.hits += 1

            if attacker.team == victim.team:
                attacker.friendly_fire += 1

        if event.kill or event.hp == 0:

            self.kill_player(
                attacker,
                victim,
            )

            return

        self.log(
            "hit",
            event.attacker,
            event.victim,
            f"Player {event.attacker} hit Player {event.victim}",
        )

    # ---------------------------------------------------

    def kill_player(
        self,
        attacker: Optional[Player],
        victim: Player,
    ):

        if victim.state == PlayerState.DEAD:
            return

        victim.state = PlayerState.DEAD

        victim.hp = 0

        victim.deaths += 1

        if attacker:

            attacker.kills += 1

        self.log(
            "kill",
            attacker.player_id if attacker else None,
            victim.player_id,
            f"Player {victim.player_id} eliminated",
        )

    # ---------------------------------------------------

    def respawn(
        self,
        player_id: int,
    ):

        if player_id not in self.players:
            return

        player = self.players[player_id]

        player.state = PlayerState.ALIVE

        player.hp = player.max_hp

        self.log(
            "respawn",
            None,
            player_id,
            f"Player {player_id} respawned",
        )

    # ---------------------------------------------------

    def alive_players(self, team: Team):

        return [

            p

            for p in self.players.values()

            if p.team == team
            and p.state == PlayerState.ALIVE

        ]

    # ---------------------------------------------------

    def team_score(self, team: Team):

        score = 0

        for player in self.players.values():

            if player.team != team:
                continue

            score += player.kills

        return score

    # ---------------------------------------------------

    def winner(self):

        red = self.team_score(Team.RED)

        blue = self.team_score(Team.BLUE)

        if red > blue:
            return Team.RED

        if blue > red:
            return Team.BLUE

        return None

    # ---------------------------------------------------

    def leaderboard(self):

        return sorted(

            self.players.values(),

            key=lambda p: (

                p.kills,

                -p.deaths,

                p.hits,

            ),

            reverse=True,

        )

    # ---------------------------------------------------

    def statistics(self):

        return {

            "red_score": self.team_score(Team.RED),

            "blue_score": self.team_score(Team.BLUE),

            "alive_red": len(
                self.alive_players(Team.RED)
            ),

            "alive_blue": len(
                self.alive_players(Team.BLUE)
            ),

            "winner": self.winner(),

            "players": len(self.players),

            "events": len(self.events),

        }

    # ---------------------------------------------------

    def log(
        self,
        event,
        attacker,
        victim,
        message,
    ):

        self.events.append(

            MatchEvent(

                timestamp=datetime.now(),

                event=event,

                attacker=attacker,

                victim=victim,

                message=message,

            )

        )