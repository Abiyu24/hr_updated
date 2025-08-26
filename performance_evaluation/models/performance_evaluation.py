import datetime
import logging
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError

_logger = logging.getLogger(__name__)

RATING_VALUATION = {
    '0': 'unsatisfactory',
    '1': 'unsatisfactory',
    '2': 'needs_improvements',
    '3': 'meet_expectation',
    '4': 'exceed_expectation',
    '5': 'outstanding'
}

class PerformancePeriod(models.Model):
    _name = "performance.period"
    _description = 'Performance Period'

    name = fields.Char(required=True)

class PerformanceEvaluationProgramConfig(models.Model):
    _name = 'performance.evaluation.program.config'
    _description = 'Performance Evaluation Program Configuration'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = "name desc"

    name = fields.Char(string="Reference", copy=False)
    personal_section = fields.Boolean()
    workplace_section = fields.Boolean()
    other_section = fields.Boolean()
    performance_evaluator = fields.Selection([
        ('csuite', 'C-Suite'),
        ('manager', 'Manager'),
        ('colleague', 'Colleague'),
        ('own', 'Own')
    ])
    email_notify_user_ids = fields.Many2many("res.users", string='Notify Users if New Evaluation Submitted and Confirmed')
    hr_email_notify = fields.Boolean("Send Email if HR APPROVE or REJECT Evaluation")
    company_id = fields.Many2one("res.company", index=True, default=lambda self: self.env.company)
    personal_line_ids = fields.One2many("personal.line", "config_id", string="Major Duties and Responsibilities",
                                        copy=True, auto_join=True, tracking=1)
    workplace_line_ids = fields.One2many("workplace.line", "config_id", string="General Job and Organization Knowledge",
                                        copy=True, auto_join=True, tracking=1)
    other_line_ids = fields.One2many("other.line", "config_id", string="Other Competencies",
                                    copy=True, auto_join=True, tracking=1)

class PersonalLine(models.Model):
    _name = "personal.line"
    _description = 'Personal Line'

    config_id = fields.Many2one("performance.evaluation.program.config", ondelete='cascade', index=True, copy=False)
    name = fields.Char(string="Description", copy=False)
    remark = fields.Char(string="Remark", copy=False)

class WorkplaceLine(models.Model):
    _name = "workplace.line"
    _description = 'Workplace Line'

    config_id = fields.Many2one("performance.evaluation.program.config", ondelete='cascade', index=True, copy=False)
    name = fields.Char(string="Description", copy=False)
    remark = fields.Char(string="Remark", copy=False)

class OtherLine(models.Model):
    _name = "other.line"
    _description = 'Other Line'

    config_id = fields.Many2one("performance.evaluation.program.config", ondelete='cascade', index=True, copy=False)
    name = fields.Char(string="Description", copy=False)
    remark = fields.Char(string="Remark", copy=False)

