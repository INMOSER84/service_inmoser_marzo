from odoo import http, _
from odoo.http import request
from odoo.exceptions import AccessError


class FsmPortal(http.Controller):

    # ── Rutas autenticadas (cliente logueado) ──────────────────

    @http.route(
        '/my/equipment/<int:equipment_id>',
        auth='user', type='http', methods=['GET'], website=True,
    )
    def portal_equipment_detail(self, equipment_id, **kw):
        """Vista autenticada del equipo para el cliente propietario."""
        # Se usa sudo() porque el usuario del portal puede no tener permisos directos de lectura en fsm.equipment
        equipment = request.env['fsm.equipment'].sudo().browse(equipment_id)
        if not equipment.exists() or equipment.partner_id != request.env.user.partner_id:
            return request.not_found()
        return request.render(
            'technical_service_management_ultimate.portal_equipment_detail',
            {'equipment': equipment}
        )

    @http.route(
        '/my/order/<int:order_id>',
        auth='user', type='http', methods=['GET'], website=True,
    )
    def portal_order_detail(self, order_id, **kw):
        """Detalle de orden con timeline de estados para el cliente."""
        # Se usa sudo() para permitir al cliente ver su propia orden sin tener permisos de backend
        order = request.env['fsm.order'].sudo().browse(order_id)
        if not order.exists() or order.partner_id != request.env.user.partner_id:
            return request.not_found()
        return request.render(
            'technical_service_management_ultimate.portal_order_detail',
            {'order': order}
        )

    # ── Ruta pública del QR (sin sesión requerida) ─────────────

    @http.route(
        '/equipment/public/<int:equipment_id>',
        auth='public', type='http', methods=['GET'], website=True,
    )
    def equipment_public_landing(self, equipment_id, token=None, **kw):
        """Landing pública del QR del equipo. Valida token permanente."""
        # sudo() necesario para acceso público (sin sesión) a datos del equipo
        equipment = request.env['fsm.equipment'].sudo().browse(equipment_id)
        if not equipment.exists() or not equipment.active:
            return request.not_found()
        if not token or equipment.access_token != token:
            return request.render(
                'technical_service_management_ultimate.portal_token_error',
                {'error': _('Token inválido o expirado.')},
                status=403,
            )
        return request.render(
            'technical_service_management_ultimate.portal_equipment_public',
            {
                'equipment': equipment,
                'show_request_button': True,
            }
        )

    # ── Acciones del portal ────────────────────────────────────

    @http.route(
        '/my/order/sign',
        auth='public', type='http', methods=['POST'], csrf=True, website=True,
    )
    def portal_sign_auth(self, order_id=None, token=None, signature=None,
                         signer_name=None, **kw):
        """Firma de autorización de presupuesto desde el portal."""
        # sudo() necesario para procesar firmas de clientes anónimos con token
        order = request.env['fsm.order'].sudo().browse(int(order_id))
        if not order.exists():
            return request.not_found()
        try:
            order.action_portal_sign(
                signature=signature,
                signer_name=signer_name,
                token=token,
                signer_ip=request.httprequest.remote_addr,
            )
            return request.render(
                'technical_service_management_ultimate.portal_sign_success',
                {'order': order}
            )
        except AccessError as e:
            # Auditoría fallida
            request.env['fsm.order.audit'].sudo().log_attempt(
                order=order,
                result='invalid',
                kw={
                    'ip_address': request.httprequest.remote_addr,
                    'user_agent': request.httprequest.user_agent.string,
                    'failure_reason': str(e),
                }
            )
            return request.render(
                'technical_service_management_ultimate.portal_token_error',
                {'error': str(e)},
                status=403,
            )

    @http.route(
        '/api/technician/gps',
        auth='user', type='json', methods=['POST'], csrf=False,
    )
    def technician_gps_ping(self, **kw):
        """Recibe ping de posición GPS del técnico."""
        # sudo() para asegurar que el técnico pueda actualizar sus coordenadas sin permisos de escritura totales
        technician = request.env['fsm.technician'].sudo().search([
            ('user_id', '=', request.env.user.id),
        ], limit=1)
        if not technician:
            return {'status': 'error', 'message': 'Técnico no encontrado.'}
        technician.write({
            'last_lat': kw.get('lat', 0.0),
            'last_lng': kw.get('lng', 0.0),
            'last_gps_update': request.env.cr.now(),
        })
        return {'status': 'ok'}
