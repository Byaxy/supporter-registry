import frappe
from frappe import _
from frappe.utils import add_to_date, getdate, now_datetime

from supporter_registry.api.v1.common import require_login
from supporter_registry.permissions import (
	can_view_dashboards,
	get_allowed_area_names,
	get_area_scope_names,
)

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
AREA_LEVELS = {"district": 1, "constituency": 2, "sub_county": 3, "parish": 4, "village": 5}


@frappe.whitelist(methods=["GET", "POST"])
def summary(area: str | None = None) -> dict:
	user = _dashboard_user()
	scope_sql, params = _scope_sql(user, area)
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


@frappe.whitelist(methods=["GET", "POST"])
def trend(weeks: int = 12, area: str | None = None) -> dict:
	user = _dashboard_user()
	scope_sql, params = _scope_sql(user, area)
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


@frappe.whitelist(methods=["GET", "POST"])
def breakdown(
	field: str = "support_level",
	area_level: str | None = None,
	area: str | None = None,
) -> dict:
	user = _dashboard_user()
	if field not in BREAKDOWN_FIELDS:
		frappe.throw(_("Invalid breakdown field."), frappe.ValidationError)
	if area_level and area_level not in AREA_FIELDS:
		frappe.throw(_("Invalid area level."), frappe.ValidationError)

	scope_sql, params = _scope_sql(user, area)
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


@frappe.whitelist(methods=["GET", "POST"])
def coverage(area: str | None = None, area_level: str | None = None) -> dict:
	user = _dashboard_user()
	if area_level and area_level not in AREA_FIELDS:
		frappe.throw(_("Invalid area level."), frappe.ValidationError)

	scope = get_area_scope_names(user, area)
	villages = _villages_in_scope(scope)
	if not villages:
		return _empty_coverage()

	covered = _covered_villages(villages)
	minimum = _min_aggregate_count()
	overall = _coverage_values(covered, villages, minimum)
	overall["rows"] = _coverage_rows(scope, villages, area_level, minimum)
	return overall


@frappe.whitelist(methods=["GET", "POST"])
def quality(area: str | None = None) -> dict:
	user = _dashboard_user()
	scope_sql, params = _scope_sql(user, area)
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


@frappe.whitelist(methods=["GET", "POST"])
def activity(area: str | None = None) -> dict:
	user = _dashboard_user()
	scope_sql, params = _scope_sql(user, area, table="s")
	if scope_sql == "1=0":
		return {"rows": []}

	cutoff_7 = add_to_date(now_datetime(), days=-7)
	cutoff_30 = add_to_date(now_datetime(), days=-30)
	supporters = frappe.db.sql(
		f"""
		select
			s.captured_by as agent,
			sum(case when s.captured_at >= %s then 1 else 0 end) as captured_7d,
			count(*) as captured_30d,
			max(s.captured_at) as last_captured
		from `tabSupporter` s
		where {_and(scope_sql, "s.status != 'Withdrawn'", "s.captured_at >= %s")}
		group by s.captured_by
		""",
		[cutoff_7, *params, cutoff_30],
		as_dict=True,
	)
	interactions = frappe.db.sql(
		f"""
		select
			i.owner as agent,
			sum(case when i.occurred_at >= %s then 1 else 0 end) as interactions_7d,
			count(*) as interactions_30d,
			max(i.occurred_at) as last_interaction
		from `tabInteraction` i
		join `tabSupporter` s on s.name = i.supporter
		where {_and(scope_sql, "s.status != 'Withdrawn'", "i.occurred_at >= %s")}
		group by i.owner
		""",
		[cutoff_7, *params, cutoff_30],
		as_dict=True,
	)

	agents = {}
	for row in supporters:
		if not row.agent:
			continue
		agents[row.agent] = {
			"agent": row.agent,
			"captured_7d": int(row.captured_7d or 0),
			"captured_30d": int(row.captured_30d or 0),
			"interactions_7d": 0,
			"interactions_30d": 0,
			"last_activity": row.last_captured,
		}
	for row in interactions:
		if not row.agent:
			continue
		entry = agents.setdefault(
			row.agent,
			{
				"agent": row.agent,
				"captured_7d": 0,
				"captured_30d": 0,
				"interactions_7d": 0,
				"interactions_30d": 0,
				"last_activity": None,
			},
		)
		entry["interactions_7d"] = int(row.interactions_7d or 0)
		entry["interactions_30d"] = int(row.interactions_30d or 0)
		if row.last_interaction and (
			not entry["last_activity"] or row.last_interaction > entry["last_activity"]
		):
			entry["last_activity"] = row.last_interaction

	minimum = _min_aggregate_count()
	rows = []
	for entry in agents.values():
		total = entry["captured_30d"] + entry["interactions_30d"]
		if total < minimum:
			continue
		entry["total_30d"] = total
		entry["full_name"] = frappe.db.get_value("User", entry["agent"], "full_name") or entry["agent"]
		entry["last_activity"] = str(entry["last_activity"]) if entry["last_activity"] else None
		rows.append(entry)
	rows.sort(key=lambda row: row["total_30d"], reverse=True)
	return {"rows": rows}


def _dashboard_user() -> str:
	user = require_login()
	if not can_view_dashboards(user):
		frappe.throw(_("You cannot view dashboards."), frappe.PermissionError)
	return user


def _scope_sql(user: str, area: str | None = None, table: str = "`tabSupporter`") -> tuple[str, list]:
	scope = get_area_scope_names(user, area)
	if scope is None:
		return "", []
	if not scope:
		return "1=0", []
	placeholders = ", ".join(["%s"] * len(scope))
	return f"{table}.`village` in ({placeholders})", sorted(scope)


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


def _covered_villages(villages: set[str]) -> set[str]:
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
	return covered


def _coverage_values(covered: set[str], villages: set[str], minimum: int) -> dict:
	if len(villages) < minimum:
		return {"covered": None, "total": None, "percent": None, "suppressed": True}
	count = len(covered)
	return {
		"covered": count,
		"total": len(villages),
		"percent": round((count / len(villages)) * 100, 2) if villages else None,
		"suppressed": False,
	}


def _coverage_rows(
	scope: set[str] | None, villages: set[str], area_level: str | None, minimum: int
) -> list[dict]:
	if not area_level:
		return []

	filters = {"level": AREA_LEVELS[area_level], "status": "Active"}
	if scope is not None:
		filters["name"] = ["in", sorted(scope)]
	areas = frappe.get_all(
		"Admin Area",
		filters=filters,
		fields=["name", "area_name", "level"],
		order_by="lft asc",
		ignore_permissions=True,
	)

	covered_all = _covered_villages(villages)
	rows = []
	for area in areas:
		child_villages = {
			name for name in frappe.db.get_descendants("Admin Area", area.name) if name in villages
		} | ({area.name} if area.name in villages else set())
		if len(child_villages) < minimum:
			rows.append(
				{
					"area": area.name,
					"area_name": area.area_name,
					"covered": None,
					"total": None,
					"percent": None,
					"suppressed": True,
				}
			)
			continue
		covered = len(child_villages & covered_all)
		rows.append(
			{
				"area": area.name,
				"area_name": area.area_name,
				"covered": covered,
				"total": len(child_villages),
				"percent": round((covered / len(child_villages)) * 100, 2),
				"suppressed": False,
			}
		)
	return rows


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


def _empty_coverage() -> dict:
	return {
		"covered": None,
		"total": None,
		"percent": None,
		"suppressed": True,
		"rows": [],
	}
