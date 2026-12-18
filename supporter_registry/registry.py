from difflib import SequenceMatcher

import frappe
from frappe import _
from frappe.utils import get_datetime, now_datetime

from supporter_registry.auth import normalise_phone
from supporter_registry.permissions import is_privileged

SYSTEM_FIELDS = {
	"name",
	"owner",
	"creation",
	"modified",
	"modified_by",
	"docstatus",
	"idx",
	"client_uuid",
	"captured_by",
	"captured_at",
	"synced_at",
	"status",
	"duplicate_of",
	"duplicate_score",
	"verification_note",
	"verified_by",
	"verified_at",
	"anonymized_at",
	"consent_captured_at",
	"consent_withdrawn_at",
	"withdrawal_method",
	"withdrawal_note",
}
UPDATE_IMMUTABLE_FIELDS = {
	*SYSTEM_FIELDS,
	"consent_given",
	"consent_method",
	"consent_text_version",
}


def get_area_ancestors(village: str | None) -> dict:
	if not village:
		frappe.throw(_("Village is required."), frappe.ValidationError)

	fields = ["name", "level", "unit_type", "parent_admin_area", "status"]
	current = frappe.db.get_value("Admin Area", village, fields, as_dict=True)
	if not current:
		frappe.throw(_("Village does not exist."), frappe.ValidationError)
	if current.level != 5 or current.unit_type not in ("Village", "Zone"):
		frappe.throw(_("Village must be a Village or Zone."), frappe.ValidationError)

	ancestors = {}
	node = current
	while node:
		if node.level == 4:
			ancestors["parish"] = node.name
		elif node.level == 3:
			ancestors["sub_county"] = node.name
		elif node.level == 2:
			ancestors["constituency"] = node.name
		elif node.level == 1:
			ancestors["district"] = node.name

		if not node.parent_admin_area:
			break
		node = frappe.db.get_value("Admin Area", node.parent_admin_area, fields, as_dict=True)

	missing = {"parish", "sub_county", "constituency", "district"} - set(ancestors)
	if missing:
		frappe.throw(
			_("Village is missing ancestors: {0}.").format(", ".join(sorted(missing))),
			frappe.ValidationError,
		)
	return ancestors


def get_active_consent_text():
	name = frappe.db.get_value("Consent Text", {"is_active": 1}, "name")
	return frappe.get_doc("Consent Text", name) if name else None


def create_supporter(data: dict, preserve_work: bool = False) -> dict:
	raw_data = dict(data or {})
	client_uuid = raw_data.get("client_uuid") or frappe.generate_hash(length=32)
	data = {key: value for key, value in raw_data.items() if key not in SYSTEM_FIELDS}
	existing_by_uuid = frappe.db.get_value("Supporter", {"client_uuid": client_uuid}, "name")
	if existing_by_uuid:
		return _doc_response(frappe.get_doc("Supporter", existing_by_uuid), "ok")

	phone = normalise_phone(data.get("phone"))
	data["phone"] = phone
	data["client_uuid"] = client_uuid
	data["captured_by"] = frappe.session.user
	data["captured_at"] = now_datetime()
	if data.get("consent_given"):
		data["consent_captured_at"] = now_datetime()

	existing_phone = frappe.db.get_value(
		"Supporter",
		{"phone_key": phone, "status": ["in", ["Pending Review", "Verified"]]},
		"name",
	)
	if existing_phone:
		existing = frappe.get_doc("Supporter", existing_phone)
		if preserve_work:
			data["status"] = "Duplicate"
			data["duplicate_of"] = existing.name
			data["duplicate_score"] = 1.0
			data["phone_key"] = None
			doc = frappe.get_doc({"doctype": "Supporter", **data})
			doc.insert()
			return _doc_response(doc, "duplicate", existing=existing.name)
		return _doc_response(existing, "duplicate", existing=existing.name)

	score = _duplicate_name_score(data, phone)
	if score and score >= _duplicate_threshold():
		data["duplicate_score"] = score

	data["status"] = "Pending Review"
	data.setdefault("capture_mode", "Online")
	if not data.get("consent_text_version"):
		active = get_active_consent_text()
		if active:
			data["consent_text_version"] = active.name

	doc = frappe.get_doc({"doctype": "Supporter", **data})
	doc.insert()
	return _doc_response(doc, "ok")


