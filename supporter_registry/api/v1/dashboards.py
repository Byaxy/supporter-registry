import frappe
from frappe import _
from frappe.utils import add_to_date, getdate, now_datetime

from supporter_registry.api.v1.common import require_login
from supporter_registry.permissions import can_view_dashboards, get_allowed_area_names

ACTIVE_STATUSES = ("Pending Review", "Verified")
BREAKDOWN_FIELDS = {
	"support_level",
	"sex",
	"age_bracket",
	"registered_voter",
	"education_level",
	"occupation",
}
AREA_FIELDS = {"village", "parish", "sub_county", "constituency", "district"}


@frappe.whitelist(methods=["GET"])
def summary() -> dict:
	user = _dashboard_user()
	scope_sql, params = _scope_sql(user)
	if scope_sql == "1=0":
		return _empty_summary()

	rows = frappe.db.sql(
		f"""
		select status, count(*) as count
		from `tabSupporter`
		where {_and(scope_sql)}
		group by status
		""",
		params,
		as_dict=True,
	)
	counts = {row.status: row.count for row in rows}
	return {
		"total_active": counts.get("Pending Review", 0) + counts.get("Verified", 0),
		"pending_review": counts.get("Pending Review", 0),
		"verified": counts.get("Verified", 0),
		"duplicates": counts.get("Duplicate", 0),
		"withdrawn": counts.get("Withdrawn", 0),
	}


@frappe.whitelist(methods=["GET"])
def trend(weeks: int = 12) -> dict:
	user = _dashboard_user()
	scope_sql, params = _scope_sql(user)
	if scope_sql == "1=0":
		return {"rows": []}

	weeks = min(max(int(weeks or 12), 1), 52)
	start = add_to_date(now_datetime(), weeks=-weeks)
	rows = frappe.db.sql(
		f"""
		select YEARWEEK(captured_at, 1) as week, count(*) as count
		from `tabSupporter`
		where {_and(scope_sql, "`tabSupporter`.`captured_at` >= %s")}
		group by YEARWEEK(captured_at, 1)
		order by week asc
		""",
		[*params, start],
		as_dict=True,
	)
	cumulative = 0
	out = []
	for row in rows:
		cumulative += row.count
		out.append({"week": row.week, "count": row.count, "cumulative": cumulative})
	return {"rows": out}


@frappe.whitelist(methods=["GET"])
def breakdown(field: str = "support_level", area_level: str | None = None) -> dict:
	user = _dashboard_user()
	if field not in BREAKDOWN_FIELDS:
		frappe.throw(_("Invalid breakdown field."), frappe.ValidationError)
	if area_level and area_level not in AREA_FIELDS:
		frappe.throw(_("Invalid area level."), frappe.ValidationError)

	scope_sql, params = _scope_sql(user)
	if scope_sql == "1=0":
		return {"rows": []}

	group_field = f"`tabSupporter`.`{field}`"
	if area_level:
		group_field = f"`tabSupporter`.`{area_level}`, {group_field}"
		select_fields = (
			f"`tabSupporter`.`{area_level}` as area, `tabSupporter`.`{field}` as label, count(*) as count"
		)
	else:
		select_fields = f"`tabSupporter`.`{field}` as label, count(*) as count"

	rows = frappe.db.sql(
		f"""
		select {select_fields}
		from `tabSupporter`
		where {_and(scope_sql, "`tabSupporter`.`status` in ('Pending Review', 'Verified')")}
		group by {group_field}
		order by count desc
		""",
		params,
		as_dict=True,
	)
	return {"rows": _suppress_rows(rows)}


@frappe.whitelist(methods=["GET"])
def coverage() -> dict:
	user = _dashboard_user()
	allowed = get_allowed_area_names(user)
	villages = _villages_in_scope(allowed)
	if not villages:
		return {"covered": None, "total": None, "percent": None, "suppressed": True}

	covered = set()
	for assignment in frappe.get_all(
		"Area Assignment",
		filters={"scope_role": "Field Agent"},
		fields=["admin_area", "active_from", "active_to"],
		ignore_permissions=True,
	):
		if not _active_assignment(assignment):
			continue
		area = assignment.admin_area
		if area in villages:
			covered.add(area)
		covered.update(name for name in frappe.db.get_descendants("Admin Area", area) if name in villages)

	count = len(covered)
	minimum = _min_aggregate_count()
	if len(villages) < minimum:
		return {"covered": None, "total": None, "percent": None, "suppressed": True}
	return {
		"covered": count,
		"total": len(villages),
		"percent": round((count / len(villages)) * 100, 2),
		"suppressed": False,
	}


@frappe.whitelist(methods=["GET"])
def quality() -> dict:
	user = _dashboard_user()
	scope_sql, params = _scope_sql(user)
	if scope_sql == "1=0":
		return {
			"missing_phone": 0,
			"missing_polling_station": 0,
			"open_duplicates": 0,
			"paper_entries": 0,
			"oldest_unsynced": None,
		}

	row = frappe.db.sql(
		f"""
		select
			coalesce(sum(case when ifnull(phone, '') = '' then 1 else 0 end), 0) as missing_phone,
			coalesce(sum(case when ifnull(polling_station, '') = '' then 1 else 0 end), 0) as missing_polling_station,
			coalesce(sum(case when status = 'Duplicate' then 1 else 0 end), 0) as open_duplicates,
			coalesce(sum(case when capture_mode = 'Paper' then 1 else 0 end), 0) as paper_entries,
			min(case when synced_at is null then captured_at end) as oldest_unsynced
		from `tabSupporter`
		where {_and(scope_sql, "`tabSupporter`.`status` != 'Withdrawn'")}
		""",
		params,
		as_dict=True,
	)[0]
	row["oldest_unsynced"] = str(row["oldest_unsynced"]) if row["oldest_unsynced"] else None
	return row


def _dashboard_user() -> str:
	user = require_login()
	if not can_view_dashboards(user):
		frappe.throw(_("You cannot view dashboards."), frappe.PermissionError)
	return user


def _scope_sql(user: str) -> tuple[str, list]:
	allowed = get_allowed_area_names(user)
	if allowed is None:
		return "", []
	if not allowed:
		return "1=0", []
	placeholders = ", ".join(["%s"] * len(allowed))
	return f"`tabSupporter`.`village` in ({placeholders})", sorted(allowed)


def _and(*conditions: str) -> str:
	parts = [condition for condition in conditions if condition]
	return " and ".join(parts) if parts else "1=1"


def _suppress_rows(rows: list[dict]) -> list[dict]:
	minimum = _min_aggregate_count()
	return [row for row in rows if int(row.get("count") or 0) >= minimum]


def _min_aggregate_count() -> int:
	return int(frappe.db.get_single_value("Registry Settings", "min_aggregate_count") or 5)


def _villages_in_scope(allowed: set[str] | None) -> set[str]:
	filters = {"level": 5, "status": "Active"}
	if allowed is not None:
		if not allowed:
			return set()
		filters["name"] = ["in", sorted(allowed)]
	return set(frappe.get_all("Admin Area", filters=filters, pluck="name", ignore_permissions=True))


def _active_assignment(assignment) -> bool:
	current = getdate(now_datetime())
	return getdate(assignment.active_from) <= current and (
		not assignment.active_to or getdate(assignment.active_to) >= current
	)


def _empty_summary() -> dict:
	return {
		"total_active": 0,
		"pending_review": 0,
		"verified": 0,
		"duplicates": 0,
		"withdrawn": 0,
	}
