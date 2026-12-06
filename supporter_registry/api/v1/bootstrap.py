import frappe

from supporter_registry import __version__
from supporter_registry.api.v1.common import require_login
from supporter_registry.permissions import (
	can_anonymize,
	can_create_supporter,
	can_export,
	can_manage_agents,
	can_review,
	can_view_dashboards,
)
from supporter_registry.registry import get_active_consent_text


@frappe.whitelist(methods=["GET"])
def get() -> dict:
	user = require_login()
	user_doc = frappe.get_doc("User", user)
	assignments = frappe.get_all(
		"Area Assignment",
		filters={"user": user},
		fields=[
			"name",
			"admin_area",
			"scope_role",
			"active_from",
			"active_to",
		],
		order_by="modified desc",
		ignore_permissions=True,
	)
	for assignment in assignments:
		assignment["active_from"] = str(assignment.active_from) if assignment.active_from else None
		assignment["active_to"] = str(assignment.active_to) if assignment.active_to else None

	consent = get_active_consent_text()
	issues = frappe.get_all(
		"Issue",
		filters={"status": "Active"},
		fields=["name", "issue_name", "sort_order"],
		order_by="sort_order asc, issue_name asc",
	)

	roles = [role for role in frappe.get_roles(user) if role not in ("All", "Guest")]

	return {
		"user": {
			"name": user_doc.name,
			"full_name": user_doc.full_name,
			"user_type": user_doc.user_type,
			"mobile_no": user_doc.mobile_no,
		},
		"roles": roles,
		"assignments": assignments,
		"app_version": __version__,
		"consent_text": (
			{
				"name": consent.name,
				"version": consent.version,
				"text": consent.text,
				"effective_from": str(consent.effective_from),
			}
			if consent
			else None
		),
		"issues": issues,
		"can_review": can_review(user),
		"can_export": can_export(user),
		"can_anonymize": can_anonymize(user),
		"can_create_supporter": can_create_supporter(user),
		"can_view_dashboards": can_view_dashboards(user),
		"can_manage_agents": can_manage_agents(user),
	}
