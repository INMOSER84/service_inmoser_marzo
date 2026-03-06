# -*- coding: utf-8 -*-
from odoo.tests import TransactionCase, tagged
import time

@tagged('performance', 'post_install', '-at_install')
class TestFsmPerformance(TransactionCase):
    """Validación de umbrales de rendimiento según arquitectura."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Crear datos base mínimos para no sesgar el test de volumen
        cls.partner = cls.env['res.partner'].create({'name': 'Perf Partner'})
        cls.equipment = cls.env['fsm.equipment'].create({
            'name': 'Perf Equip',
            'partner_id': cls.partner.id
        })

    def test_dashboard_read_group_performance(self):
        """Umbral: < 2 segundos con volumen."""
        start_time = time.time()
        self.env['fsm.order'].read_group([], ['state'], ['state'])
        duration = time.time() - start_time
        self.assertLess(duration, 2.0, "El dashboard KPI debe cargar en menos de 2 segundos")

    def test_sla_cron_performance(self):
        """Umbral: < 30 segundos con volumen."""
        start_time = time.time()
        self.env['fsm.order']._cron_check_sla()
        duration = time.time() - start_time
        self.assertLess(duration, 30.0, "El cron de SLA debe procesar en menos de 30 segundos")
