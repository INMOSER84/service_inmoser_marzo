from odoo import api, fields, models


class FsmBillingMixin(models.AbstractModel):
    _name = 'fsm.billing.mixin'
    _description = 'FSM Facturación y Costos Mixin'

    labor_cost = fields.Monetary(
        string='Costo Mano de Obra',
        currency_field='currency_id',
        default=0.0,
    )
    parts_cost = fields.Monetary(
        string='Costo de Refacciones',
        currency_field='currency_id',
        default=0.0,
    )
    discount_percentage = fields.Float(
        string='Descuento (%)',
        digits=(5, 2),
        default=0.0,
    )
    tax_ids = fields.Many2many(
        comodel_name='account.tax',
        string='Impuestos',
    )
    currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Moneda',
        default=lambda self: self.env.company.currency_id,
    )
    amount_untaxed = fields.Monetary(
        string='Subtotal sin Impuestos',
        compute='_compute_amounts',
        store=True,
        currency_field='currency_id',
    )
    amount_tax = fields.Monetary(
        string='Impuestos',
        compute='_compute_amounts',
        store=True,
        currency_field='currency_id',
    )
    amount_total = fields.Monetary(
        string='Total',
        compute='_compute_amounts',
        store=True,
        currency_field='currency_id',
    )

    @api.depends('labor_cost', 'parts_cost', 'discount_percentage', 'tax_ids')
    def _compute_amounts(self):
        """
        Calcula subtotal, impuestos y total aplicando el descuento
        sobre la suma de labor_cost + parts_cost antes de impuestos.
        Usa tax_ids.compute_all() para compatibilidad con impuestos compuestos.
        """
        for record in self:
            base = (record.labor_cost + record.parts_cost)
            discount_factor = 1.0 - (record.discount_percentage / 100.0)
            base_discounted = base * discount_factor

            if record.tax_ids:
                taxes = record.tax_ids.compute_all(
                    base_discounted,
                    currency=record.currency_id,
                    quantity=1,
                )
                record.amount_untaxed = taxes['total_excluded']
                record.amount_tax = taxes['total_included'] - taxes['total_excluded']
                record.amount_total = taxes['total_included']
            else:
                record.amount_untaxed = base_discounted
                record.amount_tax = 0.0
                record.amount_total = base_discounted
