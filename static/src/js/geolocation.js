/** @odoo-module **/

import { registry } from "@web/core/registry";

function openNavigation({ lat, lng }) {
    const ua = navigator.userAgent;
    const isIOS = /iPad|iPhone|iPod/.test(ua);
    const isAndroid = /Android/.test(ua);

    const wazeUrl = `waze://?ll=${lat},${lng}&navigate=yes`;
    const gmapsUrl = `https://maps.google.com/maps?daddr=${lat},${lng}&dirflg=d`;
    const appleMaps = `maps://maps.apple.com/?daddr=${lat},${lng}&dirflg=d`;

    if (isIOS) {
        window.open(appleMaps);
    } else if (isAndroid) {
        window.open(wazeUrl);
        setTimeout(() => window.open(gmapsUrl), 1500); // fallback si Waze no está instalado
    } else {
        window.open(gmapsUrl); // desktop
    }
}

// Acción cliente registrada para ir.actions.client tag='fsm_open_navigation'
registry.category("actions").add("fsm_open_navigation", ({ action }) => {
    const { lat, lng } = action.params;
    openNavigation({ lat, lng });
});
