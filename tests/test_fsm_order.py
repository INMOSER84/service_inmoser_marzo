# -*- coding: utf-8 -*-
from odoo.tests import TransactionCase, tagged
from odoo.exceptions import UserError


@tagged('post_install', '-at_install')
class TestFsmOrder(TransactionCase):
    """Suite de pruebas funcionales para el motor de órdenes FSM."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env['res.partner'].create({'name': 'Cliente Test QA'})
        cls.tech_user = cls.env['res.users'].create({
            'name': 'Técnico QA',
            'login': 'tech_qa_fsm',
            'groups_id': [(4, cls.env.ref(
                'technical_service_management_ultimate.group_fsm_technician').id)],
        })
        cls.technician = cls.env['fsm.technician'].create({
            'name': 'Técnico QA',
            'user_id': cls.tech_user.id,
            'technician_code': 'TEC-QA-001',
        })
        cls.equipment = cls.env['fsm.equipment'].create({
            'name': 'Equipo QA',
            'partner_id': cls.partner.id,
            'serial_number': 'QA-SN-001',
        })

    def _create_order(self, **kwargs):
        vals = {
            'partner_id': self.partner.id,
            'equipment_id': self.equipment.id,
            'reported_fault': 'Falla de prueba QA',
        }
        vals.update(kwargs)
        return self.env['fsm.order'].create(vals)

    # ── Flujo completo ───────────────────────────────────────
    def test_full_flow_to_waiting_conformity(self):
        """Flujo maestro: draft → in_progress → waiting_conformity."""
        order = self._create_order()
        self.assertEqual(order.state, 'draft')

        order.action_confirm()
        self.assertEqual(order.state, 'pending_assignment')

        # Asignar técnico y fecha
        order.with_context(bypass_field_lock=True).write({
            'technician_id': self.technician.id,
            'scheduled_date': '2026-06-01 09:00:00',
        })
        order.action_assign()
        self.assertEqual(order.state, 'assigned')

        order.action_start_transit()
        self.assertEqual(order.state, 'in_transit')

        order.action_arrive()
        self.assertIsNotNone(order.arrival_date)
        self.assertEqual(order.state, 'arrived')

        order.action_start_diagnosis()
        self.assertEqual(order.state, 'diagnosing')

        order.with_context(bypass_field_lock=True).write({
            'diagnosis': 'Compresor dañado',
            'labor_cost': 500.0,
            'parts_cost': 800.0,
        })
        order.action_request_auth()
        self.assertEqual(order.state, 'waiting_auth')

        # Simular firma de autorización desde portal
        order.with_context(bypass_field_lock=True).action_portal_sign(
            signature='aGVsbG8=',  # base64 de 'hello'
            signer_name='Cliente QA',
            signer_ip='127.0.0.1',
        )
        self.assertEqual(order.state, 'authorized')

        order.action_start_work()
        self.assertEqual(order.state, 'in_progress')
        self.assertIsNotNone(order.start_date)

        order.action_complete_service()
        self.assertEqual(order.state, 'waiting_conformity')
        self.assertIsNotNone(order.completion_time)

    # ── Protección de cancelación ────────────────────────────
    def test_cancel_protection_invoiced(self):
        """Orden facturada no puede cancelarse."""
        order = self._create_order()
        order.with_context(bypass_field_lock=True).write({'state': 'invoiced'})
        with self.assertRaises(UserError):
            order.action_cancel('Prueba de bloqueo')

    def test_cancel_protection_paid(self):
        """Orden pagada no puede cancelarse."""
        order = self._create_order()
        order.with_context(bypass_field_lock=True).write({'state': 'paid'})
        with self.assertRaises(UserError):
            order.action_cancel('Prueba de bloqueo')

    # ── Inmutabilidad progresiva ──────────────────────────────
    def test_field_lock_partner_in_assigned(self):
        """partner_id no puede modificarse si la orden está asignada."""
        order = self._create_order()
        order.with_context(bypass_field_lock=True).write({
            'technician_id': self.technician.id,
            'scheduled_date': '2026-06-01 09:00:00',
            'state': 'assigned',
        })
        other_partner = self.env['res.partner'].create({'name': 'Otro Cliente'})
        with self.assertRaises(UserError):
            order.write({'partner_id': other_partner.id})

    def test_field_lock_costs_in_waiting_auth(self):
        """Costos bloqueados en waiting_auth."""
        order = self._create_order()
        order.with_context(bypass_field_lock=True).write({
            'state': 'waiting_auth',
            'labor_cost': 300.0,
        })
        with self.assertRaises(UserError):
            order.write({'labor_cost': 500.0})

    def test_bypass_field_lock_works(self):
        """El contexto bypass_field_lock permite modificar campos protegidos."""
        order = self._create_order()
        order.with_context(bypass_field_lock=True).write({'state': 'assigned'})
        other_partner = self.env['res.partner'].create({'name': 'Otro QA'})
        # No debe lanzar UserError
        order.with_context(bypass_field_lock=True).write({'partner_id': other_partner.id})
        self.assertEqual(order.partner_id, other_partner)

    # ── Visitas fallidas ──────────────────────────────────────
    def test_failed_visit_increments(self):
        """Visita fallida incrementa contador y regresa a pending_assignment."""
        order = self._create_order()
        order.with_context(bypass_field_lock=True).write({
            'technician_id': self.technician.id,
            'scheduled_date': '2026-06-01 09:00:00',
            'state': 'assigned',
        })
        order.action_failed_visit('Cliente no disponible')
        self.assertEqual(order.failed_visit_count, 1)
        self.assertEqual(order.state, 'pending_assignment')

    def test_three_failed_visits_trigger_admin_review(self):
        """Tres visitas fallidas activan revisión administrativa."""
        order = self._create_order()
        for i in range(3):
            order.with_context(bypass_field_lock=True).write({'state': 'assigned'})
            order.action_failed_visit(f'Fallo #{i+1}')
        self.assertEqual(order.failed_visit_count, 3)
        self.assertTrue(order.in_administrative_review)

    # ── Validaciones de asignación ────────────────────────────
    def test_assign_without_technician_raises(self):
        order = self._create_order()
        order.action_confirm()
        with self.assertRaises(UserError):
            order.action_assign()  # sin technician_id

    def test_assign_without_date_raises(self):
        order = self._create_order()
        order.action_confirm()
        order.with_context(bypass_field_lock=True).write({'technician_id': self.technician.id})
        with self.assertRaises(UserError):
            order.action_assign()  # sin scheduled_date

    # ── Selección de PDF por estado ───────────────────────────
    def test_print_order_selects_work_order_report(self):
        order = self._create_order()
        order.with_context(bypass_field_lock=True).write({'state': 'in_transit'})
        action = order.action_print_order()
        self.assertIn('work_order', action.get('report_name', ''))

    # ── Auditoría inmutable ───────────────────────────────────
    def test_audit_record_cannot_be_deleted(self):
        order = self._create_order()
        audit = self.env['fsm.order.audit'].sudo().log_attempt(
            order, 'success', {'ip': '127.0.0.1'})
        with self.assertRaises(UserError):
            audit.unlink()

    # ── Rechazo de autorización ───────────────────────────────
    def test_reject_auth_returns_to_diagnosing(self):
        order = self._create_order()
        order.with_context(bypass_field_lock=True).write({'state': 'waiting_auth'})
        order.action_reject_auth('No apruebo el costo')
        self.assertEqual(order.state, 'diagnosing')
