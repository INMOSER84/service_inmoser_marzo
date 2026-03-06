# -*- coding: utf-8 -*-
from datetime import timedelta
from odoo import fields, models, api, _
from dateutil.relativedelta import relativedelta

class FSMContract(models.Model):
    _name = 'fsm.contract'
    _description = 'Contrato de Servicio'
    _inherit = ['fsm.mixin', 'mail.thread']

    name = fields.Char(string='Referencia', required=True, copy=False, readonly=True, default=lambda self: _('Nuevo'))
    partner_id = fields.Many2one('res.partner', string='Cliente', required=True, tracking=True)
    date_start = fields.Date(string='Fecha de Inicio', required=True, default=fields.Date.today)
    interval_number = fields.Integer(string='Repetir Cada', default=1)
    interval_type = fields.Selection([
        ('months', 'Meses'),
        ('weeks', 'Semanas'),
    ], string='Unidad de Intervalo', default='months', required=True)
    date_end = fields.Date(string='Fecha de Fin', compute='_compute_date_end', store=True)
    renewal_count = fields.Integer(string='Renovaciones', default=0)
    notes = fields.Text(string='Notas')

    @api.depends('date_start', 'interval_number', 'interval_type')
    def _compute_date_end(self):
        for rec in self:
            if rec.date_start and rec.interval_number > 0:
                if rec.interval_type == 'months':
                    rec.date_end = rec.date_start + relativedelta(months=rec.interval_number)
                else:
                    rec.date_end = rec.date_start + relativedelta(weeks=rec.interval_number)
            else:
                rec.date_end = False

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('Nuevo')) == _('Nuevo'):
                vals['name'] = self.env['ir.sequence'].next_by_code('fsm.contract') or _('Nuevo')
        return super().create(vals_list)

    @api.model
    def _cron_check_renewals(self):
        today = fields.Date.today()
        warning_days = 30
        upcoming = self.search([
            ('active', '=', True),
            ('date_end', '!=', False),
            ('date_end', '<=', today + timedelta(days=warning_days)),
            ('date_end', '>=', today),
        ])
        for contract in upcoming:
            # Crear orden preventiva si no existe
            existing = self.env['fsm.order'].search([
                ('partner_id', '=', contract.partner_id.id),
                ('contract_id', '=', contract.id),
                ('state', 'in', ['draft', 'assigned']),
            ], limit=1)
            if not existing:
                self.env['fsm.order'].create({
                    'partner_id': contract.partner_id.id,
                    'reported_fault': _('Servicio preventivo - Contrato %s') % contract.name,
                    'service_type': 'preventive',
                    'contract_id': contract.id,
                })
        return True
