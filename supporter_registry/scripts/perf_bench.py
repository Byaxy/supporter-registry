import json
import statistics
import time
from pathlib import Path

import frappe

from supporter_registry.api.v1 import dashboards, exports, field, followups, interactions, review, supporters

STATE_PATH = Path("/tmp/perf_seed_state.json")


def run(rounds: int = 3) -> dict:
	if not frappe.conf.developer_mode:
		frappe.throw("Performance benchmark is only allowed in developer mode.")
	rounds = max(int(rounds), 1)
	if not STATE_PATH.exists():
		frappe.throw("Run the performance seed first.")
	state = json.loads(STATE_PATH.read_text())
	areas = state["areas"]
	coordinator_phone = "+256799000101"
	analyst_phone = "+256799000102"
	cm_phone = "+256799000103"
	agent_phone = "+256799000001"
	coordinator = frappe.db.get_value("User", {"mobile_no": coordinator_phone}, "name")
	analyst = frappe.db.get_value("User", {"mobile_no": analyst_phone}, "name")
	cm = frappe.db.get_value("User", {"mobile_no": cm_phone}, "name")
	agent = frappe.db.get_value("User", {"mobile_no": agent_phone}, "name")
	parish = next(row["parish"] for row in areas if row["parish"])
	sub_county = areas[0]["sub_county"]
	village = areas[0]["name"]
	results = {}

	def measure(name, fn, user=None):
		values = []
		for _ in range(rounds):
			if user:
				frappe.set_user(user)
			else:
				frappe.set_user("Administrator")
			start = time.perf_counter()
			fn()
			values.append((time.perf_counter() - start) * 1000)
		frappe.set_user("Administrator")
		results[name] = {
			"min_ms": round(min(values), 2),
			"median_ms": round(statistics.median(values), 2),
			"max_ms": round(max(values), 2),
		}

	measure(
		"supporters_list_page",
		lambda: supporters.list_supporters(page=1, page_size=20),
		coordinator,
	)
	measure(
		"supporters_list_search",
		lambda: supporters.list_supporters(page=1, page_size=20, search="Perf Seed Supporter 050000"),
		coordinator,
	)
	measure(
		"supporters_list_area",
		lambda: supporters.list_supporters(page=1, page_size=20, area=sub_county),
		coordinator,
	)
	measure("review_queue_unverified", lambda: review.queue("unverified"), coordinator)
	measure("review_queue_possible_duplicates", lambda: review.queue("possible_duplicates"), coordinator)
	measure("dashboard_summary", lambda: dashboards.summary(), analyst)
	measure("dashboard_trend", lambda: dashboards.trend(), analyst)
	measure("dashboard_breakdown", lambda: dashboards.breakdown("support_level"), analyst)
	measure("dashboard_coverage", lambda: dashboards.coverage(area_level="sub_county"), analyst)
	measure("dashboard_quality", lambda: dashboards.quality(), analyst)
	measure("dashboard_activity", lambda: dashboards.activity(), analyst)
	measure("field_home", lambda: field.home(), agent)
	measure("followups_list", lambda: followups.list_followups(), agent)
	measure(
		"interactions_list",
		lambda: interactions.list_interactions(
			supporter=f"SUP-PERF-{state['count']:06d}",
			page=1,
			page_size=20,
		),
		coordinator,
	)
	measure(
		"export_excel_5k",
		lambda: exports.export_supporters(
			{
				"format": "Excel",
				"purpose": "Perf Benchmark Excel",
				"area": parish,
			}
		),
		cm,
	)
	results["query_plans"] = _query_plans(village)
	results["seed"] = {
		"supporters": state["count"],
		"interactions": state["interactions"],
		"seed_seconds": state["seconds"],
	}
	return results


def _query_plans(village: str) -> dict:
	plans = {}
	queries = {
		"supporter_list": (
			"explain select name from `tabSupporter` "
			"where village = %s and status != 'Withdrawn' order by modified desc limit 20",
			(village,),
		),
		"review_possible_duplicates": (
			"explain select name from `tabSupporter` "
			"where status = 'Pending Review' and duplicate_score >= %s limit 20",
			(0.85,),
		),
		"dashboard_trend": (
			"explain select YEARWEEK(captured_at, 1), count(*) from `tabSupporter` "
			"where captured_at >= date_sub(now(), interval 52 week) group by YEARWEEK(captured_at, 1)",
			(),
		),
		"activity_capture": (
			"explain select captured_by, count(*) from `tabSupporter` "
			"where captured_at >= date_sub(now(), interval 30 day) group by captured_by",
			(),
		),
	}
	for name, (query, params) in queries.items():
		plans[name] = frappe.db.sql(query, params, as_dict=True)
	return plans
