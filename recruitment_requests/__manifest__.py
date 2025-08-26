{
    'name': 'Recruitment Request Management',

    'summary': 'Manage recruitment requests ',
    'description': 'This module allows you to manage recruitment requests within  company.',
    'author': 'Tamrat',
    'category': 'Human Resources',
    'depends': ['base', 'hr','hr_recruitment'],
    'data': [
        'views/request_recruitment.xml',
        'security/ir.model.access.csv',
        'data/data.xml',


    ],
    'installable': True,
    'auto_install': False,
    'application': True,
}
