# -*- coding: utf-8 -*-
from odoo import fields, models, api, _
from odoo.exceptions import AccessError

class FsmOrderWizard(models.TransientModel):
    _name = 'fsm.order.wizard'
    _description = 'Wizard de Creación Rápida de Orden'

    partner_id = fields.Many2one('res.partner', string='Cliente', required=True)
    equipment_id = fields.Many2one('fsm.equipment', string='Equipo', required=True)
    reported_fault = fields.Text(string='Falla Reportada', required=True)
    priority = fields.Selection([('0', 'Normal'), ('1', 'Urgente'), ('2', 'Crítico')], default='0')

    def _check_wizard_access(self):
        """Valida permisos antes de ejecutar la lógica de negocio."""
        if not self.env.user.has_group('technical_service_management_ultimate.group_fsm_callcenter'):
            raise AccessError(_("No tiene permisos para esta operación."))

    def action_create_order(self):
        self.ensure_one()
        self._check_wizard_access()
            
        order = self.env['fsm.order'].create({
            'partner_id': self.partner_id.id,
            'equipment_id': self.equipment_id.id,
            'reported_fault': self.reported_fault,
            'priority': self.priority,
        })
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'fsm.order',
            'res_id': order.id,
            'view_mode': 'form',
            'target': 'current',
        }
