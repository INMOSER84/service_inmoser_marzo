/** @odoo-module **/

import { Component, useState, onWillStart, onMounted, onWillUnmount } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
import { registry } from "@web/core/registry";


class ServiceDashboard extends Component {
    static template = "technical_service_management_ultimate.ServiceDashboard";

    setup() {
        this.orm = useService("orm");
        this.notification = useService("notification");

        this.state = useState({
            kpis: {},
            technicians: [],
            recentOrders: [],
            loading: true,
        });

        this._pollInterval = null;

        onWillStart(async () => {
            await this._loadAll();
        });

        // setInterval en onMounted, nunca en setup()
        onMounted(() => {
            this._pollInterval = setInterval(() => this._loadAll(), 60_000);
        });

        // Limpieza obligatoria para evitar memory leaks
        onWillUnmount(() => {
            clearInterval(this._pollInterval);
        });
    }

    async _loadAll() {
        this.state.loading = true;
        await Promise.all([
            this._loadKpis(),
            this._loadTechnicianPositions(),
            this._loadRecentOrders(),
        ]);
        this.state.loading = false;
    }

    async _loadKpis() {
        // Una sola llamada readGroup agrupada por state
        const groups = await this.orm.readGroup(
            "fsm.order",
            [],
            ["state"],
            ["state"],
        );
        this.state.kpis = Object.fromEntries(
            groups.map(g => [g.state, g.state_count])
        );
    }

    async _loadTechnicianPositions() {
        this.state.technicians = await this.orm.searchRead(
            "fsm.technician",
            [["gps_active", "=", true]],
            ["name", "last_lat", "last_lng", "last_gps_update"],
        );
    }

    async _loadRecentOrders() {
        this.state.recentOrders = await this.orm.searchRead(
            "fsm.order",
            [],
            ["name", "partner_id", "state", "scheduled_date", "sla_breached"],
            { limit: 20, order: "create_date desc" },
        );
    }
}

registry.category("actions").add(
    "fsm_dashboard_tag",
    ServiceDashboard,
);
