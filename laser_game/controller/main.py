# -*- coding: utf-8 -*-

from odoo import http
from odoo.http import request


class LaserGameController(http.Controller):

    # ----------------------------------------------------
    # Dashboard
    # ----------------------------------------------------

    @http.route(
        "/laser/dashboard",
        auth="user",
        website=False,
    )
    def dashboard(self, **kwargs):

        values = {

            "title": "Laser Tag Dashboard",

        }

        return request.render(
            "laser_game.dashboard",
            values,
        )

    # ----------------------------------------------------
    # Arena Screen (TV)
    # ----------------------------------------------------

    @http.route(
        "/laser/arena",
        auth="user",
        website=False,
    )
    def arena(self, **kwargs):

        return request.render(
            "laser_game.arena_screen",
            {},
        )

    # ----------------------------------------------------
    # Scoreboard Screen
    # ----------------------------------------------------

    @http.route(
        "/laser/scoreboard",
        auth="user",
        website=False,
    )
    def scoreboard(self, **kwargs):

        return request.render(
            "laser_game.scoreboard_screen",
            {},
        )

    # ----------------------------------------------------
    # Match Screen
    # ----------------------------------------------------

    @http.route(
        "/laser/match/<int:match_id>",
        auth="user",
        website=False,
    )
    def match(
        self,
        match_id,
        **kwargs,
    ):

        match = request.env[
            "laser.match"
        ].sudo().browse(match_id)

        if not match.exists():

            return request.not_found()

        return request.render(

            "laser_game.match_screen",

            {

                "match": match,

            },

        )

    # ----------------------------------------------------
    # TV Mode
    # ----------------------------------------------------

    @http.route(
        "/laser/tv",
        auth="public",
        website=True,
    )
    def tv(self):

        return request.render(

            "laser_game.tv_dashboard",

            {},

        )