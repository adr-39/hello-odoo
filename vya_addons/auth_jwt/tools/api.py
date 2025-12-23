import hashlib
import json
import logging
import time

import jwt
from odoo import fields, http
from odoo.http import request

from . import settings


logger = logging.Logger(__name__)


def generate_token_pair(user_id: str):
    """Generate the access token and refresh token using `User` data and defined envars."""
    now = time.time()
    access_token = jwt.encode(
        {'sub': user_id,
         'exp': now + settings.auth_jwt_settings.jwt_access_ttl,
         },
        algorithm=settings.auth_jwt_settings.jwt_algorithm,
        key=settings.auth_jwt_settings.jwt_secret,
    )

    refresh_token = jwt.encode(
        {'sub': user_id,
         'type': 'refresh',
         'exp': now + settings.auth_jwt_settings.jwt_refresh_ttl,
         },
        algorithm=settings.auth_jwt_settings.jwt_algorithm,
        key=settings.auth_jwt_settings.jwt_secret,
    )

    return access_token, refresh_token

def rotate_token_pair(user_id: str, refresh_exp: int):
    """Generate the access token and refresh token using `User` data and defined envars."""
    access_token = jwt.encode(
        {'sub': user_id,
         'exp': time.time() + settings.auth_jwt_settings.jwt_access_ttl,
         },
        algorithm=settings.auth_jwt_settings.jwt_algorithm,
        key=settings.auth_jwt_settings.jwt_secret,
    )

    refresh_token = jwt.encode(
        {'sub': user_id,
         'type': 'refresh',
         'exp': refresh_exp,
         },
        algorithm=settings.auth_jwt_settings.jwt_algorithm,
        key=settings.auth_jwt_settings.jwt_secret,
    )

    return access_token, refresh_token

def route(path, **route_kwargs):
    auth_type = route_kwargs.get('auth')
    route_kwargs['auth'] = 'none'

    def decorator(func):
        @http.route(path, **route_kwargs)
        def wrapper(*args, **kwargs):
            if auth_type == 'jwt':
                auth_header = http.request.httprequest.headers.get('Authorization')
                if not auth_header or not auth_header.startswith('Bearer '):
                    return http.Response('{"error": "unauthorized"}', status=401, content_type='application/json')

                token = auth_header.split(' ')[1]
                try: 
                    payload = jwt.decode(token,
                                        settings.auth_jwt_settings.jwt_secret,
                                        algorithms=[settings.auth_jwt_settings.jwt_algorithm])
                    if payload.get('type') == 'refresh':
                        raise jwt.InvalidTokenError()

                    user_id = payload.get('sub')
                    user = http.request.env['res.users'].sudo().browse(int(user_id))
                    if not user.exists() or not user.active:
                        return http.Response('{"error": "user not found"}', status=401, content_type='application/json')

                    http.request.update_env(user=user.id)

                    http.request.env = http.request.env(context={
                        **http.request.env.context,
                        'jwt_sub': payload.get('sub'),
                    })
                except jwt.ExpiredSignatureError:
                    return http.Response('{"error": "token expired"}', status=401, content_type='application/json')
                except jwt.InvalidTokenError:
                    return http.Response('{"error": "invalid token"}', status=401, content_type='application/json')

            return func(*args, **kwargs)

        return wrapper

    return decorator


def response(data: dict, status: int=200):
    return http.Response(
        json.dumps(data),
        status,
        content_type='application/json',
    )

def get_valid_otp(email, otp):
    """Fetches OTP record that matches email and OTP code.

    Returns the record if valid, else None.
    """
    if not email or not otp:
        return None

    otp_hash = hashlib.sha256(otp.encode()).hexdigest()
    logger.info(f"otp: {otp_hash}")
    print(f"get_valid_otp: otp_hash: {otp_hash}")
    record = (
        request.env['auth.signup.otp']
        .sudo()
        .search([
            ('email', '=', email),
            ('otp_hash', '=', otp_hash),
            ('verified', '=', False),
            ('expires_at', '>', fields.Datetime.now())
        ], limit=1)
    )

    return record

def send_otp_email(email, otp):
    """Sends OTP email using Odoo mail template."""
    if not email or not otp:
        return False

    template = request.env.ref('your_module.email_template_signup_otp', raise_if_not_found=False)
    if not template:
        request.env['mail.mail'].sudo().create({
            'subject': 'Your Verification Code',
            'email_from': 'noreply@example.com',
            'email_to': email,
            'body_html': f'<p>Your verification code is: <strong>{otp}</strong></p>'
                         f'<p>It expires in 10 minutes.</p>',
        }).send()
        return True

    template.sudo().with_context(otp=otp).send_mail(email, force_send=True)
    return True
