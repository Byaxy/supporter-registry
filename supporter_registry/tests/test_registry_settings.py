import frappe
from frappe.tests import IntegrationTestCase


class TestRegistrySettings(IntegrationTestCase):
	def test_defaults(self):
		settings = frappe.get_single("Registry Settings")
		self.assertEqual(settings.min_aggregate_count, 5)
		self.assertEqual(settings.duplicate_name_threshold, 0.85)
		self.assertEqual(frappe.db.get_single_value("Registry Settings", "min_aggregate_count"), 5)

	def test_fixture_records(self):
		for role in (
			"Registry Admin",
			"Principal",
			"Campaign Manager",
			"Area Coordinator",
			"Field Agent",
			"Analyst",
			"Results Officer",
		):
			self.assertTrue(frappe.db.exists("Role", role), role)

		meta = frappe.get_meta("User")
		self.assertTrue(meta.has_field("sr_email_is_placeholder"))
		self.assertTrue(meta.has_field("sr_must_change_password"))
