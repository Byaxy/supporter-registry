import frappe
from frappe import _
from frappe.core.doctype.user_permission.user_permission import get_user_permissions
from frappe.utils import getdate, today

PRIVILEGED_ROLES = {"System Manager", "Registry Admin"}
REVIEW_ROLES = {"System Manager", "Registry Admin", "Campaign Manager", "Area Coordinator"}
CREATE_ROLES = {"System Manager", "Registry Admin", "Field Agent", "Area Coordinator"}
EXPORT_ROLES = {"System Manager", "Registry Admin", "Campaign Manager"}
AGENT_MANAGER_ROLES = {
	"System Manager",
	"Registry Admin",
	"Principal",
	"Campaign Manager",
	"Area Coordinator",
}
DASHBOARD_ROLES = {
	"System Manager",
	"Registry Admin",
	"Principal",
	"Campaign Manager",
	"Area Coordinator",
	"Analyst",
}
AGENT_EDITABLE_FIELDS = {
	"full_name",
	"sex",
	"age_bracket",
	"date_of_birth",
	"phone",
	"alt_phone",
	"village",
	"polling_station",
	"residence_note",
	"occupation",
	"education_level",
	"contact_language",
	"community_role",
	"registered_voter",
	"voter_card_seen",
	"support_level",
	"top_issues",
	"willing_volunteer",
	"willing_polling_agent",
	"preferred_channel",
	"consent_given",
	"consent_method",
	"consent_text_version",
	"gps_lat",
	"gps_lng",
	"app_version",
	"device_id",
}


def is_privileged(user: str | None = None) -> bool:
	user = user or frappe.session.user
	if user == "Administrator":
		return True
	return bool(PRIVILEGED_ROLES.intersection(frappe.get_roles(user)))


def has_role(user: str | None, role: str) -> bool:
	user = user or frappe.session.user
	return role in frappe.get_roles(user)


def can_review(user: str | None = None) -> bool:
	user = user or frappe.session.user
	return bool(REVIEW_ROLES.intersection(frappe.get_roles(user)))


def can_export(user: str | None = None) -> bool:
	user = user or frappe.session.user
	return bool(EXPORT_ROLES.intersection(frappe.get_roles(user)))


def can_anonymize(user: str | None = None) -> bool:
	user = user or frappe.session.user
	return is_privileged(user)


def can_view_dashboards(user: str | None = None) -> bool:
	user = user or frappe.session.user
	return bool(DASHBOARD_ROLES.intersection(frappe.get_roles(user)))


def can_manage_agents(user: str | None = None) -> bool:
	user = user or frappe.session.user
	return bool(AGENT_MANAGER_ROLES.intersection(frappe.get_roles(user)))


def can_create_supporter(user: str | None = None) -> bool:
	user = user or frappe.session.user
	return bool(CREATE_ROLES.intersection(frappe.get_roles(user)))


def get_allowed_area_names(user: str | None = None) -> set[str] | None:
	"""Return allowed Admin Area names, or None when the user is unrestricted."""
	user = user or frappe.session.user
	if is_privileged(user):
		return None

	permissions = get_user_permissions(user).get("Admin Area", [])
	return {permission.doc for permission in permissions if permission.doc}


def get_area_scope_names(user: str | None = None, area: str | None = None) -> set[str] | None:
	"""Return area names for an optional selected area, or the user's allowed names."""
	if not area:
		return get_allowed_area_names(user)
	if not has_area_access(user, area):
		frappe.throw(_("You do not have access to this area."), frappe.PermissionError)
	return {area, *frappe.db.get_descendants("Admin Area", area)}


def has_area_access(user: str | None, area: str | None) -> bool:
	if not area:
		return False
	allowed = get_allowed_area_names(user)
	return allowed is None or area in allowed


def sync_user_permissions(user: str) -> None:
	if not user or user in ("Administrator", "Guest"):
		return

	if is_privileged(user):
		_remove_admin_area_permissions(user)
		return

	areas = set()
	for assignment in frappe.get_all(
		"Area Assignment",
		filters={"user": user},
		fields=["admin_area", "active_from", "active_to"],
		ignore_permissions=True,
	):
		if _assignment_active(assignment):
			areas.add(assignment.admin_area)

	existing = frappe.get_all(
		"User Permission",
		filters={"user": user, "allow": "Admin Area"},
		fields=["name", "for_value"],
	)
	existing_values = {row.for_value for row in existing}
	for row in existing:
		if row.for_value not in areas:
			frappe.delete_doc("User Permission", row.name, ignore_permissions=True)

	for area in areas - existing_values:
		frappe.get_doc(
			{
				"doctype": "User Permission",
				"user": user,
				"allow": "Admin Area",
				"for_value": area,
				"apply_to_all_doctypes": 1,
				"hide_descendants": 0,
			}
		).insert(ignore_permissions=True)

	frappe.clear_cache(user=user)


def sync_expired_area_permissions() -> int:
	users = set(frappe.get_all("Area Assignment", pluck="user", ignore_permissions=True))
	users.update(
		frappe.get_all(
			"User Permission",
			filters={"allow": "Admin Area"},
			pluck="user",
			ignore_permissions=True,
		)
	)
	for user in users:
		sync_user_permissions(user)
	return len(users)


