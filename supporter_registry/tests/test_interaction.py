import frappe
from frappe.utils import now_datetime

from supporter_registry.registry import create_supporter, withdraw_supporter

from .test_supporter import SupporterTestBase


class TestInteraction(SupporterTestBase):
	def create_interaction(self, supporter):
		doc = frappe.get_doc(
			{
				"doctype": "Interaction",
				"supporter": supporter,
				"interaction_type": "Call",
				"channel": "Phone",
				"occurred_at": now_datetime(),
				"outcome": "Connected",
				"status": "Open",
			}
		)
		doc.insert()
		return doc

	def test_interaction_gets_client_uuid(self):
		result = create_supporter(self.supporter_data(phone="0700000111"))
		interaction = self.create_interaction(result["doc"]["name"])

		self.assertTrue(interaction.client_uuid)
		self.assertEqual(interaction.status, "Open")

	def test_interaction_rejects_withdrawn_supporter(self):
		result = create_supporter(self.supporter_data(phone="0700000112"))
		withdraw_supporter(result["doc"]["name"], "Verbal")

		with self.assertRaises(frappe.ValidationError):
			self.create_interaction(result["doc"]["name"])
