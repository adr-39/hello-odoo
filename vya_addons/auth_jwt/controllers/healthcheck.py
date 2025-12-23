from odoo import http

from ..tools import api


class Healthcheck(http.Controller):
    """Api healthcheck controller."""

    @http.route('/v1/api/healthcheck', type='http', csrf=False, methods=['GET'], auth='none')
    def healthcheck(self):
        return api.response(
            {"status": "success"},
            status=200, 
        )

    @http.route('/v1/api/healthcheck/<int:rand_int>', type='http', csrf=False, methods=['GET'], auth='none')
    def process_rand_int(self, rand_int: int):
        return api.response(
            {"status": "success", "rand_int": rand_int},
            status=200, 
        )

