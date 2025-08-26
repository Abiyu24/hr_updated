from odoo import models, fields, api

class HrApplicant(models.Model):
    _inherit = 'hr.applicant'

    def action_pass_applicant(self):
        """Move applicant to next stage or a designated 'Passed' stage"""
        for applicant in self:
            # Try to find the next stage in sequence
            next_stage = self.env['hr.recruitment.stage'].search([
                ('sequence', '>', applicant.stage_id.sequence),
                '|',
                ('job_ids', '=', False),
                ('job_ids', 'in', applicant.job_id.id if applicant.job_id else [])
            ], order='sequence asc', limit=1)

            # If no next stage found, look for a stage named 'Passed' or similar
            if not next_stage:
                next_stage = self.env['hr.recruitment.stage'].search([
                    ('name', 'ilike', 'passed'),
                    '|',
                    ('job_ids', '=', False),
                    ('job_ids', 'in', applicant.job_id.id if applicant.job_id else [])
                ], limit=1)

            if next_stage:
                applicant.stage_id = next_stage.id
                applicant.message_post(body=f"Applicant passed to {next_stage.name} stage")
            else:
                # If no suitable stage found, just post a message
                applicant.message_post(body="Applicant marked as passed")

    def action_fail_applicant(self):
        """Move applicant to a 'Failed' stage and archive"""
        for applicant in self:
            # Look for a stage named 'Failed', 'Rejected', or similar
            fail_stage = self.env['hr.recruitment.stage'].search([
                ('name', 'ilike', 'fail'),
                '|',
                ('name', 'ilike', 'reject'),
                '|',
                ('job_ids', '=', False),
                ('job_ids', 'in', applicant.job_id.id if applicant.job_id else [])
            ], limit=1)

            if fail_stage:
                applicant.stage_id = fail_stage.id
                applicant.active = False
                applicant.message_post(body=f"Applicant failed and moved to {fail_stage.name} stage")
            else:
                # If no fail stage found, just archive
                applicant.active = False
                applicant.message_post(body="Applicant failed and archived")