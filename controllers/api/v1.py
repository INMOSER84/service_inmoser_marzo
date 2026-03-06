from odoo import http, fields, _
from odoo.http import request
import json
import base64

class FsmApiV1(http.Controller):

    def _check_auth(self):
        """Verifica el header X-API-Key contra los parámetros del sistema."""
        api_key = request.httprequest.headers.get('X-API-Key')
        stored_key = request.env['ir.config_parameter'].sudo().get_param('fsm.api_v1_key')
        if not api_key or api_key != stored_key:
            return False
        return True

    def _check_rate_limit(self):
        """Verifica si la IP está bloqueada."""
        ip = request.httprequest.remote_addr
        return request.env['fsm.rate.limit'].sudo().check_rate_limit(ip)

    def _get_pagination(self, kw):
        limit = min(int(kw.get('limit', 50)), 100)
        offset = int(kw.get('offset', 0))
        return limit, offset

    def _format_order(self, order):
        return {
            'id': order.id,
            'name': order.name,
            'state': order.state,
            'partner_id': order.partner_id.id,
            'partner_name': order.partner_id.name,
            'equipment_id': order.equipment_id.id,
            'equipment_name': order.equipment_id.name,
            'scheduled_date': order.scheduled_date,
            'technician_id': order.technician_id.id if order.technician_id else False,
            'priority': order.priority,
        }

    @http.route('/api/v1/services', auth='public', type='json', methods=['GET'], csrf=False)
    def list_services(self, **kw):
        if not self._check_auth(): return {'error': 'Unauthorized', 'status': 401}
        if not self._check_rate_limit(): return {'error': 'Too many requests', 'status': 429}
        limit, offset = self._get_pagination(kw)
        orders = request.env['fsm.order'].sudo().search([], limit=limit, offset=offset, order='id desc')
        total = request.env['fsm.order'].sudo().search_count([])
        return {
            'data': [self._format_order(o) for o in orders],
            'meta': {'total': total, 'limit': limit, 'offset': offset}
        }

    @http.route('/api/v1/services/<int:order_id>/evidence', auth='public', type='json', methods=['POST'], csrf=False)
    def upload_evidence(self, order_id, **kw):
        if not self._check_auth(): return {'error': 'Unauthorized', 'status': 401}
        order = request.env['fsm.order'].sudo().browse(order_id)
        if not order.exists(): return {'error': 'Order not found', 'status': 404}
        
        vals = kw.get('data', {})
        evidence = request.env['fsm.order.evidence'].sudo().create({
            'order_id': order.id,
            'stage': vals.get('stage', 'during'),
            'image': vals.get('image'), # base64
            'comment': vals.get('comment'),
        })
        return {'status': 'ok', 'id': evidence.id}

    @http.route('/api/v1/equipment/search', auth='public', type='json', methods=['GET'], csrf=False)
    def search_equipment(self, **kw):
        if not self._check_auth(): return {'error': 'Unauthorized', 'status': 401}
        query = kw.get('q', '')
        domain = ['|', ('serial_number', 'ilike', query), ('internal_id', 'ilike', query)]
        equipments = request.env['fsm.equipment'].sudo().search(domain, limit=20)
        return {
            'data': [{'id': e.id, 'name': e.name, 'serial': e.serial_number, 'owner': e.partner_id.name} for e in equipments]
        }

    @http.route('/api/v1/technicians', auth='public', type='json', methods=['GET'], csrf=False)
    def list_technicians(self, **kw):
        if not self._check_auth(): return {'error': 'Unauthorized', 'status': 401}
        techs = request.env['fsm.technician'].sudo().search([('active','=',True)])
        return {'data': [{'id': t.id, 'name': t.name, 'code': t.technician_code} for t in techs]}
