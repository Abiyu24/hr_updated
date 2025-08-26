from odoo import models, fields, api


class EmployeeAppraisal(models.Model):
    _name = 'employee.appraisal'

    employee_id = fields.Many2one('hr.employee', string="Employee")
    name = fields.Char(string="Reference")
    position_id = fields.Many2one('hr.job',related='employee_id.job_id')
    work_location_id = fields.Many2one('hr.work.location', related='employee_id.work_location_id')
    manager_id = fields.Many2one('hr.employee', related='employee_id.parent_id')

    meeting_date = fields.Date(string="Meeting Date")








