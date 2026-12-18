import frappe
from frappe import _

from supporter_registry.api.v1.common import (
	doc_response,
	log_bulk_view,
	page_values,
	parse_write,
	require_area_in_scope,
	require_login,
	require_roles,
)
from supporter_registry.permissions import (
	AGENT_EDITABLE_FIELDS,
	REVIEW_ROLES,
	can_create_supporter,
	can_review,
	get_area_scope_names,
)
from supporter_registry.registry import (
	create_supporter,
	update_supporter,
	withdraw_supporter,
)

LIST_FIELDS = [
	"name",
	"full_name",
	"sex",
	"age_bracket",
	"phone",
	"village",
	"parish",
	"sub_county",
	"constituency",
	"district",
	"polling_station",
	"support_level",
	"registered_voter",
	"status",
	"captured_by",
	"captured_at",
	"modified",
]
DETAIL_FIELDS = [
	*LIST_FIELDS,
	"alt_phone",
	"date_of_birth",
	"residence_note",
	"occupation",
	"education_level",
	"contact_language",
	"community_role",
	"voter_card_seen",
	"willing_volunteer",
	"willing_polling_agent",
	"preferred_channel",
	"consent_given",
	"consent_method",
	"consent_text_version",
	"consent_captured_at",
	"consent_withdrawn_at",
	"withdrawal_method",
	"withdrawal_note",
	"capture_mode",
	"gps_lat",
	"gps_lng",
	"app_version",
	"device_id",
	"client_uuid",
	"top_issues",
]
REVIEW_FIELDS = [
	"duplicate_of",
	"duplicate_score",
	"verification_note",
	"verified_by",
	"verified_at",
	"anonymized_at",
]


@frappe.whitelist(methods=["GET", "POST"])
def list_supporters(
	page: int = 1,
	page_size: int = 20,
	status: str | None = None,
	village: str | None = None,
	area: str | None = None,
	search: str | None = None,
) -> dict:
	user = require_login()
	if not frappe.has_permission("Supporter", "read", user=user):
		frappe.throw(_("You cannot read supporter records."), frappe.PermissionError)

	page, page_size = page_values(page, page_size)
	filters = {}
	if status:
		filters["status"] = status
	if village:
		filters["village"] = village
	if area:
		scope = get_area_scope_names(user, area)
		if not scope:
			return {"rows": [], "page": page, "page_size": page_size}
		filters["village"] = ["in", sorted(scope)]

	or_filters = []
	if search:
		term = f"%{search.strip()}%"
		or_filters = [
			["Supporter", "full_name", "like", term],
			["Supporter", "phone", "like", term],
		]

	rows = frappe.get_list(
		"Supporter",
		fields=LIST_FIELDS,
		filters=filters,
		or_filters=or_filters,
		order_by="modified desc",
		limit_start=(page - 1) * page_size,
		limit_page_length=page_size,
	)
	log_bulk_view(
		"Supporter List",
		{
			"status": status,
			"village": village,
			"area": area,
			"search": search,
			"page": page,
			"page_size": page_size,
		},
		len(rows),
	)
	return {"rows": rows, "page": page, "page_size": page_size}


@frappe.whitelist(methods=["GET", "POST"])
def get(name: str) -> dict:
	require_login()
	doc = frappe.get_doc("Supporter", name)
	if not frappe.has_permission("Supporter", "read", doc=doc):
		frappe.throw(_("You cannot read this supporter."), frappe.PermissionError)
	return {"doc": _serialise(doc)}


@frappe.whitelist(methods=["POST"])
def create(payload: str | dict) -> dict:
	require_login()
	if not can_create_supporter():
		frappe.throw(_("You cannot create supporter records."), frappe.PermissionError)
	if not frappe.has_permission("Supporter", "create"):
		frappe.throw(_("You cannot create supporter records."), frappe.PermissionError)

	write = parse_write(payload, require_client_uuid=True)
	data = write["data"]
	require_area_in_scope(data.get("village"))
	data["client_uuid"] = write["client_uuid"]
	preserve_work = bool(data.pop("preserve_work", False))
	return _sanitise_result(create_supporter(data, preserve_work=preserve_work))


