import frappe
from frappe import _

from supporter_registry.api.v1.common import doc_response, page_values, parse_write, require_login

INTERACTION_FIELDS = [
	"name",
	"supporter",
	"interaction_type",
	"channel",
	"occurred_at",
	"outcome",
	"notes",
	"follow_up_due",
	"status",
	"client_uuid",
	"modified",
]
EDITABLE_FIELDS = {
	"interaction_type",
	"channel",
	"occurred_at",
	"outcome",
	"notes",
	"follow_up_due",
	"status",
}


@frappe.whitelist(methods=["GET", "POST"])
def list_interactions(
	page: int = 1,
	page_size: int = 20,
	supporter: str | None = None,
	status: str | None = None,
) -> dict:
	require_login()
	page, page_size = page_values(page, page_size)
	if not frappe.has_permission("Interaction", "read"):
		frappe.throw(_("You cannot read interactions."), frappe.PermissionError)

	filters = {}
	if supporter:
		filters["supporter"] = supporter
	if status:
		filters["status"] = status

	rows = frappe.get_list(
		"Interaction",
		fields=INTERACTION_FIELDS,
		filters=filters,
		order_by="occurred_at desc",
		limit_start=(page - 1) * page_size,
		limit_page_length=page_size,
	)
	return {"rows": rows, "page": page, "page_size": page_size}


@frappe.whitelist(methods=["POST"])
def create(payload: str | dict) -> dict:
	require_login()
	write = parse_write(payload, require_client_uuid=True)
	data = write["data"]
	supporter = data.get("supporter")
	if not supporter:
		frappe.throw(_("Supporter is required."), frappe.ValidationError)

	supporter_doc = frappe.get_doc("Supporter", supporter)
	if not frappe.has_permission("Supporter", "read", doc=supporter_doc):
		frappe.throw(_("You cannot access this supporter."), frappe.PermissionError)
	if not frappe.has_permission("Interaction", "create"):
		frappe.throw(_("You cannot create interactions."), frappe.PermissionError)

	existing = frappe.db.get_value("Interaction", {"client_uuid": write["client_uuid"]}, "name")
	if existing:
		return doc_response(frappe.get_doc("Interaction", existing))

	data = dict(data)
	data["client_uuid"] = write["client_uuid"]
	doc = frappe.get_doc({"doctype": "Interaction", **data})
	doc.insert()
	return doc_response(doc)


@frappe.whitelist(methods=["POST"])
def update(name: str, payload: str | dict) -> dict:
	require_login()
	write = parse_write(payload)
	doc = frappe.get_doc("Interaction", name)
	if not frappe.has_permission("Interaction", "write", doc=doc):
		frappe.throw(_("You cannot update this interaction."), frappe.PermissionError)

	for fieldname, value in write["data"].items():
		if fieldname not in EDITABLE_FIELDS:
			frappe.throw(
				_("You cannot update field {0}.").format(fieldname),
				frappe.PermissionError,
			)
		doc.set(fieldname, value)

	if write["base_modified"] and str(doc.modified) != str(write["base_modified"]):
		return {
			"status": "conflict",
			"doc": doc.as_dict(),
			"server_modified": str(doc.modified),
		}

	doc.save()
	return doc_response(doc)


list = list_interactions
