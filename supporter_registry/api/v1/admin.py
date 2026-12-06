import frappe
from frappe import _
from frappe.utils import validate_email_address

from supporter_registry.auth import (
	ADMIN_ROLES,
	APP_ROLES,
	is_placeholder_email,
	normalise_phone,
	placeholder_email,
	resolve_user,
)


def generate_temporary_password() -> str:
	return f"{frappe.generate_hash(length=12)}Aa1!"


def split_name(full_name: str) -> tuple[str, str]:
	parts = full_name.strip().split(maxsplit=1)
	return parts[0], parts[1] if len(parts) > 1 else ""


@frappe.whitelist(methods=["POST"])
def create_agent(
	phone: str,
	full_name: str,
	role: str,
	email: str | None = None,
	temporary_password: str | None = None,
) -> dict:
	frappe.only_for(ADMIN_ROLES)

	phone = normalise_phone(phone)
	full_name = (full_name or "").strip()
	role = (role or "").strip()

	if not full_name:
		frappe.throw(_("Full name is required."), frappe.ValidationError)
	if role not in APP_ROLES or not frappe.db.exists("Role", role):
		frappe.throw(_("Select a valid registry role."), frappe.ValidationError)
	if frappe.db.exists("User", {"mobile_no": phone}) or frappe.db.exists("User", {"username": phone}):
		frappe.throw(_("Phone number is already registered."), frappe.ValidationError)

	if email:
		email = email.strip().lower()
		validate_email_address(email, throw=True)
		if is_placeholder_email(email):
			frappe.throw(_("Use a real email address or leave email blank."), frappe.ValidationError)
		if frappe.db.exists("User", email):
			frappe.throw(_("Email address is already registered."), frappe.ValidationError)
		email_is_placeholder = 0
	else:
		email = placeholder_email(phone)
		email_is_placeholder = 1

	if frappe.db.exists("User", email):
		frappe.throw(_("Phone number is already registered."), frappe.ValidationError)

	password = temporary_password or generate_temporary_password()
	first_name, last_name = split_name(full_name)

	user = frappe.get_doc(
		{
			"doctype": "User",
			"email": email,
			"first_name": first_name,
			"last_name": last_name,
			"mobile_no": phone,
			"username": phone,
			"new_password": password,
			"send_welcome_email": 0,
			"enabled": 1,
			"sr_email_is_placeholder": email_is_placeholder,
			"sr_must_change_password": 1,
			"roles": [{"role": role}],
		}
	)
	user.flags.ignore_permissions = True
	user.insert()

	return {
		"user": user.name,
		"temporary_password": password,
	}


@frappe.whitelist(methods=["POST"])
def reset_password(user: str, temporary_password: str | None = None) -> dict:
	frappe.only_for(ADMIN_ROLES)

	user_id = resolve_user(user)
	if user_id in frappe.STANDARD_USERS:
		frappe.throw(_("This user cannot be reset."), frappe.ValidationError)

	password = temporary_password or generate_temporary_password()
	user_doc = frappe.get_doc("User", user_id)
	user_doc.flags.ignore_permissions = True
	user_doc.new_password = password
	user_doc.logout_all_sessions = 1
	user_doc.save()

	frappe.db.set_value("User", user_id, "sr_must_change_password", 1)
	frappe.clear_cache(user=user_id)

	return {
		"user": user_id,
		"temporary_password": password,
	}


@frappe.whitelist(methods=["GET", "POST"])
def export_logs(page: int = 1, page_size: int = 20) -> dict:
	from supporter_registry.api.v1.exports import list_logs

	return list_logs(page=page, page_size=page_size)


@frappe.whitelist(methods=["POST"])
def anonymize_supporter(name: str, note: str) -> dict:
	from supporter_registry.registry import anonymize_supporter as _anonymize_supporter

	frappe.only_for(ADMIN_ROLES)
	return _anonymize_supporter(name, note)


@frappe.whitelist(methods=["POST"])
def export_supporters(payload: str | dict) -> dict:
	from supporter_registry.api.v1.exports import export_supporters as _export_supporters

	return _export_supporters(payload)
