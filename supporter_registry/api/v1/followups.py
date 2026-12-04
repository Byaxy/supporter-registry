import frappe
from frappe import _
from frappe.utils import get_datetime, now_datetime

from supporter_registry.api.v1.common import page_values, require_login


@frappe.whitelist(methods=["GET", "POST"])
def list_followups(page: int = 1, page_size: int = 20) -> dict:
	require_login()
	page, page_size = page_values(page, page_size)
	if not frappe.has_permission("Interaction", "read"):
		frappe.throw(_("You cannot read follow-ups."), frappe.PermissionError)

	now = now_datetime()
	rows = frappe.get_list(
		"Interaction",
		fields=[
			"name",
			"supporter",
			"interaction_type",
			"channel",
			"outcome",
			"follow_up_due",
			"status",
		],
		filters={
			"status": "Open",
			"follow_up_due": ["between", ["2000-01-01 00:00:00", now]],
		},
		order_by="follow_up_due asc",
		limit_start=(page - 1) * page_size,
		limit_page_length=page_size,
	)

	for row in rows:
		row["overdue"] = bool(
			row.get("follow_up_due") and get_datetime(row["follow_up_due"]) < get_datetime(now)
		)
		details = frappe.db.get_value("Supporter", row["supporter"], ["full_name", "village"], as_dict=True)
		if details:
			row["full_name"] = details.full_name
			row["village"] = details.village
	return {"rows": rows, "page": page, "page_size": page_size}


list = list_followups
