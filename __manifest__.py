{
    'name': 'Technical Service Management Ultimate',
    'version': '18.0.1.0.0',
    'category': 'Field Service',
    'summary': 'Gestión completa del ciclo de vida de órdenes de servicio técnico en campo',
    'description': """
        Módulo integral para empresas de servicio técnico.
        Incluye órdenes con 15 estados, portal de cliente con firma digital,
        geolocalización de técnicos, geocercas, API REST, 3 PDFs automáticos,
        QR de equipos, dashboard ejecutivo y auditoría forense completa.
    """,
    'author': 'Equipo de Desarrollo',
    'website': 'https://ejemplo.com',
    'license': 'LGPL-3',
    'depends': [
        'mail',
        'portal',
        'stock',
        'account',
        'website',
    ],
    'external_dependencies': {
        'python': ['qrcode', 'Pillow'],
    },
    'data': [
        # 1. Seguridad primero
        'security/fsm_groups.xml',
        'security/fsm_security.xml',
        'security/ir.model.access.csv',
        # 2. Datos iniciales
        'data/fsm_sequence_data.xml',
        'data/fsm_mail_templates.xml',
        'data/fsm_cron_data.xml',
        'data/fsm_equipment_demo.xml',
        # 3. Vistas backend
        'views/fsm_order_views.xml',
        'views/fsm_order_quick_create.xml',
        'views/fsm_order_pending_views.xml',
        'views/fsm_equipment_views.xml',
        'views/fsm_contract_views.xml',
        'views/fsm_team_views.xml',
        'views/fsm_technician_views.xml',
        'views/fsm_inventory_views.xml',
        'views/fsm_geofence_views.xml',
        'views/res_partner_views.xml',
        'views/res_users_views.xml',
        'views/portal_templates.xml',
        'views/portal_equipment.xml',
        'views/service_dashboard_views.xml',
        'views/website_custom_branding.xml',
        # 4. Wizards
        'wizard/fsm_order_wizard_views.xml',
        'wizard/fsm_reschedule_wizard_views.xml',
        'wizard/fsm_cancel_wizard_views.xml',
        'wizard/fsm_field_change_wizard_views.xml',
        # 5. Reportes
        'report/fsm_work_order_report.xml',
        'report/fsm_budget_report.xml',
        'report/fsm_closure_report.xml',
        'report/fsm_qr_report.xml',
    ],
    'assets': {
        'web.assets_backend': [
            # Librerías vendorizadas
            'technical_service_management_ultimate/static/lib/leaflet/leaflet.css',
            'technical_service_management_ultimate/static/lib/leaflet/leaflet.js',
            'technical_service_management_ultimate/static/lib/fullcalendar/fullcalendar.css',
            'technical_service_management_ultimate/static/lib/fullcalendar/fullcalendar.js',
            # OWL templates
            'technical_service_management_ultimate/static/src/xml/dashboard_templates.xml',
            # JS propio
            'technical_service_management_ultimate/static/src/js/dashboard.js',
            'technical_service_management_ultimate/static/src/js/geolocation.js',
            'technical_service_management_ultimate/static/src/js/qr_generator.js',
            'technical_service_management_ultimate/static/src/js/offline.js',
            # SCSS
            'technical_service_management_ultimate/static/src/scss/dashboard.scss',
            'technical_service_management_ultimate/static/src/scss/fsm_styles.scss',
        ],
        'web.assets_frontend': [
            'technical_service_management_ultimate/static/lib/qrcodejs/qrcode.min.js',
            'technical_service_management_ultimate/static/src/js/portal_signature.js',
            'technical_service_management_ultimate/static/src/scss/portal.scss',
        ],
    },
    'installable': True,
    'application': True,
    'auto_install': False,
}