class PerformanceEvaluationProgram(models.Model):
    _name = 'performance.evaluation.program'
    _description = 'Performance Evaluation Program'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = "name desc"

    @api.constrains('employee_id', 'template_id')
    def _check_required_fields(self):
        for rec in self:
            if not rec.employee_id:
                raise ValidationError("Employee is required!")
            if not rec.template_id:
                raise ValidationError("Template is required!")

    @api.onchange('rating')
    def _onchange_rating(self):
        for rec in self:
            try:
                if rec.program_id and rec.program_id.template_id:
                    evaluator_type = rec.program_id.template_id.performance_evaluator
                    if evaluator_type != 'own':
                        evaluator_user = rec.program_id.evaluator_employee_id.user_id
                        current_user = rec.env.user
                        is_admin = rec.env.user.has_group('performance_evaluation.group_performance_evaluation_admin')
                        if not (evaluator_user and evaluator_user.id == current_user.id or is_admin):
                            raise ValidationError("You are not authorized to Submit Current Evaluation!")
            except AttributeError:
                _logger.error("Error in _onchange_rating: Invalid program_id or template_id")
                pass

            if rec.rating:
                rec.rating_value = RATING_VALUATION.get(rec.rating, False)
                rec.rating_star = rec.rating
            else:
                rec.rating_value = False
                rec.rating_star = False

    @api.onchange('template_id')
    def _onchange_template_id(self):
        for rec in self:
            if not rec.template_id or not rec.employee_id:
                _logger.info("Skipping _onchange_template_id: template_id=%s, employee_id=%s",
                             rec.template_id, rec.employee_id)
                rec.personal_ev_line_ids = [(5, 0, 0)]
                rec.workplace_ev_line_ids = [(5, 0, 0)]
                rec.other_ev_line_ids = [(5, 0, 0)]
                rec.evaluator_employee_id = False
                rec.evaluator_relationship = False
                continue

            rec.personal_ev_line_ids = [(5, 0, 0)]
            rec.workplace_ev_line_ids = [(5, 0, 0)]
            rec.other_ev_line_ids = [(5, 0, 0)]

            personal_lines = [(0, 0, {'name': pl.name}) for pl in rec.template_id.personal_line_ids]
            rec.personal_ev_line_ids = personal_lines

            workplace_lines = [(0, 0, {'name': wl.name}) for wl in rec.template_id.workplace_line_ids]
            rec.workplace_ev_line_ids = workplace_lines

            other_lines = [(0, 0, {'name': ol.name}) for ol in rec.template_id.other_line_ids]
            rec.other_ev_line_ids = other_lines

            rec.evaluator_relationship = rec.template_id.performance_evaluator
            if rec.template_id.performance_evaluator == 'manager' and rec.employee_id.parent_id:
                rec.evaluator_employee_id = rec.employee_id.parent_id
            elif rec.template_id.performance_evaluator == 'own':
                rec.evaluator_employee_id = rec.employee_id
            else:
                rec.evaluator_employee_id = False

    @api.onchange('evaluator_employee_id')
    def _compute_evaluator_emp_info(self):
        for rec in self:
            rec.evaluator_department_id = rec.evaluator_employee_id.department_id if rec.evaluator_employee_id else False
            rec.evaluator_job_id = rec.evaluator_employee_id.job_id if rec.evaluator_employee_id else False
            if rec.evaluator_employee_id and rec.evaluator_department_id:
                rec.evaluator_department_relationship = 'intra' if rec.evaluator_department_id.id == rec.department_id.id else 'inter'
            else:
                rec.evaluator_department_relationship = False

    @api.depends('employee_id')
    def _compute_emp_info(self):
        for rec in self:
            rec.department_id = rec.employee_id.department_id if rec.employee_id else False
            rec.job_id = rec.employee_id.job_id if rec.employee_id else False
            rec.manager_id = rec.employee_id.parent_id if rec.employee_id else False
            rec.birthday = rec.employee_id.birthday if rec.employee_id else False
            rec.country_id = rec.employee_id.country_id if rec.employee_id else False
            rec.image_1920 = rec.employee_id.image_1920 if rec.employee_id else False
            rec.visa_expire = rec.employee_id.visa_expire if rec.employee_id else False

    @api.depends('overall_personal_score', 'overall_workplace_score', 'overall_other_score')
    def _compute_overall(self):
        for rec in self:
            overall_score = 0.00
            len_av = 0
            if rec.template_id.personal_section:
                len_av += 1
                overall_score += rec.overall_personal_score
            if rec.template_id.workplace_section:
                len_av += 1
                overall_score += rec.overall_workplace_score
            if rec.template_id.other_section:
                len_av += 1
                overall_score += rec.overall_other_score

            rec.overall_score = float(format(overall_score / (len_av or 1), '.2f'))
            if 0 <= rec.overall_score <= 5:
                rec.overall_rating = str(round(rec.overall_score))
                rec.overall_rating_value = RATING_VALUATION.get(rec.overall_rating, False)
                rec.overall_rating_star = rec.overall_rating
            else:
                rec.overall_rating = False
                rec.overall_rating_value = False
                rec.overall_rating_star = False

    @api.depends('personal_ev_line_ids.rating')
    def _compute_personal_ev(self):
        for rec in self:
            len_ev = len(rec.personal_ev_line_ids) or 1
            t_rating = sum(int(line.rating or 0) for line in rec.personal_ev_line_ids)
            rec.overall_personal_score = float(format(t_rating / len_ev, '.2f'))

    @api.depends('workplace_ev_line_ids.rating')
    def _compute_workplace_ev(self):
        for rec in self:
            len_ev = len(rec.workplace_ev_line_ids) or 1
            t_rating = sum(int(line.rating or 0) for line in rec.workplace_ev_line_ids)
            rec.overall_workplace_score = float(format(t_rating / len_ev, '.2f'))

    @api.depends('other_ev_line_ids.rating')
    def _compute_other_ev(self):
        for rec in self:
            len_ev = len(rec.other_ev_line_ids) or 1
            t_rating = sum(int(line.rating or 0) for line in rec.other_ev_line_ids)
            rec.overall_other_score = float(format(t_rating / len_ev, '.2f'))

    name = fields.Char(string="Reference", copy=False, default=lambda self: _('New'))
    template_id = fields.Many2one("performance.evaluation.program.config", tracking=1, required=True)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('in_progress', 'In Progress'),
        ('hr_evaluation', 'HR Evaluation'),
        ('done', 'Completed'),
        ('reject', 'Rejected')
    ], string='Status', copy=False, tracking=1, default='draft')
    note = fields.Char(string="Remark", copy=False)
    personal_ev_line_ids = fields.One2many("program.personal.line", "program_id",
                                           string="Major Duties and Responsibilities", copy=True, auto_join=True, tracking=1)
    workplace_ev_line_ids = fields.One2many("program.workplace.line", "program_id",
                                            string="Workplace Competencies", copy=True, auto_join=True, tracking=1)
    other_ev_line_ids = fields.One2many("program.other.line", "program_id",
                                        string="Other Competencies", copy=True, auto_join=True, tracking=1)
    active = fields.Boolean(default=True, tracking=1)
    company_id = fields.Many2one("res.company", index=True, default=lambda self: self.env.company)
    performance_period_id = fields.Many2one("performance.period")
    employee_id = fields.Many2one("hr.employee", tracking=1, copy=False, required=True)
    department_id = fields.Many2one("hr.department", compute="_compute_emp_info", store=True)
    job_id = fields.Many2one("hr.job", compute="_compute_emp_info", store=True)
    evaluator_employee_id = fields.Many2one("hr.employee", tracking=1, copy=False)
    evaluator_department_id = fields.Many2one("hr.department", compute="_compute_evaluator_emp_info", store=True)
    evaluator_job_id = fields.Many2one("hr.job", compute="_compute_evaluator_emp_info", store=True)
    evaluator_department_relationship = fields.Selection([
        ('intra', 'Intra Department'),
        ('inter', 'Inter Department'),
    ], compute="_compute_evaluator_emp_info", store=True)
    evaluator_relationship = fields.Selection([
        ('csuite', 'C-Suite'),
        ('manager', 'Manager'),
        ('colleague', 'Colleague'),
        ('own', 'OWN')
    ])
    manager_id = fields.Many2one("hr.employee", compute="_compute_emp_info", store=True)
    visa_expire = fields.Date('Visa Expire Date', compute="_compute_emp_info", store=True)
    image_1920 = fields.Image(compute="_compute_emp_info", store=True)
    country_id = fields.Many2one('res.country', 'Nationality (Country)', compute="_compute_emp_info", store=True)
    birthday = fields.Date('Date of Birth', compute="_compute_emp_info", store=True)
    date_of_joining = fields.Date(copy=False)
    length_of_service = fields.Char(copy=False)
    location = fields.Char(copy=False)
    job_category = fields.Char(copy=False)
    disciplinary_action = fields.Char(copy=False)
    nature_of_disclipinary_action = fields.Many2one('discipline.category', copy=False)
    annual_leave_balance = fields.Char(copy=False)
    annual_leave_consumed_this_year = fields.Char(copy=False)
    visa_days_to_expire = fields.Char(copy=False)
    labor_card_expiry = fields.Date(copy=False)
    labor_card_days_to_expire = fields.Char(copy=False)
    job_description = fields.Text(copy=False, compute="_compute_job_summary")
    hr_remarks = fields.Text(copy=False)
    manager_remarks = fields.Text(copy=False)
    positive_points = fields.Text(tracking=1, copy=False)
    negative_points = fields.Text(tracking=1, copy=False)
    extra_remarks = fields.Text(tracking=1, copy=False, string="Evaluator Comment")
    employee_comment = fields.Text(tracking=1, copy=False, string="Employee Comment")
    date_of_evaluation = fields.Datetime(copy=False)
    overall_score = fields.Float(compute="_compute_overall", store=True, tracking=1)
    overall_rating = fields.Selection([
        ('0', '0'),
        ('1', '1'),
        ('2', '2'),
        ('3', '3'),
        ('4', '4'),
        ('5', '5'),
    ], string='Rating', copy=False)
    overall_rating_value = fields.Selection([
        ('unsatisfactory', 'Unsatisfactory'),
        ('needs_improvements', 'Needs improvements'),
        ('meet_expectation', 'Meet Expectation'),
        ('exceed_expectation', 'Exceed Expectation'),
        ('outstanding', 'Outstanding'),
    ], copy=False, tracking=1)
    overall_rating_star = fields.Selection([
        ('0', '0'),
        ('1', '1'),
        ('2', '2'),
        ('3', '3'),
        ('4', '4'),
        ('5', '5'),
    ], copy=False)

    overall_personal_score = fields.Float(compute="_compute_personal_ev", store=True)
    overall_workplace_score = fields.Float(compute="_compute_workplace_ev", store=True)
    overall_other_score = fields.Float(compute="_compute_other_ev", store=True)

    @api.depends('employee_id')
    def _compute_job_summary(self):
        for rec in self:
            contract = self.env['hr.contract'].search([('employee_id', '=', rec.employee_id.id), ('state', '=', 'open')], limit=1)
            rec.job_description = contract.job_id.description if contract and contract.job_id else False

    @api.model
    def create(self, vals):
        if 'company_id' in vals:
            self = self.with_company(vals['company_id'])
        if vals.get('name', _('New')) == _('New'):
            vals['name'] = self.env['ir.sequence'].next_by_code('performance.evaluation.program') or _('New')
        if 'employee_id' in vals and 'template_id' in vals and vals['employee_id'] and vals['template_id']:
            template = self.env['performance.evaluation.program.config'].sudo().browse(vals['template_id'])
            employee = self.env['hr.employee'].sudo().browse(vals['employee_id'])
            if template.performance_evaluator == 'manager' and employee.parent_id:
                vals['evaluator_employee_id'] = employee.parent_id.id
            elif template.performance_evaluator == 'own':
                vals['evaluator_employee_id'] = vals['employee_id']
            else:
                vals['evaluator_employee_id'] = False
        else:
            vals['evaluator_employee_id'] = False
        return super(PerformanceEvaluationProgram, self).create(vals)

    def write(self, vals):
        if 'template_id' in vals and self.employee_id:
            template = self.env['performance.evaluation.program.config'].sudo().browse(vals['template_id'])
            if template.performance_evaluator == 'manager' and self.employee_id.parent_id:
                vals['evaluator_employee_id'] = self.employee_id.parent_id.id
            elif template.performance_evaluator == 'own':
                vals['evaluator_employee_id'] = self.employee_id.id
            else:
                vals['evaluator_employee_id'] = False
        if 'hr_remarks' in vals and not self.env.user.has_group('performance_evaluation.group_performance_evaluation_admin'):
            raise ValidationError("You are not authorized to update HR Remarks!")
        if 'disciplinary_action' in vals and not self.env.user.has_group('performance_evaluation.group_performance_evaluation_admin'):
            raise ValidationError("You are not authorized to update disciplinary action!")
        if 'nature_of_disclipinary_action' in vals and not self.env.user.has_group('performance_evaluation.group_performance_evaluation_admin'):
            raise ValidationError("You are not authorized to update nature of disciplinary action!")
        return super(PerformanceEvaluationProgram, self).write(vals)

    def confirm_program(self):
        for rec in self:
            web_base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
            link = web_base_url + '/web#id=%d&view_type=form&model=%s' % (rec.id, rec._name)
            mail_content = (
                f"Hello,<br>New Employee Evaluation Request {rec.name} is added in the system.<br>"
                f"<b>For Employee - </b>{rec.employee_id.name}<br>"
                "<p style='box-sizing:border-box;margin-bottom: 0px;'>"
                "To access Evaluation Request, you can use the following link: </p>"
                "<p style='margin:0px 0 12px 0;box-sizing:border-box;'></p>"
                "<div style='margin: 16px 0px 16px 0px;'>"
                f"<a href='{link}' style='padding: 5px 10px; color: #FFFFFF;"
                "background-color: #875A7B;border: 1px solid #875A7B;border-radius: 3px'>"
                "<strong style='box-sizing:border-box;font-weight:bolder;'>View Evaluation Request</strong>"
                "</a></div><br><br>Thank You, <br>" + str(rec.company_id.name)
            )
            main_content = {
                'subject': _('New Employee Evaluation Request - %s for Employee %s') % (rec.name, rec.employee_id.name),
                'author_id': rec.env.user.partner_id.id,
                'body_html': mail_content,
                'email_to': rec.evaluator_employee_id.user_id.login if rec.evaluator_employee_id and rec.evaluator_employee_id.user_id else False,
                'recipient_ids': [(6, 0, [user.partner_id.id for user in rec.template_id.email_notify_user_ids])],
            }
            self.env['mail.mail'].sudo().create(main_content).send()
            rec.state = 'in_progress'

    def submit_evaluation_program(self):
        for rec in self:
            if not rec.template_id.performance_evaluator == 'own' and rec.evaluator_employee_id.user_id.id != rec.env.user.id and not rec.env.user.has_group('performance_evaluation.group_performance_evaluation_admin'):
                raise ValidationError("You are not authorized to Submit Current Evaluation!")
            web_base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
            link = web_base_url + '/web#id=%d&view_type=form&model=%s' % (rec.id, rec._name)
            mail_content = (
                f"Hello,<br>Employee Evaluation Request {rec.name} is Submitted in the system.<br>"
                f"<b>For Employee - </b>{rec.employee_id.name}<br>"
                "<b>Thank you for your evaluation.</b><br>"
                "<p style='box-sizing:border-box;margin-bottom: 0px;'>"
                "To access Evaluation Request, you can use the following link: </p>"
                "<p style='margin:0px 0 12px 0;box-sizing:border-box;'></p>"
                "<div style='margin: 16px 0px 16px 0px;'>"
                f"<a href='{link}' style='padding: 5px 10px; color: #FFFFFF;"
                "background-color: #875A7B;border: 1px solid #875A7B;border-radius: 3px'>"
                "<strong style='box-sizing:border-box;font-weight:bolder;'>View Evaluation Request</strong>"
                "</a></div><br><br>Thank You, <br>" + str(rec.company_id.name)
            )
            main_content = {
                'subject': _('Employee Evaluation - %s for Employee %s') % (rec.name, rec.employee_id.name),
                'author_id': rec.env.user.partner_id.id,
                'body_html': mail_content,
                'email_to': rec.evaluator_employee_id.user_id.login if rec.evaluator_employee_id and rec.evaluator_employee_id.user_id else False,
            }
            self.env['mail.mail'].sudo().create(main_content).send()

            mail_content1 = (
                f"Hello,<br>Employee Evaluation Request {rec.name} is Submitted in the system.<br>"
                f"<b>For Employee - </b>{rec.employee_id.name}<br>"
                f"<b>Evaluator Employee - </b>{rec.evaluator_employee_id.name}<br>"
                "<p style='box-sizing:border-box;margin-bottom: 0px;'>"
                "To access Evaluation Request, you can use the following link: </p>"
                "<p style='margin:0px 0 12px 0;box-sizing:border-box;'></p>"
                "<div style='margin: 16px 0px 16px 0px;'>"
                f"<a href='{link}' style='padding: 5px 10px; color: #FFFFFF;"
                "background-color: #875A7B;border: 1px solid #875A7B;border-radius: 3px'>"
                "<strong style='box-sizing:border-box;font-weight:bolder;'>View Evaluation Request</strong>"
                "</a></div><br><br>Thank You, <br>" + str(rec.company_id.name)
            )
            main_content1 = {
                'subject': _('HR Evaluation Request - %s for Employee %s') % (rec.name, rec.employee_id.name),
                'author_id': rec.env.user.partner_id.id,
                'body_html': mail_content1,
                'recipient_ids': [(6, 0, [user.partner_id.id for user in rec.template_id.email_notify_user_ids])],
            }
            self.env['mail.mail'].sudo().create(main_content1).send()
            rec.date_of_evaluation = datetime.datetime.now()
            rec.state = 'hr_evaluation'

    def approve_hr_program(self):
        for rec in self:
            if rec.template_id.hr_email_notify:
                web_base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
                link = web_base_url + '/web#id=%d&view_type=form&model=%s' % (rec.id, rec._name)
                mail_content = (
                    f"Hello,<br>Employee Evaluation Request {rec.name} is Completed in the system.<br>"
                    f"<b>For Employee - </b>{rec.employee_id.name}<br>"
                    f"<b>Evaluator Employee - </b>{rec.evaluator_employee_id.name}<br>"
                    "<p style='box-sizing:border-box;margin-bottom: 0px;'>"
                    "To access Evaluation, you can use the following link: </p>"
                    "<p style='margin:0px 0 12px 0;box-sizing:border-box;'></p>"
                    "<div style='margin: 16px 0px 16px 0px;'>"
                    f"<a href='{link}' style='padding: 5px 10px; color: #FFFFFF;"
                    "background-color: #875A7B;border: 1px solid #875A7B;border-radius: 3px'>"
                    "<strong style='box-sizing:border-box;font-weight:bolder;'>View Evaluation Request</strong>"
                    "</a></div><br><br>Thank You, <br>" + str(rec.company_id.name)
                )
                main_content = {
                    'subject': _('HR Evaluation Completed - %s for Employee %s') % (rec.name, rec.employee_id.name),
                    'author_id': rec.env.user.partner_id.id,
                    'body_html': mail_content,
                    'email_to': rec.evaluator_employee_id.user_id.login if rec.evaluator_employee_id and rec.evaluator_employee_id.user_id else False,
                    'recipient_ids': [(6, 0, [user.partner_id.id for user in rec.template_id.email_notify_user_ids])],
                }
                self.env['mail.mail'].sudo().create(main_content).send()
            rec.state = 'done'

    def reject_hr_program(self):
        for rec in self:
            if rec.template_id.hr_email_notify:
                web_base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
                link = web_base_url + '/web#id=%d&view_type=form&model=%s' % (rec.id, rec._name)
                mail_content = (
                    f"Hello,<br>Employee Evaluation Request {rec.name} is Rejected by HR.<br>"
                    f"<b>For Employee - </b>{rec.employee_id.name}<br>"
                    f"<b>Evaluator Employee - </b>{rec.evaluator_employee_id.name}<br>"
                    "<p style='box-sizing:border-box;margin-bottom: 0px;'>"
                    "To access Evaluation, you can use the following link: </p>"
                    "<p style='margin:0px 0 12px 0;box-sizing:border-box;'></p>"
                    "<div style='margin: 16px 0px 16px 0px;'>"
                    f"<a href='{link}' style='padding: 5px 10px; color: #FFFFFF;"
                    "background-color: #875A7B;border: 1px solid #875A7B;border-radius: 3px'>"
                    "<strong style='box-sizing:border-box;font-weight:bolder;'>View Evaluation Request</strong>"
                    "</a></div><br><br>Thank You, <br>" + str(rec.company_id.name)
                )
                main_content = {
                    'subject': _('HR Evaluation Rejected - %s for Employee %s') % (rec.name, rec.employee_id.name),
                    'author_id': rec.env.user.partner_id.id,
                    'body_html': mail_content,
                    'email_to': rec.evaluator_employee_id.user_id.login if rec.evaluator_employee_id and rec.evaluator_employee_id.user_id else False,
                    'recipient_ids': [(6, 0, [user.partner_id.id for user in rec.template_id.email_notify_user_ids])],
                }
                self.env['mail.mail'].sudo().create(main_content).send()
            rec.state = 'reject'

    def reset_to_draft_program(self):
        for rec in self:
            rec.state = 'draft'

    def send_reminder_email(self):
        for rec in self:
            web_base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
            link = web_base_url + '/web#id=%d&view_type=form&model=%s' % (rec.id, rec._name)
            mail_content = (
                f"Hello,<br>Employee Evaluation Request {rec.name} is pending in the system.<br>"
                f"<b>For Employee - </b>{rec.employee_id.name}<br>"
                f"<b>Evaluator Employee - </b>{rec.evaluator_employee_id.name}<br>"
                "<b>Kindly Submit evaluation as early as possible.</b><br>"
                "<p style='box-sizing:border-box;margin-bottom: 0px;'>"
                "To access Evaluation Request, you can use the following link: </p>"
                "<p style='margin:0px 0 12px 0;box-sizing:border-box;'></p>"
                "<div style='margin: 16px 0px 16px 0px;'>"
                f"<a href='{link}' style='padding: 5px 10px; color: #FFFFFF;"
                "background-color: #875A7B;border: 1px solid #875A7B;border-radius: 3px'>"
                "<strong style='box-sizing:border-box;font-weight:bolder;'>View Evaluation Request</strong>"
                "</a></div><br><br>Thank You, <br>" + str(rec.company_id.name)
            )
            main_content = {
                'subject': _('Reminder for Employee Evaluation - %s for Employee %s') % (rec.name, rec.employee_id.name),
                'author_id': rec.env.user.partner_id.id,
                'body_html': mail_content,
                'email_to': rec.evaluator_employee_id.user_id.login if rec.evaluator_employee_id and rec.evaluator_employee_id.user_id else False,
                'recipient_ids': [(6, 0, [user.partner_id.id for user in rec.template_id.email_notify_user_ids])],
            }
            self.env['mail.mail'].sudo().create(main_content).send()

    def open_all_evaluations(self):
        self.ensure_one()
        records = self.env['performance.evaluation.program'].search([('employee_id', '=', self.employee_id.id)])
        action = self.env["ir.actions.actions"]._for_xml_id("performance_evaluation.performance_evaluation_program_action")
        action["context"] = {"create": False}
        if len(records) > 1:
            action['domain'] = [('id', 'in', records.ids)]
        elif len(records) == 1:
            form_view = [(self.env.ref('performance_evaluation.performance_evaluation_program_view_form').id, 'form')]
            action['views'] = form_view + [(state, view) for state, view in action['views'] if view != 'form'] if 'views' in action else form_view
            action['res_id'] = records.ids[0]
        else:
            action = {'type': 'ir.actions.act_window_close'}
        return action

