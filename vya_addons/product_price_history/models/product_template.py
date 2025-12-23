from odoo import fields, models
from odoo.exceptions import UserError


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    def write(self, vals):
        for product in self:
            old_price = product.list_price
            res = super(ProductTemplate, product).write(vals)
            if 'list_price' in vals:
                self.env['product.price.history'].create({
                    'product_tmpl_id': product.id,
                    'old_price': old_price,
                    'new_price': vals['list_price'],
                    'changed_by': self.env.user.id,
                })
        return True
