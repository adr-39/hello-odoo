# -*- coding: utf-8 -*-
# from odoo import http


# class ProductPriceHistory(http.Controller):
#     @http.route('/product_price_history/product_price_history', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/product_price_history/product_price_history/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('product_price_history.listing', {
#             'root': '/product_price_history/product_price_history',
#             'objects': http.request.env['product_price_history.product_price_history'].search([]),
#         })

#     @http.route('/product_price_history/product_price_history/objects/<model("product_price_history.product_price_history"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('product_price_history.object', {
#             'object': obj
#         })

