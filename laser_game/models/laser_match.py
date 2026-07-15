from odoo import api, fields, models
from odoo.exceptions import UserError


class LaserMatch(models.Model):
    _name = "laser.match"
    _description = "Laser Match"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _rec_name = "name"
    _order = "id desc"

    ##############################################
    # Basic
    ##############################################

    name = fields.Char(
        default=lambda self: self.env["ir.sequence"].next_by_code("laser.match")
    )

    active = fields.Boolean(default=True)

    sale_order_id = fields.Many2one(
        "sale.order",
        required=True,
        ondelete="cascade",
    )

    arena_id = fields.Many2one(
        "laser.arena",
        required=True,
    )

    company_id = fields.Many2one(
        related="sale_order_id.company_id",
        store=True,
    )

    sale_order_payment_status = fields.Selection(
        related="sale_order_id.payment_status",
        store=True,
    )

    ##############################################
    # Match
    ##############################################

    state = fields.Selection([
        ("draft", "Draft"),
        ("ready", "Ready"),
        ("countdown", "Countdown"),
        ("running", "Running"),
        ("paused", "Paused"),
        ("finished", "Finished"),
        ("cancelled", "Cancelled"),
    ], default="draft", tracking=True)

    game_mode = fields.Selection([
        ("tdm", "Team Death Match"),
        ("ffa", "Free For All"),
        ("domination", "Domination"),
        ("capture", "Capture Flag"),
    ], default="tdm")

    duration = fields.Integer(default=15)

    countdown = fields.Integer(default=10)

    start_time = fields.Datetime()

    end_time = fields.Datetime()

    ##############################################
    # Settings
    ##############################################

    health = fields.Integer(default=100)

    shield = fields.Integer(default=100)

    lives = fields.Integer(default=10)

    friendly_fire = fields.Boolean()

    night_mode = fields.Boolean()

    respawn = fields.Boolean(default=True)

    ##############################################
    # Relations
    ##############################################

    team_ids = fields.One2many(
        "laser.team",
        "match_id",
    )

    player_ids = fields.One2many(
        "laser.player",
        "match_id",
    )

    event_ids = fields.One2many(
        "laser.event",
        "match_id",
    )

    ##############################################
    # Live Dashboard
    ##############################################

    total_players = fields.Integer(
        compute="_compute_dashboard",
        store=True,
    )

    connected_players = fields.Integer(
        compute="_compute_dashboard",
        store=True,
    )

    alive_players = fields.Integer(
        compute="_compute_dashboard",
        store=True,
    )

    red_score = fields.Integer(
        compute="_compute_dashboard",
        store=True,
    )

    blue_score = fields.Integer(
        compute="_compute_dashboard",
        store=True,
    )

    winner_team_id = fields.Many2one(
        "laser.team",
    )

    @api.depends(
        "player_ids.connected",
        "player_ids.alive",
        "team_ids.score",
    )
    def _compute_dashboard(self):

        for rec in self:

            rec.total_players = len(rec.player_ids)

            rec.connected_players = len(
                rec.player_ids.filtered("connected")
            )

            rec.alive_players = len(
                rec.player_ids.filtered("alive")
            )

            red = rec.team_ids.filtered(
                lambda t: t.color == "red"
            )[:1]

            blue = rec.team_ids.filtered(
                lambda t: t.color == "blue"
            )[:1]

            rec.red_score = red.score if red else 0
            rec.blue_score = blue.score if blue else 0

    ################################################
    # Buttons
    ################################################

    def action_prepare(self):

        self.ensure_one()

        if not self.player_ids:
            raise UserError("No players.")

        self.state = "ready"

    def action_start(self):

        self.ensure_one()

        if not self.player_ids:
            raise UserError("No players.")

        if self.sale_order_id.payment_status != "paid":
            raise UserError(
                "Payment is not complete for order %s yet. "
                "The match cannot start until it is fully paid."
                % (self.sale_order_id.name or "")
            )

        self.write({
            "state": "running",
            "start_time": fields.Datetime.now(),
        })

    def action_pause(self):

        self.state = "paused"

    def action_resume(self):

        self.state = "running"

    def action_finish(self):

        self.write({
            "state": "finished",
            "end_time": fields.Datetime.now(),
        })

    def action_cancel(self):

        self.state = "cancelled"

    def action_reset(self):

        self.player_ids.action_reset_stats()

        self.state = "draft"