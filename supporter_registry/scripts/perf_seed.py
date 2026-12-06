import json
import random
import time
from datetime import datetime, timedelta
from pathlib import Path

import frappe
from frappe.utils import today

from supporter_registry.api.v1.admin import create_agent

PREFIX = "Perf Seed"
SUPPORTER_PREFIX = "SUP-PERF-"
INTERACTION_PREFIX = "INT-PERF-"
PASSWORD = "PerfPass-43A1W"
DEFAULT_COUNT = 100_000
DEFAULT_INTERACTIONS = 30_000
STATE_PATH = Path("/tmp/perf_seed_state.json")
AGENT_PHONES = [f"+2567990000{i:02d}" for i in range(1, 11)]
COORDINATOR_PHONE = "+256799000101"
ANALYST_PHONE = "+256799000102"
CAMPAIGN_MANAGER_PHONE = "+256799000103"


def run(action: str = "seed", count: int = DEFAULT_COUNT, interactions: int = DEFAULT_INTERACTIONS) -> dict:
	if not frappe.conf.developer_mode:
		frappe.throw("Performance seed is only allowed in developer mode.")
	if action == "cleanup":
		return cleanup()
	if action != "seed":
		frappe.throw("Action must be seed or cleanup.")

	count = int(count)
	interactions = int(interactions)
	if count <= 0 or interactions < 0:
		frappe.throw("Count must be positive and interactions cannot be negative.")
	if frappe.db.sql(
		"select 1 from `tabSupporter` where name like %s limit 1",
		(f"{SUPPORTER_PREFIX}%",),
	):
		frappe.throw("Performance data already exists. Run cleanup first.")

	random.seed(20261205)
	frappe.set_user("Administrator")
	start = time.perf_counter()
	consent, created_consent = _consent()
	areas = _areas()
	users = _users()
	users["consent"] = consent
	for index, agent in enumerate(users["agents"]):
		_assign(agent, areas[index]["name"], "Field Agent")
	_assign(users["coordinator"], areas[0]["sub_county"], "Area Coordinator")
	_assign(users["analyst"], areas[0]["district"], "Analyst")
	_assign(users["campaign_manager"], areas[0]["district"], "Campaign Manager")
	_supporters(count, areas, users)
	_interactions(interactions, count, users["agents"])
	frappe.db.commit()
	state = {
		"count": count,
		"interactions": interactions,
		"password": PASSWORD,
		"consent": consent,
		"created_consent": created_consent,
		"areas": areas,
		"users": users,
		"seconds": round(time.perf_counter() - start, 2),
	}
	STATE_PATH.write_text(json.dumps(state, indent=2))
	return state


def cleanup() -> dict:
	frappe.set_user("Administrator")
	supporters = _count("tabSupporter", "name", f"{SUPPORTER_PREFIX}%")
	interactions = _count("tabInteraction", "name", f"{INTERACTION_PREFIX}%")
	frappe.db.sql("delete from `tabInteraction` where name like %s", (f"{INTERACTION_PREFIX}%",))
	frappe.db.sql("delete from `tabSupporter` where name like %s", (f"{SUPPORTER_PREFIX}%",))

	for log in frappe.get_all(
		"Export Log",
		filters={"purpose": ["like", "Perf Benchmark%"]},
		fields=["name", "file"],
	):
		if log.file:
			file_name = frappe.db.get_value("File", {"file_url": log.file}, "name")
			if file_name:
				frappe.delete_doc("File", file_name, force=True, ignore_permissions=True)
		frappe.delete_doc("Export Log", log.name, force=True, ignore_permissions=True)

	users = frappe.get_all("User", filters={"full_name": ["like", f"{PREFIX}%"]}, pluck="name")
	if users:
		placeholders = ", ".join(["%s"] * len(users))
		frappe.db.sql(f"delete from `tabArea Assignment` where user in ({placeholders})", tuple(users))
		frappe.db.sql(f"delete from `tabUser Permission` where user in ({placeholders})", tuple(users))
	for user in users:
		if frappe.db.exists("User", user):
			frappe.delete_doc("User", user, force=True, ignore_permissions=True)

	for name in frappe.get_all(
		"Admin Area",
		filters={"area_name": ["like", f"{PREFIX}%"]},
		pluck="name",
		order_by="lft desc",
	):
		frappe.delete_doc("Admin Area", name, force=True, ignore_permissions=True)

	for name in frappe.get_all(
		"Consent Text",
		filters={"version": ["like", "perf-seed-%"]},
		pluck="name",
	):
		frappe.delete_doc("Consent Text", name, force=True, ignore_permissions=True)

	frappe.db.commit()
	if STATE_PATH.exists():
		STATE_PATH.unlink()
	return {"supporters_deleted": supporters, "interactions_deleted": interactions}


