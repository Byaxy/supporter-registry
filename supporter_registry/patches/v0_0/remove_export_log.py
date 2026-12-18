import frappe


def execute() -> None:
	if not frappe.db.exists("DocType", "Export Log"):
		return

	for file_name in frappe.get_all(
		"File",
		filters={"attached_to_doctype": "Export Log"},
		pluck="name",
		ignore_permissions=True,
	):
		frappe.delete_doc("File", file_name, force=True, ignore_permissions=True)

	for name in frappe.get_all("Export Log", pluck="name", ignore_permissions=True):
		frappe.delete_doc("Export Log", name, force=True, ignore_permissions=True)

	frappe.delete_doc("DocType", "Export Log", force=True, ignore_permissions=True)
