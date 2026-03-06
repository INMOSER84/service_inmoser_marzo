/** @odoo-module **/

import { registry } from "@web/core/registry";

export const portalSignature = {
    selector: '.o_portal_signature_form',
    start() {
        const canvas = this.el.querySelector('#signature');
        if (!canvas) return;
        
        const ctx = canvas.getContext('2d');
        const input = this.el.querySelector('#signature-data');
        let drawing = false;
        let lastX, lastY;

        const startDrawing = (e) => {
            drawing = true;
            [lastX, lastY] = [e.offsetX || e.touches[0].clientX - canvas.offsetLeft, e.offsetY || e.touches[0].clientY - canvas.offsetTop];
        };

        const draw = (e) => {
            if (!drawing) return;
            ctx.beginPath();
            ctx.moveTo(lastX, lastY);
            const x = e.offsetX || e.touches[0].clientX - canvas.offsetLeft;
            const y = e.offsetY || e.touches[0].clientY - canvas.offsetTop;
            ctx.lineTo(x, y);
            ctx.stroke();
            [lastX, lastY] = [x, y];
        };

        const stopDrawing = () => {
            drawing = false;
            input.value = canvas.toDataURL().split(',')[1]; // Solo base64
        };

        canvas.addEventListener('mousedown', startDrawing);
        canvas.addEventListener('mousemove', draw);
        canvas.addEventListener('mouseup', stopDrawing);
        canvas.addEventListener('touchstart', startDrawing);
        canvas.addEventListener('touchmove', draw);
        canvas.addEventListener('touchend', stopDrawing);
        
        this.el.querySelector('.clear-signature')?.addEventListener('click', () => {
            ctx.clearRect(0, 0, canvas.width, canvas.height);
            input.value = "";
        });
    }
};

// Se suele registrar como public widget en frontend
// registry.category("public_widgets").add("portal_signature", portalSignature);