@frappe.whitelist(methods=["POST"])
def update(name: str, payload: str | dict) -> dict:
	require_login()
	write = parse_write(payload)
	doc = frappe.get_doc("Supporter", name)
	if not frappe.has_permission("Supporter", "write", doc=doc):
		frappe.throw(_("You cannot update this supporter."), frappe.PermissionError)

	if not can_review():
		for fieldname in write["data"]:
			if fieldname not in AGENT_EDITABLE_FIELDS:
				frappe.throw(
					_("You cannot update field {0}.").format(fieldname),
					frappe.PermissionError,
				)

	if write["data"].get("village"):
		require_area_in_scope(write["data"]["village"])

	return _sanitise_result(update_supporter(name, write["data"], write["base_modified"]))


@frappe.whitelist(methods=["POST"])
def withdraw(name: str, method: str, note: str | None = None) -> dict:
	require_login()
	doc = frappe.get_doc("Supporter", name)
	if not frappe.has_permission("Supporter", "write", doc=doc):
		frappe.throw(_("You cannot withdraw this supporter."), frappe.PermissionError)
	return _sanitise_result(withdraw_supporter(name, method, note))


@frappe.whitelist(methods=["POST"])
def verify(name: str, note: str | None = None) -> dict:
	require_roles(REVIEW_ROLES)
	doc = _writable_supporter(name)
	if doc.status != "Pending Review":
		frappe.throw(_("Only Pending Review records can be verified."), frappe.ValidationError)
	doc.status = "Verified"
	if note:
		doc.verification_note = note
	doc.save()
	return doc_response(doc)


@frappe.whitelist(methods=["POST"])
def mark_duplicate(name: str, duplicate_of: str) -> dict:
	require_roles(REVIEW_ROLES)
	doc = _writable_supporter(name)
	target = frappe.get_doc("Supporter", duplicate_of)
	if not frappe.has_permission("Supporter", "read", doc=target):
		frappe.throw(_("You cannot access the duplicate target."), frappe.PermissionError)
	if doc.status != "Pending Review":
		frappe.throw(_("Only Pending Review records can be marked duplicate."), frappe.ValidationError)
	if target.status not in ("Pending Review", "Verified"):
		frappe.throw(_("Duplicate target must be active."), frappe.ValidationError)

	doc.status = "Duplicate"
	doc.duplicate_of = target.name
	doc.save()
	return doc_response(doc)


@frappe.whitelist(methods=["POST"])
def merge(name: str, into: str) -> dict:
	require_roles(REVIEW_ROLES)
	source = frappe.get_doc("Supporter", name)
	target = frappe.get_doc("Supporter", into)
	if source.status != "Duplicate":
		frappe.throw(_("Only Duplicate records can be merged."), frappe.ValidationError)
	if target.status not in ("Pending Review", "Verified"):
		frappe.throw(_("Merge target must be active."), frappe.ValidationError)
	if not frappe.has_permission("Supporter", "write", doc=source):
		frappe.throw(_("You cannot merge this record."), frappe.PermissionError)
	if not frappe.has_permission("Supporter", "read", doc=target):
		frappe.throw(_("You cannot access the merge target."), frappe.PermissionError)

	for interaction in frappe.get_all("Interaction", filters={"supporter": source.name}, pluck="name"):
		frappe.db.set_value("Interaction", interaction, "supporter", target.name)

	source.duplicate_of = target.name
	source.save()
	return {"status": "ok", "doc": target.as_dict(), "server_modified": str(target.modified)}


def _writable_supporter(name: str):
	doc = frappe.get_doc("Supporter", name)
	if not frappe.has_permission("Supporter", "write", doc=doc):
		frappe.throw(_("You cannot modify this supporter."), frappe.PermissionError)
	return doc


def _serialise(doc) -> dict:
	return _serialise_dict(doc.as_dict() if hasattr(doc, "as_dict") else doc)


def _serialise_dict(doc: dict) -> dict:
	fields = DETAIL_FIELDS + (REVIEW_FIELDS if can_review() else [])
	out = {fieldname: doc.get(fieldname) for fieldname in fields if fieldname != "top_issues"}
	out["top_issues"] = [
		{"issue": row.get("issue"), "rank": row.get("rank")} for row in (doc.get("top_issues") or [])
	]
	return out


def _sanitise_result(result: dict) -> dict:
	if isinstance(result.get("doc"), dict):
		result["doc"] = _serialise_dict(result["doc"])
	return result


list = list_supporters
