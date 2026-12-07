from odoo import models, fields, api
from odoo.exceptions import ValidationError, UserError


class PrintOrder(models.Model):
    _name = 'print.management.order'
    _description = 'Printing Order'

    name = fields.Char(
        string='Order Reference',
        required=True,
        default='New',
        copy=False,
        readonly=True,
    )

    customer_id = fields.Many2one(
        comodel_name='res.partner',
        string='Customer',
        required=True,
    )

    product_id = fields.Many2one(
        comodel_name='product.product',
        string='Printing Product',
        required=True,
    )

    quantity = fields.Float(
        string='Quantity',
        required=True,
        default=1.0,
    )

    specifications = fields.Text(
        string='Printing Specifications',
    )

    printing_type = fields.Selection(
        selection=[
            ('magazine', 'Magazine'),
            ('notebook', 'Notebook'),
            ('receipt_book', 'Receipt Book'),
            ('poster', 'Poster'),
        ],
        string='Printing Type',
        help='Select the type of printing job.',
    )

    paper_size = fields.Selection(
        selection=[
            ('a4', 'A4'),
            ('a3', 'A3'),
            ('a5', 'A5'),
            ('custom', 'Custom'),
        ],
        string='Paper Size',
        help='Select the paper size required for this order.',
    )

    paper_gsm = fields.Float(
        string='Paper GSM',
        default=80.0,
        help='Paper weight in grams per square metre (GSM).',
    )

    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company',
        required=True,
        default=lambda self: self.env.company,
        readonly=True,
    )

    currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Currency',
        related='company_id.currency_id',
        store=True,
        readonly=True,
    )

    unit_price = fields.Monetary(
        string='Price Per Copy',
        currency_field='currency_id',
        default=0.0,
    )

    total_price = fields.Monetary(
        string='Total Price',
        currency_field='currency_id',
        compute='_compute_total_price',
        store=True,
    )

    # Payment tracking
    amount_paid = fields.Monetary(
        string='Amount Paid',
        currency_field='currency_id',
        default=0.0,
    )

    balance_due = fields.Monetary(
        string='Outstanding Balance',
        currency_field='currency_id',
        compute='_compute_balance_due',
        store=True,
    )

    payment_status = fields.Selection(
        selection=[
            ('unpaid', 'Unpaid'),
            ('partial', 'Partially Paid'),
            ('paid', 'Fully Paid'),
        ],
        string='Payment Status',
        compute='_compute_payment_status',
        store=True,
    )

    # Design management
    design_attachment_ids = fields.Many2many(
        comodel_name='ir.attachment',
        relation='print_order_design_attachment_rel',
        column1='order_id',
        column2='attachment_id',
        string='Design Files',
    )

    design_status = fields.Selection(
        selection=[
            ('pending', 'Pending Approval'),
            ('approved', 'Approved'),
            ('revision', 'Revision Required'),
        ],
        string='Design Status',
        default='pending',
        copy=False,
    )

    design_approved_by = fields.Many2one(
        comodel_name='res.users',
        string='Design Approved By',
        readonly=True,
        copy=False,
    )

    design_approval_date = fields.Datetime(
        string='Design Approval Date',
        readonly=True,
        copy=False,
    )

    # Sales and production links
    sale_order_id = fields.Many2one(
        comodel_name='sale.order',
        string='Sales Order',
        readonly=True,
        copy=False,
    )

    production_id = fields.Many2one(
        comodel_name='print.management.production',
        string='Production Order',
        readonly=True,
        copy=False,
    )

    # Expanded order workflow
    state = fields.Selection(
        selection=[
            ('draft', 'Draft'),
            ('quoted', 'Quotation Created'),
            ('confirmed', 'Confirmed'),
            ('design', 'Design In Progress'),
            ('design_approved', 'Design Approved'),
            ('in_production', 'In Production'),
            ('ready_handover', 'Ready for Handover'),
            ('handed_over', 'Handed Over to Reception'),
            ('delivered', 'Delivered to Customer'),
            ('cancelled', 'Cancelled'),
        ],
        string='Status',
        default='draft',
        required=True,
        readonly=True,
        copy=False,
    )

    internal_notes = fields.Text(
        string='Internal Notes',
    )

    @api.depends('quantity', 'unit_price')
    def _compute_total_price(self):
        for record in self:
            record.total_price = record.quantity * record.unit_price

    @api.depends('total_price', 'amount_paid')
    def _compute_balance_due(self):
        for record in self:
            record.balance_due = max(
                record.total_price - record.amount_paid,
                0.0,
            )

    @api.depends('total_price', 'amount_paid')
    def _compute_payment_status(self):
        for record in self:
            if record.amount_paid <= 0:
                record.payment_status = 'unpaid'
            elif record.amount_paid >= record.total_price:
                record.payment_status = 'paid'
            else:
                record.payment_status = 'partial'

    @api.constrains('quantity')
    def _check_quantity(self):
        for record in self:
            if record.quantity <= 0:
                raise ValidationError(
                    'Printing order quantity must be greater than zero.'
                )

    @api.constrains('amount_paid', 'total_price')
    def _check_amount_paid(self):
        for record in self:
            if record.amount_paid < 0:
                raise ValidationError(
                    'The amount paid cannot be negative.'
                )

            if record.amount_paid > record.total_price:
                raise ValidationError(
                    'The amount paid cannot exceed the total order price.'
                )

    @api.onchange('quantity')
    def _onchange_quantity(self):
        if self.quantity and self.quantity <= 0:
            return {
                'warning': {
                    'title': 'Invalid Quantity',
                    'message': 'Please enter a quantity greater than zero.',
                    'type': 'notification',
                }
            }

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('name') or vals.get('name') == 'New':
                vals['name'] = (
                    self.env['ir.sequence'].next_by_code(
                        'print.management.order'
                    ) or 'New'
                )

        return super().create(vals_list)

    # Create a quotation
    def action_create_sale_order(self):
        self.ensure_one()

        if self.sale_order_id:
            sale_order = self.sale_order_id
        else:
            if not self.customer_id:
                raise UserError(
                    'Please select a customer before creating a Sales Order.'
                )

            if not self.product_id:
                raise UserError(
                    'Please select a printing product before creating a Sales Order.'
                )

            if self.quantity <= 0:
                raise UserError('Quantity must be greater than zero.')

            if self.unit_price <= 0:
                raise UserError(
                    'Please enter a valid price per copy before creating a Sales Order.'
                )

            pricelist = self.env['product.pricelist'].search([
                ('currency_id', '=', self.currency_id.id),
                ('company_id', 'in', [False, self.company_id.id]),
            ], limit=1)

            if not pricelist:
                raise UserError(
                    'No Sales Pricelist was found for your company currency. '
                    'Please configure a matching pricelist first.'
                )

            sale_order = self.env['sale.order'].with_company(
                self.company_id
            ).create({
                'partner_id': self.customer_id.id,
                'company_id': self.company_id.id,
                'pricelist_id': pricelist.id,
                'order_line': [
                    (0, 0, {
                        'product_id': self.product_id.id,
                        'name': (
                            f'{self.product_id.display_name} - '
                            f'Printing Order {self.name}'
                        ),
                        'product_uom_qty': self.quantity,
                        'product_uom_id': self.product_id.uom_id.id,
                        'price_unit': self.unit_price,
                    })
                ],
            })

            self.sale_order_id = sale_order.id
            self.state = 'quoted'

        return {
            'type': 'ir.actions.act_window',
            'name': 'Sales Order',
            'res_model': 'sale.order',
            'view_mode': 'form',
            'res_id': sale_order.id,
            'target': 'current',
        }

    # Confirm the quotation
    def action_confirm_sale_order(self):
        self.ensure_one()

        if not self.sale_order_id:
            raise UserError(
                'Please create a quotation before confirming the order.'
            )

        if self.sale_order_id.state not in ('draft', 'sent'):
            raise UserError(
                'This Sales Order is already confirmed or cannot be confirmed.'
            )

        self.sale_order_id.action_confirm()
        self.state = 'confirmed'

        return True

    # Move the order into design
    def action_start_design(self):
        self.ensure_one()

        if self.state != 'confirmed':
            raise UserError(
                'Only confirmed orders can enter the design stage.'
            )

        self.write({
            'state': 'design',
            'design_status': 'pending',
        })

        return True

    # Approve the design
    def action_approve_design(self):
        self.ensure_one()

        if self.state != 'design':
            raise UserError(
                'The order must be in the design stage before approval.'
            )

        if not self.design_attachment_ids:
            raise UserError(
                'Please attach at least one design file before approval.'
            )

        self.write({
            'state': 'design_approved',
            'design_status': 'approved',
            'design_approved_by': self.env.user.id,
            'design_approval_date': fields.Datetime.now(),
        })

        return True

    # Request design changes
    def action_request_design_revision(self):
        self.ensure_one()

        if self.state != 'design':
            raise UserError(
                'Design revisions can only be requested during the design stage.'
            )

        self.write({
            'design_status': 'revision',
        })

        return True

    # Start production
    def action_start_production(self):
        self.ensure_one()

        if not self.sale_order_id or self.sale_order_id.state != 'sale':
            raise UserError(
                'Please confirm the Sales Order before starting production.'
            )

        if self.design_status != 'approved':
            raise UserError(
                'Please obtain design approval before starting production.'
            )

        if self.production_id:
            production = self.production_id
        else:
            production = self.env[
                'print.management.production'
            ].create({
                'order_id': self.id,
            })

            self.production_id = production.id

        return {
            'type': 'ir.actions.act_window',
            'name': 'Printing Production',
            'res_model': 'print.management.production',
            'view_mode': 'form',
            'res_id': production.id,
            'target': 'current',
        }

    # Handover to reception
    def action_handover(self):
        self.ensure_one()

        if self.state != 'ready_handover':
            raise UserError(
                'Only completed production orders can be handed over.'
            )

        self.state = 'handed_over'
        return True

    # Deliver to customer
    def action_deliver(self):
        self.ensure_one()

        if self.state != 'handed_over':
            raise UserError(
                'The order must be handed over to reception first.'
            )

        if self.balance_due > 0:
            raise UserError(
                'Please collect the outstanding payment before delivery.'
            )

        self.state = 'delivered'
        return True

    # Cancel the order
    def action_cancel_order(self):
        self.ensure_one()

        if self.state in ('delivered', 'cancelled'):
            raise UserError(
                'A delivered or already cancelled order cannot be cancelled.'
            )

        self.state = 'cancelled'
        return True