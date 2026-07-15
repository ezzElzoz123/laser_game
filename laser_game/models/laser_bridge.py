import logging

from odoo import api, fields, models
from odoo.exceptions import UserError

from ..services.ble_runtime import BLERuntime

_logger = logging.getLogger(__name__)


class LaserBridge(models.Model):
    _name = "laser.bridge"
    _description = "Laser BLE Bridge (Receiver)"

    name = fields.Char(required=True)

    # Kept for a future "remote bridge machine reachable over the
    # network" setup. Not used by the current BLE-over-USB/onboard
    # adapter flow below (ble_name/ble_address).
    ip_address = fields.Char()

    port = fields.Integer(default=8001)

    token = fields.Char()

    ###################################
    # BLE (the physical receiver)
    ###################################

    ble_name = fields.Char(
        help="Advertised BLE name of the receiver, e.g. 'PJY-1234' or "
             "'WYC-1234'. Filled in automatically by 'Scan'.",
    )

    ble_address = fields.Char(
        help="BLE MAC/UUID address of the receiver. Filled in "
             "automatically by 'Scan'.",
    )

    ble_version = fields.Selection([
        ("old", "Old protocol (WYC)"),
        ("new", "New protocol (PJY)"),
    ])

    online = fields.Boolean(
        string="Connected",
        help="True while Odoo holds an active BLE connection to this "
             "receiver.",
    )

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

    ###################################
    # Buttons
    ###################################

    def action_scan(self):
        """
        Looks for nearby receivers over BLE and stores the first match
        found on this record. Requires the Odoo server process to run on
        a machine that has a Bluetooth adapter physically close to the
        receiver (built-in or USB dongle) and the 'bleak' Python package
        installed.
        """

        self.ensure_one()

        runtime = BLERuntime.instance()

        try:
            devices = runtime.scan(timeout=10)

        except RuntimeError as exc:
            # bleak not installed on this machine
            raise UserError(str(exc))

        except Exception as exc:
            _logger.exception("BLE scan failed")
            raise UserError(repr(exc))

        if not devices:
            raise UserError(
                "No receiver found. Make sure the receiver is powered "
                "on, in range, and not already connected to another "
                "application/phone."
            )

        device = devices[0]

        self.write({
            "ble_name": device.name,
            "ble_address": device.address,
            "ble_version": device.version,
        })

        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": "Receiver found",
                "message": "%s (%s)" % (device.name, device.address),
                "type": "success",
            },
        }

    def action_connect(self):

        self.ensure_one()

        if not self.ble_address:
            raise UserError(
                "No receiver selected yet. Click 'Scan' first."
            )

        runtime = BLERuntime.instance()

        from ..services.ble_gateway import LaserDevice

        device = LaserDevice(
            name=self.ble_name or "",
            address=self.ble_address,
            version=self.ble_version or "old",
        )

        try:
            runtime.connect(device)

        except Exception as exc:
            _logger.exception("BLE connect failed")
            raise UserError("Could not connect to the receiver: %s" % exc)

        # Make sure future hit/kill/battery events coming from the
        # receiver get written back into this database.
        runtime.add_event_listener(self._make_event_handler())

        self.write({
            "online": True,
            "last_ping": fields.Datetime.now(),
        })

    def action_disconnect(self):

        self.ensure_one()

        runtime = BLERuntime.instance()

        try:
            runtime.disconnect()

        except Exception as exc:
            _logger.exception("BLE disconnect failed")
            raise UserError(
                "Could not disconnect cleanly: %s" % exc
            )

        self.online = False

    ###################################
    # BLE event -> database bridge
    ###################################

    def _make_event_handler(self):
        """
        Returns a callback safe to call from the BLE background thread:
        it opens its own cursor/environment (the thread that raises the
        BLE notification is NOT an Odoo worker thread and does not have
        one already).
        """

        db_name = self.env.cr.dbname

        def handler(event):

            try:
                import odoo

                registry = odoo.registry(db_name)

                with registry.cursor() as cr:

                    env = api.Environment(
                        cr, api.SUPERUSER_ID, {}
                    )

                    match = env["laser.match"].sudo().search(
                        [("state", "=", "running")],
                        limit=1,
                    )

                    if not match:
                        _logger.warning(
                            "Received a BLE event but no match is "
                            "currently running, dropping it: %s",
                            event,
                        )
                        return

                    env["laser.event"].sudo().create({
                        "match_id": match.id,
                        "event_type": (
                            "kill" if getattr(event, "kill", False)
                            else "hit"
                        ),
                        "health_after": getattr(event, "hp", 0),
                        "raw_packet": str(event),
                    })

            except Exception:
                _logger.exception(
                    "Failed to persist BLE event coming from receiver"
                )

        return handler
