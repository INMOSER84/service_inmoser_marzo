# -*- coding: utf-8 -*-
from odoo import fields, models

class FsmTeam(models.Model):
    """Equipos de Trabajo Técnicos (Brigadas)."""
    _name = 'fsm.team'
    _description = 'Equipo Técnico FSM'
    _inherit = ['fsm.mixin']

    name = fields.Char('Nombre del Equipo', required=True)
    leader_id = fields.Many2one('fsm.technician', string='Líder de Equipo')
    member_ids = fields.Many2many('fsm.technician', string='Técnicos Miembros')
    active = fields.Boolean(default=True)
