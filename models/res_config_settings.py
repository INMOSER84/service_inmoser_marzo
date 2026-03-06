# -*- coding: utf-8 -*-
from odoo import api, fields, models

class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    whatsapp_api_url = fields.Char(string='WhatsApp API URL', config_parameter='whatsapp.api_url')
    whatsapp_api_token = fields.Char(string='WhatsApp API Token', config_parameter='whatsapp.api_token')
    fsm_auto_assign_enabled = fields.Boolean(string='Auto-asignación activada', config_parameter='fsm.auto_assign.enabled')
    fsm_google_maps_api_key = fields.Char(string='Google Maps API Key', config_parameter='fsm.google_maps_api_key')

    def set_values(self):
        super().set_values()
        param = self.env['ir.config_parameter'].sudo()
        param.set_param('whatsapp.api_url', self.whatsapp_api_url)
        param.set_param('whatsapp.api_token', self.whatsapp_api_token)
        param.set_param('fsm.auto_assign.enabled', self.fsm_auto_assign_enabled)
        param.set_param('fsm.google_maps_api_key', self.fsm_google_maps_api_key)

    @api.model
    def get_values(self):
        res = super().get_values()
        param = self.env['ir.config_parameter'].sudo()
        res.update(
            whatsapp_api_url=param.get_param('whatsapp.api_url'),
            whatsapp_api_token=param.get_param('whatsapp.api_token'),
            fsm_auto_assign_enabled=param.get_param('fsm.auto_assign.enabled'),
            fsm_google_maps_api_key=param.get_param('fsm.google_maps_api_key'),
        )
        return res
