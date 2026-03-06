# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import AccessError

class FsmRescheduleWizard(models.TransientModel):
    """Asistente para reagendar servicios técnicos con registro en auditoría."""
    _name = 'fsm.reschedule.wizard'
    _description = 'Asistente de Reagendación'

    order_id = fields.Many2one('fsm.order', string="Orden de Servicio", required=True)
    new_date = fields.Datetime(string="Nueva Fecha Programada", required=True)
    reason = fields.Text(string="Motivo del Cambio", required=True)

    def _check_wizard_access(self):
        if not self.env.user.has_group('technical_service_management_ultimate.group_fsm_supervisor'):
            raise AccessError(_("Solo los supervisores pueden reagendar servicios."))

    def action_reschedule(self):
        self.ensure_one()
        self._check_wizard_access()
        
        old_date = self.order_id.scheduled_date
        
        # Actualizar orden con bypass
        self.order_id.with_context(bypass_field_lock=True).write({
            'scheduled_date': self.new_date,
            'state': 'assigned' if self.order_id.technician_id else 'pending_assignment'
        })
        
        # Registrar en el historial de modificaciones
        self.env['fsm.order.field.change'].create({
            'order_id': self.order_id.id,
            'field_name': 'scheduled_date',
            'field_label': _('Fecha Programada'),
            'old_value': str(old_date),
            'new_value': str(self.new_date),
            'state_at_change': self.order_id.state,
            'change_reason': self.reason,
            'requested_by': self.env.uid,
            'status': 'direct'
        })
        
        self.order_id.message_post(
            body=_("🔄 Servicio reagendado para el %s. Motivo: %s") % (self.new_date, self.reason)
        )
        return {'type': 'ir.actions.act_window_close'}
