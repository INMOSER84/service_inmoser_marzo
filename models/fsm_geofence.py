import math

from odoo import api, fields, models, _


class FsmGeofence(models.Model):
    _name = 'fsm.geofence'
    _description = 'Geocerca de Ubicación de Cliente'
    _order = 'name asc'

    name = fields.Char(string='Nombre', required=True)
    fence_type = fields.Selection(
        selection=[
            ('circle', 'Círculo'),
            ('rectangle', 'Rectángulo'),
            ('polygon', 'Polígono'),
        ],
        string='Tipo de Geocerca',
        required=True,
        default='circle',
    )
    center_lat = fields.Float(string='Latitud Central', digits=(10, 7))
    center_lng = fields.Float(string='Longitud Central', digits=(10, 7))
    radius_meters = fields.Float(string='Radio (metros)', default=200.0)
    coordinates_json = fields.Text(
        string='Vértices (JSON)',
        help='JSON de coordenadas para geocercas tipo rectángulo o polígono.',
    )
    tolerance_meters = fields.Float(
        string='Tolerancia GPS (metros)',
        default=50.0,
        help='Margen para evitar falsas alertas por imprecisión GPS urbana (±15-50m típico).',
    )
    trigger_event = fields.Selection(
        selection=[
            ('enter', 'Al Entrar'),
            ('exit', 'Al Salir'),
            ('both', 'Entrada y Salida'),
        ],
        string='Evento Disparador',
        default='enter',
    )
    action_type = fields.Selection(
        selection=[
            ('notify_supervisor', 'Notificar Supervisor'),
            ('auto_transition', 'Transición Automática de Estado'),
            ('log_only', 'Solo Registrar'),
        ],
        string='Acción al Disparar',
        default='notify_supervisor',
    )
    auto_transition_to = fields.Selection(
        selection=[
            ('arrived', 'Llegó al Sitio'),
        ],
        string='Transicionar a Estado',
        help='Solo aplica cuando action_type = auto_transition.',
    )
    notification_user_ids = fields.Many2many(
        comodel_name='res.users',
        string='Usuarios a Notificar',
    )
    partner_id = fields.Many2one(
        comodel_name='res.partner',
        string='Ubicación del Cliente',
        index=True,
    )
    active = fields.Boolean(string='Activo', default=True)

    def _haversine_distance(self, lat1, lng1, lat2, lng2):
        """
        Calcula la distancia en metros entre dos coordenadas GPS
        usando la fórmula de Haversine.
        """
        R = 6_371_000  # radio de la Tierra en metros
        phi1 = math.radians(lat1)
        phi2 = math.radians(lat2)
        dphi = math.radians(lat2 - lat1)
        dlambda = math.radians(lng2 - lng1)
        a = (math.sin(dphi / 2) ** 2
             + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2)
        return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    def evaluate_position(self, technician_id, lat, lng):
        """
        Evalúa la posición GPS del técnico contra las geocercas activas.
        Aplica tolerancia y evita disparos repetidos validando el estado de la orden activa.
        """
        triggered = []
        # Buscar orden activa en tránsito para este técnico
        active_order = self.env['fsm.order'].sudo().search([
            ('technician_id', '=', technician_id),
            ('state', '=', 'in_transit')
        ], limit=1)

        if not active_order:
            return triggered

        for fence in self:
            if fence.fence_type == 'circle':
                dist = self._haversine_distance(
                    fence.center_lat, fence.center_lng, lat, lng
                )
                inside = dist <= fence.radius_meters
                # Zona de incertidumbre en la frontera para evitar rebote
                near_boundary = abs(dist - fence.radius_meters) < fence.tolerance_meters

                if inside and not near_boundary:
                    if fence.trigger_event in ('enter', 'both'):
                        triggered.append(fence)
                        # Pasamos lat y lng exactos del evento
                        fence._execute_action(active_order, lat, lng)

        return triggered

    def _execute_action(self, order, lat, lng):
        """Ejecuta la acción configurada usando las coordenadas del evento."""
        self.ensure_one()
        if order.state != 'in_transit':
            return

        if self.action_type == 'log_only':
            return
        if self.action_type == 'notify_supervisor':
            for user in self.notification_user_ids:
                order.message_post(
                    body=_("📡 Geocerca disparada: El técnico ha entrado al área de %s.") % self.name,
                    partner_ids=[user.partner_id.id],
                    subtype_id=self.env.ref('mail.mt_comment').id
                )
        elif self.action_type == 'auto_transition':
            if self.auto_transition_to == 'arrived':
                # Solo transiciona si la orden está efectivamente en el sitio del partner vinculado
                if order.partner_id == self.partner_id:
                    # Usamos las coordenadas del evento actual
                    order.action_arrive(lat=lat, lng=lng)
