from odoo import api, fields, models


class ApprovalRequest(models.Model):
    _inherit = "approval.request"

    is_perdiem_request = fields.Boolean(
        string="Perdiem Advance Request", default=True
    )
    request_date = fields.Date(
        string="Date", default=fields.Date.context_today
    )
    employee_id = fields.Many2one(
        "hr.employee",
        string="Requested By (Employee)",
        compute="_compute_employee_details",
        store=True,
        readonly=False,
    )
    department_id = fields.Many2one(
        "hr.department",
        string="Section/Department",
        compute="_compute_employee_details",
        store=True,
        readonly=False,
    )
    immediate_supervisor_id = fields.Many2one(
        "hr.employee",
        string="Immediate Supervisor",
        compute="_compute_employee_details",
        store=True,
        readonly=False,
    )

    work_order_no = fields.Char(string="Work Order No")
    customer_name = fields.Char(string="Customer Name")
    activities_to_perform = fields.Text(string="Activities to be performed")

    # Cost Breakdown
    currency_id = fields.Many2one(
        "res.currency",
        string="Currency",
        default=lambda self: self.env.company.currency_id,
    )
    perdiem_food = fields.Monetary(string="Perdiem for Food", currency_field="currency_id")
    perdiem_accommodation = fields.Monetary(string="Perdiem for Accommodation", currency_field="currency_id")
    perdiem_fuel = fields.Monetary(string="Fuel", currency_field="currency_id")
    perdiem_others_desc = fields.Char(string="Others Description")
    perdiem_others = fields.Monetary(string="Others Amount", currency_field="currency_id")
    perdiem_total = fields.Monetary(
        string="Total",
        compute="_compute_perdiem_total",
        store=True,
        currency_field="currency_id",
    )

    means_of_transport = fields.Char(string="Means of Transport")
    destination = fields.Char(string="Destination")
    comments = fields.Text(string="Comments if any")

    # Tana II Manager Approval tracking
    manager_approved_by = fields.Many2one("res.users", string="Approved By (Tana II Manager)", readonly=True)
    manager_approved_date = fields.Date(string="Approval Date", readonly=True)

    @api.depends("request_owner_id")
    def _compute_employee_details(self):
        for rec in self:
            emp = self.env["hr.employee"].search(
                [("user_id", "=", rec.request_owner_id.id)], limit=1
            )
            rec.employee_id = emp
            rec.department_id = emp.department_id
            rec.immediate_supervisor_id = emp.parent_id

    @api.depends("perdiem_food", "perdiem_accommodation", "perdiem_fuel", "perdiem_others")
    def _compute_perdiem_total(self):
        for rec in self:
            rec.perdiem_total = (
                (rec.perdiem_food or 0.0)
                + (rec.perdiem_accommodation or 0.0)
                + (rec.perdiem_fuel or 0.0)
                + (rec.perdiem_others or 0.0)
            )

    def action_approve(self, approver=None):
        res = super().action_approve(approver=approver)
        for rec in self:
            if rec.request_status == "approved":
                rec.write({
                    "manager_approved_by": self.env.user.id,
                    "manager_approved_date": fields.Date.today(),
                })
        return res

    def action_print_perdiem_form(self):
        self.ensure_one()
        return self.env.ref(
            "approvals_perdiem_request.action_report_perdiem_advance"
        ).report_action(self)