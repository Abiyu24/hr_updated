{
    'name': 'Custom HR Recruitment',
    'version': '1.0',
    'summary': 'Adds Pass/Fail buttons to recruitment process',
    'category': 'Human Resources',
    'author': 'Your Name',
    'website': 'https://www.yourwebsite.com',
    'depends': ['hr_recruitment'],
    'data': [
        'security/ir.model.access.csv',
        'views/hr_recruitment_reports_views.xml',
        'views/hr_applicant_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
