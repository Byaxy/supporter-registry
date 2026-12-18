import frappe
from frappe import _

from supporter_registry.permissions import has_area_access, is_privileged


def parse_write(payload=None, *, require_client_uuid: bool = False) -> dict:
	if not payload:
		frappe.throw(_("Request payload is required."), frappe.ValidationError)
	if isinstance(payload, str):
		payload = frappe.parse_json(payload)
	if not isinstance(payload, dict):
		frappe.throw(_("Invalid request payload."), frappe.ValidationError)

	data = payload.get("data", payload)
	if not isinstance(data, dict):
		frappe.throw(_("Payload data must be an object."), frappe.ValidationError)

	client_uuid = payload.get("client_uuid") or data.get("client_uuid")
	if require_client_uuid and not client_uuid:
		frappe.throw(_("client_uuid is required."), frappe.ValidationError)
	if client_uuid:
		data = dict(data)
		data["client_uuid"] = client_uuid

	return {
		"op_id": payload.get("op_id"),
		"client_uuid": client_uuid,
		"base_modified": payload.get("base_modified"),
		"data": data,
	}


def require_login() -> str:
	user = frappe.session.user
	if not user or user == "Guest":
		frappe.throw(_("Login required."), frappe.PermissionError)
	return user


def require_roles(roles: set[str]) -> None:
	require_login()
	if not roles.intersection(frappe.get_roles()):
		frappe.throw(_("You are not allowed to perform this action."), frappe.PermissionError)


def require_area_in_scope(area: str | None, user: str | None = None) -> None:
	if not area:
		frappe.throw(_("Area is required."), frappe.ValidationError)
	if not has_area_access(user, area):
		frappe.throw(_("You do not have access to this area."), frappe.PermissionError)


def doc_response(doc, status: str = "ok", existing: str | None = None) -> dict:
	response = {
		"status": status,
		"doc": doc.as_dict() if hasattr(doc, "as_dict") else doc,
		"server_modified": str(doc.modified) if hasattr(doc, "modified") else None,
	}
	if existing:
		response["existing"] = existing
	return response


def page_values(page: int = 1, page_size: int = 20, max_page_size: int = 100) -> tuple[int, int]:
	page = max(int(page or 1), 1)
	page_size = min(max(int(page_size or 20), 1), max_page_size)
	return page, page_size


def is_guest() -> bool:
	return frappe.session.user in (None, "", "Guest")


def assert_not_guest() -> None:
	if is_guest():
		frappe.throw(_("Login required."), frappe.PermissionError)


def assert_privileged_or_roles(roles: set[str]) -> None:
	if is_privileged(frappe.session.user):
		return
	require_roles(roles)


def log_bulk_view(
	action: str,
	filters: dict,
	row_count: int,
	reference_doctype: str = "Supporter",
) -> None:
	frappe.get_doc(
		{
			"doctype": "Registry Audit Log",
			"user": frappe.session.user,
			"action": action,
			"reference_doctype": reference_doctype,
			"filters": frappe.as_json(filters or {}),
			"row_count": int(row_count or 0),
			"ip": getattr(frappe.local, "request_ip", None),
		}
	).insert(ignore_permissions=True)
