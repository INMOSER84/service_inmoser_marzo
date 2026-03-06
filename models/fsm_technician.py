import datetime

from odoo import api, fields, models, _
from odoo.exceptions import UserError


class FsmTechnician(models.Model):
    _name = 'fsm.technician'
    _description = 'Técnico de Servicio en Campo'
    _order = 'name asc'

    user_id = fields.Many2one(
        comodel_name='res.users',
        string='Usuario',
        required=True,
        ondelete='restrict',
    )
    name = fields.Char(
        string='Nombre',
        related='user_id.name',
        store=True,
        readonly=True,
    )
    technician_code = fields.Char(
        string='Código de Técnico',
        readonly=True,
        copy=False,
        index=True,
    )
    zone_ids = fields.Many2many(
        comodel_name='res.country.state',
        string='Zonas Asignadas',
    )
    specialty_ids = fields.Many2many(
        comodel_name='fsm.equipment.category',
        string='Especialidades',
    )
    virtual_stock_location_id = fields.Many2one(
        comodel_name='stock.location',
        string='Ubicación de Stock Virtual',
    )
    order_ids = fields.One2many(
        comodel_name='fsm.order',
        inverse_name='technician_id',
        string='Órdenes Asignadas',
    )
    order_count = fields.Integer(
        string='Total de Órdenes',
        compute='_compute_order_count',
    )
    last_lat = fields.Float(
        string='Última Latitud GPS',
        digits=(10, 7),
    )
    last_lng = fields.Float(
        string='Última Longitud GPS',
        digits=(10, 7),
    )
    last_gps_update = fields.Datetime(string='Última Actualización GPS')
    gps_active = fields.Boolean(
        string='GPS Activo',
        compute='_compute_gps_active',
        store=False,
    )
    active = fields.Boolean(string='Activo', default=True)

    _sql_constraints = [
        ('user_id_unique', 'UNIQUE(user_id)', 'Cada usuario solo puede ser técnico una vez.'),
        ('code_unique', 'UNIQUE(technician_code)', 'El código de técnico debe ser único.'),
    ]

    @api.model_create_multi
    def create(self, vals_list):
        """Asigna código de técnico secuencial al crear. Soporta creación en lote."""
        for vals in vals_list:
            if not vals.get('technician_code'):
                vals['technician_code'] = self.env['ir.sequence'].next_by_code(
                    'fsm.technician'
                )
        return super().create(vals_list)

    @api.depends('order_ids')
    def _compute_order_count(self):
        for record in self:
            record.order_count = len(record.order_ids)

    @api.depends('last_gps_update')
    def _compute_gps_active(self):
        """El GPS se considera activo si la última actualización fue hace menos de 10 min."""
        threshold = datetime.datetime.now() - datetime.timedelta(minutes=10)
        for record in self:
            record.gps_active = bool(
                record.last_gps_update and record.last_gps_update >= threshold
            )

    def _cron_reset_inactive_gps(self):
        """
        Cron diario. Fuerza recálculo de gps_active para todos los técnicos.
        Como gps_active no está en store=True, la limpieza es informativa
        en el contexto del dashboard (ya filtra por gps_active en searchRead).
        Actualiza last_gps_update a False en técnicos sin ping > 24h.
        """
        cutoff = datetime.datetime.now() - datetime.timedelta(hours=24)
        inactive = self.search([
            ('last_gps_update', '<', cutoff),
            ('last_gps_update', '!=', False),
        ])
        inactive.write({'last_lat': 0.0, 'last_lng': 0.0, 'last_gps_update': False})
    
    def action_view_orders(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Órdenes del Técnico'),
            'res_model': 'fsm.order',
            'view_mode': 'list,form',
            'domain': [('technician_id', '=', self.id)],
            'context': {'default_technician_id': self.id},
        }
