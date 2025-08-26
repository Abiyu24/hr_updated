from odoo import models, fields, api

class Performance(models.Model):
    _name = 'employee.performance.master'
    _description = 'performance lines master'

    appraisal_id = fields.Many2one('employee.appraisal', string="Template")

    employee_id = fields.Many2one('hr.employee', related="appraisal_id.employee_id")
    name = fields.Char(string="Reference", required=True)
    position_id = fields.Many2one('hr.job', related='appraisal_id.position_id')
    work_location_id = fields.Many2one('hr.work.location', related='appraisal_id.work_location_id')
    manager_id = fields.Many2one('hr.employee', related='appraisal_id.manager_id')
    #
    meeting_date = fields.Date(string="Meeting Date", related="appraisal_id.meeting_date")

    # template_id = fields.Many2one('employee.appraisal', string="Reference")

    over_all_score = fields.Selection([
        ('excellent', 'Excellent/5'),
        ('good', 'Good/4'),
        ('satisfactory', 'Satisfactory/3'),
        ('moderate', 'Moderate/2'),
        ('insufficient', 'Insufficient/1')
        ], string="Over all score")

    appraisal_line_ids = fields.One2many('performance.lines', 'master_id',)
    # appraisal_line_id = fields.Many2many('performance.lines', )

    manager_comment = fields.Text(string="Manager Comment")
    employee_comment = fields.Text(string="Employee Comment")

    state = fields.Selection([
        ('draft','Draft'),
        ('submit', 'Submitted'),
        ('approve', 'Approved'),
        ('confirm', 'Confirmed'),
    ], default='draft')

    def action_submit(self):
        self.state = "submit"

    def action_approve(self):
        self.state = "approve"

    def action_confirm(self):
        self.state = "confirm"










