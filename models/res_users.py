from odoo import api, fields, models


class ResUsers(models.Model):
    _inherit = 'res.users'

    access_all_reports = fields.Boolean(
        string="Access All Reports",
        compute="_compute_access_all_reports",
        inverse="_inverse_access_all_reports",
        store=False,
    )

    def _compute_access_all_reports(self):
        for user in self:
            user.access_all_reports = user.has_group('all_reports.group_all_reports_user')

    def _inverse_access_all_reports(self):
        user_group = self.env.ref('all_reports.group_all_reports_user')
        mgr_group = self.env.ref('all_reports.group_all_reports_manager', raise_if_not_found=False)
        for user in self:
            if user.access_all_reports:
                if user_group not in user.group_ids:
                    user.sudo().write({'group_ids': [fields.Command.link(user_group.id)]})
            else:
                cmds = [fields.Command.unlink(user_group.id)]
                if mgr_group and mgr_group in user.group_ids:
                    cmds.append(fields.Command.unlink(mgr_group.id))
                user.sudo().write({'group_ids': cmds})

    @api.model_create_multi
    def create(self, vals_list):
        users = super().create(vals_list)
        admin_group = self.env.ref('base.group_system', raise_if_not_found=False)
        user_group = self.env.ref('all_reports.group_all_reports_user', raise_if_not_found=False)
        mgr_group = self.env.ref('all_reports.group_all_reports_manager', raise_if_not_found=False)

        if admin_group and user_group:
            target_group = mgr_group or user_group
            for user, vals in zip(users, vals_list):
                if (
                    not vals.get('access_all_reports')
                    and admin_group in user.group_ids
                    and user_group not in user.group_ids
                ):
                    user.sudo().write({'group_ids': [fields.Command.link(target_group.id)]})
        return users

    @api.model
    def _all_reports_init_admin_access(self):
        ICP = self.env['ir.config_parameter'].sudo()
        if ICP.get_str('all_reports.admin_access_initialized'):
            return

        admin_group = self.env.ref('base.group_system', raise_if_not_found=False)
        user_group = self.env.ref('all_reports.group_all_reports_user', raise_if_not_found=False)
        mgr_group = self.env.ref('all_reports.group_all_reports_manager', raise_if_not_found=False)

        if admin_group and user_group:
            target_group = mgr_group or user_group
            admins = self.sudo().search([
                ('group_ids', 'in', admin_group.ids),
                ('group_ids', 'not in', user_group.ids),
            ])
            if admins:
                admins.write({'group_ids': [fields.Command.link(target_group.id)]})

        ICP.set_str('all_reports.admin_access_initialized', '1')