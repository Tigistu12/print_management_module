# noinspection PyStatementEffect
{
    'name': 'Print Management',
    'version': '19.0.1.0.0',
    'summary': 'Manage printing orders, pricing, sales, and production',
    'description': """
        Print Management System
        =======================
        Manage printing orders from creation to production.
        Calculate printing prices and create sales orders.
        Track production activities and generate reports.
        Manage user roles and access permissions.
    """,
    'category': 'Sales',
    'author': 'Tigistu Shewangzaw',
    'license': 'LGPL-3',

    'depends': [
        'base',
        'sale',
    ],

    'data': [
        'security/groups.xml',
        'data/print_sequence.xml',
        'security/ir.model.access.csv',
        'views/print_order_views.xml',
        'views/production_views.xml',
        'views/reporting_views.xml',
        'report/print_reports.xml',
        'views/menus.xml',
    ],

    'application': True,
    'installable': True,
    'auto_install': False,
}
