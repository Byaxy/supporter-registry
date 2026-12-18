import frappe


def apply_auth_settings() -> None:
	frappe.db.set_single_value("System Settings", "allow_login_using_mobile_number", 1)
	frappe.db.set_single_value("System Settings", "allow_login_using_user_name", 1)
	frappe.db.set_single_value("System Settings", "enable_two_factor_auth", 0)
	frappe.db.set_single_value("System Settings", "session_expiry", "12:00")


def apply_registry_defaults() -> None:
	if not frappe.db.sql("select 1 from `tabSingles` where doctype = %s limit 1", ("Registry Settings",)):
		frappe.get_single("Registry Settings").save(ignore_permissions=True)


def after_install() -> None:
	apply_auth_settings()
	apply_registry_defaults()
