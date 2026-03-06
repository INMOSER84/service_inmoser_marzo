from odoo import api, fields, models, _
from odoo.exceptions import UserError


class FsmWhatsappService(models.Model):
    _name = 'fsm.whatsapp.service'
    _description = 'Configuración de Servicio de Mensajería WhatsApp'
    _order = 'name asc'

    name = fields.Char(string='Nombre de Configuración', required=True)
    provider = fields.Selection(
        selection=[
            ('twilio', 'Twilio'),
            ('meta', 'Meta Cloud API'),
        ],
        string='Proveedor',
        required=True,
    )
    api_url = fields.Char(string='URL del API', required=True)
    # El token de API se almacena en ir.config_parameter (cifrado),
    # no como campo plain text en el modelo.
    config_param_key = fields.Char(
        string='Clave en ir.config_parameter',
        help='Nombre de la clave donde se guarda el token de forma segura.',
        required=True,
    )
    active = fields.Boolean(string='Activo', default=True)

    def _get_api_token(self):
        """Recupera el token desde ir.config_parameter de forma segura."""
        self.ensure_one()
        return self.env['ir.config_parameter'].sudo().get_param(self.config_param_key)

    def send_message(self, to_number, message, order_id=None):
        """
        Envía mensaje WhatsApp vía HTTP al proveedor configurado.
        Retorna True si el envío es exitoso.
        Registra el resultado en el chatter si se provee order_id.
        """
        self.ensure_one()
        import requests

        token = self._get_api_token()
        if not token:
            raise UserError(_(
                "No se encontró el token del proveedor WhatsApp. "
                "Configúrelo en Ajustes → Parámetros del Sistema."
            ))

        try:
            if self.provider == 'twilio':
                payload = {
                    'To': f'whatsapp:{to_number}',
                    'From': f'whatsapp:{self.api_url}',
                    'Body': message,
                }
                response = requests.post(
                    self.api_url,
                    data=payload,
                    auth=('account_sid', token),
                    timeout=15,
                )
            elif self.provider == 'meta':
                headers = {
                    'Authorization': f'Bearer {token}',
                    'Content-Type': 'application/json',
                }
                payload = {
                    'messaging_product': 'whatsapp',
                    'to': to_number,
                    'type': 'text',
                    'text': {'body': message},
                }
                response = requests.post(
                    self.api_url,
                    json=payload,
                    headers=headers,
                    timeout=15,
                )

            success = response.status_code in (200, 201)
            if order_id:
                order = self.env['fsm.order'].browse(order_id)
                if order.exists():
                    order.message_post(body=_(
                        "WhatsApp %s → %s: %s"
                    ) % ('✅' if success else '❌', to_number, message[:100]))
            return success

        except requests.exceptions.RequestException as e:
            raise UserError(_("Error al enviar WhatsApp: %s") % str(e))