def _count(table: str, field: str, pattern: str) -> int:
	return int(
		frappe.db.sql(
			f"select count(*) from `{table}` where `{field}` like %s",
			(pattern,),
		)[0][0]
	)


def _consent():
	active = frappe.db.get_value("Consent Text", {"is_active": 1}, "name")
	if active:
		return active, None
	doc = frappe.get_doc(
		{
			"doctype": "Consent Text",
			"version": f"perf-seed-{frappe.generate_hash(length=8)}",
			"effective_from": today(),
			"is_active": 1,
			"text": "<p>Synthetic performance test consent.</p>",
		}
	)
	doc.insert()
	return doc.name, doc.name


def _area(name: str, unit_type: str, parent: str | None = None):
	return frappe.get_doc(
		{
			"doctype": "Admin Area",
			"code": f"PERF-{frappe.generate_hash(length=10)}",
			"area_name": name,
			"parent_admin_area": parent,
			"unit_type": unit_type,
			"status": "Active",
		}
	).insert()


def _areas() -> list[dict]:
	district = _area(f"{PREFIX} District", "District")
	rows = []
	for county_index in range(3):
		county = _area(f"{PREFIX} County {county_index + 1}", "County", district.name)
		for sub_index in range(2):
			sub_county = _area(
				f"{PREFIX} Sub-county {county_index + 1}-{sub_index + 1}",
				"Sub-county",
				county.name,
			)
			for parish_index in range(3):
				parish = _area(
					f"{PREFIX} Parish {county_index + 1}-{sub_index + 1}-{parish_index + 1}",
					"Parish",
					sub_county.name,
				)
				for village_index in range(5):
					village = _area(
						f"{PREFIX} Village {county_index + 1}-{sub_index + 1}-{parish_index + 1}-{village_index + 1}",
						"Village",
						parish.name,
					)
					rows.append(
						{
							"name": village.name,
							"parish": parish.name,
							"sub_county": sub_county.name,
							"constituency": county.name,
							"district": district.name,
						}
					)
	return rows


def _users() -> dict:
	agents = []
	for index, phone in enumerate(AGENT_PHONES, start=1):
		user = create_agent(
			phone=phone,
			full_name=f"{PREFIX} Agent {index:02d}",
			role="Field Agent",
			temporary_password=PASSWORD,
		)["user"]
		frappe.db.set_value("User", user, "sr_must_change_password", 0)
		agents.append(user)
	coordinator = create_agent(
		phone=COORDINATOR_PHONE,
		full_name=f"{PREFIX} Coordinator",
		role="Area Coordinator",
		temporary_password=PASSWORD,
	)["user"]
	analyst = create_agent(
		phone=ANALYST_PHONE,
		full_name=f"{PREFIX} Analyst",
		role="Analyst",
		temporary_password=PASSWORD,
	)["user"]
	campaign_manager = create_agent(
		phone=CAMPAIGN_MANAGER_PHONE,
		full_name=f"{PREFIX} Campaign Manager",
		role="Campaign Manager",
		temporary_password=PASSWORD,
	)["user"]
	for user in (coordinator, analyst, campaign_manager):
		frappe.db.set_value("User", user, "sr_must_change_password", 0)
		frappe.clear_cache(user=user)
	for user in agents:
		frappe.clear_cache(user=user)
	return {
		"agents": agents,
		"coordinator": coordinator,
		"analyst": analyst,
		"campaign_manager": campaign_manager,
	}


def _assign(user: str, area: str, role: str) -> None:
	frappe.get_doc(
		{
			"doctype": "Area Assignment",
			"user": user,
			"admin_area": area,
			"scope_role": role,
			"active_from": today(),
		}
	).insert()


