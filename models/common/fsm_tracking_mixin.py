from odoo import api, fields, models


class FsmTrackingMixin(models.AbstractModel):
    _name = 'fsm.tracking.mixin'
    _description = 'FSM Tracking de Cambios de Estado Mixin'

    tracking_ids = fields.One2many(
        comodel_name='fsm.order.tracking',
        inverse_name='order_id',
        string='Historial de Estados',
        readonly=True,
    )

    def write(self, vals):
        """
        Sobrescribe write() para registrar cambios de estado
        en fsm.order.tracking automáticamente.
        Solo actúa cuando el campo 'state' cambia.
        """
        old_states = {rec.id: rec.state for rec in self}
        result = super().write(vals)
        if 'state' in vals:
            for record in self:
                old_state = old_states.get(record.id)
                if old_state != record.state:
                    self.env['fsm.order.tracking'].create({
                        'order_id': record.id,
                        'old_state': old_state,
                        'new_state': record.state,
                        'changed_by': self.env.user.id,
                    })
        return result
