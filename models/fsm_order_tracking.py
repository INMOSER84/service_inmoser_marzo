# -*- coding: utf-8 -*-
from odoo import fields, models, api, _
from odoo.exceptions import UserError

class FSMOrderTracking(models.Model):
    _name = 'fsm.order.tracking'
    _description = 'Historial de Estados'
    _order = 'create_date desc'

    order_id = fields.Many2one('fsm.order', string='Orden', required=True, ondelete='cascade', index=True)
    old_state = fields.Selection(selection=lambda self: self.env['fsm.order']._fields['state'].selection, string='Estado Anterior')
    new_state = fields.Selection(selection=lambda self: self.env['fsm.order']._fields['state'].selection, string='Nuevo Estado', required=True)
    changed_by = fields.Many2one('res.users', string='Cambiado por', default=lambda self: self.env.user)
    notes = fields.Text(string='Notas')
    create_date = fields.Datetime(string='Fecha', default=fields.Datetime.now, readonly=True)

    def unlink(self):
        raise UserError(_("El historial de estados es inmutable."))