def _supporters(count: int, areas: list[dict], users: dict) -> None:
	statuses = ["Pending Review"] * 82 + ["Verified"] * 16 + ["Duplicate"] + ["Withdrawn"]
	sexes = ["Female", "Male", "Other", "Prefer not to say"]
	ages = ["18-24", "25-34", "35-44", "45-54", "55-64", "65+"]
	support_levels = ["Strong", "Leaning", "Undecided", "Opposed", "Unknown"]
	voter_values = ["Unknown", "Yes", "No"]
	now = datetime.now()
	fields = [
		"name",
		"creation",
		"modified",
		"modified_by",
		"owner",
		"docstatus",
		"idx",
		"consent_given",
		"consent_method",
		"consent_text_version",
		"consent_captured_at",
		"full_name",
		"sex",
		"age_bracket",
		"phone",
		"phone_key",
		"village",
		"parish",
		"sub_county",
		"constituency",
		"district",
		"support_level",
		"registered_voter",
		"voter_card_seen",
		"client_uuid",
		"captured_by",
		"captured_at",
		"capture_mode",
		"status",
		"duplicate_of",
		"duplicate_score",
		"verified_by",
		"verified_at",
	]
	first_name = f"{SUPPORTER_PREFIX}000001"

	def rows():
		for index in range(1, count + 1):
			area = areas[(index * 37) % len(areas)]
			status = statuses[index % len(statuses)]
			phone = f"+2567{70_000_000 + index:08d}"
			captured = now - timedelta(
				days=random.randint(0, 365),
				seconds=random.randint(0, 86_399),
			)
			agent = users["agents"][index % len(users["agents"])]
			verified = status == "Verified"
			yield (
				f"{SUPPORTER_PREFIX}{index:06d}",
				captured,
				captured,
				agent,
				agent,
				0,
				0,
				0 if status == "Withdrawn" else 1,
				"Verbal",
				users["consent"],
				captured,
				f"Perf Seed Supporter {index:06d}",
				sexes[index % len(sexes)],
				ages[index % len(ages)],
				phone,
				phone if status in ("Pending Review", "Verified") else None,
				area["name"],
				area["parish"],
				area["sub_county"],
				area["constituency"],
				area["district"],
				support_levels[index % len(support_levels)],
				voter_values[index % len(voter_values)],
				voter_values[(index + 1) % len(voter_values)],
				f"perf-client-{index:06d}",
				agent,
				captured,
				"Paper" if index % 37 == 0 else "Online",
				status,
				first_name if status == "Duplicate" else None,
				0.92 if status == "Pending Review" and index % 97 == 0 else 0,
				users["coordinator"] if verified else None,
				captured + timedelta(days=2) if verified else None,
			)

	frappe.db.bulk_insert("Supporter", fields, rows(), chunk_size=2000)


def _interactions(count: int, supporter_count: int, agents: list[str]) -> None:
	types = ["Call", "SMS", "WhatsApp", "Visit", "Meeting", "Other"]
	channels = ["Phone", "SMS", "WhatsApp", "In person", "Other"]
	outcomes = ["Connected", "No answer", "Call back", "Refused", "Follow-up needed", "Other"]
	now = datetime.now()
	fields = [
		"name",
		"creation",
		"modified",
		"modified_by",
		"owner",
		"docstatus",
		"idx",
		"supporter",
		"interaction_type",
		"channel",
		"occurred_at",
		"outcome",
		"notes",
		"follow_up_due",
		"status",
		"client_uuid",
	]

	def rows():
		for index in range(1, count + 1):
			supporter_index = ((index * 53) % supporter_count) + 1
			occurred = now - timedelta(
				days=random.randint(0, 180),
				seconds=random.randint(0, 86_399),
			)
			agent = agents[index % len(agents)]
			yield (
				f"{INTERACTION_PREFIX}{index:06d}",
				occurred,
				occurred,
				agent,
				agent,
				0,
				0,
				f"{SUPPORTER_PREFIX}{supporter_index:06d}",
				types[index % len(types)],
				channels[index % len(channels)],
				occurred,
				outcomes[index % len(outcomes)],
				f"Synthetic interaction {index:06d}",
				occurred + timedelta(days=7) if index % 11 == 0 else None,
				"Open" if index % 4 == 0 else "Done",
				f"perf-interaction-{index:06d}",
			)

	frappe.db.bulk_insert("Interaction", fields, rows(), chunk_size=2000)
