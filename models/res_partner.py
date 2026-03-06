import urllib.parse

from odoo import api, fields, models, _
from odoo.exceptions import UserError


class ResPartner(models.Model):
    _inherit = 'res.partner'

    # Los campos partner_latitude, partner_longitude y geo_localized
    # ya existen en res.partner del core.

    technical_id = fields.Char(
        string='ID Técnico Interno del Cliente',
        copy=False,
        index=True,
    )

    def action_geo_localize(self):
        """
        Geocodifica la dirección del partner usando Nominatim (OpenStreetMap).
        Fallback: Google Maps Geocoding API.
        """
        self.ensure_one()
        if not self.street:
            raise UserError(_(
                "El partner no tiene dirección registrada para geocodificar."
            ))

        address = f'{self.street}, {self.city}, {self.country_id.name}'
        api_key = self.env['ir.config_parameter'].sudo().get_param(
            'fsm.google_maps_api_key'
        )

        import requests
        try:
            if api_key:
                encoded = urllib.parse.quote(address)
                url = (
                    f'https://maps.googleapis.com/maps/api/geocode/json'
                    f'?address={encoded}&key={api_key}'
                )
                response = requests.get(url, timeout=10)
                data = response.json()
                if data.get('results'):
                    location = data['results'][0]['geometry']['location']
                    lat, lng = location['lat'], location['lng']
                else:
                    raise UserError(_("La dirección no pudo ser geocodificada con Google."))
            else:
                encoded = urllib.parse.quote(address)
                url = (
                    f'https://nominatim.openstreetmap.org/search'
                    f'?q={encoded}&format=json&limit=1'
                )
                response = requests.get(
                    url, timeout=10,
                    headers={'User-Agent': 'OdooFSM/18.0'}
                )
                results = response.json()
                if results:
                    lat = float(results[0]['lat'])
                    lng = float(results[0]['lon'])
                else:
                    raise UserError(_("La dirección no pudo ser geocodificada con Nominatim."))

            self.write({
                'partner_latitude': lat,
                'partner_longitude': lng,
                # 'geo_localized': True, # Depende de si existe en base
            })
        except requests.exceptions.Timeout:
            raise UserError(_("Tiempo de espera agotado al conectar con el servicio de geocodificación."))

    def action_open_in_maps(self):
        """
        Abre Google Maps con las coordenadas o dirección del partner.
        """
        self.ensure_one()
        if self.partner_latitude and self.partner_longitude:
            url = (
                f'https://maps.google.com/maps'
                f'?q={self.partner_latitude},{self.partner_longitude}'
            )
        elif self.street:
            address = urllib.parse.quote(
                f'{self.street}, {self.city or ""}, {self.country_id.name or ""}'
            )
            url = f'https://maps.google.com/maps?q={address}'
        else:
            raise UserError(_(
                "El cliente no tiene dirección ni coordenadas registradas."
            ))
        return {'type': 'ir.actions.act_url', 'url': url, 'target': 'new'}

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('technical_id'):
                vals['technical_id'] = self.env['ir.sequence'].next_by_code('res.partner.technical.seq')
        return super().create(vals_list)
