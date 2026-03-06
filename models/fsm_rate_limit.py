from odoo import api, fields, models, _
from odoo.exceptions import UserError
import datetime

class FsmRateLimit(models.Model):
    _name = 'fsm.rate.limit'
    _description = 'Control de Rate Limit por IP'
    _order = 'create_date desc'

    ip_address = fields.Char(string='Dirección IP', required=True, index=True)
    attempt_count = fields.Integer(string='Intentos Fallidos', default=0)
    last_attempt = fields.Datetime(string='Último Intento', default=fields.Datetime.now)
    blocked_until = fields.Datetime(string='Bloqueado Hasta')
    
    def check_rate_limit(self, ip_address):
        """
        Verifica si la IP está bloqueada. 
        Retorna True si está permitido, False si está bloqueado.
        """
        limit = self.search([('ip_address', '=', ip_address)], limit=1)
        if not limit:
            return True
            
        now = fields.Datetime.now()
        if limit.blocked_until and limit.blocked_until > now:
            return False
            
        # Reset counter if last attempt was > 15 min ago
        if limit.last_attempt and (now - limit.last_attempt).total_seconds() > 900:
             limit.write({'attempt_count': 0, 'blocked_until': False})
             
        return True

    def log_failed_attempt(self, ip_address):
        """Registra un intento fallido y bloquea si es necesario."""
        limit = self.search([('ip_address', '=', ip_address)], limit=1)
        now = fields.Datetime.now()
        
        if not limit:
            limit = self.create({'ip_address': ip_address, 'attempt_count': 1, 'last_attempt': now})
        else:
            # Check reset window again just in case
            if (now - limit.last_attempt).total_seconds() > 900:
                new_count = 1
            else:
                new_count = limit.attempt_count + 1
            
            vals = {'attempt_count': new_count, 'last_attempt': now}
            
            if new_count >= 5:
                vals['blocked_until'] = now + datetime.timedelta(minutes=30)
            
            limit.write(vals)
