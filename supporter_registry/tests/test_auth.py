from contextlib import contextmanager

import frappe
from frappe.utils.password import check_password

from supporter_registry.auth import (
	enforce_password_change,
	normalise_phone,
	placeholder_email,
	redirect_password_change,
	reject_placeholder_email_login,
	reset_password,
	update_password,
)


class TestAuthNormalisation(frappe.tests.IntegrationTestCase):
	def test_phone_variants(self):
		expected = "+256700000001"
		for phone in (
			"0700000001",
			"256700000001",
			"+256700000001",
			"+256 700 000 001",
			"0700-000-001",
		):
			self.assertEqual(normalise_phone(phone), expected)

	def test_invalid_phone(self):
		for phone in ("", "123", "+254700000001", "070000000"):
			with self.assertRaises(frappe.ValidationError):
				normalise_phone(phone)

	def test_placeholder_email(self):
		self.assertEqual(
			placeholder_email("+256700000001"),
			"256700000001@agents.supporter-registry.local",
		)


class TestAuthLifecycle(frappe.tests.IntegrationTestCase):
	def setUp(self):
		super().setUp()
		from unittest.mock import Mock

		frappe.set_user("Administrator")
		self.addCleanup(frappe.set_user, "Administrator")
		self.addCleanup(setattr, frappe.local.flags, "redirect_location", None)
		self.addCleanup(setattr, frappe.local.flags, "sr_password_change_redirect", None)
		self._login_manager = getattr(frappe.local, "login_manager", None)
		manager = Mock()
		manager.check_password.side_effect = check_password
		manager.login_as.side_effect = frappe.set_user
		frappe.local.login_manager = manager
		self.addCleanup(self._restore_login_manager)

	def _restore_login_manager(self):
		if self._login_manager is None:
			del frappe.local.login_manager
		else:
			frappe.local.login_manager = self._login_manager

	def create_agent(self, *, email: str | None = None):
		from supporter_registry.api.v1.admin import create_agent

		result = create_agent(
			phone="+256700000010",
			full_name="Auth Test",
			role="Field Agent",
			email=email,
			temporary_password="TempPass-43A1W",
		)
		self.addCleanup(self.delete_user, result["user"])
		return result

	def delete_user(self, user: str):
		frappe.set_user("Administrator")
		if frappe.db.exists("User", user):
			frappe.delete_doc("User", user, force=True)

	@contextmanager
	def request_path(self, path: str):
		original = getattr(frappe.local, "request", None)
		frappe.local.request = frappe._dict(path=path)
		try:
			yield
		finally:
			if original is None:
				del frappe.local.request
			else:
				frappe.local.request = original

	def test_placeholder_login_rejected(self):
		agent = self.create_agent()
		original_form_dict = frappe.local.form_dict
		try:
			frappe.local.form_dict = frappe._dict(usr=agent["user"])
			with self.assertRaises(frappe.AuthenticationError):
				reject_placeholder_email_login()

			frappe.local.form_dict = frappe._dict(usr="+256700000010")
			reject_placeholder_email_login()
		finally:
			frappe.local.form_dict = original_form_dict

	def test_placeholder_reset_rejected(self):
		agent = self.create_agent()
		with self.assertRaises(frappe.PermissionError):
			reset_password(agent["user"])

	def test_real_email_reset_is_rejected(self):
		agent = self.create_agent(email=f"{frappe.generate_hash(length=8)}@example.com")
		with self.assertRaises(frappe.PermissionError):
			reset_password(agent["user"])

	def test_first_login_guard_redirects(self):
		agent = self.create_agent()
		with self.set_user(agent["user"]):
			with self.request_path("/registry"):
				enforce_password_change()
			self.assertTrue(frappe.local.flags.sr_password_change_redirect)
			self.assertEqual(frappe.local.flags.redirect_location, "/update-password?first_login=1")

	def test_redirect_hook_sets_location(self):
		from werkzeug.wrappers import Response

		frappe.local.flags.sr_password_change_redirect = True
		frappe.local.flags.redirect_location = "/update-password?first_login=1"
		response = Response()

		redirect_password_change(response=response)

		self.assertEqual(response.status_code, 302)
		self.assertEqual(response.headers["Location"], "/update-password?first_login=1")

	def test_first_login_guard_allows_update_page(self):
		agent = self.create_agent()
		with self.set_user(agent["user"]):
			with self.request_path("/update-password"):
				enforce_password_change()

	def test_first_login_guard_allows_password_cmd(self):
		agent = self.create_agent()
		frappe.local.flags.sr_password_change_redirect = None
		original_form_dict = frappe.local.form_dict
		try:
			with self.set_user(agent["user"]):
				frappe.local.form_dict = frappe._dict(cmd="frappe.core.doctype.user.user.update_password")
				with self.request_path("/"):
					enforce_password_change()
		finally:
			frappe.local.form_dict = original_form_dict

		self.assertFalse(frappe.local.flags.get("sr_password_change_redirect"))

	def test_first_login_guard_blocks_api(self):
		agent = self.create_agent()
		with self.set_user(agent["user"]):
			with self.request_path("/api/method/supporter_registry.api.spike.ping"):
				with self.assertRaises(frappe.PermissionError):
					enforce_password_change()

	def test_password_change_clears_flag(self):
		agent = self.create_agent()
		frappe.cache.hset("redirect_after_login", agent["user"], "/registry")
		with self.set_user(agent["user"]):
			result = update_password(
				new_password="Changed-43A1W",
				old_password="TempPass-43A1W",
				logout_all_sessions=0,
			)

		self.assertEqual(result, "/registry")
		self.assertFalse(frappe.db.get_value("User", agent["user"], "sr_must_change_password"))
		self.assertTrue(check_password(agent["user"], "Changed-43A1W"))
