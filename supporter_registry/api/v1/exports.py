from collections import Counter

import frappe
from frappe import _
from frappe.utils import now_datetime
from frappe.utils.file_manager import save_file
from frappe.utils.pdf import get_pdf
from frappe.utils.xlsxutils import make_xlsx

from supporter_registry.api.v1.common import page_values, require_login
from supporter_registry.permissions import can_export, get_area_scope_names

MAX_EXPORT_ROWS = 10_000
EXPORT_FIELDS = [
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
]
HEADERS = [
	"ID",
	"Full Name",
	"Sex",
	"Age Bracket",
	"Phone",
	"Village",
	"Parish",
	"Sub-county",
	"Constituency",
	"District",
	"Polling Station",
	"Support Level",
	"Registered Voter",
	"Status",
	"Captured By",
	"Captured At",
]


def export_supporters(payload: str | dict) -> dict:
	require_login()
	if not can_export():
		frappe.throw(_("You cannot export supporter data."), frappe.PermissionError)

	payload = frappe.parse_json(payload) if isinstance(payload, str) else (payload or {})
	export_format = (payload.get("format") or payload.get("export_format") or "").strip()
	purpose = (payload.get("purpose") or "").strip()
	area = (payload.get("area") or "").strip()
	search = (payload.get("search") or "").strip()
	filters = payload.get("filters") or {}
	if isinstance(filters, str):
		filters = frappe.parse_json(filters)
	if not isinstance(filters, dict):
		frappe.throw(_("Filters must be an object."), frappe.ValidationError)
	if export_format not in ("Excel", "PDF"):
		frappe.throw(_("Export format must be Excel or PDF."), frappe.ValidationError)
	if not purpose:
		frappe.throw(_("Export purpose is required."), frappe.ValidationError)

	scope = get_area_scope_names(frappe.session.user, area) if area else None
	or_filters = []
	if search:
		term = f"%{search}%"
		or_filters = [
			["Supporter", "full_name", "like", term],
			["Supporter", "phone", "like", term],
		]
	if scope is not None and not scope:
		rows = []
	else:
		if scope is not None:
			filters["village"] = ["in", sorted(scope)]
		rows = frappe.get_list(
			"Supporter",
			fields=EXPORT_FIELDS,
			filters=filters,
			or_filters=or_filters,
			order_by="modified desc",
			limit_page_length=MAX_EXPORT_ROWS + 1,
		)
	if len(rows) > MAX_EXPORT_ROWS:
		frappe.throw(
			_("Export exceeds the {0} row limit. Narrow the filters.").format(MAX_EXPORT_ROWS),
			frappe.ValidationError,
		)

	content = _excel(rows) if export_format == "Excel" else _pdf(rows, filters, purpose)
	filename = _filename(export_format)
	log = frappe.get_doc(
		{
			"doctype": "Export Log",
			"user": frappe.session.user,
			"export_type": "Supporters",
			"export_format": export_format,
			"filters": frappe.as_json(filters),
			"row_count": len(rows),
			"ip": getattr(frappe.local, "request_ip", None),
			"purpose": purpose,
		}
	)
	log.insert(ignore_permissions=True)
	file_doc = save_file(filename, content, "Export Log", log.name, is_private=1)
	log.db_set("file", file_doc.file_url)

	return {
		"status": "ok",
		"file": file_doc.file_url,
		"rows": len(rows),
		"export_log": log.name,
	}


@frappe.whitelist(methods=["GET", "POST"])
def list_logs(page: int = 1, page_size: int = 20) -> dict:
	require_login()
	if not can_export():
		frappe.throw(_("You cannot view export logs."), frappe.PermissionError)

	page, page_size = page_values(page, page_size)
	rows = frappe.get_list(
		"Export Log",
		fields=[
			"name",
			"user",
			"export_type",
			"export_format",
			"filters",
			"row_count",
			"file",
			"ip",
			"purpose",
			"timestamp",
		],
		order_by="timestamp desc",
		limit_start=(page - 1) * page_size,
		limit_page_length=page_size,
	)
	for row in rows:
		row["user_full_name"] = frappe.db.get_value("User", row.user, "full_name") or row.user
	return {"rows": rows, "page": page, "page_size": page_size}


def _excel(rows: list[dict]) -> bytes:
	data = [HEADERS]
	for row in rows:
		data.append([row.get(fieldname) for fieldname in EXPORT_FIELDS])
	return make_xlsx(data, "Supporters").getvalue()


def _pdf(rows: list[dict], filters: dict, purpose: str) -> bytes:
	counts = Counter(row.get("status") or "Unknown" for row in rows)
	html = frappe.render_template(
		"templates/exports/supporters_summary.html",
		{
			"generated_at": now_datetime(),
			"generated_by": frappe.session.user,
			"purpose": purpose,
			"filters": frappe.as_json(filters, indent=2),
			"row_count": len(rows),
			"status_counts": [{"status": key, "count": value} for key, value in counts.items()],
		},
	)
	return get_pdf(html)


def _filename(export_format: str) -> str:
	extension = "xlsx" if export_format == "Excel" else "pdf"
	stamp = now_datetime().strftime("%Y%m%d-%H%M%S")
	return f"supporters-{stamp}.{extension}"
