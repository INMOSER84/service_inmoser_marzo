# -*- coding: utf-8 -*-
from odoo import fields, models

class FSMEqBrand(models.Model):
    _name = 'fsm.equipment.brand'
    _description = 'Marca de Equipo'
    _inherit = ['fsm.mixin']

    name = fields.Char(string='Nombre', required=True, translate=True)
    logo = fields.Image(string='Logo', max_width=256, max_height=256)
