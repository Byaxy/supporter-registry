import frappe
from frappe.utils.password import check_password

from supporter_registry.api.v1 import admin

from .base import SupporterRegistryTestCase


class TestAdmin(SupporterRegistryTestCase):
	def test_create_agent_with_placeholder_email(self):
		result = self.create_agent(role="Field Agent")
		user = frappe.get_doc("User", result["user"])

		self.assertEqual(user.mobile_no, user.username)
		self.assertTrue(user.sr_email_is_placeholder)
		self.assertTrue(user.sr_must_change_password)
		self.assertTrue(user.email.endswith("@agents.supporter-registry.local"))
		self.assertEqual(user.get("roles")[0].role, "Field Agent")
		self.assertTrue(check_password(user.name, result["temporary_password"]))

	def test_create_agent_with_real_email(self):
		email = f"{frappe.generate_hash(length=8)}@example.com"
		result = self.create_agent(role="Area Coordinator", email=email)
		user = frappe.get_doc("User", result["user"])

		self.assertEqual(user.email, email)
		self.assertFalse(user.sr_email_is_placeholder)
		self.assertTrue(user.sr_must_change_password)
		self.assertTrue(check_password(user.name, result["temporary_password"]))

	def test_duplicate_phone_rejected(self):
		result = self.create_agent()
		phone = frappe.db.get_value("User", result["user"], "mobile_no")

		with self.assertRaises(frappe.ValidationError):
			admin.create_agent(
				phone=phone,
				full_name="Duplicate Agent",
				role="Field Agent",
			)

	def test_invalid_role_rejected(self):
		with self.assertRaises(frappe.ValidationError):
			admin.create_agent(
				phone=self.next_phone(),
				full_name="Invalid Role",
				role="System Manager",
			)

	def test_non_admin_cannot_create_agent(self):
		result = self.create_agent()
		with self.set_user(result["user"]):
			with self.assertRaises(frappe.PermissionError):
				admin.create_agent(
					phone=self.next_phone(),
					full_name="Not Allowed",
					role="Field Agent",
				)

	def test_registry_admin_can_create_agent(self):
		admin_agent = self.create_agent(role="Registry Admin")
		with self.set_user(admin_agent["user"]):
			result = admin.create_agent(
				phone=self.next_phone(),
				full_name="Managed Agent",
				role="Field Agent",
			)
			self.addCleanup(self.delete_user, result["user"])

		self.assertTrue(frappe.db.exists("User", result["user"]))

	def test_reset_password(self):
		result = self.create_agent()
		new_password = "ResetPass-43A1W"

		admin.reset_password(result["user"], temporary_password=new_password)

		self.assertTrue(check_password(result["user"], new_password))
		self.assertTrue(frappe.db.get_value("User", result["user"], "sr_must_change_password"))
		with self.assertRaises(frappe.AuthenticationError):
			check_password(result["user"], result["temporary_password"])

	def test_registry_admin_can_reset_password(self):
		target = self.create_agent()
		admin_agent = self.create_agent(role="Registry Admin")
		new_password = "AdminReset-43A1W"

		with self.set_user(admin_agent["user"]):
			admin.reset_password(target["user"], temporary_password=new_password)

		self.assertTrue(check_password(target["user"], new_password))
		self.assertTrue(frappe.db.get_value("User", target["user"], "sr_must_change_password"))

	def test_reset_blocks_standard_users(self):
		with self.assertRaises(frappe.ValidationError):
			admin.reset_password("Administrator")
