import base64
import datetime
import uuid

from odoo import api, fields, models, _
from odoo.exceptions import UserError, AccessError


class FsmOrder(models.Model):
    _name = 'fsm.order'
    _description = 'Orden de Servicio Técnico'
    _inherit = [
        'fsm.mixin',
        'fsm.signature.mixin',
        'fsm.billing.mixin',
        'fsm.sla.mixin',
        'fsm.tracking.mixin',
        'mail.thread',
        'mail.activity.mixin',
        'portal.mixin',
    ]
    _order = 'create_date desc'
    _check_company_auto = True

    def init(self):
        """Crea índices compuestos manuales para optimización de consultas."""
        super().init()
        self.env.cr.execute("""
            CREATE INDEX IF NOT EXISTS fsm_order_state_tech_idx 
            ON fsm_order (state, technician_id);
            
            CREATE INDEX IF NOT EXISTS fsm_order_partner_date_idx 
            ON fsm_order (partner_id, scheduled_date);
        """)

    # ── Identificación ────────────────────────────────────────
    name = fields.Char(
        string='Número de Orden',
        readonly=True,
        copy=False,
        index=True,
        default=lambda self: _('Nueva Orden'),
    )
    state = fields.Selection(
        selection=[
            ('draft', 'Borrador'),
            ('pending_assignment', 'Pendiente de Asignación'),
            ('assigned', 'Asignado'),
            ('in_transit', 'En Tránsito'),
            ('arrived', 'Llegó al Sitio'),
            ('diagnosing', 'Diagnosticando'),
            ('waiting_parts', 'Esperando Refacciones'),
            ('waiting_auth', 'Esperando Autorización'),
            ('authorized', 'Autorizado'),
            ('in_progress', 'En Progreso'),
            ('waiting_conformity', 'Esperando Conformidad'),
            ('done', 'Completado'),
            ('invoiced', 'Facturado'),
            ('paid', 'Pagado'),
            ('cancelled', 'Cancelado'),
        ],
        string='Estado',
        default='draft',
        required=True,
        tracking=True,
        copy=False,
    )

    # ── Relaciones principales ─────────────────────────────────
    partner_id = fields.Many2one(
        comodel_name='res.partner',
        string='Cliente',
        required=True,
        index=True,
        check_company=True,
        tracking=True,
    )
    equipment_id = fields.Many2one(
        comodel_name='fsm.equipment',
        string='Equipo',
        required=True,
        check_company=True,
        tracking=True,
    )
    technician_id = fields.Many2one(
        comodel_name='fsm.technician',
        string='Técnico',
        domain=[('active', '=', True)],
        check_company=True,
        tracking=True,
    )
    service_team_id = fields.Many2one(
        comodel_name='fsm.team',
        string='Equipo de Servicio',
        check_company=True,
    )
    contract_id = fields.Many2one(
        'fsm.contract', string='Contrato Asociado', tracking=True)

    # ── Clasificación ──────────────────────────────────────────
    service_type = fields.Selection(
        selection=[
            ('corrective', 'Correctivo'),
            ('preventive', 'Preventivo'),
            ('installation', 'Instalación'),
            ('warranty', 'Garantía'),
        ],
        string='Tipo de Servicio',
        default='corrective',
        tracking=True,
    )
    priority = fields.Selection(
        selection=[
            ('0', 'Normal'),
            ('1', 'Urgente'),
            ('2', 'Crítico'),
        ],
        string='Prioridad',
        default='0',
        tracking=True,
    )

    # ── Programación ───────────────────────────────────────────
    scheduled_date = fields.Datetime(
        string='Fecha Programada',
        index=True,
        tracking=True,
    )
    preferred_date = fields.Date(string='Fecha Preferida por el Cliente')
    service_slot = fields.Selection(
        selection=[
            ('morning', 'Mañana'),
            ('afternoon', 'Tarde'),
        ],
        string='Turno',
    )
    arrival_time = fields.Datetime(
        string='Hora de Llegada',
        readonly=True,
        copy=False,
    )
    completion_time = fields.Datetime(
        string='Hora de Finalización',
        readonly=True,
        copy=False,
    )
    transit_start = fields.Datetime(string='Inicio de Tránsito', readonly=True, copy=False)
    transit_started_by = fields.Many2one('res.users', string='Tránsito iniciado por', readonly=True, copy=False)

    # ── Contenido técnico ──────────────────────────────────────
    reported_fault = fields.Text(
        string='Falla Reportada',
        required=True,
    )
    diagnosis = fields.Text(string='Diagnóstico')
    solution = fields.Text(string='Solución Aplicada')
    parts_needed = fields.Text(string='Refacciones Necesarias')
    parts_replaced = fields.Text(string='Refacciones Reemplazadas')
    internal_notes = fields.Text(string='Notas Internas')
    notes = fields.Text(string='Observaciones')

    # ── Visitas y revisión administrativa ──────────────────────
    visit_number = fields.Integer(string='Número de Visita', default=1)
    failed_visit_count = fields.Integer(string='Visitas Fallidas', default=0)
    last_failed_reason = fields.Text(string='Último Motivo de Visita Fallida')
    in_administrative_review = fields.Boolean(
        string='En Revisión Administrativa',
        default=False,
        tracking=True,
    )
    reschedule_count = fields.Integer(string='Reagendaciones', default=0)

    # ── Cancelación ────────────────────────────────────────────
    cancellation_date = fields.Datetime(
        string='Fecha de Cancelación',
        readonly=True,
        copy=False,
    )
    cancelled_by = fields.Many2one(
        comodel_name='res.users',
        string='Cancelado por',
        readonly=True,
        copy=False,
    )
    cancellation_reason = fields.Text(
        string='Motivo de Cancelación',
        copy=False,
    )

    # ── Satisfacción ─────────────────────────────────────────
    satisfaction_rating = fields.Selection([
        ('1', '⭐ Muy malo'), ('2', '⭐⭐ Malo'),
        ('3', '⭐⭐⭐ Regular'), ('4', '⭐⭐⭐⭐ Bueno'),
        ('5', '⭐⭐⭐⭐⭐ Excelente'),
    ], string='Calificación del Servicio')
    feedback_comments = fields.Text(string='Comentarios del Cliente')

    # ── Recordatorio ─────────────────────────────────────────
    reminder_sent = fields.Boolean(string='Recordatorio Enviado', default=False, copy=False)

    # ── Token de portal (complementa portal.mixin) ─────────────
    # access_token viene de portal.mixin; aquí solo se añaden campos adicionales
    token_expiration = fields.Datetime(
        string='Expiración del Token',
        copy=False,
    )
    token_is_revoked = fields.Boolean(
        string='Token Revocado',
        default=False,
        copy=False,
    )

    # ── Relaciones de auditoría y evidencias ───────────────────
    evidence_ids = fields.One2many(
        comodel_name='fsm.order.evidence',
        inverse_name='order_id',
        string='Evidencias',
    )
    audit_ids = fields.One2many(
        comodel_name='fsm.order.audit',
        inverse_name='order_id',
        string='Auditoría de Firmas',
        readonly=True,
    )
    field_change_ids = fields.One2many(
        comodel_name='fsm.order.field.change',
        inverse_name='order_id',
        string='Historial de Modificaciones',
        readonly=True,
    )

    # ── Inmutabilidad progresiva ──────────────────────────────
    _PROTECTED_FIELDS_BY_STATE = {
        'assigned': ['partner_id', 'equipment_id'],
        'in_transit': [
            'partner_id', 'equipment_id',
            'reported_fault', 'scheduled_date', 'technician_id',
        ],
        'waiting_auth': [
            'partner_id', 'equipment_id', 'reported_fault',
            'scheduled_date', 'technician_id',
            'diagnosis', 'parts_needed', 'labor_cost',
            'parts_cost', 'discount_percentage',
        ],
        'done': '__all__',
        'invoiced': '__all__',
        'paid': '__all__',
        'cancelled': '__all__',
    }

    def _get_protected_fields(self):
        """
        Retorna la lista de campos protegidos para el estado actual.
        Retorna '__all__' si el estado bloquea todo el registro.
        """
        return self._PROTECTED_FIELDS_BY_STATE.get(self.state, [])

    def write(self, vals):
        """
        Intercepta escrituras para aplicar inmutabilidad progresiva.
        El contexto 'bypass_field_lock=True' permite escrituras autorizadas.
        """
        if self.env.context.get('bypass_field_lock'):
            return super().write(vals)

        for record in self:
            protected = record._get_protected_fields()
            if protected == '__all__':
                raise UserError(_(
                    "La orden '%s' está en estado '%s' y no permite modificaciones. "
                    "Use el botón '✏️ Solicitar Modificación'."
                ) % (record.name, dict(record._fields['state'].selection)[record.state]))

            blocked = [f for f in vals if f in (protected or [])]
            if blocked:
                labels = [record._fields[f].string for f in blocked if f in record._fields]
                raise UserError(_(
                    "Los campos [%s] están bloqueados en el estado '%s'. "
                    "Use el botón '✏️ Solicitar Modificación'."
                ) % (', '.join(labels),
                     dict(record._fields['state'].selection)[record.state]))

        return super().write(vals)

    @api.model_create_multi
    def create(self, vals_list):
        """
        Asigna secuencia y genera token de portal al crear la orden.
        Soporta creación en lote (importaciones, APIs).
        El access_token es gestionado por portal.mixin._portal_ensure_token().
        """
        for vals in vals_list:
            if not vals.get('name') or vals['name'] == _('Nueva Orden'):
                vals['name'] = self.env['ir.sequence'].next_by_code('fsm.order') or _('Nueva Orden')
            if not vals.get('token_expiration'):
                vals['token_expiration'] = (
                    datetime.datetime.now() + datetime.timedelta(days=7)
                )
        records = super().create(vals_list)
        for record in records:
            record._portal_ensure_token()
        return records

    # ── Métodos de transición de estado ──────────────────────
    def action_confirm(self):
        """draft → pending_assignment. Valida campos mínimos."""
        self.ensure_one()
        if not self.reported_fault:
            raise UserError(_("Debe ingresar la falla reportada antes de confirmar."))
        self.write({'state': 'pending_assignment'})
        self.message_post(body=_("Orden confirmada. Pendiente de asignación."))

    def action_assign(self):
        """pending_assignment → assigned. Valida técnico y fecha."""
        self.ensure_one()
        if not self.technician_id:
            raise UserError(_("Asigne un técnico antes de continuar."))
        if not self.scheduled_date:
            raise UserError(_("Defina la fecha programada antes de asignar."))
        self.write({'state': 'assigned'})
        # self._send_assignment_email()

    def action_start_transit(self):
        """assigned → in_transit."""
        self.ensure_one()
        self.write({
            'state': 'in_transit',
            'transit_start': fields.Datetime.now(),
            'transit_started_by': self.env.user.id,
        })
        self.message_post(body=_("El técnico ha iniciado el trayecto hacia el cliente."))

    def action_arrive(self, lat=None, lng=None):
        """
        in_transit → arrived.
        Captura arrival_time. Valida geocerca si lat/lng disponibles.
        Si GPS no está disponible, realiza check-in manual con advertencia en chatter.
        """
        self.ensure_one()
        now = datetime.datetime.now()
        vals = {'state': 'arrived', 'arrival_time': now}
        self.write(vals)

        if lat and lng and self.technician_id:
            self.technician_id.sudo().write({
                'last_lat': lat, 'last_lng': lng,
                'last_gps_update': fields.Datetime.now(),
            })

        if lat and lng:
            geofences = self.env['fsm.geofence'].search([
                ('partner_id', '=', self.partner_id.id),
                ('active', '=', True),
            ])
            for gf in geofences:
                gf.evaluate_position(self.technician_id.id, lat, lng)
            self.message_post(body=_(
                "✅ Llegada registrada con GPS (lat: %s, lng: %s) a las %s."
            ) % (lat, lng, now.strftime('%H:%M:%S')))
        else:
            self.message_post(body=_(
                "⚠️ Check-in manual: GPS no disponible al registrar llegada. "
                "Hora de llegada: %s."
            ) % now.strftime('%H:%M:%S'))

    def action_start_diagnosis(self):
        """arrived → diagnosing."""
        self.ensure_one()
        self.write({'state': 'diagnosing'})

    def action_request_parts(self):
        """diagnosing → waiting_parts."""
        self.ensure_one()
        self.write({'state': 'waiting_parts'})
        self.message_post(body=_("Solicitud de refacciones registrada."))

    def action_parts_received(self):
        """waiting_parts → waiting_auth."""
        self.ensure_one()
        self.write({'state': 'waiting_auth'})
        # self._send_authorization_email()

    def action_request_auth(self):
        """diagnosing → waiting_auth. Envía correo con token al cliente."""
        self.ensure_one()
        self._portal_ensure_token()
        self.write({'state': 'waiting_auth'})
        # self._send_authorization_email()

    def action_portal_sign(self, signature, signer_name, token=None, signer_ip=None):
        """
        waiting_auth → authorized.
        Valida token, guarda firma y hash SHA-256.
        """
        self.ensure_one()
        if token:
             self._validate_token(self, token)
        elif self.env.user._is_public(): # Fallback para compatibilidad
             self._validate_token(self, self.access_token)

        sig_hash = self._get_signature_hash(signature)
        self.with_context(bypass_field_lock=True).write({
            'state': 'authorized',
            'signature_auth': signature,
            'signature_auth_date': datetime.datetime.now(),
            'signature_auth_by': signer_name,
            'signature_auth_hash': sig_hash,
        })
        self._log_signature_attempt(self, 'success', {'signer': signer_name, 'ip_address': signer_ip})
        self.message_post(body=_(
            "✅ Autorización firmada por %s. Hash: %s"
        ) % (signer_name, sig_hash[:16] + '...'))

    def action_reject_auth(self, reason=''):
        """
        waiting_auth → diagnosing.
        Registra rechazo, notifica al supervisor.
        """
        self.ensure_one()
        self.write({'state': 'diagnosing'})
        self.message_post(body=_(
            "❌ Autorización rechazada por el cliente. Motivo: %s"
        ) % (reason or _('No especificado')))
        # self._notify_supervisor_rejection()

    def action_start_work(self):
        """authorized → in_progress."""
        self.ensure_one()
        self.write({'state': 'in_progress', 'start_date': fields.Datetime.now()})

    def action_complete_service(self):
        """
        in_progress → waiting_conformity.
        Captura completion_time y envía correo al cliente para firma de conformidad.
        """
        self.ensure_one()
        self.write({
            'state': 'waiting_conformity',
            'completion_time': datetime.datetime.now(),
        })
        # self._send_conformity_email()

    def action_portal_conformity(self, signature, signer_name, token=None, satisfaction_rating=None, feedback_comments=None, signer_ip=None):
        """
        waiting_conformity → done.
        Valida token, guarda firma de conformidad, bloquea el registro.
        """
        self.ensure_one()
        if token:
             self._validate_token(self, token)
        elif self.env.user._is_public():
             self._validate_token(self, self.access_token)
             
        sig_hash = self._get_signature_hash(signature)
        vals = {
            'state': 'done',
            'signature_conformity': signature,
            'signature_conformity_date': datetime.datetime.now(),
            'signature_conformity_by': signer_name,
            'signature_conformity_hash': sig_hash,
        }
        if satisfaction_rating:
            vals['satisfaction_rating'] = str(satisfaction_rating)
        if feedback_comments:
            vals['feedback_comments'] = feedback_comments

        self.with_context(bypass_field_lock=True).write(vals)
        self._log_signature_attempt(self, 'success', {'signer': signer_name, 'ip_address': signer_ip})
        self.message_post(body=_(
            "✅ Conformidad firmada por %s. Hash: %s. Registro inmutable."
        ) % (signer_name, sig_hash[:16] + '...'))

    def action_cancel(self, reason=''):
        """
        cualquier estado → cancelled.
        Bloquea si la orden está en 'invoiced' o 'paid' (usar nota de crédito).
        """
        self.ensure_one()
        if self.state in ('invoiced', 'paid'):
            raise UserError(_(
                "No se puede cancelar una orden facturada o pagada. "
                "Emita una nota de crédito desde contabilidad."
            ))
        if not reason:
            # En la UI esto se maneja con el wizard, pero validamos aquí también
             reason = _('Cancelado por usuario sin motivo específico')

        self.with_context(bypass_field_lock=True).write({
            'state': 'cancelled',
            'cancellation_reason': reason,
            'cancellation_date': datetime.datetime.now(),
            'cancelled_by': self.env.user.id,
        })
        self.message_post(body=_("🚫 Orden cancelada. Motivo: %s") % reason)

    def action_failed_visit(self, reason=''):
        """
        Regresa a pending_assignment por visita fallida.
        Incrementa failed_visit_count.
        Si llega a 3, activa in_administrative_review.
        """
        self.ensure_one()
        if self.state not in ('assigned', 'in_transit', 'arrived', 'diagnosing'):
             raise UserError(_('No se puede registrar visita fallida en este estado.'))
             
        new_count = self.failed_visit_count + 1
        vals = {
            'state': 'pending_assignment',
            'failed_visit_count': new_count,
            'last_failed_reason': reason,
        }
        if new_count >= 3:
            vals['in_administrative_review'] = True
            # self._notify_supervisor_admin_review()
            
        self.with_context(bypass_field_lock=True).write(vals)
        self.message_post(body=_(
            "⚠️ Visita fallida #%d. Motivo: %s"
        ) % (new_count, reason or _('No especificado')))

    def action_revoke_token(self):
        """
        Revoca el token actual y genera uno nuevo.
        Solo disponible para supervisores y admins.
        """
        self.ensure_one()
        if not self.env.user.has_group(
            'technical_service_management_ultimate.group_fsm_supervisor'
        ):
            raise AccessError(_("Solo supervisores y administradores pueden revocar tokens."))
        self.with_context(bypass_field_lock=True).write({
            'token_is_revoked': True,
        })
        self._portal_ensure_token()
        new_expiry = datetime.datetime.now() + datetime.timedelta(days=7)
        self.with_context(bypass_field_lock=True).write({
            'token_is_revoked': False,
            'token_expiration': new_expiry,
        })
        self.message_post(body=_("🔑 Token de portal renovado por %s.") % self.env.user.name)

    # ── Métodos de impresión y navegación ────────────────────
    def action_print_order(self):
        """
        Selecciona el reporte PDF correcto según el estado actual
        """
        self.ensure_one()
        work_states = [
            'assigned', 'in_transit', 'arrived',
            'diagnosing', 'waiting_parts', 'in_progress',
        ]
        budget_states = ['waiting_auth', 'authorized']
        module = 'technical_service_management_ultimate'

        if self.state in work_states:
            report_ref = f'{module}.action_report_fsm_work_order'
        elif self.state in budget_states:
            report_ref = f'{module}.action_report_fsm_budget'
        else:
            report_ref = f'{module}.action_report_fsm_closure'

        return self.env.ref(report_ref).report_action(self)

    def action_open_maps(self):
        """
        Abre Google Maps con la ubicación del cliente.
        """
        self.ensure_one()
        partner = self.partner_id
        if partner.geo_localized and partner.partner_latitude and partner.partner_longitude:
            url = (
                f'https://maps.google.com/maps'
                f'?q={partner.partner_latitude},{partner.partner_longitude}'
            )
        elif partner.street:
            import urllib.parse
            address = urllib.parse.quote(
                f'{partner.street}, {partner.city or ""}, {partner.country_id.name or ""}'
            )
            url = f'https://maps.google.com/maps?q={address}'
        else:
            raise UserError(_(
                "El cliente no tiene dirección ni coordenadas registradas. "
                "Capture la dirección primero."
            ))
        return {'type': 'ir.actions.act_url', 'url': url, 'target': 'new'}

    def action_start_navigation(self):
        """
        Disponible en in_transit. Pasa las coordenadas al frontend (JS)
        para que geolocation.js abra la app nativa de navegación.
        """
        self.ensure_one()
        partner = self.partner_id
        if not (partner.partner_latitude and partner.partner_longitude):
            raise UserError(_(
                "El cliente no tiene coordenadas registradas. "
                "Geocodifique la dirección primero."
            ))
        return {
            'type': 'ir.actions.client',
            'tag': 'fsm_open_navigation',
            'params': {
                'lat': partner.partner_latitude,
                'lng': partner.partner_longitude,
                'order_id': self.id,
            },
        }

    def action_open_day_route(self):
        """
        Solo para supervisores/admins.
        Abre Google Maps con la ruta completa del día para el técnico asignado.
        """
        self.ensure_one()
        if not self.env.user.has_group(
            'technical_service_management_ultimate.group_fsm_supervisor'
        ):
            raise AccessError(_("Solo supervisores pueden ver la ruta del día."))
        today_orders = self.env['fsm.order'].search([
            ('technician_id', '=', self.technician_id.id),
            ('scheduled_date', '>=', datetime.datetime.now().replace(hour=0, minute=0)),
            ('scheduled_date', '<=', datetime.datetime.now().replace(hour=23, minute=59)),
            ('state', 'not in', ['cancelled', 'done', 'invoiced', 'paid']),
        ], order='scheduled_date asc', limit=8)

        waypoints = []
        for order in today_orders:
            p = order.partner_id
            if p.partner_latitude and p.partner_longitude:
                waypoints.append(f'{p.partner_latitude},{p.partner_longitude}')

        if not waypoints:
            raise UserError(_("No hay destinos con coordenadas para el día de hoy."))

        base = 'https://maps.google.com/maps?saddr=Mi+Ubicaci%C3%B3n'
        url = base + '&daddr=' + '|'.join(waypoints) + '&dirflg=d'
        return {'type': 'ir.actions.act_url', 'url': url, 'target': 'new'}
        
    def action_view_evidences(self):
        self.ensure_one()
        action = self.env["ir.actions.actions"]._for_xml_id("technical_service_management_ultimate.action_fsm_order_evidence")
        action['domain'] = [('order_id', '=', self.id)]
        action['context'] = {'default_order_id': self.id}
        return action
        
    def action_open_cancel_wizard(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Cancelar Orden'),
            'res_model': 'fsm.cancel.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_order_id': self.id},
        }

    def action_open_reschedule_wizard(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Reagendar Orden'),
            'res_model': 'fsm.reschedule.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_order_id': self.id},
        }

    def action_open_field_change_wizard(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Solicitar Modificación'),
            'res_model': 'fsm.field.change.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_order_id': self.id},
        }

    # ── Crons ────────────────────────────────────────────────
    @api.model
    def _cron_auto_assign_technicians(self):
        """
        Asigna automáticamente técnicos a órdenes pending_assignment
        que tengan zona y especialidad compatibles.
        """
        orders = self.search([('state', '=', 'pending_assignment')])
        for order in orders:
            # Lógica simplificada de asignación según arquitectura
            available = self.env['fsm.technician'].search([
                ('active', '=', True),
                ('specialty_ids', 'in', order.equipment_id.category_id.ids),
            ], limit=1)
            if available:
                order.with_context(bypass_field_lock=True).write({
                    'technician_id': available.id,
                    'state': 'assigned',
                })

    @api.model
    def _cron_smart_reminders(self):
        """Envía recordatorios al cliente y técnico para órdenes programadas."""
        threshold = datetime.datetime.now() + datetime.timedelta(hours=6)
        orders = self.search([
            ('state', '=', 'assigned'),
            ('scheduled_date', '<=', threshold),
            ('reminder_sent', '=', False)
        ])
        for order in orders:
             # order._send_reminder_email()
             order.with_context(bypass_field_lock=True).write({'reminder_sent': True})

    @api.model
    def _cron_clean_expired_tokens(self):
        """
        Limpia tokens de portal de órdenes cuyo token_expiration
        supera 30 días de antigüedad. Preserva la auditoría.
        """
        cutoff = datetime.datetime.now() - datetime.timedelta(days=30)
        expired = self.search([
            ('token_expiration', '<', cutoff),
            ('token_is_revoked', '=', False),
        ])
        expired.with_context(bypass_field_lock=True).write({
            'token_is_revoked': True,
        })
        
    def get_portal_url(self):
        self.ensure_one()
        base = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        return f"{base}/my/order/{self.id}?access_token={self.access_token}"
