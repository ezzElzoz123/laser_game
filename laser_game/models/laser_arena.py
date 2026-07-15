from odoo import api, fields, models


class LaserArena(models.Model):
    _name = "laser.arena"
    _description = "Laser Game Arena"
    _order = "name"

    name = fields.Char(required=True)
    code = fields.Char(required=True)
    active = fields.Boolean(default=True)

    max_players = fields.Integer(default=20)
    max_teams = fields.Integer(default=2)

    notes = fields.Text()

    sale_order_ids = fields.One2many(
        "sale.order",
        "arena_id",
    )

    current_match_count = fields.Integer(
        compute="_compute_match_count"
    )

    @api.depends("sale_order_ids")
    def _compute_match_count(self):
        for rec in self:
            rec.current_match_count = len(
                rec.sale_order_ids.filtered(
                    lambda s: s.match_state in ("ready", "running", "paused")
                )
            )

    _sql_constraints = [
        (
            "arena_code_unique",
            "unique(code)",
            "Arena code must be unique."
        )
    ]