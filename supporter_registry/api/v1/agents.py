import frappe
from frappe import _
from frappe.utils import getdate, today

from supporter_registry.api.v1.common import (
	page_values,
	parse_write,
	require_area_in_scope,
	require_login,
)
from supporter_registry.auth import APP_ROLES
from supporter_registry.permissions import (
	can_manage_agents,
	get_area_scope_names,
)

ASSIGNMENT_FIELDS = [
	"name",
	"user",
	"admin_area",
	"scope_role",
	"active_from",
	"active_to",
	"assigned_by",
	"modified",
]


@frappe.whitelist(methods=["GET", "POST"])
def assignments(area: str | None = None, page: int = 1, page_size: int = 20) -> dict:
	user = _manager()
	page, page_size = page_values(page, page_size)
	scope = get_area_scope_names(user, area)
	if scope is not None and not scope:
		return {"rows": [], "page": page, "page_size": page_size}

	filters = {}
	if scope is not None:
		filters["admin_area"] = ["in", sorted(scope)]

	rows = frappe.get_list(
		"Area Assignment",
		fields=ASSIGNMENT_FIELDS,
		filters=filters,
		order_by="modified desc",
		limit_start=(page - 1) * page_size,
		limit_page_length=page_size,
	)
	for row in rows:
		row["full_name"] = frappe.db.get_value("User", row.user, "full_name") or row.user
		row["area_name"] = frappe.db.get_value("Admin Area", row.admin_area, "area_name") or row.admin_area
		row["active_from"] = str(row.active_from) if row.active_from else None
		row["active_to"] = str(row.active_to) if row.active_to else None
		row["active"] = _is_active(row)
	return {"rows": rows, "page": page, "page_size": page_size}


@frappe.whitelist(methods=["POST"])
def create_assignment(payload: str | dict) -> dict:
	_manager()
	data = parse_write(payload)["data"]
	user = _validated_user(data.get("user"))
	area = _validated_area(data.get("admin_area"))
	role = _validated_role(data.get("scope_role"))
	active_from = _date(data.get("active_from")) or getdate(today())
	active_to = _date(data.get("active_to"))

	doc = frappe.get_doc(
		{
			"doctype": "Area Assignment",
			"user": user,
			"admin_area": area,
			"scope_role": role,
			"active_from": active_from,
			"active_to": active_to,
			"assigned_by": frappe.session.user,
		}
	)
	doc.insert()
	return _assignment_response(doc)


@frappe.whitelist(methods=["POST"])
def update_assignment(name: str, payload: str | dict) -> dict:
	_manager()
	doc = frappe.get_doc("Area Assignment", name)
	if not frappe.has_permission("Area Assignment", "write", doc=doc):
		frappe.throw(_("You cannot update this assignment."), frappe.PermissionError)

	data = parse_write(payload)["data"]
	if "user" in data:
		doc.user = _validated_user(data.get("user"))
	if "admin_area" in data:
		doc.admin_area = _validated_area(data.get("admin_area"))
	if "scope_role" in data:
		doc.scope_role = _validated_role(data.get("scope_role"))
	if "active_from" in data:
		doc.active_from = _date(data.get("active_from")) or getdate(today())
	if "active_to" in data:
		doc.active_to = _date(data.get("active_to"))
	doc.save()
	return _assignment_response(doc)


@frappe.whitelist(methods=["POST"])
def delete_assignment(name: str) -> dict:
	_manager()
	doc = frappe.get_doc("Area Assignment", name)
	if not frappe.has_permission("Area Assignment", "delete", doc=doc):
		frappe.throw(_("You cannot delete this assignment."), frappe.PermissionError)
	doc.delete()
	return {"status": "ok"}


@frappe.whitelist(methods=["GET", "POST"])
def search_users(q: str | None = None) -> dict:
	_manager()
	users = {
		row.parent
		for row in frappe.get_all(
			"Has Role",
			filters={"role": ["in", list(APP_ROLES)]},
			fields=["parent"],
			ignore_permissions=True,
		)
	}
	if not users:
		return {"users": []}

	filters = [
		["User", "name", "in", sorted(users)],
		["User", "enabled", "=", 1],
	]
	or_filters = []
	term = (q or "").strip()
	if term:
		like = f"%{term}%"
		or_filters = [
			["User", "full_name", "like", like],
			["User", "name", "like", like],
			["User", "mobile_no", "like", like],
		]
	rows = frappe.get_all(
		"User",
		fields=["name", "full_name", "mobile_no", "username"],
		filters=filters,
		or_filters=or_filters,
		order_by="full_name asc",
		limit_page_length=20,
		ignore_permissions=True,
	)
	return {"users": rows}


def _manager() -> str:
	user = require_login()
	if not can_manage_agents(user):
		frappe.throw(_("You cannot manage agents."), frappe.PermissionError)
	return user


def _validated_user(user: str | None) -> str:
	user = (user or "").strip()
	if not user or not frappe.db.exists("User", user):
		frappe.throw(_("Select a valid user."), frappe.ValidationError)
	if not frappe.db.get_value("User", user, "enabled"):
		frappe.throw(_("This user is disabled."), frappe.ValidationError)
	return user


def _validated_area(area: str | None) -> str:
	area = (area or "").strip()
	require_area_in_scope(area)
	status = frappe.db.get_value("Admin Area", area, "status")
	if status != "Active":
		frappe.throw(_("Select an active area."), frappe.ValidationError)
	return area


def _validated_role(role: str | None) -> str:
	role = (role or "").strip()
	if role not in APP_ROLES:
		frappe.throw(_("Select a valid scope role."), frappe.ValidationError)
	return role


def _date(value: str | None):
	return getdate(value) if value else None


def _is_active(row: dict) -> bool:
	current = getdate(today())
	active_from = getdate(row.get("active_from")) if row.get("active_from") else None
	active_to = getdate(row.get("active_to")) if row.get("active_to") else None
	return bool(active_from and active_from <= current and (not active_to or active_to >= current))


def _assignment_response(doc) -> dict:
	return {
		"status": "ok",
		"doc": {
			"name": doc.name,
			"user": doc.user,
			"full_name": frappe.db.get_value("User", doc.user, "full_name") or doc.user,
			"admin_area": doc.admin_area,
			"area_name": frappe.db.get_value("Admin Area", doc.admin_area, "area_name") or doc.admin_area,
			"scope_role": doc.scope_role,
			"active_from": str(doc.active_from) if doc.active_from else None,
			"active_to": str(doc.active_to) if doc.active_to else None,
			"assigned_by": doc.assigned_by,
		},
	}
