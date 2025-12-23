# -*- coding: utf-8 -*-
{
    'name': "product_price_history",

    'summary': "Product price history",

    'description': """
Product price history
    """,

    'author': "VYA",

    'category': 'Sales',
    'version': '0.1',
    'license': 'AGPL-3',
    'depends': ['base', 'product', 'sale'],

    'data': [
        'security/ir.model.access.csv',
        'views/product_price_history_view.xml',
        'views/product_price_history_menu.xml',
    ],
    'demo': [
        'demo/demo.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}

