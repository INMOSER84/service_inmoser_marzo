from odoo import http
from odoo.http import request

class FsmApiV2(http.Controller):

    @http.route(['/api/v2', '/api/v2/<path:remaining>'], auth='public', type='json', methods=['GET', 'POST', 'PUT', 'DELETE'], csrf=False)
    def api_v2_stub(self, **kw):
        """
        API v2 - Planificada para la versión 18.0.2.0.0.
        Retorna HTTP 501 Not Implemented según la arquitectura.
        """
        return {
            'error': 'Not Implemented',
            'message': 'La API v2 está planificada para el próximo lanzamiento. Por favor use la v1.',
            'status': 501
        }
