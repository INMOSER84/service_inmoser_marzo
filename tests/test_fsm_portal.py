# -*- coding: utf-8 -*-
from odoo.tests import HttpCase, tagged
from odoo.exceptions import AccessError
import datetime

@tagged('post_install', '-at_install')
class TestFsmPortal(HttpCase):
    """Pruebas de seguridad del portal y validación de tokens."""

    def setUp(self):
        super(TestFsmPortal, self).setUp()
        self.partner = self.env['res.partner'].create({'name': 'Cliente Portal QA'})
        self.equipment = self.env['fsm.equipment'].create({
            'name': 'Equipo Seguro',
            'partner_id': self.partner.id,
            'serial_number': 'SEC-001'
        })
        self.order = self.env['fsm.order'].create({
            'partner_id': self.partner.id,
            'equipment_id': self.equipment.id,
            'reported_fault': 'Error Portal'
        })

    def test_portal_access_validation(self):
        """Prueba acceso con token válido, inválido y revocado."""
        # 1. Token Válido
        url = f"/my/order/{self.order.id}?access_token={self.order.access_token}"
        response = self.url_open(url)
        self.assertEqual(response.status_code, 200)

        # 2. Token Inválido
        url_bad = f"/my/order/{self.order.id}?access_token=wrong_token"
        response_bad = self.url_open(url_bad)
        self.assertIn(response_bad.status_code, [302, 403])

        # 3. Token Revocado
        self.order.token_is_revoked = True
        response_revoked = self.url_open(url)
        self.assertIn(response_revoked.status_code, [302, 403])

    def test_token_expiration(self):
        """Prueba de validación de token expirado."""
        order = self.order
        # Forzar expiración
        order.token_expiration = datetime.datetime.now() - datetime.timedelta(days=1)
        token = order.access_token
        
        # Validar lógica de negocio
        with self.assertRaises(AccessError):
            order._validate_token(order, token)
            
        # Validar respuesta HTTP
        url = f"/my/order/{order.id}?access_token={token}"
        response = self.url_open(url)
        self.assertIn(response.status_code, [302, 403])
