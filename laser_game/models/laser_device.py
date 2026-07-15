from odoo import api, fields, models
from odoo.exceptions import ValidationError


class LaserDevice(models.Model):
    _name = "laser.device"
    _description = "Laser Game Device"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _rec_name = "display_name"
    _order = "device_type,name"

    active = fields.Boolean(default=True)

    name = fields.Char(required=True, tracking=True)

    code = fields.Char(required=True)

    display_name = fields.Char(
        compute="_compute_display_name",
        store=True,
    )

    ###################################
    # Device
    ###################################

    device_type = fields.Selection([
        ("helmet", "Helmet"),
        ("vest", "Vest"),
        ("gun", "Gun"),
    ], required=True)

    color = fields.Selection([
        ("red", "Red"),
        ("blue", "Blue"),
        ("neutral", "Neutral"),
    ], default="neutral")

    ###################################
    # BLE
    ###################################

    ble_name = fields.Char()

    ble_address = fields.Char()

    service_uuid = fields.Char()

    write_uuid = fields.Char()

    notify_uuid = fields.Char()

    firmware = fields.Char()

    ###################################
    # Status
    ###################################

    battery = fields.Integer()

    rssi = fields.Integer()

    connected = fields.Boolean()

    paired = fields.Boolean()

    online = fields.Boolean()

    last_seen = fields.Datetime()

    ###################################
    # Assignment
    ###################################

    player_id = fields.Many2one(
        "laser.player",
    )

    sale_order_id = fields.Many2one(
        related="player_id.sale_order_id",
        store=True,
    )

    bridge_id = fields.Many2one(
        "laser.bridge"
    )

    ###################################
    # Statistics
    ###################################

    packet_sent = fields.Integer()

    packet_received = fields.Integer()

    error_count = fields.Integer()

    ###################################
    # Compute
    ###################################

    @api.depends("name", "device_type")
    def _compute_display_name(self):

        for rec in self:
            rec.display_name = "%s - %s" % (
                rec.device_type.upper() if rec.device_type else '',
                rec.name,
            )

    ###################################
    # Constraints
    ###################################

    _sql_constraints = [

        (
            "laser_device_code_unique",
            "unique(code)",
            "Device code already exists."
        ),

        (
            "laser_device_ble_unique",
            "unique(ble_address)",
            "BLE Address already exists."
        ),

    ]

    ###################################
    # Buttons
    ###################################

    def action_connect(self):
        """
        NOTE: individual helmets/vests/guns are NOT connected to Odoo
        directly over BLE - only the receiver (see `laser.bridge`) is.
        The receiver then talks to all equipment over its own wireless
        protocol, addressing each piece of equipment by player number.
        This button only marks the equipment as "in use" in Odoo; the
        real BLE connection is made once, on the receiver's record
        (Laser Game > Bridges), via its Connect button.
        """

        self.write({
            "connected": True,
            "online": True,
        })

    def action_disconnect(self):

        self.write({
            "connected": False,
        })

    def action_pair(self):

        self.paired = True

    def action_unpair(self):

        self.paired = False

    def action_reset_statistics(self):

        self.write({
            "packet_sent": 0,
            "packet_received": 0,
            "error_count": 0,
        })

    def action_ping(self):
        """
        المرحلة الثانية:
        هنبعت Ping Packet للجهاز.
        """
        return True