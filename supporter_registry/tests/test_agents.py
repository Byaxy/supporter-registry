import frappe

from supporter_registry.api.v1 import agents

from .plan4_base import Plan4TestBase


class TestAgentsApi(Plan4TestBase):
	def principal(self):
		principal = self.create_agent(role="Principal")
		self.assign_area(principal["user"], self.hierarchy["district"].name, "Principal")
		return principal

	def test_principal_can_manage_assignments(self):
		principal = self.principal()
		agent = self.create_agent(role="Field Agent")
		payload = frappe.as_json(
			{
				"data": {
					"user": agent["user"],
					"admin_area": self.hierarchy["parish"].name,
					"scope_role": "Field Agent",
					"active_from": "2026-01-01",
				}
			}
		)

		with self.set_user(principal["user"]):
			created = agents.create_assignment(payload)
			listed = agents.assignments(area=self.hierarchy["district"].name)
			users = agents.search_users("Test Agent")

		self.assertEqual(created["status"], "ok")
		self.assertIn(created["doc"]["name"], {row["name"] for row in listed["rows"]})
		self.assertTrue(any(row["name"] == agent["user"] for row in users["users"]))

	def test_area_coordinator_cannot_assign_outside_scope(self):
		coordinator = self.create_agent(role="Area Coordinator")
		self.assign_area(coordinator["user"], self.hierarchy["sub_county"].name, "Area Coordinator")
		agent = self.create_agent(role="Field Agent")
		outside_sub_county = self.create_area(
			"Agents Outside Sub-county",
			"Sub-county",
			self.hierarchy["county"].name,
		)
		outside_parish = self.create_area("Agents Outside Parish", "Parish", outside_sub_county.name)
		outside_village = self.create_area("Agents Outside Village", "Village", outside_parish.name)

		with self.set_user(coordinator["user"]):
			with self.assertRaises(frappe.PermissionError):
				agents.create_assignment(
					{
						"data": {
							"user": agent["user"],
							"admin_area": outside_village.name,
							"scope_role": "Field Agent",
						}
					}
				)

	def test_analyst_cannot_manage_agents(self):
		analyst = self.create_agent(role="Analyst")
		with self.set_user(analyst["user"]):
			with self.assertRaises(frappe.PermissionError):
				agents.assignments()
