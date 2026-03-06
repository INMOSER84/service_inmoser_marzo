import hashlib

from odoo import api, fields, models
from odoo.exceptions import AccessError


class FsmSignatureMixin(models.AbstractModel):
    _name = 'fsm.signature.mixin'
    _description = 'FSM Firma y Token Mixin'

    # Firma de autorización (cliente aprueba presupuesto)
    signature_auth = fields.Binary(
        string='Firma de Autorización',
        attachment=True,
        copy=False,
    )
    signature_auth_date = fields.Datetime(
        string='Fecha de Autorización',
        readonly=True,
        copy=False,
    )
    signature_auth_by = fields.Char(
        string='Autorizado por',
        readonly=True,
        copy=False,
    )
    signature_auth_hash = fields.Char(
        string='Hash SHA-256 (Autorización)',
        readonly=True,
        copy=False,
    )

    # Firma de conformidad (cliente acepta trabajo terminado)
    signature_conformity = fields.Binary(
        string='Firma de Conformidad',
        attachment=True,
        copy=False,
    )
    signature_conformity_date = fields.Datetime(
        string='Fecha de Conformidad',
        readonly=True,
        copy=False,
    )
    signature_conformity_by = fields.Char(
        string='Firmado por (Conformidad)',
        readonly=True,
        copy=False,
    )
    signature_conformity_hash = fields.Char(
        string='Hash SHA-256 (Conformidad)',
        readonly=True,
        copy=False,
    )

    def _get_signature_hash(self, signature_binary):
        """Retorna el hash SHA-256 en hexadecimal del binario de firma."""
        if not signature_binary:
            return False
        import base64
        raw = base64.b64decode(signature_binary)
        return hashlib.sha256(raw).hexdigest()

    def _validate_token(self, order, token):
        """
        Verifica que el token sea válido para la orden dada.
        Lanza AccessError si el token está revocado, expirado o no coincide.
        """
        from odoo.tools import datetime as dt_tools
        import datetime

        if order.token_is_revoked:
            raise AccessError('Token revocado.')
        if order.token_expiration and order.token_expiration < datetime.datetime.now():
            raise AccessError('Token expirado.')
        if order.access_token != token:
            raise AccessError('Token inválido.')

    def _log_signature_attempt(self, order, result, kw):
        """Delega el registro del intento al modelo fsm.order.audit."""
        self.env['fsm.order.audit'].sudo().log_attempt(
            order=order,
            result=result,
            kw=kw,
        )
