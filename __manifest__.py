# noinspection PyStatementEffect
{
    'name': 'Print Management',
    'version': '19.0.1.0.0',
    'summary': 'Manage printing orders, pricing, sales, and production',

    'description': """
        Print Management System

        Features:
        - Printing order management
        - Printing pricing configuration
        - Automatic printing cost calculation
        - Customer and product management
        - Sales quotation integration
        - Payment tracking
        - Design attachment and approval
        - Production assignment and tracking
        - Order handover and delivery
        - Printing reports
    """,

    'category': 'Sales',
    'author': 'Tigistu Shewangzaw',
    'license': 'LGPL-3',

    'depends': [
        'base',
        'sale',
        'mail',
    ],

    'data': [
        'security/groups.xml',
        'data/print_sequence.xml',
        'security/ir.model.access.csv',
        'views/print_pricing_views.xml',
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