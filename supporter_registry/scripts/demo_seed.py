import frappe
from frappe import _
from frappe.utils import today

from supporter_registry.api.v1.admin import create_agent

AREA_CODE_PREFIX = "DEMO-NAKA-"
STATION_CODE_PREFIX = "DEMO-PS-"
CONSENT_VERSION = "demo-nakasongola-v1"
SUPPORTER_PHONE_PREFIX = "+2567702000"
TEMPORARY_PASSWORD = "Nakaso-Temp-2026!"

DEMO_CONSENT_TEXT = """
<p>DEMO ONLY. I agree that the Nakasongola County campaign may record my name,
phone number, village, polling station, support level, and priority issues
for supporter mobilisation and follow-up. I understand that I can withdraw
consent at any time.</p>
"""

AREAS = [
	("DEMO-NAKA-DISTRICT", "Nakasongola", "District", None),
	("DEMO-NAKA-COUNTY", "Nakasongola County", "County", "DEMO-NAKA-DISTRICT"),
	("DEMO-NAKA-KAKOOGE", "Kakooge", "Sub-county", "DEMO-NAKA-COUNTY"),
	("DEMO-NAKA-WABINYONYI", "Wabinyonyi", "Sub-county", "DEMO-NAKA-COUNTY"),
	("DEMO-NAKA-KALONGO", "Kalongo", "Sub-county", "DEMO-NAKA-COUNTY"),
	("DEMO-NAKA-P-KYAMBOGO", "Kyambogo", "Parish", "DEMO-NAKA-KAKOOGE"),
	("DEMO-NAKA-P-KYABUTAIKA", "Kyabutaika", "Parish", "DEMO-NAKA-KAKOOGE"),
	("DEMO-NAKA-P-WABIGALO", "Wabigalo", "Parish", "DEMO-NAKA-WABINYONYI"),
	("DEMO-NAKA-P-KYAMUYINGO", "Kyamuyingo", "Parish", "DEMO-NAKA-WABINYONYI"),
	("DEMO-NAKA-P-KIWAMBYA", "Kiwambya", "Parish", "DEMO-NAKA-KALONGO"),
	("DEMO-NAKA-V-KYAMBOGO-KYAMBOGO", "Kyambogo", "Village", "DEMO-NAKA-P-KYAMBOGO"),
	("DEMO-NAKA-V-KYAMBOGO-KYANIKA", "Kyanika", "Village", "DEMO-NAKA-P-KYAMBOGO"),
	("DEMO-NAKA-V-KYAMBOGO-KAMUWANULA", "Kamuwanula", "Village", "DEMO-NAKA-P-KYAMBOGO"),
	("DEMO-NAKA-V-KYABUTAIKA-KYAMPISI", "Kyampisi", "Village", "DEMO-NAKA-P-KYABUTAIKA"),
	("DEMO-NAKA-V-KYABUTAIKA-KYANAKA", "Kyanaka", "Village", "DEMO-NAKA-P-KYABUTAIKA"),
	("DEMO-NAKA-V-KYABUTAIKA-WAKASIMBA", "Wakasimba", "Village", "DEMO-NAKA-P-KYABUTAIKA"),
	("DEMO-NAKA-V-WABIGALO-WABIGALO", "Wabigalo", "Village", "DEMO-NAKA-P-WABIGALO"),
	("DEMO-NAKA-V-WABIGALO-NAMAYONJO", "Namayonjo", "Village", "DEMO-NAKA-P-WABIGALO"),
	("DEMO-NAKA-V-WABIGALO-KIBATIKO", "Kibatiko", "Village", "DEMO-NAKA-P-WABIGALO"),
	("DEMO-NAKA-V-KYAMUYINGO-KYAMUYINGO", "Kyamuyingo", "Village", "DEMO-NAKA-P-KYAMUYINGO"),
	("DEMO-NAKA-V-KYAMUYINGO-KYABAGANGA", "Kyabaganga", "Village", "DEMO-NAKA-P-KYAMUYINGO"),
	("DEMO-NAKA-V-KYAMUYINGO-ISEGERO", "Isegero", "Village", "DEMO-NAKA-P-KYAMUYINGO"),
	("DEMO-NAKA-V-KIWAMBYA-KIWAMBYA", "Kiwambya", "Village", "DEMO-NAKA-P-KIWAMBYA"),
	("DEMO-NAKA-V-KIWAMBYA-NALUKONGE", "Nalukonge", "Village", "DEMO-NAKA-P-KIWAMBYA"),
	("DEMO-NAKA-V-KIWAMBYA-BUDENGEDDE", "Budengedde", "Village", "DEMO-NAKA-P-KIWAMBYA"),
]

