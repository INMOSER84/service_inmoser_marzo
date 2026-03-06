# -*- coding: utf-8 -*-
from odoo import fields, models, api, _

class ResUsers(models.Model):
    _inherit = 'res.users'

    technician_count = fields.Integer(string='Técnico FSM', compute='_compute_technician_count')

    def _compute_technician_count(self):
        for user in self:
            user.technician_count = self.env['fsm.technician'].search_count([('user_id', '=', user.id)])

    def action_view_fsm_technician(self):
        self.ensure_one()
        technician = self.env['fsm.technician'].search([('user_id', '=', self.id)], limit=1)
        if not technician:
            return True
        return {
            'type': 'ir.actions.act_window',
            'name': _('Técnico FSM'),
            'res_model': 'fsm.technician',
            'view_mode': 'form',
            'res_id': technician.id,
            'target': 'current',
        }
