from odoo import models, fields, api
from odoo.exceptions import ValidationError, UserError


class PrintManagementOrder(models.Model):
    _name = 'print.management.order'
    _description = 'Printing Order'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'create_date desc, id desc'

    # ---------------------------------------------------------
    # BASIC ORDER INFORMATION
    # ---------------------------------------------------------

    name = fields.Char(
        string='Order Reference',
        required=True,
        copy=False,
        readonly=True,
        default='New',
        tracking=True,
    )

    company_id = fields.Many2one(
        'res.company',
        string='Company',
        required=True,
        default=lambda self: self.env.company,
        tracking=True,
    )

    currency_id = fields.Many2one(
        'res.currency',
        string='Currency',
        related='company_id.currency_id',
        store=True,
        readonly=True,
    )

    customer_id = fields.Many2one(
        'res.partner',
        string='Customer',
        required=True,
        tracking=True,
    )

    product_id = fields.Many2one(
        'product.product',
        string='Product',
        tracking=True,
    )

    order_date = fields.Date(
        string='Order Date',
        default=fields.Date.context_today,
        required=True,
    )

    printing_type = fields.Selection(
        [
            ('digital', 'Digital Printing'),
            ('offset', 'Offset Printing'),
            ('screen', 'Screen Printing'),
            ('large_format', 'Large Format Printing'),
            ('other', 'Other'),
        ],
        string='Printing Type',
        required=True,
        default='digital',
        tracking=True,
    )

    paper_size = fields.Selection(
        [
            ('a5', 'A5'),
            ('a4', 'A4'),
            ('a3', 'A3'),
            ('custom', 'Custom Size'),
        ],
        string='Paper Size',
        default='a4',
        required=True,
    )

    paper_gsm = fields.Float(
        string='Paper GSM',
        default=80.0,
        required=True,
    )

    quantity = fields.Integer(
        string='Quantity',
        default=100,
        required=True,
        tracking=True,
    )

    description = fields.Text(string='Order Description')

    # ---------------------------------------------------------
    # PRICING CONFIGURATION AND CALCULATOR INPUTS
    # ---------------------------------------------------------

    pricing_id = fields.Many2one(
        'print.management.pricing',
        string='Pricing Configuration',
        domain="[('active', '=', True), ('company_id', '=', company_id)]",
        default=lambda self: self.env['print.management.pricing'].search(
            [
                ('company_id', '=', self.env.company.id),
                ('active', '=', True),
            ],
            limit=1,
        ),
        tracking=True,
    )

    paper_width_mm = fields.Float(
        string='Paper Width (mm)',
        default=210.0,
    )

    paper_height_mm = fields.Float(
        string='Paper Height (mm)',
        default=297.0,
    )

    color_count = fields.Integer(
        string='Number of Colours',
        default=4,
    )

    print_sides = fields.Integer(
        string='Printed Sides',
        default=2,
    )

    finishing_type = fields.Selection(
        [
            ('none', 'No Finishing'),
            ('lamination', 'Lamination'),
            ('binding', 'Binding'),
            ('folding', 'Folding'),
            ('other', 'Other'),
        ],
        string='Finishing Type',
        default='none',
    )

    # ---------------------------------------------------------
    # COST BREAKDOWN
    # ---------------------------------------------------------

    paper_cost = fields.Monetary(
        string='Paper Cost',
        currency_field='currency_id',
        compute='_compute_price_breakdown',
        store=True,
    )

    ink_cost = fields.Monetary(
        string='Ink Cost',
        currency_field='currency_id',
        compute='_compute_price_breakdown',
        store=True,
    )

    press_cost = fields.Monetary(
        string='Press Cost',
        currency_field='currency_id',
        compute='_compute_price_breakdown',
        store=True,
    )

    plate_cost = fields.Monetary(
        string='Plate Cost',
        currency_field='currency_id',
        compute='_compute_price_breakdown',
        store=True,
    )

    finishing_cost = fields.Monetary(
        string='Finishing Cost',
        currency_field='currency_id',
        compute='_compute_price_breakdown',
        store=True,
    )

    wastage_cost = fields.Monetary(
        string='Wastage Cost',
        currency_field='currency_id',
        compute='_compute_price_breakdown',
        store=True,
    )

    cost_before_profit = fields.Monetary(
        string='Cost Before Profit',
        currency_field='currency_id',
        compute='_compute_price_breakdown',
        store=True,
    )

    profit_amount = fields.Monetary(
        string='Profit Amount',
        currency_field='currency_id',
        compute='_compute_price_breakdown',
        store=True,
    )

    tax_amount = fields.Monetary(
        string='Tax Amount',
        currency_field='currency_id',
        compute='_compute_price_breakdown',
        store=True,
    )

    unit_price = fields.Monetary(
        string='Unit Price',
        currency_field='currency_id',
        compute='_compute_unit_price',
        store=True,
        readonly=True,
    )

    total_price = fields.Monetary(
        string='Total Price',
        currency_field='currency_id',
        compute='_compute_total_price',
        store=True,
        readonly=True,
    )

    # ---------------------------------------------------------
    # PAYMENT TRACKING
    # ---------------------------------------------------------

    amount_paid = fields.Monetary(
        string='Amount Paid',
        currency_field='currency_id',
        default=0.0,
        tracking=True,
    )

    balance_due = fields.Monetary(
        string='Balance Due',
        currency_field='currency_id',
        compute='_compute_payment',
        store=True,
    )

    payment_status = fields.Selection(
        [
            ('unpaid', 'Unpaid'),
            ('partial', 'Partially Paid'),
            ('paid', 'Paid'),
        ],
        string='Payment Status',
        compute='_compute_payment',
        store=True,
        tracking=True,
    )

    # ---------------------------------------------------------
    # DESIGN MANAGEMENT
    # ---------------------------------------------------------

    design_attachment_ids = fields.Many2many(
        'ir.attachment',
        'print_order_design_attachment_rel',
        'order_id',
        'attachment_id',
        string='Design Attachments',
    )

    design_status = fields.Selection(
        [
            ('pending', 'Pending'),
            ('approved', 'Approved'),
            ('revision', 'Revision Required'),
        ],
        string='Design Status',
        default='pending',
        tracking=True,
    )

    approved_by = fields.Many2one(
        'res.users',
        string='Approved By',
        readonly=True,
    )

    approved_date = fields.Datetime(
        string='Approval Date',
        readonly=True,
    )

    # ---------------------------------------------------------
    # SALES AND PRODUCTION LINKS
    # ---------------------------------------------------------

    sale_order_id = fields.Many2one(
        'sale.order',
        string='Sales Quotation',
        readonly=True,
        copy=False,
    )

    production_id = fields.Many2one(
        'print.management.production',
        string='Production Record',
        readonly=True,
        copy=False,
    )

    production_user_id = fields.Many2one(
        'res.users',
        string='Assigned Production User',
        tracking=True,
    )

    production_notes = fields.Text(
        string='Production Notes',
    )

    # ---------------------------------------------------------
    # WORKFLOW
    # ---------------------------------------------------------

    state = fields.Selection(
        [
            ('draft', 'Draft'),
            ('quoted', 'Quoted'),
            ('confirmed', 'Confirmed'),
            ('design', 'Design'),
            ('design_approved', 'Design Approved'),
            ('in_production', 'In Production'),
            ('ready_handover', 'Ready for Handover'),
            ('handed_over', 'Handed Over'),
            ('delivered', 'Delivered'),
            ('cancelled', 'Cancelled'),
        ],
        string='Status',
        default='draft',
        tracking=True,
        copy=False,
    )

    internal_notes = fields.Text(string='Internal Notes')

    # =========================================================
    # CREATE ORDER
    # =========================================================

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:

            if not vals.get('name') or vals.get('name') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'print.management.order'
                ) or 'New'

            company_id = vals.get('company_id') or self.env.company.id

            # Automatically select an active pricing configuration.
            if not vals.get('pricing_id'):
                pricing = self.env['print.management.pricing'].search(
                    [
                        ('company_id', '=', company_id),
                        ('active', '=', True),
                    ],
                    limit=1,
                )
                if pricing:
                    vals['pricing_id'] = pricing.id

            # Apply standard paper dimensions.
            # Custom dimensions are preserved for custom paper size.
            paper_size = vals.get('paper_size', 'a4')

            dimensions = {
                'a5': (148.0, 210.0),
                'a4': (210.0, 297.0),
                'a3': (297.0, 420.0),
            }

            if paper_size in dimensions:
                width, height = dimensions[paper_size]
                vals['paper_width_mm'] = width
                vals['paper_height_mm'] = height

        return super().create(vals_list)

    # =========================================================
    # ONCHANGE METHODS
    # =========================================================

    @api.onchange('paper_size')
    def _onchange_paper_size_dimensions(self):
        dimensions = {
            'a5': (148.0, 210.0),
            'a4': (210.0, 297.0),
            'a3': (297.0, 420.0),
        }

        if self.paper_size in dimensions:
            self.paper_width_mm, self.paper_height_mm = dimensions[
                self.paper_size
            ]

    @api.onchange('company_id')
    def _onchange_company_pricing(self):
        if self.pricing_id and self.pricing_id.company_id != self.company_id:
            self.pricing_id = False

        if self.company_id:
            pricing = self.env['print.management.pricing'].search(
                [
                    ('company_id', '=', self.company_id.id),
                    ('active', '=', True),
                ],
                limit=1,
            )
            if pricing:
                self.pricing_id = pricing
            else:
                self.pricing_id = False

    # =========================================================
    # AUTOMATIC PRICE BREAKDOWN
    # =========================================================

    @api.depends(
        'quantity',
        'paper_gsm',
        'paper_width_mm',
        'paper_height_mm',
        'color_count',
        'print_sides',
        'finishing_type',
        'pricing_id',
        'pricing_id.paper_cost_per_kg',
        'pricing_id.ink_cost_per_sqm_per_color',
        'pricing_id.press_cost_per_sqm_per_side',
        'pricing_id.plate_cost_per_color',
        'pricing_id.finishing_cost_per_copy',
        'pricing_id.wastage_percent',
        'pricing_id.profit_margin_percent',
        'pricing_id.tax_percent',
    )
    def _compute_price_breakdown(self):

        for order in self:

            # Reset all calculated amounts.
            order.paper_cost = 0.0
            order.ink_cost = 0.0
            order.press_cost = 0.0
            order.plate_cost = 0.0
            order.finishing_cost = 0.0
            order.wastage_cost = 0.0
            order.cost_before_profit = 0.0
            order.profit_amount = 0.0
            order.tax_amount = 0.0

            pricing = order.pricing_id

            # Do not calculate without a valid pricing configuration.
            if not pricing or not pricing.active:
                continue

            if pricing.company_id != order.company_id:
                continue

            if (
                order.quantity <= 0
                or order.paper_width_mm <= 0
                or order.paper_height_mm <= 0
                or order.paper_gsm <= 0
                or order.color_count <= 0
                or order.print_sides not in (1, 2)
            ):
                continue

            # Area of one sheet in square metres.
            area_sqm = (
                order.paper_width_mm * order.paper_height_mm
            ) / 1000000.0

            # Total paper weight in kilograms.
            paper_weight_kg = (
                area_sqm
                * order.paper_gsm
                / 1000.0
                * order.quantity
            )

            # 1. Paper cost.
            order.paper_cost = (
                paper_weight_kg * pricing.paper_cost_per_kg
            )

            # 2. Ink cost.
            order.ink_cost = (
                area_sqm
                * order.quantity
                * order.color_count
                * pricing.ink_cost_per_sqm_per_color
            )

            # 3. Press cost.
            order.press_cost = (
                area_sqm
                * order.quantity
                * order.print_sides
                * pricing.press_cost_per_sqm_per_side
            )

            # 4. Plate cost.
            order.plate_cost = (
                order.color_count * pricing.plate_cost_per_color
            )

            # 5. Finishing cost.
            if order.finishing_type != 'none':
                order.finishing_cost = (
                    order.quantity * pricing.finishing_cost_per_copy
                )

            # Direct production cost.
            direct_cost = (
                order.paper_cost
                + order.ink_cost
                + order.press_cost
                + order.plate_cost
                + order.finishing_cost
            )

            # 6. Wastage cost.
            order.wastage_cost = (
                direct_cost * pricing.wastage_percent / 100.0
            )

            # 7. Cost before profit.
            order.cost_before_profit = (
                direct_cost + order.wastage_cost
            )

            # 8. Profit amount.
            order.profit_amount = (
                order.cost_before_profit
                * pricing.profit_margin_percent
                / 100.0
            )

            # 9. Tax amount.
            taxable_amount = (
                order.cost_before_profit + order.profit_amount
            )

            order.tax_amount = (
                taxable_amount * pricing.tax_percent / 100.0
            )

    # =========================================================
    # UNIT PRICE AND TOTAL PRICE
    # =========================================================

    @api.depends(
        'cost_before_profit',
        'profit_amount',
        'tax_amount',
        'quantity',
    )
    def _compute_unit_price(self):
        for order in self:
            if order.quantity > 0:
                order.unit_price = (
                    order.cost_before_profit
                    + order.profit_amount
                    + order.tax_amount
                ) / order.quantity
            else:
                order.unit_price = 0.0

    @api.depends('quantity', 'unit_price')
    def _compute_total_price(self):
        for order in self:
            order.total_price = order.quantity * order.unit_price

    # =========================================================
    # PAYMENT COMPUTATION
    # =========================================================

    @api.depends('total_price', 'amount_paid')
    def _compute_payment(self):
        for order in self:
            order.balance_due = order.total_price - order.amount_paid

            if order.amount_paid <= 0:
                order.payment_status = 'unpaid'
            elif order.amount_paid >= order.total_price:
                order.payment_status = 'paid'
            else:
                order.payment_status = 'partial'

    # =========================================================
    # VALIDATION
    # =========================================================

    @api.constrains('quantity')
    def _check_quantity(self):
        for order in self:
            if order.quantity <= 0:
                raise ValidationError(
                    'Order quantity must be greater than zero.'
                )

    @api.constrains(
        'paper_width_mm',
        'paper_height_mm',
        'paper_gsm',
    )
    def _check_paper_dimensions(self):
        for order in self:
            if order.paper_width_mm <= 0:
                raise ValidationError(
                    'Paper width must be greater than zero.'
                )

            if order.paper_height_mm <= 0:
                raise ValidationError(
                    'Paper height must be greater than zero.'
                )

            if order.paper_gsm <= 0:
                raise ValidationError(
                    'Paper GSM must be greater than zero.'
                )

    @api.constrains('color_count')
    def _check_color_count(self):
        for order in self:
            if order.color_count < 1:
                raise ValidationError(
                    'Number of colours must be at least one.'
                )

    @api.constrains('print_sides')
    def _check_print_sides(self):
        for order in self:
            if order.print_sides not in (1, 2):
                raise ValidationError(
                    'Printed sides must be either 1 or 2.'
                )

    @api.constrains('amount_paid', 'total_price')
    def _check_amount_paid(self):
        for order in self:
            if order.amount_paid < 0:
                raise ValidationError(
                    'Amount paid cannot be negative.'
                )

            if order.amount_paid > order.total_price:
                raise ValidationError(
                    'Amount paid cannot exceed the total order price.'
                )

    @api.constrains('pricing_id', 'company_id')
    def _check_pricing_company(self):
        for order in self:
            if (
                order.pricing_id
                and order.pricing_id.company_id != order.company_id
            ):
                raise ValidationError(
                    'The pricing configuration must belong to the same company as the order.'
                )

    # =========================================================
    # SALES QUOTATION
    # =========================================================

    def action_create_sale_order(self):
        for order in self:

            if order.sale_order_id:
                raise UserError(
                    'A sales quotation has already been created for this order.'
                )

            if not order.customer_id:
                raise UserError(
                    'Please select a customer before creating a quotation.'
                )

            if not order.product_id:
                raise UserError(
                    'Please select a product before creating a quotation.'
                )

            if order.total_price <= 0:
                raise UserError(
                    'The order price must be greater than zero. '
                    'Please check the pricing configuration.'
                )

            sale_order = self.env['sale.order'].create({
                'partner_id': order.customer_id.id,
                'company_id': order.company_id.id,
                'origin': order.name,
                'order_line': [
                    (0, 0, {
                        'product_id': order.product_id.id,
                        'name': order.name,
                        'product_uom_qty': order.quantity,
                        'price_unit': order.unit_price,
                        # Tax is already included in the calculated unit price.
                        'tax_ids': [(5, 0, 0)],
                    })
                ],
            })

            order.sale_order_id = sale_order.id
            order.state = 'quoted'

        return True

    def action_confirm_sale_order(self):
        for order in self:
            if not order.sale_order_id:
                raise UserError(
                    'Create a sales quotation first.'
                )

            if order.sale_order_id.state not in ('draft', 'sent'):
                raise UserError(
                    'The sales quotation cannot be confirmed in its current state.'
                )

            order.sale_order_id.action_confirm()
            order.state = 'confirmed'

        return True

    # =========================================================
    # DESIGN WORKFLOW
    # =========================================================

    def action_start_design(self):
        for order in self:
            if order.state not in ('confirmed', 'design'):
                raise UserError(
                    'The order must be confirmed before starting design.'
                )

            order.state = 'design'
            order.design_status = 'pending'

        return True

    def action_approve_design(self):
        for order in self:
            if not order.design_attachment_ids:
                raise UserError(
                    'Please attach the design file before approving the design.'
                )

            order.design_status = 'approved'
            order.approved_by = self.env.user
            order.approved_date = fields.Datetime.now()
            order.state = 'design_approved'

        return True

    def action_request_design_revision(self):
        for order in self:
            order.design_status = 'revision'
            order.state = 'design'

        return True

    # =========================================================
    # PRODUCTION WORKFLOW
    # =========================================================

    def action_start_production(self):
        for order in self:
            if order.state != 'design_approved':
                raise UserError(
                    'The design must be approved before production starts.'
                )

            if not order.production_user_id:
                raise UserError(
                    'Please assign a production user before starting production.'
                )

            order.state = 'in_production'

        return True

    def action_mark_ready_handover(self):
        for order in self:
            if order.state != 'in_production':
                raise UserError(
                    'Only orders currently in production can be marked ready.'
                )

            order.state = 'ready_handover'

        return True

    # =========================================================
    # HANDOVER AND DELIVERY
    # =========================================================

    def action_handover(self):
        for order in self:
            if order.state != 'ready_handover':
                raise UserError(
                    'The order must be ready for handover first.'
                )

            order.state = 'handed_over'

        return True

    def action_deliver(self):
        for order in self:
            if order.state != 'handed_over':
                raise UserError(
                    'The order must be handed over before it can be delivered.'
                )

            order.state = 'delivered'

        return True

    # =========================================================
    # CANCEL ORDER
    # =========================================================

    def action_cancel(self):
        for order in self:
            if order.state == 'delivered':
                raise UserError(
                    'A delivered order cannot be cancelled.'
                )

            order.state = 'cancelled'

        return True

    # =========================================================
    # RESET TO DRAFT
    # =========================================================

    def action_reset_to_draft(self):
        for order in self:
            if order.state != 'cancelled':
                raise UserError(
                    'Only cancelled orders can be reset to draft.'
                )

            order.state = 'draft'

        return True