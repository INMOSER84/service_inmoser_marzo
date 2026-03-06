import datetime

from odoo import api, fields, models


class FsmSlaMixin(models.AbstractModel):
    _name = 'fsm.sla.mixin'
    _description = 'FSM SLA y Vencimientos Mixin'

    # Requiere campo 'priority' en el modelo concreto que lo hereda.
    sla_deadline = fields.Datetime(
        string='Fecha Límite SLA',
        compute='_compute_sla_deadline',
        store=True,
    )
    sla_breached = fields.Boolean(
        string='SLA Vencido',
        compute='_compute_sla_breached',
        store=True,
    )

    @api.depends('priority', 'create_date')
    def _compute_sla_deadline(self):
        """
        Calcula la fecha límite según la prioridad:
        - 0 (Normal): 72 horas
        - 1 (Urgente): 24 horas
        - 2 (Crítico): 4 horas
        """
        hours_map = {'0': 72, '1': 24, '2': 4}
        for record in self:
            if record.create_date:
                hours = hours_map.get(record.priority or '0', 72)
                record.sla_deadline = record.create_date + datetime.timedelta(hours=hours)
            else:
                record.sla_deadline = False

    @api.depends('sla_deadline')
    def _compute_sla_breached(self):
        now = datetime.datetime.now()
        for record in self:
            record.sla_breached = bool(record.sla_deadline and record.sla_deadline < now)

    def _cron_check_sla(self):
        """
        Recalcula sla_breached en lote para todas las órdenes activas.
        Invocado desde ir.cron apuntando al modelo concreto (fsm.order).
        Usa write() en lote para eficiencia.
        """
        now = datetime.datetime.now()
        breached = self.search([
            ('sla_deadline', '<', now),
            ('sla_breached', '=', False),
            ('state', 'not in', ['done', 'invoiced', 'paid', 'cancelled']),
        ])
        if breached:
            breached.write({'sla_breached': True})
