import frappe
from frappe.utils import add_to_date, today

from .base import SupporterRegistryTestCase


class TestAreaAssignment(SupporterRegistryTestCase):
	def test_area_assignment(self):
		hierarchy = self.create_hierarchy()
		agent = self.create_agent(role="Field Agent")

		doc = frappe.get_doc(
			{
				"doctype": "Area Assignment",
				"user": agent["user"],
				"admin_area": hierarchy["village"].name,
				"scope_role": "Field Agent",
				"active_from": today(),
			}
		)
		doc.insert()

		self.assertEqual(doc.assigned_by, "Administrator")
		self.assertEqual(doc.scope_role, "Field Agent")

	def test_active_to_before_active_from_rejected(self):
		hierarchy = self.create_hierarchy()
		agent = self.create_agent(role="Field Agent")

		with self.assertRaises(frappe.ValidationError):
			frappe.get_doc(
				{
					"doctype": "Area Assignment",
					"user": agent["user"],
					"admin_area": hierarchy["village"].name,
					"scope_role": "Field Agent",
					"active_from": today(),
					"active_to": add_to_date(today(), days=-1),
				}
			).insert()

	def test_invalid_scope_role_rejected(self):
		hierarchy = self.create_hierarchy()
		agent = self.create_agent(role="Field Agent")

		with self.assertRaises(frappe.ValidationError):
			frappe.get_doc(
				{
					"doctype": "Area Assignment",
					"user": agent["user"],
					"admin_area": hierarchy["village"].name,
					"scope_role": "Invalid Role",
					"active_from": today(),
				}
			).insert()