STATIONS = [
	("DEMO-PS-001", "Kyambogo P/S", "DEMO-NAKA-P-KYAMBOGO"),
	("DEMO-PS-002", "Kyabutaika P/S", "DEMO-NAKA-P-KYABUTAIKA"),
	("DEMO-PS-003", "Wabigalo P/S", "DEMO-NAKA-P-WABIGALO"),
	("DEMO-PS-004", "Kyamuyingo Chance School", "DEMO-NAKA-P-KYAMUYINGO"),
	("DEMO-PS-005", "Kiwambya P/S", "DEMO-NAKA-P-KIWAMBYA"),
]

ISSUES = [
	("Roads", 1),
	("Water", 2),
	("Health", 3),
	("Education", 4),
	("Youth jobs", 5),
	("Land", 6),
	("Security", 7),
	("Agriculture", 8),
]

USERS = [
	("+256770100001", "Demo Candidate", "Principal"),
	("+256770100002", "Demo Campaign Manager", "Campaign Manager"),
	("+256770100003", "Demo Coordinator Kakooge", "Area Coordinator"),
	("+256770100004", "Demo Coordinator Wabinyonyi", "Area Coordinator"),
	("+256770100005", "Demo Analyst", "Analyst"),
	("+256770100006", "Demo Registry Admin", "Registry Admin"),
	("+256770100011", "Demo Agent Kyambogo", "Field Agent"),
	("+256770100012", "Demo Agent Kyabutaika", "Field Agent"),
	("+256770100013", "Demo Agent Wabigalo", "Field Agent"),
	("+256770100014", "Demo Agent Kyamuyingo", "Field Agent"),
]

ASSIGNMENTS = [
	("+256770100001", "DEMO-NAKA-COUNTY", "Principal"),
	("+256770100002", "DEMO-NAKA-COUNTY", "Campaign Manager"),
	("+256770100003", "DEMO-NAKA-KAKOOGE", "Area Coordinator"),
	("+256770100004", "DEMO-NAKA-WABINYONYI", "Area Coordinator"),
	("+256770100005", "DEMO-NAKA-COUNTY", "Analyst"),
	("+256770100011", "DEMO-NAKA-P-KYAMBOGO", "Field Agent"),
	("+256770100012", "DEMO-NAKA-P-KYABUTAIKA", "Field Agent"),
	("+256770100013", "DEMO-NAKA-P-WABIGALO", "Field Agent"),
	("+256770100014", "DEMO-NAKA-P-KYAMUYINGO", "Field Agent"),
]


def run(action: str = "reference") -> dict:
	if not frappe.conf.developer_mode:
		frappe.throw(_("Demo seed is only allowed in developer mode."))
	if action == "cleanup":
		return cleanup()
	if action != "reference":
		frappe.throw(_("Action must be reference or cleanup."))

	frappe.set_user("Administrator")
	counts = {
		"consent": _consent(),
		"areas": _areas(),
		"stations": _stations(),
		"issues": _issues(),
		"users": _users(),
		"assignments": _assignments(),
	}
	frappe.db.commit()
	return counts


