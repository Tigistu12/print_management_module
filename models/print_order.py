from odoo import models, fields, api


class PrintOrder(models.Model):
    _name = 'print.management.order'
    _description = 'Printing Order'

    name = fields.Char(
        string='Order Reference',
        required=True,
        default='New',
        copy=False,
    )

    customer_id = fields.Many2one(
        'res.partner',
        string='Customer',
        required=True,
    )

    product_id = fields.Many2one(
        'product.product',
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
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('name') or vals.get('name') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'print.management.order'
                ) or 'New'

        return super().create(vals_list)


