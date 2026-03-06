from odoo import api, fields, models, _
from odoo.exceptions import UserError


class FsmOrderFieldChange(models.Model):
    _name = 'fsm.order.field.change'
    _description = 'Registro de Modificaciones de Campos en Órdenes'
    _order = 'create_date desc'

    order_id = fields.Many2one(
        comodel_name='fsm.order',
        string='Orden',
        required=True,
        ondelete='cascade',
        index=True,
    )
    field_name = fields.Char(
        string='Campo (nombre técnico)',
        required=True,
    )
    field_label = fields.Char(
        string='Campo (etiqueta)',
        required=True,
    )
    old_value = fields.Char(string='Valor Anterior')
    new_value = fields.Char(string='Valor Nuevo')
    state_at_change = fields.Char(string='Estado al Momento del Cambio')
    change_reason = fields.Text(
        string='Motivo del Cambio',
        required=True,
    )
    requested_by = fields.Many2one(
        comodel_name='res.users',
        string='Solicitado por',
        default=lambda self: self.env.user,
    )
    approved_by = fields.Many2one(
        comodel_name='res.users',
        string='Aprobado por',
    )
    approved_date = fields.Datetime(string='Fecha de Aprobación')
    status = fields.Selection(
        selection=[
            ('pending', 'Pendiente de Aprobación'),
            ('approved', 'Aprobado'),
            ('rejected', 'Rechazado'),
            ('direct', 'Aplicado Directamente'),
        ],
        string='Estado',
        default='pending',
        required=True,
    )

    def action_apply(self):
        self.ensure_one()
        # Aplicar el cambio a la orden usando bypass_field_lock
        # Manejar tipos de datos si es necesario (simplificado aquí)
        val = self.new_value
        # Si es Many2one, necesitamos el ID entero
        field_obj = self.order_id._fields[self.field_name]
        if field_obj.type == 'many2one':
             val = int(val)
        elif field_obj.type == 'float' or field_obj.type == 'monetary':
             val = float(val)
        elif field_obj.type == 'datetime':
             val = fields.Datetime.to_datetime(val)
        elif field_obj.type == 'date':
             val = fields.Date.to_date(val)

        self.order_id.with_context(bypass_field_lock=True).write({
            self.field_name: val
        })
        self.status = 'approved' if self.status == 'pending' else 'direct'
        self.approved_by = self.env.uid
        self.approved_date = fields.Datetime.now()

    def action_approve(self):
        self.ensure_one()
        if not self.env.user.has_group('technical_service_management_ultimate.group_fsm_supervisor'):
            raise AccessError(_("Solo los supervisores pueden aprobar cambios."))
        self.action_apply()

    def unlink(self):
        raise UserError(_(
            "El historial de modificaciones de campos es inmutable y no puede eliminarse."
        ))