def cleanup() -> dict:
	frappe.set_user("Administrator")
	deleted = {
		"interactions": 0,
		"supporters": 0,
		"area_assignments": 0,
		"user_permissions": 0,
		"users": 0,
		"polling_stations": 0,
		"areas": 0,
		"issues": 0,
		"consent": 0,
	}
	skipped = []

	demo_users = frappe.get_all(
		"User",
		filters={"mobile_no": ["in", [phone for phone, _, _ in USERS]]},
		pluck="name",
	)
	supporter_names = frappe.get_all(
		"Supporter",
		filters={"phone_key": ["like", f"{SUPPORTER_PHONE_PREFIX}%"]},
		pluck="name",
	)
	supporter_names += frappe.get_all(
		"Supporter",
		filters={"phone": ["like", f"{SUPPORTER_PHONE_PREFIX}%"]},
		pluck="name",
	)
	supporter_names = sorted(set(supporter_names))

	if supporter_names:
		for name in frappe.get_all(
			"Interaction",
			filters={"supporter": ["in", supporter_names]},
			pluck="name",
		):
			frappe.delete_doc("Interaction", name, force=True, ignore_permissions=True)
			deleted["interactions"] += 1
		for name in supporter_names:
			frappe.delete_doc("Supporter", name, force=True, ignore_permissions=True)
			deleted["supporters"] += 1

	if demo_users:
		for doctype, key in (
			("Area Assignment", "area_assignments"),
			("User Permission", "user_permissions"),
		):
			for name in frappe.get_all(doctype, filters={"user": ["in", demo_users]}, pluck="name"):
				frappe.delete_doc(doctype, name, force=True, ignore_permissions=True)
				deleted[key] += 1

	for name in demo_users:
		try:
			frappe.delete_doc("User", name, force=True, ignore_permissions=True)
			deleted["users"] += 1
		except Exception as exc:
			skipped.append(f"User {name}: {exc}")

	for name in frappe.get_all(
		"Polling Station",
		filters={"code": ["like", f"{STATION_CODE_PREFIX}%"]},
		pluck="name",
	):
		frappe.delete_doc("Polling Station", name, force=True, ignore_permissions=True)
		deleted["polling_stations"] += 1

	for name in frappe.get_all(
		"Admin Area",
		filters={"code": ["like", f"{AREA_CODE_PREFIX}%"]},
		pluck="name",
		order_by="lft desc",
	):
		try:
			frappe.delete_doc("Admin Area", name, force=True, ignore_permissions=True)
			deleted["areas"] += 1
		except Exception as exc:
			skipped.append(f"Admin Area {name}: {exc}")

	for issue_name, _sort_order in ISSUES:
		if not frappe.db.exists("Issue", issue_name):
			continue
		try:
			frappe.delete_doc("Issue", issue_name, force=True, ignore_permissions=True)
			deleted["issues"] += 1
		except Exception as exc:
			skipped.append(f"Issue {issue_name}: {exc}")

	if frappe.db.exists("Consent Text", CONSENT_VERSION):
		referenced = frappe.db.exists("Supporter", {"consent_text_version": CONSENT_VERSION})
		if referenced:
			skipped.append(f"Consent Text {CONSENT_VERSION}: still referenced by supporters")
		else:
			frappe.delete_doc("Consent Text", CONSENT_VERSION, force=True, ignore_permissions=True)
			deleted["consent"] = 1

	frappe.db.commit()
	return {"deleted": deleted, "skipped": skipped}


def _consent() -> dict:
	if frappe.db.exists("Consent Text", CONSENT_VERSION):
		return {"name": CONSENT_VERSION, "created": False}

	active = frappe.db.get_value("Consent Text", {"is_active": 1}, "name")
	if active:
		frappe.throw(
			_("Deactivate consent text {0} before running the demo seed.").format(active),
			frappe.ValidationError,
		)

	doc = frappe.get_doc(
		{
			"doctype": "Consent Text",
			"version": CONSENT_VERSION,
			"effective_from": today(),
			"is_active": 1,
			"text": DEMO_CONSENT_TEXT,
		}
	)
	doc.insert(ignore_permissions=True)
	return {"name": doc.name, "created": True}