class ProgramPersonalLine(models.Model):
    _name = "program.personal.line"
    _description = 'Program Personal Line'

    @api.onchange('rating')
    def _onchange_rating(self):
        for rec in self:
            if not rec.program_id.template_id.performance_evaluator == 'own' and rec.program_id.evaluator_employee_id.user_id.id != rec.env.user.id and not rec.env.user.has_group('performance_evaluation.group_performance_evaluation_admin'):
                raise ValidationError("You are not authorized to Submit Current Evaluation!")
            if rec.rating:
                rec.rating_value = RATING_VALUATION.get(rec.rating, False)
                rec.rating_star = rec.rating
            else:
                rec.rating_value = False
                rec.rating_star = False

    program_id = fields.Many2one("performance.evaluation.program", ondelete='cascade', index=True)
    state = fields.Selection(related="program_id.state")
    name = fields.Char(string="Description")
    remark = fields.Char(string="Remark", copy=False)
    rating = fields.Selection([
        ('0', '0'),
        ('1', '1'),
        ('2', '2'),
        ('3', '3'),
        ('4', '4'),
        ('5', '5'),
    ], string='Rating', copy=False)
    rating_value = fields.Selection([
        ('unsatisfactory', 'Unsatisfactory'),
        ('needs_improvements', 'Needs improvements'),
        ('meet_expectation', 'Meet Expectation'),
        ('exceed_expectation', 'Exceed Expectation'),
        ('outstanding', 'Outstanding'),
    ], copy=False)
    rating_star = fields.Selection([
        ('0', '0'),
        ('1', '1'),
        ('2', '2'),
        ('3', '3'),
        ('4', '4'),
        ('5', '5'),
    ], copy=False)

