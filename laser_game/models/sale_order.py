from odoo import api, fields, models


class SaleOrder(models.Model):
    _inherit = "sale.order"

    ##############################################
    # Laser Game
    ##############################################

    arena_id = fields.Many2one(
        "laser.arena",
        string="Arena",
        tracking=True,
    )

    match_ids = fields.One2many(
        "laser.match",
        "sale_order_id",
        string="Laser Matches",
    )

    match_count = fields.Integer(
        compute="_compute_match_count",
    )

    match_state = fields.Selection([
        ("none", "No Match"),
        ("draft", "Draft"),
        ("ready", "Ready"),
        ("countdown", "Countdown"),
        ("running", "Running"),
        ("paused", "Paused"),
        ("finished", "Finished"),
        ("cancelled", "Cancelled"),
    ], compute="_compute_match_state", store=True)

    ##############################################
    # Payment / Invoicing status
    ##############################################
    # Aggregates payment_state from all non-cancelled invoices linked to
    # this order, so laser.match can require full payment before a match
    # is allowed to start (action_start).

    payment_status = fields.Selection([
        ("no_invoice", "Nothing to Pay"),
        ("not_paid", "Not Paid"),
        ("partial", "Partially Paid"),
        ("paid", "Paid"),
        ("reversed", "Reversed"),
    ], compute="_compute_payment_status", store=True)

    ##############################################
    # Compute
    ##############################################

    @api.depends("match_ids")
    def _compute_match_count(self):
        for order in self:
            order.match_count = len(order.match_ids)

    @api.depends("match_ids.state")
    def _compute_match_state(self):
        for order in self:
            last_match = order.match_ids.filtered(
                lambda m: m.state != "cancelled"
            ).sorted("id", reverse=True)[:1]

            order.match_state = last_match.state if last_match else "none"

    @api.depends(
        "invoice_ids.state",
        "invoice_ids.payment_state",
        "invoice_ids.amount_residual",
    )
    def _compute_payment_status(self):

        for order in self:

            invoices = order.invoice_ids.filtered(
                lambda inv: inv.move_type == "out_invoice"
                and inv.state == "posted"
            )

            if not invoices:
                order.payment_status = "no_invoice"
                continue

            states = set(invoices.mapped("payment_state"))

            if states <= {"paid", "in_payment"}:
                order.payment_status = "paid"

            elif "reversed" in states:
                order.payment_status = "reversed"

            elif states & {"partial"}:
                order.payment_status = "partial"

            elif any(inv.amount_residual < inv.amount_total for inv in invoices):
                order.payment_status = "partial"

            else:
                order.payment_status = "not_paid"

    ##############################################
    # Buttons
    ##############################################

    def action_create_laser_match(self):

        self.ensure_one()

        if not self.arena_id:
            from odoo.exceptions import UserError
            raise UserError("Please select an Arena before creating a match.")

        match = self.env["laser.match"].create({
            "sale_order_id": self.id,
            "arena_id": self.arena_id.id,
        })

        return {
            "type": "ir.actions.act_window",
            "res_model": "laser.match",
            "view_mode": "form",
            "res_id": match.id,
        }

    def action_view_laser_matches(self):

        self.ensure_one()

        action = {
            "type": "ir.actions.act_window",
            "name": "Laser Matches",
            "res_model": "laser.match",
            "domain": [("sale_order_id", "=", self.id)],
            "view_mode": "tree,form",
        }

        if self.match_count == 1:
            action.update({
                "view_mode": "form",
                "res_id": self.match_ids.id,
            })

        return action
