import frappe


def execute() -> None:
	frappe.db.add_index("Supporter", ["village", "status"])
	frappe.db.add_index("Supporter", ["status", "captured_at"])
	frappe.db.add_index("Interaction", ["owner", "occurred_at"])
	frappe.db.add_index("Interaction", ["supporter", "status"])
	frappe.db.add_index("Export Log", ["timestamp"])
