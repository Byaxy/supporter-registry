import frappe
from frappe import _
from frappe.utils import now_datetime

from supporter_registry.api.v1.common import require_login
from supporter_registry.permissions import is_privileged


@frappe.whitelist(methods=["GET", "POST"])
def home() -> dict:
	user = require_login()
	roles = frappe.get_roles(user)
	if not is_privileged(user) and "Field Agent" not in roles:
		frappe.throw(_("You cannot view the field home."), frappe.PermissionError)

	privileged = is_privileged(user)
	owner_sql = "1=1" if privileged else "s.owner = %s"
	params = [] if privileged else [user]

	counts = frappe.db.sql(
		f"""
		select
			coalesce(sum(case when s.status = 'Pending Review' then 1 else 0 end), 0) as pending,
			coalesce(sum(case when s.status = 'Verified' then 1 else 0 end), 0) as verified,
			coalesce(sum(case when s.capture_mode = 'Paper' then 1 else 0 end), 0) as paper,
			coalesce(count(*), 0) as total
		from `tabSupporter` s
		where {owner_sql} and s.status != 'Withdrawn'
		""",
		params,
		as_dict=True,
	)[0]

	followups_due = frappe.db.sql(
		f"""
		select count(*) as count
		from `tabInteraction` i
		join `tabSupporter` s on s.name = i.supporter
		where i.status = 'Open'
			and i.follow_up_due is not null
			and i.follow_up_due <= %s
			and {owner_sql}
		""",
		[now_datetime(), *params],
		as_dict=True,
	)[0].count

	assignments = frappe.get_all(
		"Area Assignment",
		filters={"user": user},
		fields=["name", "admin_area", "scope_role", "active_from", "active_to"],
		order_by="modified desc",
		ignore_permissions=True,
	)
	for assignment in assignments:
		assignment["area_name"] = frappe.db.get_value("Admin Area", assignment.admin_area, "area_name")

	recent = frappe.get_list(
		"Supporter",
		fields=["name", "full_name", "phone", "village", "status", "modified"],
		filters={"status": ["!=", "Withdrawn"]},
		order_by="modified desc",
		limit_page_length=5,
	)

	return {
		"total": counts.total,
		"pending_review": counts.pending,
		"verified": counts.verified,
		"paper_entries": counts.paper,
		"followups_due": followups_due,
		"assignments": assignments,
		"recent_supporters": recent,
	}