class ProgramWorkplaceLine(models.Model):
    _name = "program.workplace.line"
    _description = 'Program Workplace Line'

    @api.onchange('rating')
    def _onchange_rating(self):
        for rec in self:
            if not rec.program_id.template_id.performance_evaluator == 'own' and rec.program_id.evaluator_employee_id.user_id.id != rec.env.user.id and not rec.env.user.has_group('performance_evaluation.group_performance_evaluation_admin'):
                raise ValidationError("You are not authorized to Submit Current Evaluation!")
            if rec.rating:
                rec.rating_value = RATING_VALUATION.get(rec.rating, False)
                rec.rating_star = rec.rating
            else:
                rec.rating_value = False
                rec.rating_star = False

    program_id = fields.Many2one("performance.evaluation.program", ondelete='cascade', index=True)
    state = fields.Selection(related="program_id.state")
    name = fields.Char(string="Description")
    remark = fields.Char(string="Remark", copy=False)
    rating = fields.Selection([
        ('0', '0'),
        ('1', '1'),
        ('2', '2'),
        ('3', '3'),
        ('4', '4'),
        ('5', '5'),
    ], string='Rating', copy=False)
    rating_value = fields.Selection([
        ('unsatisfactory', 'Unsatisfactory'),
        ('needs_improvements', 'Needs improvements'),
        ('meet_expectation', 'Meet Expectation'),
        ('exceed_expectation', 'Exceed Expectation'),
        ('outstanding', 'Outstanding'),
    ], copy=False)
    rating_star = fields.Selection([
        ('0', '0'),
        ('1', '1'),
        ('2', '2'),
        ('3', '3'),
        ('4', '4'),
        ('5', '5'),
    ], copy=False)

