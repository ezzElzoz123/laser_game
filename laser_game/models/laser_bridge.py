from odoo import api, fields, models


class LaserBridge(models.Model):
    _name = "laser.bridge"
    _description = "Laser BLE Bridge"

    name = fields.Char(required=True)

    ip_address = fields.Char()

    port = fields.Integer(default=8001)

    token = fields.Char()

    online = fields.Boolean()

    version = fields.Char()

    last_ping = fields.Datetime()

    arena_id = fields.Many2one(
        "laser.arena"
    )

    device_ids = fields.One2many(
        "laser.device",
        "bridge_id"
    )

    device_count = fields.Integer(
        compute="_compute_device_count"
    )

    @api.depends("device_ids")
    def _compute_device_count(self):

        for rec in self:
            rec.device_count = len(rec.device_ids)