import frappe

from supporter_registry.api.v1 import supporters

from .plan4_base import Plan4TestBase


class TestWithdrawal(Plan4TestBase):
	def field_agent(self):
		agent = self.create_agent(role="Field Agent")
		self.assign_area(agent["user"], self.hierarchy["village"].name)
		return agent

	def test_owner_can_withdraw_and_record_is_hidden(self):
		agent = self.field_agent()
		name = self.make_supporter("0700000600", user=agent["user"])

		with self.set_user(agent["user"]):
			result = supporters.withdraw(name, "Written", "Requested by supporter")
			with self.assertRaises(frappe.PermissionError):
				supporters.get(name)
			rows = supporters.list_supporters(status="Withdrawn")

		doc = frappe.get_doc("Supporter", name)
		self.assertEqual(result["doc"]["status"], "Withdrawn")
		self.assertEqual(doc.status, "Withdrawn")
		self.assertEqual(doc.consent_given, 0)
		self.assertEqual(doc.withdrawal_method, "Written")
		self.assertEqual(doc.withdrawal_note, "Requested by supporter")
		self.assertIsNotNone(doc.consent_withdrawn_at)
		self.assertIsNone(doc.phone_key)
		self.assertEqual(rows["rows"], [])

	def test_agent_cannot_withdraw_another_users_record(self):
		agent = self.field_agent()
		other = self.make_supporter("0700000601")

		with self.set_user(agent["user"]):
			with self.assertRaises(frappe.PermissionError):
				supporters.withdraw(other, "Written", "Not mine")

	def test_repeated_withdrawal_is_rejected(self):
		name = self.make_supporter("0700000602")
		supporters.withdraw(name, "Written", "First request")

		with self.set_user("Administrator"):
			with self.assertRaises(frappe.ValidationError):
				supporters.withdraw(name, "Written", "Second request")
