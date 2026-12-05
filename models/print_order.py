from odoo import models, fields, api
from odoo.exceptions import ValidationError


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

    state = fields.Selection(
        selection=[
            ('draft', 'Draft'),
            ('confirmed', 'Confirmed'),
            ('in_production', 'In Production'),
            ('completed', 'Completed'),
            ('cancelled', 'Cancelled'),
        ],
        string='Status',
        default='draft',
        required=True,
        readonly=True,
    )

    @api.constrains('quantity')
    def _check_quantity(self):
        for record in self:
            if record.quantity <= 0:
                raise ValidationError(
                    'Printing order quantity must be greater than zero.'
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
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'print.management.order'
                ) or 'New'

        return super().create(vals_list)
