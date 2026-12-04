import frappe
from frappe import _

from supporter_registry.api.v1.common import require_login
from supporter_registry.permissions import get_allowed_area_names


@frappe.whitelist(methods=["GET", "POST"])
def tree(include_retired: int = 0) -> dict:
	return {"areas": _area_rows(include_retired=bool(int(include_retired)))}


@frappe.whitelist(methods=["GET", "POST"])
def search(q: str | None = None, include_retired: int = 0) -> dict:
	text = (q or "").strip().casefold()
	rows = _area_rows(include_retired=bool(int(include_retired)))
	if text:
		rows = [row for row in rows if text in row["area_name"].casefold() or text in row["code"].casefold()]
	return {"areas": rows}


def _area_rows(include_retired: bool = False) -> list[dict]:
	user = require_login()
	allowed = get_allowed_area_names(user)
	if allowed is not None and not allowed:
		return []

	filters = {} if include_retired else {"status": "Active"}
	rows = frappe.get_all(
		"Admin Area",
		fields=[
			"name",
			"area_name",
			"code",
			"parent_admin_area",
			"level",
			"unit_type",
			"status",
		],
		filters=filters,
		order_by="lft asc",
		ignore_permissions=True,
	)
	by_name = {row.name: row for row in rows}

	if allowed is None:
		visible = set(by_name)
	else:
		visible = set()
		for name in allowed:
			node = by_name.get(name)
			while node:
				visible.add(node.name)
				if not node.parent_admin_area:
					break
				node = by_name.get(node.parent_admin_area)

	result = []
	for row in rows:
		if row.name not in visible:
			continue
		in_scope = allowed is None or row.name in allowed
		result.append(
			{
				"name": row.name,
				"area_name": row.area_name,
				"code": row.code,
				"parent_admin_area": row.parent_admin_area,
				"level": row.level,
				"unit_type": row.unit_type,
				"status": row.status,
				"in_scope": in_scope,
				"selectable": in_scope and row.status == "Active",
			}
		)
	return result


@frappe.whitelist(methods=["GET", "POST"])
def stations(village: str | None = None) -> dict:
	user = require_login()
	allowed = get_allowed_area_names(user)
	if allowed is not None and not allowed:
		return {"stations": []}

	rows = frappe.get_all(
		"Polling Station",
		filters={"status": "Active"},
		fields=["name", "station_name", "code", "parish", "village"],
		order_by="station_name asc",
		ignore_permissions=True,
	)

	if village:
		area = frappe.db.get_value(
			"Admin Area", village, ["parent_admin_area", "level", "unit_type"], as_dict=True
		)
		if not area or area.level != 5 or area.unit_type not in ("Village", "Zone"):
			frappe.throw(_("Select a valid village."), frappe.ValidationError)
		if allowed is not None and village not in allowed:
			frappe.throw(_("You do not have access to this village."), frappe.PermissionError)
		rows = [
			row
			for row in rows
			if row.village == village or (not row.village and row.parish == area.parent_admin_area)
		]
	elif allowed is not None:
		rows = [row for row in rows if row.parish in allowed or row.village in allowed]

	return {"stations": rows}
