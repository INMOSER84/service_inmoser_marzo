# -*- coding: utf-8 -*-
from odoo import fields, models

class FSMEqCategory(models.Model):
    _name = 'fsm.equipment.category'
    _description = 'Categoría de Equipo'
    _inherit = ['fsm.mixin']

    name = fields.Char(string='Nombre', required=True, translate=True)
    parent_id = fields.Many2one('fsm.equipment.category', string='Categoría Padre', ondelete='cascade')
    parent_path = fields.Char(index=True)
    child_ids = fields.One2many('fsm.equipment.category', 'parent_id', string='Subcategorías')
