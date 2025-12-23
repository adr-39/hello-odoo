from odoo import models, fields


class SignupOTP(models.Model):
    _name = 'auth.signup.otp'
    _description = 'Signup OTP Verification'

    email = fields.Char(required=True, index=True, readonly=True)
    otp_hash = fields.Char(required=True, readonly=True)
    verified = fields.Boolean(default=False)
    verification_token = fields.Char()
    expires_at = fields.Datetime(required=True)
