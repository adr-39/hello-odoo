{
    'name': "auth_jwt",
    'summary': "Bearer JWT authentication",
    'author': "VYA",

    'category': 'Administration',
    'version': '0.1',

    'depends': ['base'],
    'auto_install': False,

    # always loaded
    'data': [
        # 'security/ir.model.access.csv',
        'views/views.xml',
        'views/templates.xml',
    ],
}

