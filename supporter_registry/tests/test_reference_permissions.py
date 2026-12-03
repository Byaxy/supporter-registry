import frappe

from .base import SupporterRegistryTestCase


class TestReferencePermissions(SupporterRegistryTestCase):
	def test_registry_admin_can_import(self):
		admin_agent = self.create_agent(role="Registry Admin")
		self.assertTrue(frappe.has_permission("Admin Area", "import", user=admin_agent["user"]))
		self.assertTrue(frappe.has_permission("Polling Station", "import", user=admin_agent["user"]))

	def test_campaign_manager_cannot_import(self):
		manager = self.create_agent(role="Campaign Manager")
		self.assertFalse(frappe.has_permission("Admin Area", "import", user=manager["user"]))
		self.assertFalse(frappe.has_permission("Polling Station", "import", user=manager["user"]))

	def test_field_agent_cannot_read_admin_areas(self):
		agent = self.create_agent(role="Field Agent")
		self.assertFalse(frappe.has_permission("Admin Area", "read", user=agent["user"]))
		self.assertFalse(frappe.has_permission("Polling Station", "read", user=agent["user"]))
