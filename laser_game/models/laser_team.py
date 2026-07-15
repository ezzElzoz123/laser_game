from odoo import api, fields, models


class LaserTeam(models.Model):
    _name = "laser.team"
    _description = "Laser Game Team"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "sequence"

    sequence = fields.Integer(default=10)

    active = fields.Boolean(default=True)

    name = fields.Char(required=True)

    code = fields.Char()

    color = fields.Selection([
        ("red", "Red"),
        ("blue", "Blue"),
        ("green", "Green"),
        ("yellow", "Yellow"),
    ], required=True)

    color_hex = fields.Char()

    match_id = fields.Many2one(
        "laser.match",
        required=True,
        ondelete="cascade",
    )

    sale_order_id = fields.Many2one(
        related="match_id.sale_order_id",
        store=True,
    )

    player_ids = fields.One2many(
        "laser.player",
        "team_id",
    )

    ########################################
    # Live Statistics
    ########################################

    score = fields.Integer(
        compute="_compute_statistics",
        store=True,
    )

    kills = fields.Integer(
        compute="_compute_statistics",
        store=True,
    )

    deaths = fields.Integer(
        compute="_compute_statistics",
        store=True,
    )

    alive_players = fields.Integer(
        compute="_compute_statistics",
        store=True,
    )

    connected_players = fields.Integer(
        compute="_compute_statistics",
        store=True,
    )

    total_players = fields.Integer(
        compute="_compute_statistics",
        store=True,
    )

    ########################################
    # Result
    ########################################

    winner = fields.Boolean()

    ready = fields.Boolean(
        compute="_compute_ready",
        store=True,
    )

    ########################################
    # Compute
    ########################################

    @api.depends(
        "player_ids",
        "player_ids.score",
        "player_ids.kills",
        "player_ids.deaths",
        "player_ids.connected",
        "player_ids.alive",
        "player_ids.ready",
    )
    def _compute_statistics(self):

        for rec in self:

            rec.score = sum(rec.player_ids.mapped("score"))

            rec.kills = sum(rec.player_ids.mapped("kills"))

            rec.deaths = sum(rec.player_ids.mapped("deaths"))

            rec.total_players = len(rec.player_ids)

            rec.alive_players = len(
                rec.player_ids.filtered(
                    lambda p: p.alive
                )
            )

            rec.connected_players = len(
                rec.player_ids.filtered(
                    lambda p: p.connected
                )
            )

    @api.depends("player_ids.ready")
    def _compute_ready(self):

        for rec in self:

            if not rec.player_ids:
                rec.ready = False
                continue

            rec.ready = all(
                rec.player_ids.mapped("ready")
            )

    ########################################
    # Buttons
    ########################################

    def action_reset_score(self):

        self.player_ids.action_reset_stats()

    def action_ready_team(self):

        self.player_ids.action_ready()

    def action_unready_team(self):

        self.player_ids.action_not_ready()

    def action_kill_all(self):

        self.player_ids.action_kill()

    def action_revive_all(self):

        self.player_ids.action_revive()