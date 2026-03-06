from odoo import api, fields, models


class FsmMixin(models.AbstractModel):
    _name = 'fsm.mixin'
    _description = 'FSM Base Mixin'

    active = fields.Boolean(
        string='Activo',
        default=True,
    )
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Compañía',
        default=lambda self: self.env.company,
        check_company=True,
    )
    color = fields.Integer(string='Color')
