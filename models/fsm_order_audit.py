from odoo import api, fields, models, _
from odoo.exceptions import UserError


class FsmOrderAudit(models.Model):
    _name = 'fsm.order.audit'
    _description = 'Auditoría de Intentos de Firma en Portal'
    _order = 'create_date desc'

    order_id = fields.Many2one(
        comodel_name='fsm.order',
        string='Orden',
        required=True,
        ondelete='cascade',
        index=True,
    )
    ip_address = fields.Char(string='Dirección IP')
    user_agent = fields.Char(string='User Agent')
    timestamp_received = fields.Datetime(
        string='Timestamp',
        default=fields.Datetime.now,
    )
    signature_hash = fields.Char(string='Hash SHA-256 de Firma')
    result = fields.Selection(
        selection=[
            ('success', 'Exitoso'),
            ('expired', 'Token Expirado'),
            ('revoked', 'Token Revocado'),
            ('rate_limited', 'Rate Limited'),
            ('invalid', 'Token Inválido'),
        ],
        string='Resultado',
        required=True,
    )
    failure_reason = fields.Text(string='Motivo de Falla')
    company_id = fields.Many2one(
        comodel_name='res.company',
        default=lambda self: self.env.company,
    )

    def log_attempt(self, order, result, kw):
        """
        Registra un intento de firma desde el portal.
        Usa sudo() porque el usuario del portal no tiene sesión autenticada.
        """
        self.sudo().create({
            'order_id': order.id,
            'ip_address': kw.get('ip_address', ''),
            'user_agent': kw.get('user_agent', ''),
            'signature_hash': kw.get('signature_hash', ''),
            'result': result,
            'failure_reason': kw.get('failure_reason', ''),
            'company_id': order.company_id.id,
        })

    def unlink(self):
        raise UserError(_(
            "Los registros de auditoría de firmas son inmutables y no pueden eliminarse."
        ))
