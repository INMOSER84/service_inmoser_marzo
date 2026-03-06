# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import AccessError, UserError

class FsmCancelWizard(models.TransientModel):
    """Asistente para cancelar órdenes con justificación obligatoria."""
    _name = 'fsm.cancel.wizard'
    _description = 'Asistente de Cancelación FSM'

    order_id = fields.Many2one('fsm.order', string="Orden", required=True)
    reason = fields.Text(string="Motivo de Cancelación", required=True)

    def _check_wizard_access(self):
        if not self.env.user.has_group('technical_service_management_ultimate.group_fsm_supervisor'):
            raise AccessError(_("Solo los supervisores pueden cancelar órdenes."))

    def action_cancel_order(self):
        self.ensure_one()
        self._check_wizard_access()

        if self.order_id.state in ['invoiced', 'paid']:
            raise UserError(_("No se puede cancelar una orden facturada o pagada. Use notas de crédito."))

        self.order_id.with_context(bypass_field_lock=True).write({
            'state': 'cancelled',
            'cancellation_reason': self.reason,
            'cancellation_date': fields.Datetime.now(),
            'cancelled_by': self.env.uid
        })
        
        self.order_id.message_post(body=_("🚫 Orden cancelada. Motivo: %s") % self.reason)
        return {'type': 'ir.actions.act_window_close'}
