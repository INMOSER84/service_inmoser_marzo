# -*- coding: utf-8 -*-
from odoo import fields, models, api, _
from odoo.exceptions import UserError

class FSMInventoryMobile(models.Model):
    _name = 'fsm.inventory.mobile'
    _description = 'Inventario Móvil'
    _inherit = ['fsm.mixin']

    technician_id = fields.Many2one('fsm.technician', string='Técnico', required=True, index=True)
    product_id = fields.Many2one('product.product', string='Producto', required=True)
    quantity = fields.Float(string='Cantidad', required=True, default=0.0)
    min_quantity = fields.Float(string='Cantidad Mínima', default=0.0)
    max_quantity = fields.Float(string='Cantidad Máxima', default=0.0)
    location_in_vehicle = fields.Selection([
        ('box1', 'Caja #1'),
        ('box2', 'Caja #2'),
        ('trunk', 'Cajuela'),
        ('cabin', 'Cabina'),
    ], string='Ubicación')
    state = fields.Selection([
        ('normal', 'Normal'),
        ('low', 'Bajo'),
        ('critical', 'Crítico'),
        ('out', 'Sin Stock'),
    ], compute='_compute_state', store=True)

    @api.depends('quantity', 'min_quantity')
    def _compute_state(self):
        for rec in self:
            if rec.quantity <= 0:
                rec.state = 'out'
            elif rec.quantity <= rec.min_quantity:
                rec.state = 'critical'
            elif rec.quantity <= rec.min_quantity * 1.5:
                rec.state = 'low'
            else:
                rec.state = 'normal'

    def consume(self, qty):
        self.ensure_one()
        if self.quantity < qty:
            raise UserError(_('Stock insuficiente de %s') % self.product_id.name)
        self.quantity -= qty
        return True

    def restock(self, qty):
        self.ensure_one()
        self.quantity += qty
        return True