class ProgramOtherLine(models.Model):
    _name = "program.other.line"
    _description = 'Program Other Line'

    @api.onchange('rating')
    def _onchange_rating(self):
        for rec in self:
            if not rec.program_id.template_id.performance_evaluator == 'own' and rec.program_id.evaluator_employee_id.user_id.id != rec.env.user.id and not rec.env.user.has_group('performance_evaluation.group_performance_evaluation_admin'):
                raise ValidationError("You are not authorized to Submit Current Evaluation!")
            if rec.rating:
                rec.rating_value = RATING_VALUATION.get(rec.rating, False)
                rec.rating_star = rec.rating
            else:
                rec.rating_value = False
                rec.rating_star = False

    program_id = fields.Many2one("performance.evaluation.program", ondelete='cascade', index=True)
    state = fields.Selection(related="program_id.state")
    name = fields.Char(string="Description")
    remark = fields.Char(string="Remark", copy=False)
    rating = fields.Selection([
        ('0', '0'),
        ('1', '1'),
        ('2', '2'),
        ('3', '3'),
        ('4', '4'),
        ('5', '5'),
    ], string='Rating', copy=False)
    rating_value = fields.Selection([
        ('unsatisfactory', 'Unsatisfactory'),
        ('needs_improvements', 'Needs improvements'),
        ('meet_expectation', 'Meet Expectation'),
        ('exceed_expectation', 'Exceed Expectation'),
        ('outstanding', 'Outstanding'),
    ], copy=False)
    rating_star = fields.Selection([
        ('0', '0'),
        ('1', '1'),
        ('2', '2'),
        ('3', '3'),
        ('4', '4'),
        ('5', '5'),
    ], copy=False)