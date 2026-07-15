from odoo import fields, models


class LaserEvent(models.Model):
    _name = "laser.event"
    _description = "Laser Event"
    _order = "event_time desc"

    match_id = fields.Many2one(
        "laser.match",
        required=True,
        ondelete="cascade",
    )

    shooter_player_id = fields.Many2one(
        "laser.player",
    )

    target_player_id = fields.Many2one(
        "laser.player",
    )

    shooter_device_id = fields.Many2one(
        "laser.device",
    )

    target_device_id = fields.Many2one(
        "laser.device",
    )

    event_type = fields.Selection([
        ("hit", "Hit"),
        ("kill", "Kill"),
        ("respawn", "Respawn"),
        ("connect", "Connect"),
        ("disconnect", "Disconnect"),
        ("battery", "Battery"),
        ("start", "Start"),
        ("finish", "Finish"),
    ])

    damage = fields.Integer()

    health_before = fields.Integer()

    health_after = fields.Integer()

    shield_before = fields.Integer()

    shield_after = fields.Integer()

    raw_packet = fields.Text()

    event_time = fields.Datetime(
        default=fields.Datetime.now
    )