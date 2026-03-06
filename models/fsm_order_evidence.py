# -*- coding: utf-8 -*-
from odoo import fields, models

class FSMOrderEvidence(models.Model):
    _name = 'fsm.order.evidence'
    _description = 'Evidencias de la Orden'
    _order = 'create_date desc'

    order_id = fields.Many2one('fsm.order', string='Orden', required=True, ondelete='cascade', index=True)
    stage = fields.Selection([
        ('before', 'Antes'),
        ('during', 'Durante'),
        ('after', 'Después'),
    ], string='Etapa', required=True)
    image = fields.Binary(string='Imagen', required=True, attachment=True)
    comment = fields.Char(string='Comentario')
    create_date = fields.Datetime(string='Fecha de Carga', default=fields.Datetime.now, readonly=True)
    user_id = fields.Many2one('res.users', string='Cargado por', default=lambda self: self.env.user, readonly=True)
