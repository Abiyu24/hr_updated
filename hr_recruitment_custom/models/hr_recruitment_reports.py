from odoo import models, fields, api
from datetime import datetime, timedelta


class RecruitmentReportsWizard(models.TransientModel):
    _name = 'recruitment.reports.wizard'
    _description = 'Recruitment Reports Wizard'

    date_from = fields.Date(string='From Date', default=fields.Date.context_today)
    date_to = fields.Date(string='To Date', default=fields.Date.context_today)
    job_id = fields.Many2one('hr.job', string='Job Position')
    stage_id = fields.Many2one('hr.recruitment.stage', string='Stage')
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    report_type = fields.Selection([
        ('job_stage', 'By Job Position and Stage'),
        ('time_stage', 'By Time and Stage'),
        ('job_time', 'By Job Position and Time')
    ], string='Report Type', default='job_stage')

    def action_generate_report(self):
        """Generate the recruitment report based on selected criteria"""
        self.ensure_one()

        # Build domain based on wizard selections
        domain = []
        if self.date_from:
            domain.append(('create_date', '>=', self.date_from))
        if self.date_to:
            # Convert date_to to end of day
            date_to_datetime = fields.Datetime.to_datetime(self.date_to) + timedelta(hours=23, minutes=59, seconds=59)
            domain.append(('create_date', '<=', date_to_datetime))
        if self.job_id:
            domain.append(('job_id', '=', self.job_id.id))
        if self.stage_id:
            domain.append(('stage_id', '=', self.stage_id.id))
        if self.company_id:
            domain.append(('company_id', '=', self.company_id.id))

        # Determine group by based on report type
        group_by = []
        if self.report_type == 'job_stage':
            group_by = ['job_id', 'stage_id']
        elif self.report_type == 'time_stage':
            group_by = ['create_date:month', 'stage_id']
        elif self.report_type == 'job_time':
            group_by = ['job_id', 'create_date:month']

        # Return action to show the report
        return {
            'type': 'ir.actions.act_window',
            'name': 'Recruitment Report - %s' % (self.job_id.name if self.job_id else 'All Jobs'),
            'res_model': 'hr.applicant',
            'view_mode': 'pivot,graph,tree',
            'domain': domain,
            'context': {
                'group_by': group_by,
                'search_default_filter_creation_month': 1,
            }
        }

    def action_view_applications(self):
        """View applications based on the selected criteria"""
        self.ensure_one()

        domain = []
        if self.date_from:
            domain.append(('create_date', '>=', self.date_from))
        if self.date_to:
            # Convert date_to to end of day
            date_to_datetime = fields.Datetime.to_datetime(self.date_to) + timedelta(hours=23, minutes=59, seconds=59)
            domain.append(('create_date', '<=', date_to_datetime))
        if self.job_id:
            domain.append(('job_id', '=', self.job_id.id))
        if self.stage_id:
            domain.append(('stage_id', '=', self.stage_id.id))
        if self.company_id:
            domain.append(('company_id', '=', self.company_id.id))

        return {
            'type': 'ir.actions.act_window',
            'name': 'Applications - %s' % (self.job_id.name if self.job_id else 'All Jobs'),
            'res_model': 'hr.applicant',
            'view_mode': 'tree,form',
            'domain': domain,
            'context': {'group_by': 'stage_id'}
        }