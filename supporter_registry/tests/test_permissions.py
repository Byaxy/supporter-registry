import frappe
from frappe.utils import today

from supporter_registry.registry import create_supporter

from .test_supporter import SupporterTestBase


class TestPermissions(SupporterTestBase):
	def assign(self, user, area, role="Field Agent"):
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

	def make_supporter(self, phone, village, user=None):
		data = self.supporter_data(phone=phone, village=village)
		if user:
			with self.set_user(user):
				return create_supporter(data)["doc"]["name"]
		return create_supporter(data)["doc"]["name"]

	def test_assignment_syncs_and_removes_user_permission(self):
		agent = self.create_agent(role="Field Agent")
		assignment = self.assign(agent["user"], self.hierarchy["village"].name)

		permission = frappe.db.exists(
			"User Permission",
			{"user": agent["user"], "allow": "Admin Area", "for_value": self.hierarchy["village"].name},
		)
		self.assertTrue(permission)

		frappe.delete_doc("Area Assignment", assignment.name, ignore_permissions=True)
		self.assertFalse(
			frappe.db.exists(
				"User Permission",
				{"user": agent["user"], "allow": "Admin Area", "for_value": self.hierarchy["village"].name},
			)
		)

	def test_parent_assignment_covers_descendant_village(self):
		agent = self.create_agent(role="Field Agent")
		self.assign(agent["user"], self.hierarchy["parish"].name)
		supporter = self.make_supporter("0700000200", self.hierarchy["village"].name, agent["user"])

		with self.set_user(agent["user"]):
			rows = frappe.get_list("Supporter", filters={"name": supporter}, fields=["name"])
		self.assertEqual([row.name for row in rows], [supporter])

	def test_agent_cannot_see_other_village(self):
		agent = self.create_agent(role="Field Agent")
		other_village = self.create_area("Other Village", "Village", self.hierarchy["parish"].name)
		self.assign(agent["user"], self.hierarchy["village"].name)
		own = self.make_supporter("0700000201", self.hierarchy["village"].name, agent["user"])
		other = self.make_supporter("0700000202", other_village.name)

		with self.set_user(agent["user"]):
			rows = frappe.get_list(
				"Supporter",
				filters={"name": ["in", [own, other]]},
				fields=["name"],
			)
		self.assertEqual([row.name for row in rows], [own])

	def test_area_coordinator_sees_assigned_subcounty(self):
		coordinator = self.create_agent(role="Area Coordinator")
		self.assign(coordinator["user"], self.hierarchy["sub_county"].name, "Area Coordinator")
		first = self.make_supporter("0700000203", self.hierarchy["village"].name)
		second_village = self.create_area("Second Village", "Village", self.hierarchy["parish"].name)
		second = self.make_supporter("0700000204", second_village.name)

		with self.set_user(coordinator["user"]):
			rows = frappe.get_list(
				"Supporter",
				filters={"name": ["in", [first, second]]},
				fields=["name"],
			)
		self.assertEqual({row.name for row in rows}, {first, second})

	def test_unassigned_non_admin_sees_nothing(self):
		principal = self.create_agent(role="Principal")
		supporter = self.make_supporter("0700000205", self.hierarchy["village"].name)

		with self.set_user(principal["user"]):
			rows = frappe.get_list("Supporter", filters={"name": supporter}, fields=["name"])
		self.assertEqual(rows, [])

	def test_analyst_has_no_supporter_read(self):
		analyst = self.create_agent(role="Analyst")
		self.assertFalse(frappe.has_permission("Supporter", "read", user=analyst["user"]))

	def test_agent_cannot_write_review_fields(self):
		agent = self.create_agent(role="Field Agent")
		self.assign(agent["user"], self.hierarchy["village"].name)
		supporter = self.make_supporter("0700000206", self.hierarchy["village"].name, agent["user"])

		with self.set_user(agent["user"]):
			doc = frappe.get_doc("Supporter", supporter)
			doc.verification_note = "Agent should not write this"
			doc.save()
			doc.reload()
		self.assertIsNone(doc.verification_note)

	def test_agent_cannot_change_status(self):
		agent = self.create_agent(role="Field Agent")
		self.assign(agent["user"], self.hierarchy["village"].name)
		supporter = self.make_supporter("0700000207", self.hierarchy["village"].name, agent["user"])

		with self.set_user(agent["user"]):
			doc = frappe.get_doc("Supporter", supporter)
			doc.status = "Verified"
			with self.assertRaises(frappe.PermissionError):
				doc.save()
