from odoo import api, fields, models
from odoo.exceptions import ValidationError


class LaserPlayer(models.Model):
    _name = "laser.player"
    _description = "Laser Game Player"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "team_id, sequence, id"

    sequence = fields.Integer(default=10)

    active = fields.Boolean(default=True)

    match_id = fields.Many2one(
        "laser.match",
        required=True,
        ondelete="cascade",
    )

    sale_order_id = fields.Many2one(
        related="match_id.sale_order_id",
        store=True,
    )

    company_id = fields.Many2one(
        related="sale_order_id.company_id",
        store=True,
    )

    currency_id = fields.Many2one(
        related="sale_order_id.currency_id",
        store=True,
    )

    partner_id = fields.Many2one(
        "res.partner",
        required=True,
        tracking=True,
    )

    name = fields.Char(
        related="partner_id.name",
        store=True,
    )

    nickname = fields.Char()

    team_id = fields.Many2one(
        "laser.team",
        required=True,
        domain="[('match_id','=',match_id)]",
    )

    team_color = fields.Selection(
        related="team_id.color",
        store=True,
    )

    #########################################
    # BLE Identification
    #########################################

    number = fields.Integer(
        string="Player Number (BLE)",
        help="Number used inside the BLE bitmask sent to the equipment "
             "(1-120). Assigned automatically per match.",
    )

    #########################################
    # Equipment
    #########################################

    helmet_device_id = fields.Many2one(
        "laser.device",
        domain="[('device_type','=','helmet')]",
    )

    vest_device_id = fields.Many2one(
        "laser.device",
        domain="[('device_type','=','vest')]",
    )

    gun_device_id = fields.Many2one(
        "laser.device",
        domain="[('device_type','=','gun')]",
    )

    #########################################
    # Game
    #########################################

    health = fields.Integer(default=100)

    shield = fields.Integer(default=100)

    lives = fields.Integer(default=10)

    kills = fields.Integer(default=0)

    deaths = fields.Integer(default=0)

    assists = fields.Integer(default=0)

    shots = fields.Integer(default=0)

    hits = fields.Integer(default=0)

    score = fields.Integer(default=0)

    #########################################
    # Live
    #########################################

    connected = fields.Boolean()

    ready = fields.Boolean()

    alive = fields.Boolean(default=True)

    battery = fields.Integer()

    ping = fields.Integer()

    status = fields.Selection([
        ("waiting", "Waiting"),
        ("ready", "Ready"),
        ("playing", "Playing"),
        ("dead", "Dead"),
        ("offline", "Offline"),
    ], default="waiting")

    #########################################
    # Compute
    #########################################

    accuracy = fields.Float(
        compute="_compute_accuracy",
        store=True,
    )

    equipment_complete = fields.Boolean(
        compute="_compute_equipment_complete",
        store=True,
    )

    @api.depends("shots", "hits")
    def _compute_accuracy(self):
        for rec in self:
            if rec.shots:
                rec.accuracy = (rec.hits / rec.shots) * 100
            else:
                rec.accuracy = 0

    @api.depends(
        "helmet_device_id",
        "vest_device_id",
        "gun_device_id",
    )
    def _compute_equipment_complete(self):
        for rec in self:
            rec.equipment_complete = bool(
                rec.helmet_device_id
                and rec.vest_device_id
                and rec.gun_device_id
            )

    #########################################
    # Create / Numbering
    #########################################

    @api.model_create_multi
    def create(self, vals_list):

        records = super().create(vals_list)

        for rec in records:

            if rec.number:
                continue

            existing = rec.match_id.player_ids.mapped("number")

            next_number = 1

            while next_number in existing:
                next_number += 1

            rec.number = next_number

            existing.append(next_number)

        return records

    #########################################
    # Constraints
    #########################################

    _sql_constraints = [
        (
            "laser_player_match_number_unique",
            "unique(match_id, number)",
            "This player number is already used in this match.",
        ),
    ]

    @api.constrains(
        "helmet_device_id",
        "vest_device_id",
        "gun_device_id",
    )
    def _check_unique_devices(self):

        for rec in self:

            players = self.search([
                ("match_id", "=", rec.match_id.id),
                ("id", "!=", rec.id),
            ])

            if rec.helmet_device_id and rec.helmet_device_id in players.mapped("helmet_device_id"):
                raise ValidationError("Helmet already assigned to another player in this match.")

            if rec.vest_device_id and rec.vest_device_id in players.mapped("vest_device_id"):
                raise ValidationError("Vest already assigned to another player in this match.")

            if rec.gun_device_id and rec.gun_device_id in players.mapped("gun_device_id"):
                raise ValidationError("Gun already assigned to another player in this match.")

    #########################################
    # Buttons
    #########################################

    def action_ready(self):
        self.write({
            "ready": True,
            "status": "ready",
        })

    def action_not_ready(self):
        self.write({
            "ready": False,
            "status": "waiting",
        })

    def action_kill(self):

        self.write({
            "alive": False,
            "status": "dead",
            "deaths": self.deaths + 1,
        })

    def action_revive(self):

        self.write({
            "alive": True,
            "status": "playing",
            "health": 100,
            "shield": 100,
        })

    def action_reset_stats(self):

        self.write({
            "kills": 0,
            "deaths": 0,
            "assists": 0,
            "shots": 0,
            "hits": 0,
            "score": 0,
            "health": 100,
            "shield": 100,
            "alive": True,
        })
