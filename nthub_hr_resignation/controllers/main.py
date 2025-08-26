# -*- coding: utf-8 -*-
# Part of Odoo. See COPYRIGHT & LICENSE files for full copyright and licensing details.

import base64
from odoo import http, tools, fields, _
from datetime import datetime
from odoo.http import request
from odoo.exceptions import ValidationError
from odoo.addons.portal.controllers.portal import CustomerPortal, pager as portal_pager, get_records_pager
from operator import itemgetter
from odoo.tools import DEFAULT_SERVER_DATE_FORMAT as DF, date_utils, groupby as groupbyelem


class PortalAccount(CustomerPortal):

    # def _prepare_portal_layout_values(self):
    #     values = super(PortalAccount, self)._prepare_portal_layout_values()
    #     values['trip_count'] = 0
    #     if request.env['hr.employee'].check_access_rights('read', raise_exception=False) and request.env['business.trip.request'].check_access_rights('read', raise_exception=False):
    #         business_obj = request.env['business.trip.request'].sudo()
    #         domain = business_obj._businesstrip_get_portal_domain()
    #         trip_count = business_obj.sudo().search_count(domain)
    #         values['trip_count'] = trip_count
    #     values['page_name'] = 'trip'
    #     return values
    #
    # @http.route(['/my/trips', '/my/trip/page/<int:page>'], type='http', auth="user", website=True)
    # def portal_my_trips(self, page=1, access_token=None, search=None, search_in='all', sortby=None, groupby='state', **kw):
    #     values = self._prepare_portal_layout_values()
    #     trip_obj = request.env['business.trip.request'].sudo()
    #     domain = trip_obj._businesstrip_get_portal_domain()
    #
    #     searchbar_sortings = {
    #         'name': {'label': _('Name'), 'order': 'name asc'},
    #         'request_date': {'label': _('Request Date'), 'order': 'request_date asc'},
    #         'start_date': {'label': _('Start Date'), 'order': 'start_date asc'},
    #         'end_date': {'label': _('End Date'), 'order': 'end_date asc'},
    #         'state': {'label': _('Status'), 'order': 'state desc'},
    #     }
    #
    #     searchbar_groupby = {
    #         'none': {'input': 'none', 'label': _('None')},
    #         'state': {'input': 'state', 'label': _('Status')},
    #     }
    #
    #     if not sortby:
    #         sortby = 'name'
    #     order = searchbar_sortings[sortby]['order']
    #
    #     # count for pager
    #     trip_count = trip_obj.search_count(domain)
    #
    #     pager = portal_pager(
    #         url="/my/trips",
    #         total=trip_count,
    #         page=page,
    #         url_args={'search_in': search_in, 'search': search},
    #         step=12
    #     )
    #
    #     # content according to pager and archive selected
    #     trip_ids = trip_obj.search(domain,  order=order, limit=12, offset=pager['offset'])
    #     grouped_trip = [trip_ids]
    #     request.session['trip_history'] = trip_ids.ids[:100]
    #     if groupby == 'state':
    #         grouped_trip = [trip_obj.concat(*g) for k, g in groupbyelem(trip_ids, itemgetter('state'))]
    #
    #     travel_class = trip_obj._fields['travel_class']._description_selection(request.env)
    #     values.update({
    #         'trip_ids': trip_ids,
    #         'page_name': 'trip',
    #         'trip_count': trip_count,
    #         'pager': pager,
    #         'default_url': '/my/trips',
    #         'searchbar_sortings': searchbar_sortings,
    #         'sortby': sortby,
    #         'groupby': groupby,
    #         'grouped_trip': grouped_trip,
    #         'searchbar_groupby': searchbar_groupby,
    #         'travel_class': travel_class,
    #     })
    #
    #     return request.render("portal_business_trip.portal_my_trip", values)
    #
    @http.route('/my/resignation', type='http', auth="user", website=True)
    def resignation_details(self,access_token=None, **kw):

        resignation_sudo = request.env['hr.employee.resignation'].sudo().search([('state','!=','done'),('create_uid','=',request.env.uid)],limit=1,order="id desc")
        # if resignation_sudo.employee_id.user_id.id != request.env.uid:
        #     return request.redirect("%s?error=%s" % ('/my/resignation', 'Not Allowed.'))
        if resignation_sudo:
            resignation_id = resignation_sudo
            kw['resignation_id'] = resignation_id
        return request.render("nthub_hr_resignation.portal_resignation", kw)

    @http.route('/create/resignation/request', type='http', auth='user', website=True, csrf=False)
    def resignation_request_form(self, create_from_header=None, **kw):
        resignation_obj = request.env['hr.employee.resignation'].sudo()
        # employee_id = request.env['hr.employee'].get_employee()
        employee_ids = request.env['hr.employee'].sudo().search([])
        # if employee_id:
        #     kw['employee_id'] = employee_id
        if create_from_header:
            kw['create_from_header'] = True
        kw['page_name'] = 'resignation_create'
        kw['ticket_date'] = fields.Date.today()
        kw['resignation_id'] = False
        kw['employee_ids'] = employee_ids
        return request.render("nthub_hr_resignation.portal_resignation", kw)


    # def resignation_record(self, post):
    #     employee_id = request.env['hr.employee'].get_employee()
    #     if not employee_id:
    #         raise ValidationError(_('Employee not find please set your employee first.'))
    #     if employee_id:
    #         post['employee_id'] = employee_id.id
    #         post['department_id'] = employee_id.department_id.id
    #     return post

    @http.route('/resignation/request', type='http', auth='public', website=True)
    def apply4resignation(self, **post):
        resignation_id = request.env['hr.employee.resignation'].sudo(request.env.uid)
        if post.get('resignation_id'):
            resignation_id = resignation_id.browse(int(post.get('resignation_id')))
        attached_files = request.httprequest.files.getlist('ufile')
        try:
            if len(post) > 1:
                values = post
                # values.pop('trip_id')
                for value in ['resignation_id', 'ufile']:
                    post.pop(value)
                values['employee_id'] = int(values['employee_id'])
                if resignation_id:
                    resignation_id.check_access_rights('write')
                    resignation_id.write(values)
                    # self.btrip_attchcreate(attached_files, resignation_id)
                    # if resignation_id.state == 'draft':
                    #     resignation_id.action_confirm()
                    return request.render("nthub_hr_resignation.thankyou_resignation", {'record': resignation_id})
                else:
                    record = resignation_id.create(values)
                    if record:
                        self.btrip_attchcreate(attached_files, record)
                    return request.render("nthub_hr_resignation.thankyou_resignation", {'record': record})
        except Exception as e:
            request.env.cr.rollback()
            return request.redirect("/my/trips?error=%s" % tools.ustr(e))


    def btrip_attchcreate(self, ufiles, record):
        for file in ufiles:
            ufile = file.read()
            vals = {
                'res_model': 'hr.employee.resignation',
                'res_id': record.id,
                'datas': base64.b64encode(ufile),
                'type': 'binary',
                'name': file.filename,
            }
            request.env['ir.attachment'].sudo().create(vals)