def _areas() -> dict:
	created = 0
	for code, area_name, unit_type, parent_code in AREAS:
		if frappe.db.exists("Admin Area", code):
			area = frappe.db.get_value(
				"Admin Area",
				code,
				["area_name", "unit_type", "parent_admin_area"],
				as_dict=True,
			)
			if (
				area.area_name != area_name
				or area.unit_type != unit_type
				or (area.parent_admin_area or None) != parent_code
			):
				frappe.throw(
					_("Demo area {0} exists with different values.").format(code),
					frappe.ValidationError,
				)
			continue

		frappe.get_doc(
			{
				"doctype": "Admin Area",
				"code": code,
				"area_name": area_name,
				"parent_admin_area": parent_code,
				"unit_type": unit_type,
				"status": "Active",
				"valid_from": today(),
			}
		).insert(ignore_permissions=True)
		created += 1
	return {"total": len(AREAS), "created": created}


def _stations() -> dict:
	created = 0
	for code, station_name, parish in STATIONS:
		if frappe.db.exists("Polling Station", code):
			station = frappe.db.get_value(
				"Polling Station",
				code,
				["station_name", "parish"],
				as_dict=True,
			)
			if station.station_name != station_name or station.parish != parish:
				frappe.throw(
					_("Demo polling station {0} exists with different values.").format(code),
					frappe.ValidationError,
				)
			continue

		frappe.get_doc(
			{
				"doctype": "Polling Station",
				"code": code,
				"station_name": station_name,
				"parish": parish,
				"status": "Active",
			}
		).insert(ignore_permissions=True)
		created += 1
	return {"total": len(STATIONS), "created": created}


def _issues() -> dict:
	created = 0
	for issue_name, sort_order in ISSUES:
		if frappe.db.exists("Issue", issue_name):
			continue
		frappe.get_doc(
			{
				"doctype": "Issue",
				"issue_name": issue_name,
				"status": "Active",
				"sort_order": sort_order,
			}
		).insert(ignore_permissions=True)
		created += 1
	return {"total": len(ISSUES), "created": created}


def _users() -> dict:
	created = 0
	for phone, full_name, role in USERS:
		existing = frappe.db.get_value("User", {"mobile_no": phone}, "name")
		if existing:
			stored_name = frappe.db.get_value("User", existing, "full_name")
			if stored_name != full_name:
				frappe.throw(
					_("Phone {0} already belongs to user {1}.").format(phone, stored_name),
					frappe.ValidationError,
				)
			if role not in frappe.get_roles(existing):
				frappe.throw(
					_("User {0} does not have role {1}.").format(existing, role),
					frappe.ValidationError,
				)
			continue

		result = create_agent(
			phone=phone,
			full_name=full_name,
			role=role,
			temporary_password=TEMPORARY_PASSWORD,
		)
		frappe.clear_cache(user=result["user"])
		created += 1
	return {"total": len(USERS), "created": created}


def _assignments() -> dict:
	created = 0
	for phone, area, role in ASSIGNMENTS:
		user = frappe.db.get_value("User", {"mobile_no": phone}, "name")
		if not user:
			frappe.throw(_("Demo user {0} is missing.").format(phone), frappe.ValidationError)

		existing = frappe.get_all(
			"Area Assignment",
			filters={"user": user, "admin_area": area, "scope_role": role},
			fields=["name", "active_to"],
		)
		if any(not row.active_to for row in existing):
			continue

		frappe.get_doc(
			{
				"doctype": "Area Assignment",
				"user": user,
				"admin_area": area,
				"scope_role": role,
				"active_from": today(),
			}
		).insert(ignore_permissions=True)
		created += 1
	return {"total": len(ASSIGNMENTS), "created": created}