def supporter_query_conditions(user: str | None = None, doctype: str | None = None) -> str:
	user = user or frappe.session.user
	if is_privileged(user):
		return ""

	conditions = []
	area_condition = _in_clause("`tabSupporter`.`village`", get_allowed_area_names(user))
	if area_condition:
		conditions.append(area_condition)

	if has_role(user, "Field Agent"):
		conditions.append("`tabSupporter`.`status` not in ('Duplicate', 'Withdrawn')")
	else:
		conditions.append("`tabSupporter`.`status` != 'Withdrawn'")

	return " and ".join(conditions)


def supporter_has_permission(doc=None, ptype=None, user=None, debug=False) -> bool:
	user = user or frappe.session.user
	if is_privileged(user):
		return True
	if doc is None:
		return False
	if doc.get("status") == "Withdrawn" and ptype in ("read", "select"):
		return False
	if has_role(user, "Field Agent") and doc.get("status") == "Duplicate" and ptype in ("read", "select"):
		return False

	allowed = get_allowed_area_names(user)
	if allowed is None:
		return True
	return bool(allowed) and doc.get("village") in allowed


def interaction_query_conditions(user: str | None = None, doctype: str | None = None) -> str:
	user = user or frappe.session.user
	if is_privileged(user):
		return ""

	area_condition = _in_clause("`tabSupporter`.`village`", get_allowed_area_names(user))
	if not area_condition:
		return "1=0"

	return f"""`tabInteraction`.`supporter` in (
		select `tabSupporter`.`name` from `tabSupporter`
		where `tabSupporter`.`status` != 'Withdrawn' and {area_condition}
	)"""


def interaction_has_permission(doc=None, ptype=None, user=None, debug=False) -> bool:
	user = user or frappe.session.user
	if is_privileged(user):
		return True
	if doc is None or not doc.get("supporter"):
		return False

	supporter = frappe.db.get_value(
		"Supporter",
		doc.get("supporter"),
		["village", "status"],
		as_dict=True,
	)
	if not supporter or supporter.status == "Withdrawn":
		return False

	allowed = get_allowed_area_names(user)
	if allowed is None:
		return True
	return bool(allowed) and supporter.village in allowed


def polling_station_query_conditions(user: str | None = None, doctype: str | None = None) -> str:
	user = user or frappe.session.user
	if is_privileged(user):
		return ""

	allowed = get_allowed_area_names(user)
	if not allowed:
		return "1=0"

	parish = _in_clause("`tabPolling Station`.`parish`", allowed)
	village = _in_clause("`tabPolling Station`.`village`", allowed)
	return f"({parish} or {village})"


def polling_station_has_permission(doc=None, ptype=None, user=None, debug=False) -> bool:
	user = user or frappe.session.user
	if is_privileged(user):
		return True
	if doc is None:
		return False

	allowed = get_allowed_area_names(user)
	if allowed is None:
		return True
	if not allowed:
		return False
	return doc.get("parish") in allowed or doc.get("village") in allowed


def admin_area_query_conditions(user: str | None = None, doctype: str | None = None) -> str:
	user = user or frappe.session.user
	if is_privileged(user):
		return ""

	allowed = get_allowed_area_names(user)
	if allowed is None:
		return ""
	return "" if allowed else "1=0"


def admin_area_has_permission(doc=None, ptype=None, user=None, debug=False) -> bool:
	user = user or frappe.session.user
	if is_privileged(user):
		return True
	if doc is None:
		return False

	allowed = get_allowed_area_names(user)
	if allowed is None:
		return True
	if not allowed:
		return False
	if doc.is_new() if hasattr(doc, "is_new") else False:
		return doc.get("parent_admin_area") in allowed
	return doc.get("name") in allowed


def area_assignment_query_conditions(user: str | None = None, doctype: str | None = None) -> str:
	user = user or frappe.session.user
	if is_privileged(user):
		return ""

	allowed = get_allowed_area_names(user)
	if allowed is None:
		return ""
	return _in_clause("`tabArea Assignment`.`admin_area`", allowed) or "1=0"


def area_assignment_has_permission(doc=None, ptype=None, user=None, debug=False) -> bool:
	user = user or frappe.session.user
	if is_privileged(user):
		return True
	if doc is None:
		return False

	allowed = get_allowed_area_names(user)
	if allowed is None:
		return True
	return bool(allowed) and doc.get("admin_area") in allowed


def _assignment_active(assignment) -> bool:
	active_from = assignment.active_from
	active_to = assignment.active_to
	current = getdate(today())
	return getdate(active_from) <= current and (not active_to or getdate(active_to) >= current)


def _in_clause(field: str, values: set[str] | None) -> str:
	if values is None:
		return ""
	if not values:
		return "1=0"
	escaped = ", ".join(frappe.db.escape(value) for value in sorted(values))
	return f"{field} in ({escaped})"


def _remove_admin_area_permissions(user: str) -> None:
	for row in frappe.get_all(
		"User Permission",
		filters={"user": user, "allow": "Admin Area"},
		pluck="name",
	):
		frappe.delete_doc("User Permission", row, ignore_permissions=True)
	frappe.clear_cache(user=user)
