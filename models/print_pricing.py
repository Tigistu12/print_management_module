from odoo import models, fields, api
from odoo.exceptions import ValidationError


class PrintManagementPricing(models.Model):
    _name = 'print.management.pricing'
    _description = 'Printing Pricing Configuration'
    _order = 'company_id, name'

    name = fields.Char(
        string='Configuration Name',
        required=True,
        default='Standard Printing Rates',
    )

    active = fields.Boolean(
        string='Active',
        default=True,
    )

    company_id = fields.Many2one(
        'res.company',
        string='Company',
        required=True,
        default=lambda self: self.env.company,
    )

    currency_id = fields.Many2one(
        'res.currency',
        string='Currency',
        related='company_id.currency_id',
        store=True,
        readonly=True,
    )

    # Base production rates
    paper_cost_per_kg = fields.Monetary(
        string='Paper Cost per Kg',
        currency_field='currency_id',
        required=True,
        default=100.0,
    )

    ink_cost_per_sqm_per_color = fields.Monetary(
        string='Ink Cost per m² per Colour',
        currency_field='currency_id',
        required=True,
        default=10.0,
    )

    press_cost_per_sqm_per_side = fields.Monetary(
        string='Press Cost per m² per Side',
        currency_field='currency_id',
        required=True,
        default=5.0,
    )

    plate_cost_per_color = fields.Monetary(
        string='Plate Cost per Colour',
        currency_field='currency_id',
        required=True,
        default=100.0,
    )

    finishing_cost_per_copy = fields.Monetary(
        string='Finishing Cost per Copy',
        currency_field='currency_id',
        required=True,
        default=2.0,
    )

    # Additional percentages
    wastage_percent = fields.Float(
        string='Wastage (%)',
        required=True,
        default=5.0,
    )

    profit_margin_percent = fields.Float(
        string='Profit Margin (%)',
        required=True,
        default=20.0,
    )

    tax_percent = fields.Float(
        string='Tax (%)',
        required=True,
        default=15.0,
    )

    @api.constrains(
        'paper_cost_per_kg',
        'ink_cost_per_sqm_per_color',
        'press_cost_per_sqm_per_side',
        'plate_cost_per_color',
        'finishing_cost_per_copy',
    )
    def _check_cost_rates(self):
        for record in self:
            rates = [
                record.paper_cost_per_kg,
                record.ink_cost_per_sqm_per_color,
                record.press_cost_per_sqm_per_side,
                record.plate_cost_per_color,
                record.finishing_cost_per_copy,
            ]

            if any(rate < 0 for rate in rates):
                raise ValidationError(
                    'Pricing rates cannot be negative.'
                )

    @api.constrains('wastage_percent', 'tax_percent')
    def _check_percentage_limits(self):
        for record in self:
            if not 0 <= record.wastage_percent <= 100:
                raise ValidationError(
                    'Wastage percentage must be between 0 and 100.'
                )

            if not 0 <= record.tax_percent <= 100:
                raise ValidationError(
                    'Tax percentage must be between 0 and 100.'
                )

    @api.constrains('profit_margin_percent')
    def _check_profit_margin(self):
        for record in self:
            if record.profit_margin_percent < 0:
                raise ValidationError(
                    'Profit margin cannot be negative.'
                )

    @api.constrains('name', 'company_id')
    def _check_unique_name_per_company(self):
        for record in self:
            if not record.name:
                continue

            duplicate = self.search_count([
                ('id', '!=', record.id),
                ('name', '=', record.name),
                ('company_id', '=', record.company_id.id),
            ])

            if duplicate:
                raise ValidationError(
                    'A pricing configuration with this name already '
                    'exists for this company.'
                )