def update_supporter(name: str, data: dict, base_modified: str | None = None) -> dict:
	doc = frappe.get_doc("Supporter", name)
	if base_modified and get_datetime(doc.modified) != get_datetime(base_modified):
		return _doc_response(doc, "conflict")

	data = dict(data or {})
	original_phone = doc.phone
	original_alt_phone = doc.alt_phone

	phone_changed = "phone" in data and _phone_differs(original_phone, data.get("phone"))
	alt_phone_changed = "alt_phone" in data and _phone_differs(original_alt_phone, data.get("alt_phone"))
	if (phone_changed or alt_phone_changed) and not is_privileged(frappe.session.user):
		frappe.throw(
			_("Only registry administrators can change phone numbers."),
			frappe.PermissionError,
		)

	for key, value in data.items():
		if key in UPDATE_IMMUTABLE_FIELDS:
			continue
		if key == "top_issues":
			doc.set("top_issues", value)
		else:
			doc.set(key, value)

	doc.save()
	if phone_changed:
		doc.add_comment(
			"Comment",
			_("Phone changed from {0} to {1}.").format(original_phone, doc.phone),
		)
	if alt_phone_changed:
		doc.add_comment(
			"Comment",
			_("Alternate phone changed from {0} to {1}.").format(
				original_alt_phone or _("None"), doc.alt_phone or _("None")
			),
		)
	return _doc_response(doc, "ok")


def _phone_differs(current: str | None, value) -> bool:
	if value in (None, ""):
		return bool(current)
	try:
		return normalise_phone(value) != current
	except frappe.ValidationError:
		return True


def withdraw_supporter(name: str, method: str, note: str | None = None) -> dict:
	doc = frappe.get_doc("Supporter", name)
	if doc.status == "Withdrawn":
		frappe.throw(_("This supporter is already withdrawn."), frappe.ValidationError)
	if doc.status == "Duplicate":
		frappe.throw(_("Duplicate records cannot be withdrawn."), frappe.ValidationError)
	doc.status = "Withdrawn"
	doc.consent_given = 0
	doc.withdrawal_method = method
	doc.withdrawal_note = note
	doc.consent_withdrawn_at = now_datetime()
	doc.save()
	return _doc_response(doc, "ok")


def anonymize_supporter(name: str, note: str) -> dict:
	note = (note or "").strip()
	if not note:
		frappe.throw(_("Anonymisation reason is required."), frappe.ValidationError)

	doc = frappe.get_doc("Supporter", name)
	if doc.status != "Withdrawn":
		frappe.throw(_("Only withdrawn supporters can be anonymised."), frappe.ValidationError)
	if doc.anonymized_at:
		frappe.throw(_("This supporter has already been anonymised."), frappe.ValidationError)

	for interaction in frappe.get_all("Interaction", filters={"supporter": doc.name}, pluck="name"):
		interaction_doc = frappe.get_doc("Interaction", interaction)
		if interaction_doc.notes:
			interaction_doc.notes = None
			interaction_doc.flags.ignore_validate = True
			interaction_doc.save(ignore_permissions=True)

	doc.full_name = "Anonymized Supporter"
	doc.phone = "+256700000000"
	doc.alt_phone = None
	doc.date_of_birth = None
	doc.residence_note = None
	doc.polling_station = None
	doc.occupation = None
	doc.education_level = None
	doc.contact_language = None
	doc.community_role = None
	doc.preferred_channel = None
	doc.registered_voter = "Unknown"
	doc.voter_card_seen = "Unknown"
	doc.willing_volunteer = 0
	doc.willing_polling_agent = 0
	doc.gps_lat = None
	doc.gps_lng = None
	doc.device_id = None
	doc.app_version = None
	doc.client_uuid = frappe.generate_hash(length=32)
	doc.set("top_issues", [])
	doc.consent_given = 0
	doc.withdrawal_method = "Admin"
	doc.withdrawal_note = _append_note(doc.withdrawal_note, note)
	doc.anonymized_at = now_datetime()
	doc.save(ignore_permissions=True)
	doc.add_comment("Comment", _("Manual anonymisation: {0}").format(note))
	return _doc_response(doc, "ok")


def _append_note(existing: str | None, note: str) -> str:
	return f"{existing}\nAnonymised: {note}".strip() if existing else f"Anonymised: {note}"


def _duplicate_name_score(data: dict, phone: str) -> float | None:
	full_name = _normalise_name(data.get("full_name"))
	village = data.get("village")
	if not full_name or not village:
		return None

	rows = frappe.get_all(
		"Supporter",
		filters={
			"village": village,
			"status": ["in", ["Pending Review", "Verified"]],
			"phone_key": ["!=", phone],
		},
		fields=["full_name"],
	)
	if not rows:
		return None

	return max(SequenceMatcher(None, full_name, _normalise_name(row.full_name)).ratio() for row in rows)


def _duplicate_threshold() -> float:
	return float(frappe.db.get_single_value("Registry Settings", "duplicate_name_threshold") or 0.85)


def _normalise_name(value: str | None) -> str:
	return " ".join((value or "").casefold().split())


def _doc_response(doc, status: str, existing: str | None = None) -> dict:
	response = {
		"status": status,
		"doc": doc.as_dict(),
		"server_modified": str(doc.modified),
	}
	if existing:
		response["existing"] = existing
	return response
