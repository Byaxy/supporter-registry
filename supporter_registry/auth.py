import re

import frappe
from frappe import _

APP_ROLES = (
	"Registry Admin",
	"Principal",
	"Campaign Manager",
	"Area Coordinator",
	"Field Agent",
	"Analyst",
	"Results Officer",
)
ADMIN_ROLES = ("Registry Admin", "System Manager")
PLACEHOLDER_DOMAIN = "agents.supporter-registry.local"
PHONE_PATTERN = re.compile(r"^\+2567\d{8}$")

CHANGE_PASSWORD_PATHS = {
	"/login",
	"/update-password",
	"/api/method/login",
	"/api/method/logout",
	"/api/method/frappe.auth.get_logged_user",
	"/api/method/frappe.core.doctype.user.user.test_password_strength",
	"/api/method/frappe.core.doctype.user.user.update_password",
	"/website_script.js",
	"/favicon.ico",
}
CHANGE_PASSWORD_COMMANDS = {
	"frappe.core.doctype.user.user.test_password_strength",
	"frappe.core.doctype.user.user.update_password",
}
CHANGE_PASSWORD_PREFIXES = ("/assets/", "/files/")


def normalise_phone(phone: str | None) -> str:
	digits = re.sub(r"\D", "", phone or "")
	if digits.startswith("00"):
		digits = digits[2:]
	if digits.startswith("256"):
		digits = digits[3:]
	if digits.startswith("0"):
		digits = digits[1:]

	normalised = f"+256{digits}"
	if not PHONE_PATTERN.fullmatch(normalised):
		frappe.throw(_("Enter a valid Ugandan phone number."), frappe.ValidationError)
	return normalised


def placeholder_email(phone: str) -> str:
	return f"{normalise_phone(phone).lstrip('+')}@{PLACEHOLDER_DOMAIN}"


def is_placeholder_email(email: str | None) -> bool:
	return (email or "").strip().lower().endswith(f"@{PLACEHOLDER_DOMAIN}")


def resolve_user(identifier: str | None) -> str:
	identifier = (identifier or "").strip()
	if not identifier:
		frappe.throw(_("User is required."), frappe.ValidationError)

	if frappe.db.exists("User", identifier):
		return identifier

	for field in ("username", "mobile_no"):
		user = frappe.db.get_value("User", {field: identifier}, "name")
		if user:
			return user

	try:
		phone = normalise_phone(identifier)
	except frappe.ValidationError:
		phone = None
	if phone:
		user = frappe.db.get_value("User", {"mobile_no": phone}, "name")
		if user:
			return user

	frappe.throw(_("User not found."), frappe.DoesNotExistError)


def reject_placeholder_email_login(login_manager=None) -> None:
	login_input = (frappe.form_dict.get("usr") or "").strip().lower()
	if not login_input:
		return
	if frappe.db.exists("User", {"name": login_input, "sr_email_is_placeholder": 1}):
		frappe.throw(
			_("Use your phone number or username to sign in."),
			frappe.AuthenticationError,
			title=_("Login not allowed"),
		)


def enforce_password_change() -> None:
	user = frappe.session.user
	if user in ("Guest", "Administrator"):
		return
	if not frappe.db.get_value("User", user, "sr_must_change_password"):
		return

	path = frappe.local.request.path
	command = (getattr(frappe.local, "form_dict", {}) or {}).get("cmd")
	if (
		path in CHANGE_PASSWORD_PATHS
		or path.startswith(CHANGE_PASSWORD_PREFIXES)
		or command in CHANGE_PASSWORD_COMMANDS
	):
		return
	if path.startswith("/api/"):
		frappe.throw(
			_("Change your password before continuing."),
			frappe.PermissionError,
			title=_("Password change required"),
		)

	headers = getattr(frappe.local.request, "headers", None)
	accept = headers.get("Accept", "") if headers else ""
	if "text/html" in accept:
		frappe.cache.hset("redirect_after_login", user, path)

	frappe.local.flags.sr_password_change_redirect = True
	frappe.local.flags.redirect_location = "/update-password?first_login=1"


def redirect_password_change(response=None, request=None) -> None:
	if not frappe.local.flags.get("sr_password_change_redirect") or response is None:
		return
	response.status_code = 302
	response.headers["Location"] = frappe.local.flags.redirect_location
	response.set_data(b"")


@frappe.whitelist(allow_guest=True, methods=["POST"])
def update_password(
	new_password: str,
	logout_all_sessions: int = 0,
	key: str | None = None,
	old_password: str | None = None,
):
	from frappe.core.doctype.user.user import update_password as _update_password

	user = frappe.session.user
	redirect_to = frappe.cache.hget("redirect_after_login", user) if user != "Guest" else None

	result = _update_password(
		new_password=new_password,
		logout_all_sessions=logout_all_sessions,
		key=key,
		old_password=old_password,
	)

	user = frappe.session.user
	if user != "Guest" and frappe.db.get_value("User", user, "sr_must_change_password"):
		frappe.db.set_value("User", user, "sr_must_change_password", 0)
		frappe.clear_cache(user=user)
		return redirect_to or "/registry"

	return result


@frappe.whitelist(allow_guest=True, methods=["POST"])
def reset_password(user: str):
	from frappe.core.doctype.user.user import reset_password as _reset_password

	if frappe.db.exists("User", {"name": (user or "").strip().lower(), "sr_email_is_placeholder": 1}):
		frappe.throw(
			_("Password reset by email is not available for this account."),
			frappe.PermissionError,
			title=_("Use your administrator"),
		)

	return _reset_password(user)
