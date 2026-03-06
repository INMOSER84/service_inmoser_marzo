# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import AccessError

class FsmFieldChangeWizard(models.TransientModel):
    """Asistente para solicitar la modificación de campos protegidos por estado."""
    _name = 'fsm.field.change.wizard'
    _description = 'Asistente de Modificación Auditada'

    order_id = fields.Many2one('fsm.order', string="Orden", required=True)
    field_name = fields.Selection([
        ('partner_id', 'Cliente'),
        ('equipment_id', 'Equipo'),
        ('labor_cost', 'Costo Mano de Obra'),
        ('parts_cost', 'Costo Refacciones'),
        ('discount_percentage', 'Descuento (%)'),
        ('technician_id', 'Técnico Asignado'),
        ('scheduled_date', 'Fecha Programada'),
        ('reported_fault', 'Falla Reportada'),
        ('diagnosis', 'Diagnóstico')
    ], string="Campo a modificar", required=True)
    
    old_value = fields.Char(string="Valor Actual", readonly=True)
    new_value = fields.Char(string="Nuevo Valor", required=True)
    change_reason = fields.Text(string="Motivo de la modificación", required=True)

    def _check_wizard_access(self, field_name):
        user = self.env.user
        critical_fields = ['partner_id', 'equipment_id', 'labor_cost', 'parts_cost', 'technician_id', 'diagnosis']
        if field_name in critical_fields:
            if not user.has_group('technical_service_management_ultimate.group_fsm_supervisor'):
                raise AccessError(_("Solo supervisores pueden modificar campos críticos."))
        elif not user.has_group('technical_service_management_ultimate.group_fsm_callcenter'):
            raise AccessError(_("No tiene permisos para solicitar modificaciones."))

    @api.onchange('field_name')
    def _onchange_field_name(self):
        if self.field_name:
            val = getattr(self.order_id, self.field_name)
            if hasattr(val, 'display_name'):
                self.old_value = val.display_name
            else:
                self.old_value = str(val)

    def action_request_change(self):
        self.ensure_one()
        self._check_wizard_access(self.field_name)
        
        # Determinar si requiere aprobación (según arquitectura 4.5)
        # Campos directos para callcenter (ej: notas, scheduled_date si no está en in_transit+)
        requires_approval = self.field_name != 'scheduled_date' or self.order_id.state in ['done', 'invoiced', 'paid']
        
        change_rec = self.env['fsm.order.field.change'].create({
            'order_id': self.order_id.id,
            'field_name': self.field_name,
            'field_label': dict(self._fields['field_name'].selection).get(self.field_name),
            'old_value': self.old_value,
            'new_value': self.new_value,
            'state_at_change': self.order_id.state,
            'change_reason': self.change_reason,
            'requested_by': self.env.uid,
            'status': 'pending' if requires_approval else 'direct'
        })
        
        if not requires_approval:
            change_rec.action_apply()
            self.order_id.message_post(body=_("✅ Cambio directo aplicado en '%s' por %s.") % (change_rec.field_label, self.env.user.name))
        else:
            self.order_id.message_post(body=_("⏳ Solicitud de cambio pendiente para '%s'. Motivo: %s") % (change_rec.field_label, self.change_reason))
            
        return {'type': 'ir.actions.act_window_close'}
