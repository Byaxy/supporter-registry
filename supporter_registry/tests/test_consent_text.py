import frappe
from frappe.utils import today

from .base import SupporterRegistryTestCase


class TestConsentText(SupporterRegistryTestCase):
	def create_consent(self, version: str, active: bool = False):
		doc = frappe.get_doc(
			{
				"doctype": "Consent Text",
				"version": version,
				"effective_from": today(),
				"is_active": 1 if active else 0,
				"text": f"<p>{version}</p>",
			}
		)
		doc.insert()
		return doc

	def test_draft_fixture_is_inactive(self):
		self.assertTrue(frappe.db.exists("Consent Text", "draft-v1"))
		self.assertFalse(frappe.db.get_value("Consent Text", "draft-v1", "is_active"))

	def test_only_one_active_consent_text(self):
		first = self.create_consent("test-v1", active=True)
		with self.assertRaises(frappe.ValidationError):
			self.create_consent("test-v2", active=True)

		first.is_active = 0
		first.save()

		second = self.create_consent("test-v2", active=True)
		self.assertTrue(second.is_active)
