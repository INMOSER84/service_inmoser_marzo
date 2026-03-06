import base64
import io

import qrcode

from odoo import api, fields, models, _
from odoo.exceptions import UserError


class FsmEquipment(models.Model):
    _name = 'fsm.equipment'
    _description = 'Equipo del Cliente'
    _inherit = [
        'fsm.mixin',
        'mail.thread',
        'mail.activity.mixin',
    ]
    _order = 'name asc'
    _check_company_auto = True

    _sql_constraints = [
        ('serial_number_company_unique', 'unique(serial_number, company_id)', 
         'El número de serie debe ser único por compañía.')
    ]

    name = fields.Char(string='Nombre', required=True)
    internal_id = fields.Char(string='ID Interno', readonly=True, copy=False, index=True, default=lambda self: _('Nuevo'))
    partner_id = fields.Many2one('res.partner', string='Cliente Propietario', required=True, tracking=True, check_company=True)
    category_id = fields.Many2one('fsm.equipment.category', string='Categoría')
    brand_id = fields.Many2one('fsm.equipment.brand', string='Marca')
    model = fields.Char(string='Modelo Comercial')
    serial_number = fields.Char(string='Número de Serie', copy=False, index=True)
    warranty_start = fields.Date(string='Inicio Garantía')
    warranty_end = fields.Date(string='Fin Garantía')
    warranty_active = fields.Boolean(string='Garantía Vigente', compute='_compute_warranty_active', store=True)
    image = fields.Binary(string='Foto del Equipo', attachment=True)
    notes = fields.Text(string='Observaciones Técnicas')
    location_notes = fields.Text(string='Ubicación Física')
    access_token = fields.Char(string='Token Público (Permanente)', copy=False, readonly=True, index=True)
    qr_code = fields.Binary(string='Imagen QR', compute='_compute_qr_code', store=True, attachment=True)
    portal_url = fields.Char(string='URL Pública QR', compute='_compute_portal_url')
    order_ids = fields.One2many('fsm.order', 'equipment_id', string='Historial de Servicios')
    order_count = fields.Integer(string='Cant. Servicios', compute='_compute_order_stats')
    last_service_date = fields.Date(string='Último Servicio', compute='_compute_order_stats', store=True)

    @api.model_create_multi
    def create(self, vals_list):
        """
        Asigna secuencia interna y genera token UUID4 permanente.
        Soporta creación en lote.
        """
        for vals in vals_list:
            if not vals.get('internal_id') or vals.get('internal_id') == _('Nuevo'):
                vals['internal_id'] = self.env['ir.sequence'].next_by_code('fsm.equipment')
            if not vals.get('access_token'):
                import uuid
                vals['access_token'] = str(uuid.uuid4())
        return super().create(vals_list)

    @api.depends('warranty_end')
    def _compute_warranty_active(self):
        today = fields.Date.today()
        for rec in self:
            rec.warranty_active = rec.warranty_end and rec.warranty_end >= today

    @api.depends('order_ids')
    def _compute_order_stats(self):
        for rec in self:
            rec.order_count = len(rec.order_ids)
            last_order = self.env['fsm.order'].search([
                ('equipment_id', '=', rec.id),
                ('state', '=', 'done')
            ], order='completion_time desc', limit=1)
            rec.last_service_date = last_order.completion_time.date() if last_order else False

    @api.depends('id', 'access_token')
    def _compute_portal_url(self):
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        for record in self:
            if record.id and record.access_token:
                record.portal_url = (
                    f'{base_url}/equipment/public/{record.id}'
                    f'?token={record.access_token}'
                )
            else:
                record.portal_url = False

    @api.depends('access_token', 'portal_url')
    def _compute_qr_code(self):
        """
        Genera PNG 200×200px con la URL pública del equipo.
        URL: https://<dominio>/equipment/public/<id>?token=<access_token>
        Error correction: L (suficiente para URL corta en etiqueta 58mm).
        """
        for record in self:
            url = record.portal_url
            if not url:
                record.qr_code = False
                continue
            qr = qrcode.QRCode(
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=10,
                border=2,
            )
            qr.add_data(url)
            qr.make(fit=True)
            img = qr.make_image(fill_color='black', back_color='white')
            buffer = io.BytesIO()
            img.save(buffer, format='PNG')
            record.qr_code = base64.b64encode(buffer.getvalue())

    def action_revoke_token(self):
        self.ensure_one()
        import uuid
        self.access_token = str(uuid.uuid4())
        return True

    def action_print_qr(self):
        self.ensure_one()
        return self.env.ref('technical_service_management_ultimate.action_report_fsm_qr_label').report_action(self)

    def action_view_orders(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Historial de Servicios'),
            'res_model': 'fsm.order',
            'view_mode': 'list,form',
            'domain': [('equipment_id', '=', self.id)],
            'context': {
                'default_equipment_id': self.id,
                'default_partner_id': self.partner_id.id
            },
        }
