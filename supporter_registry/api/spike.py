import frappe


@frappe.whitelist(methods=["GET"])
def ping() -> str:
	return "pong"
