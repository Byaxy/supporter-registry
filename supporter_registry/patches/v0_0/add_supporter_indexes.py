import frappe


def execute() -> None:
	frappe.db.add_index("Supporter", ["modified"])
