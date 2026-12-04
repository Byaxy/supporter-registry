import frappe
from frappe.utils import today

from supporter_registry.api.v1 import supporters
from supporter_registry.registry import create_supporter

from .test_supporter import SupporterTestBase


class Plan4TestBase(SupporterTestBase):
	def assign_area(self, user, area, role="Field Agent"):
		doc = frappe.get_doc(
			{
				"doctype": "Area Assignment",
				"user": user,
				"admin_area": area,
				"scope_role": role,
				"active_from": today(),
			}
		)
		doc.insert()
		self.addCleanup(self.delete_assignment, doc.name)
		return doc

	def delete_assignment(self, name):
		if frappe.db.exists("Area Assignment", name):
			frappe.delete_doc("Area Assignment", name, ignore_permissions=True)

	def make_supporter(self, phone, village=None, user=None, **overrides):
		data = self.supporter_data(
			phone=phone,
			village=village or self.hierarchy["village"].name,
			**overrides,
		)
		if user:
			with self.set_user(user):
				return create_supporter(data)["doc"]["name"]
		return create_supporter(data)["doc"]["name"]

	def write_payload(self, phone, client_uuid=None, **overrides):
		data = self.supporter_data(
			phone=phone,
			village=self.hierarchy["village"].name,
			**overrides,
		)
		if "top_issues" in data:
			data["top_issues"] = [
				{"issue": row.get("issue"), "rank": row.get("rank", index + 1)}
				for index, row in enumerate(data["top_issues"])
			]
		return frappe.as_json(
			{
				"client_uuid": client_uuid or frappe.generate_hash(length=32),
				"data": data,
			}
		)
