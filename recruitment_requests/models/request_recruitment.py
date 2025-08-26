from odoo import models, fields, api, _


class RecruitmentRequest(models.Model):
    _name = 'recruitment.request'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Store Request"
    _rec_name = 'order_reference'

    order_reference = fields.Char(string='Order Reference', required=True, copy=False, readonly=True,
                                  default=lambda self: _("New"))
    request_date = fields.Date(string='Request Date', default=fields.Date.today())
    request_department = fields.Many2one('hr.department', string='Request Department')
    department_head = fields.Many2one('hr.employee', string='Department Head')
    wanted_job_position = fields.Many2one('hr.job', string='Wanted Job Position')
    selection_type = fields.Selection([('replacement', 'Replacement'), ('new', 'Additional')], string='Type of Recruitment')
    reason = fields.Text(string='Reason')
    number_of_wanted_employees = fields.Integer(string='Number of Wanted Employees')
    work_experience = fields.Float(string='Minimum Work Experience (years)')
    expected_start_date = fields.Date(string='Expected Start Date')
    contract_type = fields.Selection([('full_time', 'Full Time'), ('part_time', 'Part Time'), ('contract', 'Contract')], string='Contract Type')
    age_requirements = fields.Selection([('18-25', '18-25'), ('26-35', '26-35'), ('36-45', '36-45'), ('46-55', '46-55'), ('55+', '55+')], string='Age Requirements')
    # experience_required = fields.Integer(string='Experience Required (in years)')
    skill_requirements = fields.Text(string='Skill Requirements')
    education_level = fields.Selection([
        ('high_school', 'High School'),
        ('bachelor', 'Bachelor'),
        ('master', 'Master'),
        ('phd', 'PhD'),
        ('other', 'Other')
    ], string='Education Level')
    experience_level = fields.Selection([
        ('entry', 'Entry Level'),
        ('junior', 'Junior Level'),
        ('mid', 'Mid Level'),
        ('senior', 'Senior Level'),
        ('executive', 'Executive Level')
    ], string='Experience Level')

    state = fields.Selection([
        ('draft', ' Draft'),
        ('tobe_approve', 'Department Approve'),
        ('approve', ' HR approve'),
        ('done', ' CEO approved'),
        ('recuirtmented','Recruitment Done'),
        ('reject', 'Reject ')], default='draft', string="Status", required=True)


    def action_tobe_approve(self):
        for rec in self:
            rec.state = 'tobe_approve'

    def action_approve(self):
        for rec in self:
            rec.state = 'approve'

    def action_reject(self):
        for rec in self:
            rec.state = 'reject'

    def action_done(self):
        for rec in self:
            rec.state = 'done'

    def action_draft(self):
        for rec in self:
            rec.state = 'draft'
    def action_recruitment_done(self):
        for rec in self:
            rec.state = 'recuirtmented'

    @api.model
    def create(self, vals):
        # if not vals.get('note'):
        # vals['note'] = 'Store Request'
        if vals.get('order_reference', _('New')) == _('New'):
            vals['order_reference'] = self.env['ir.sequence'].next_by_code('recruitment.request') or _('New')
        res = super(RecruitmentRequest, self).create(vals)
        return res
