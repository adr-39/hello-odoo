from odoo import models, fields


class ProductPriceHistory(models.Model):
    _name = 'product.price.history'
    _description = 'Product Price History'
    _order = 'change_date desc'
 
    product_tmpl_id = fields.Many2one(
        'product.template',
        required=True,
        ondelete='cascade',
        readonly=True,
    )
    old_price = fields.Float(required=True, readonly=True)
    new_price = fields.Float(required=True, readonly=True)
    changed_by = fields.Many2one('res.users', required=True, readonly=True)
    change_date = fields.Datetime(default=fields.Datetime.now, readonly=True)

