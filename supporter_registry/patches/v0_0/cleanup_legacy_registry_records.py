import frappe


def execute() -> None:
	if frappe.db.exists("Consent Text", "draft-v1") and not frappe.db.exists(
		"Supporter", {"consent_text_version": "draft-v1"}
	):
		frappe.delete_doc("Consent Text", "draft-v1", force=True, ignore_permissions=True)

	frappe.db.delete(
		"Singles",
		{
			"doctype": "Registry Settings",
			"field": ["in", ["data_controller_name", "dpo_contact"]],
		},
	)
