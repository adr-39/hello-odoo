import logging
import json
import random
import uuid
from datetime import timedelta
from hashlib import sha256

import jwt
from odoo import fields, http
from odoo.http import request
from pydantic import BaseModel, Field

from ..tools import api, settings

AUTH_API_PREFIX = '/v1/api/auth'

logger = logging.Logger(__name__)


# TODO use them
# Validation ##################################################################
class RegisterUser(BaseModel):
    login: str = Field(..., min_length=1, description='Login username')
    password: str = Field(..., min_length=1, description='Login password')

class RotateRefreshToken(BaseModel):
    refresh_token: str = Field(...)
    

# Controllers #################################################################
class Auth(http.Controller):
    """Bearer JWT authorization controller."""

    @api.route(f'{AUTH_API_PREFIX}/register', type='http', auth='none', methods=['POST'], csrf=False)
    def register(self): 
        try:
            raw = request.httprequest.data
            data = json.loads(raw.decode('utf-8'))
            login = data.get('login')

            if not login:
                return api.response(
                    {'error': 'login is required', 'status': 'error'},
                    status=400,
                )

            existing_user = request.env['res.users'].sudo().search([('login', '=', login)], limit=1)
            if existing_user:
                return api.response(
                    {'error': 'login user already exists', 'status': 'error'},
                    status=400,
                )

            otp = str(random.randint(100_000, 999_999))
            print(f"register: otp: {otp}")
            logger.info(f"register: otp: {otp}")

            otp_hash = sha256(otp.encode()).hexdigest()
            print(f"register: otp_hash: {otp_hash}")
            logger.info(f"register: otp_hash: {otp_hash}")
            request.env['auth.signup.otp'].sudo().create({
                'email': login,
                'otp_hash': otp_hash,
                'expires_at': fields.Datetime.now() + timedelta(minutes=10),
            })

            api.send_otp_email(login, otp)
            
            return api.response({
                'status': 'success',
                'message': 'OTP sent',
            }, status=200)

        except json.JSONDecodeError: 
            return api.response(
                {'status': 'error', 'error': 'invalid JSON payload'},
                status=400,
            )
        except Exception as e:
            return api.response(
                {'status': 'error', 'error': str(e)},
                status=500,
            )

    @api.route(f'{AUTH_API_PREFIX}/login', type='http', auth='none', methods=['POST'], csrf=False)
    def login(self):
        try:
            data = request.get_json_data()
            login = data.get('login')
            password = data.get('password')

            if not login or not password:
                return api.response(
                    {'status': 'error', 'message': 'missing login or password'},
                    status=401,
                )

            db = request.env.cr.dbname
            uid = request.session.authenticate(db, login, password)
            if not uid:
                return api.response(
                    {'status': 'error', 'message': 'authentication failed'},
                    status=401,
                )

            access_token, refresh_token = api.generate_token_pair(str(uid))
            return api.response({
                'status': 'success',
                'data': {
                    'access_token': access_token,
                    'refresh_token': refresh_token,
                },
            }, status=200)

        except Exception:
            return api.response(
                {'status': 'error', 'message': 'authentication failed'},
                status=401,
            )         

    @api.route(f'{AUTH_API_PREFIX}/logout')
    def logout(self): ...

    @api.route(f'{AUTH_API_PREFIX}/verify-otp', type='http', auth='none', csrf=False)
    def verify_otp(self):
        data = request.get_json_data()
        email = data.get('login')
        otp = data.get('otp')

        if not email or not otp: 
            return api.response(
                {'error': 'login and otp are required', 'status': 'error'},
                status=400,
            )

        logger.info(f"verify-otp: otp: {otp}")
        print(f"verify-otp: otp: {otp}")
        record = api.get_valid_otp(email, otp)
        if not record:
            return api.response(
                {'error': 'Invalid or expired OTP', 'status': 'error'},
                status=401,
            )

        record.verified = True
        record.verification_token = str(uuid.uuid4())

        return api.response({
            'status': 'success',
            'data': {
                'verification_token': record.verification_token,
            },
        }, status=200)

    @api.route(f'{AUTH_API_PREFIX}/set-password', type='http', auth='none', csrf=False)
    def set_password(self):
        data = request.get_json_data()
        token = data.get('token')
        name = data.get('name')
        password = data.get('password')

        record = request.env['auth.signup.otp'].sudo().search([
            ('verification_token', '=', token),
            ('verified', '=', True),
            ('expires_at', '>', fields.Datetime.now()),
        ], limit=1)

        if not record:
            return api.response({'error': 'Invalid or expired token'},
                                status=201)

        sudo_env = request.env(user=request.env.ref('base.user_admin').id) 
        company = sudo_env['res.company'].search([], limit=1)
        portal_group = sudo_env.ref('base.group_portal')

        user = sudo_env['res.users'].create({
            'login': record.email,
            'email': record.email,
            'password': password,
            'name': name,
            'active': True,
            'company_id': company.id,
            'company_ids': [(4, company.id)], # Use (4, id) to add to list
            'groups_id': [(6, 0, [portal_group.id])],
        })

        record.unlink()  

        return api.response({'status': 'success', 'uid': user.id},
                            status=201)

    @api.route(f'{AUTH_API_PREFIX}/refresh', type='http', auth='none', methods=['POST'], csrf=False)
    def refresh_token(self): 
        raw = request.httprequest.data
        data = json.loads(raw.decode('utf-8'))
        refresh_token = data.get('refresh_token')

        payload = jwt.decode(refresh_token,
                             settings.auth_jwt_settings.jwt_secret,
                             algorithms=[settings.auth_jwt_settings.jwt_algorithm])

        if payload.get('type') != 'refresh':
            return api.response({'status': 'error', 'message': 'invalid token type'}, status=401)

        sub, exp = payload.get('sub'), payload.get('exp')
        if not sub or not exp:
            return api.response({'status': 'error', 'message': 'invalid token'}, status=401)

        access_token, refresh_token = api.rotate_token_pair(sub, exp)
        return api.response({
            'data': {    
                'access_token': access_token,
                'refresh_token': refresh_token,
            },
            'status': 'success',
        }, status=200)
        
    @api.route(f'{AUTH_API_PREFIX}/whoami', type='http', auth='jwt', methods=['GET'], csrf=False)
    def protected(self):
        return api.response({
            'data': {   
                'user_id': request.env.user.id,
            },
            'status': 'success',
        }, status=200)

