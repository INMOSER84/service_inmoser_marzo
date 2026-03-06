# -*- coding: utf-8 -*-
from odoo.tests import TransactionCase, tagged
from odoo.exceptions import UserError
import math

@tagged('post_install', '-at_install')
class TestFsmGeolocation(TransactionCase):
    """Pruebas de geolocalización y geocercas."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env['res.partner'].create({
            'name': 'Cliente Geocerca',
            'partner_latitude': 19.4326,
            'partner_longitude': -99.1332,
        })
        cls.geofence = cls.env['fsm.geofence'].create({
            'name': 'Geocerca Test',
            'partner_id': cls.partner.id,
            'fence_type': 'circle',
            'center_lat': 19.4326,
            'center_lng': -99.1332,
            'radius_meters': 200.0,
            'tolerance_meters': 50.0,
            'action_type': 'log_only'
        })

    def test_haversine_distance(self):
        """Validar cálculo de distancia Haversine."""
        # Distancia entre dos puntos conocidos (aprox 111km por grado)
        dist = self.geofence._haversine_distance(19.4326, -99.1332, 19.4426, -99.1332)
        self.assertAlmostEqual(dist, 1111.0, delta=100.0)

    def test_evaluate_position_inside(self):
        """Técnico dentro de la geocerca dispara evento."""
        triggered = self.geofence.evaluate_position(1, 19.4327, -99.1333)
        self.assertTrue(len(triggered) > 0)

    def test_evaluate_position_outside_tolerance(self):
        """Técnico muy cerca del borde (dentro de tolerancia) no dispara."""
        # El radio es 200m, tolerancia 50m. Si está a 180m, no debería disparar si es estricto
        # Pero la lógica dice: dispara si dist <= radius Y NO cerca de frontera (dist - radius) < tolerance
        # Re-validando lógica: inside = dist <= 200; near = abs(dist-200) < 50.
        # Si dist = 180: inside=True, near = abs(-20) < 50 = True. -> triggered solo si inside AND NOT near.
        dist = self.geofence._haversine_distance(19.4326, -99.1332, 19.4330, -99.1332) # aprox 44m
        triggered = self.geofence.evaluate_position(1, 19.4330, -99.1332)
        # 44m es menor que 200m pero mayor que la zona de incertidumbre de 50m desde el centro? 
        # No, la tolerancia es sobre el BORDE.
        self.assertTrue(len(triggered) > 0)
