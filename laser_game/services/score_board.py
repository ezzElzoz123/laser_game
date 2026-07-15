# -*- coding: utf-8 -*-

from __future__ import annotations

from dataclasses import asdict
from typing import Dict, List

from .game_engine import GameEngine, Player, Team


class ScoreBoard:

    def __init__(self, engine: GameEngine):
        self.engine = engine

    # ---------------------------------------------------------
    # Team Statistics
    # ---------------------------------------------------------

    def team_statistics(self) -> Dict:

        red_players = [
            p for p in self.engine.players.values()
            if p.team == Team.RED
        ]

        blue_players = [
            p for p in self.engine.players.values()
            if p.team == Team.BLUE
        ]

        return {

            "red": {

                "score": self.engine.team_score(Team.RED),

                "alive": len(self.engine.alive_players(Team.RED)),

                "dead": len(red_players) - len(self.engine.alive_players(Team.RED)),

                "players": len(red_players),

            },

            "blue": {

                "score": self.engine.team_score(Team.BLUE),

                "alive": len(self.engine.alive_players(Team.BLUE)),

                "dead": len(blue_players) - len(self.engine.alive_players(Team.BLUE)),

                "players": len(blue_players),

            }

        }

    # ---------------------------------------------------------
    # Player Ranking
    # ---------------------------------------------------------

    def leaderboard(self):

        players = sorted(

            self.engine.players.values(),

            key=lambda p: (

                p.kills,

                p.hits,

                -p.deaths,

            ),

            reverse=True,

        )

        return [

            {

                "rank": index + 1,

                "player_id": player.player_id,

                "team": player.team.value,

                "kills": player.kills,

                "deaths": player.deaths,

                "hits": player.hits,

                "hp": player.hp,

                "alive": player.state.value,

            }

            for index, player in enumerate(players)

        ]

    # ---------------------------------------------------------
    # MVP
    # ---------------------------------------------------------

    def mvp(self):

        ranking = self.engine.leaderboard()

        if not ranking:
            return None

        player = ranking[0]

        return {

            "player": player.player_id,

            "team": player.team.value,

            "kills": player.kills,

            "hits": player.hits,

            "deaths": player.deaths,

        }

    # ---------------------------------------------------------
    # Kill / Death Ratio
    # ---------------------------------------------------------

    def kd_ratio(self, player: Player):

        if player.deaths == 0:

            return float(player.kills)

        return round(

            player.kills / player.deaths,

            2,

        )

    # ---------------------------------------------------------
    # Accuracy
    # ---------------------------------------------------------

    def accuracy(self, player: Player):

        if player.hits == 0:

            return 0

        if player.kills == 0:

            return 0

        return round(

            player.kills / player.hits * 100,

            2,

        )

    # ---------------------------------------------------------
    # Player Card
    # ---------------------------------------------------------

    def player_statistics(
        self,
        player_id: int,
    ):

        player = self.engine.players[player_id]

        return {

            "player_id": player.player_id,

            "team": player.team.value,

            "hp": player.hp,

            "alive": player.state.value,

            "kills": player.kills,

            "deaths": player.deaths,

            "hits": player.hits,

            "friendly_fire": player.friendly_fire,

            "kd": self.kd_ratio(player),

            "accuracy": self.accuracy(player),

        }

    # ---------------------------------------------------------
    # Dashboard Payload
    # ---------------------------------------------------------

    def dashboard(self):

        return {

            "running": self.engine.started,

            "winner": self.engine.winner().value if self.engine.winner() else None,

            "statistics": self.team_statistics(),

            "leaderboard": self.leaderboard(),

            "mvp": self.mvp(),

            "events": [

                {

                    "time": event.timestamp.strftime("%H:%M:%S"),

                    "type": event.event,

                    "attacker": event.attacker,

                    "victim": event.victim,

                    "message": event.message,

                }

                for event in self.engine.events[-50:]

            ],

        }