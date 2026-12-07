from odoo import models, fields, api
from odoo.exceptions import UserError


class PrintProduction(models.Model):
    _name = 'print.management.production'
    _description = 'Printing Production'
    _order = 'id desc'

    name = fields.Char(
        string='Production Reference',
        required=True,
        readonly=True,
        copy=False,
        default='New',
    )

    order_id = fields.Many2one(
        comodel_name='print.management.order',
        string='Printing Order',
        required=True,
        readonly=True,
        ondelete='restrict',
    )

    sale_order_id = fields.Many2one(
        comodel_name='sale.order',
        string='Sales Order',
        related='order_id.sale_order_id',
        store=True,
        readonly=True,
    )

    customer_id = fields.Many2one(
        comodel_name='res.partner',
        string='Customer',
        related='order_id.customer_id',
        store=True,
        readonly=True,
    )

    product_id = fields.Many2one(
        comodel_name='product.product',
        string='Printing Product',
        related='order_id.product_id',
        store=True,
        readonly=True,
    )

    quantity = fields.Float(
        string='Production Quantity',
        related='order_id.quantity',
        store=True,
        readonly=True,
    )

    # Worker assignment
    assigned_worker_id = fields.Many2one(
        comodel_name='res.users',
        string='Assigned Production Worker',
        domain=[('share', '=', False)],
    )

    assigned_date = fields.Date(
        string='Assignment Date',
        readonly=True,
    )

    worker_notes = fields.Text(
        string='Worker Instructions and Updates',
    )

    state = fields.Selection(
        selection=[
            ('draft', 'Draft'),
            ('in_progress', 'In Progress'),
            ('completed', 'Completed'),
            ('cancelled', 'Cancelled'),
        ],
        string='Production Status',
        default='draft',
        required=True,
        copy=False,
    )

    start_date = fields.Date(
        string='Production Start Date',
        readonly=True,
    )

    completion_date = fields.Date(
        string='Completion Date',
        readonly=True,
    )

    notes = fields.Text(
        string='Production Notes',
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('name') or vals.get('name') == 'New':
                vals['name'] = (
                    self.env['ir.sequence'].next_by_code(
                        'print.management.production'
                    ) or 'New'
                )

        return super().create(vals_list)

    def write(self, vals):
        if 'assigned_worker_id' in vals:
            for record in self:
                if record.state != 'draft':
                    raise UserError(
                        'A production worker can only be assigned '
                        'while the production order is in draft.'
                    )

            vals['assigned_date'] = fields.Date.today()

        return super().write(vals)

    def action_start_production(self):
        for record in self:
            if record.state != 'draft':
                raise UserError(
                    'Only draft production orders can be started.'
                )

            if not record.assigned_worker_id:
                raise UserError(
                    'Please assign a production worker before starting.'
                )

            if record.order_id.design_status != 'approved':
                raise UserError(
                    'The printing design must be approved before production.'
                )

            record.write({
                'state': 'in_progress',
                'start_date': fields.Date.today(),
            })

            record.order_id.write({
                'state': 'in_production',
            })

        return True

    def action_complete_production(self):
        for record in self:
            if record.state != 'in_progress':
                raise UserError(
                    'Only production orders in progress can be completed.'
                )

            record.write({
                'state': 'completed',
                'completion_date': fields.Date.today(),
            })

            record.order_id.write({
                'state': 'ready_handover',
            })

        return True

    def action_cancel_production(self):
        for record in self:
            if record.state == 'completed':
                raise UserError(
                    'Completed production cannot be cancelled.'
                )

            if record.state == 'cancelled':
                raise UserError(
                    'This production order is already cancelled.'
                )

            record.write({
                'state': 'cancelled',
            })

            record.order_id.write({
                'state': 'cancelled',
            })

        return True