import frappe
from frappe.utils import add_to_date, now_datetime

from supporter_registry.api.v1 import areas, bootstrap, dashboards, followups, interactions, supporters
from supporter_registry.registry import create_supporter

from .plan4_base import Plan4TestBase


class TestApi(Plan4TestBase):
	def test_bootstrap(self):
		agent = self.create_agent(role="Field Agent")
		self.assign_area(agent["user"], self.hierarchy["village"].name)

		with self.set_user(agent["user"]):
			data = bootstrap.get()

		self.assertEqual(data["user"]["name"], agent["user"])
		self.assertIn("Field Agent", data["roles"])
		self.assertEqual(data["consent_text"]["name"], self.consent.name)
		self.assertTrue(data["assignments"])

	def test_scoped_areas_tree(self):
		agent = self.create_agent(role="Field Agent")
		self.assign_area(agent["user"], self.hierarchy["village"].name)

		with self.set_user(agent["user"]):
			data = areas.tree()

		names = {row["name"] for row in data["areas"]}
		self.assertIn(self.hierarchy["village"].name, names)
		self.assertIn(self.hierarchy["parish"].name, names)
		self.assertNotIn(
			self.create_area("Outside Village", "Village", self.hierarchy["parish"].name).name, names
		)

	def test_create_is_idempotent(self):
		agent = self.create_agent(role="Field Agent")
		self.assign_area(agent["user"], self.hierarchy["village"].name)
		payload = self.write_payload("0700000300")
		baseline = frappe.db.count("Supporter")

		with self.set_user(agent["user"]):
			first = supporters.create(payload)
			second = supporters.create(payload)

		self.assertEqual(first["status"], "ok")
		self.assertEqual(first["doc"]["name"], second["doc"]["name"])
		self.assertEqual(frappe.db.count("Supporter"), baseline + 1)

	def test_list_get_and_search(self):
		agent = self.create_agent(role="Field Agent")
		self.assign_area(agent["user"], self.hierarchy["village"].name)

		with self.set_user(agent["user"]):
			created = supporters.create(self.write_payload("0700000309"))
			listed = supporters.list_supporters(search="Test Supporter")
			detail = supporters.get(created["doc"]["name"])

		self.assertTrue(any(row["name"] == created["doc"]["name"] for row in listed["rows"]))
		self.assertEqual(detail["doc"]["name"], created["doc"]["name"])

	def test_area_coordinator_can_create(self):
		coordinator = self.create_agent(role="Area Coordinator")
		self.assign_area(coordinator["user"], self.hierarchy["sub_county"].name, "Area Coordinator")

		with self.set_user(coordinator["user"]):
			result = supporters.create(self.write_payload("0700000310"))

		self.assertEqual(result["status"], "ok")

	def test_duplicate_phone_response(self):
		agent = self.create_agent(role="Field Agent")
		self.assign_area(agent["user"], self.hierarchy["village"].name)

		with self.set_user(agent["user"]):
			first = supporters.create(self.write_payload("0700000301"))
			second = supporters.create(self.write_payload("0700000301"))

		self.assertEqual(second["status"], "duplicate")
		self.assertEqual(second["existing"], first["doc"]["name"])

	def test_update_conflict(self):
		agent = self.create_agent(role="Field Agent")
		self.assign_area(agent["user"], self.hierarchy["village"].name)

		with self.set_user(agent["user"]):
			created = supporters.create(self.write_payload("0700000302"))
			doc = frappe.get_doc("Supporter", created["doc"]["name"])
			payload = frappe.as_json(
				{
					"base_modified": str(add_to_date(doc.modified, seconds=-1)),
					"data": {"full_name": "Changed Name"},
				}
			)
			result = supporters.update(doc.name, payload)

		self.assertEqual(result["status"], "conflict")
		self.assertEqual(frappe.db.get_value("Supporter", doc.name, "full_name"), "Test Supporter")

	def test_agent_cannot_update_outside_assignment(self):
		agent = self.create_agent(role="Field Agent")
		self.assign_area(agent["user"], self.hierarchy["village"].name)
		other_village = self.create_area("Outside Village 2", "Village", self.hierarchy["parish"].name)
		other = self.make_supporter("0700000303", other_village.name)

		with self.set_user(agent["user"]):
			with self.assertRaises(frappe.PermissionError):
				supporters.update(other, frappe.as_json({"data": {"full_name": "Hack"}}))

	def test_withdraw(self):
		agent = self.create_agent(role="Field Agent")
		self.assign_area(agent["user"], self.hierarchy["village"].name)

		with self.set_user(agent["user"]):
			created = supporters.create(self.write_payload("0700000304"))
			result = supporters.withdraw(created["doc"]["name"], "Verbal", "Requested")

		self.assertEqual(result["doc"]["status"], "Withdrawn")

	def test_verify_and_merge(self):
		coordinator = self.create_agent(role="Area Coordinator")
		self.assign_area(coordinator["user"], self.hierarchy["sub_county"].name, "Area Coordinator")
		target = self.make_supporter("0700000305")
		source = self.make_supporter("0700000306")

		with self.set_user(coordinator["user"]):
			verified = supporters.verify(target)
			marked = supporters.mark_duplicate(source, target)
			interaction = interactions.create(
				frappe.as_json(
					{
						"client_uuid": frappe.generate_hash(length=32),
						"data": {
							"supporter": source,
							"interaction_type": "Call",
							"channel": "Phone",
							"occurred_at": now_datetime(),
							"status": "Open",
						},
					}
				)
			)
			merged = supporters.merge(source, target)

		self.assertEqual(verified["doc"]["status"], "Verified")
		self.assertEqual(marked["doc"]["status"], "Duplicate")
		self.assertEqual(merged["status"], "ok")
		self.assertEqual(
			frappe.db.get_value("Interaction", interaction["doc"]["name"], "supporter"),
			target,
		)

	def test_interaction_and_followups(self):
		agent = self.create_agent(role="Field Agent")
		self.assign_area(agent["user"], self.hierarchy["village"].name)

		with self.set_user(agent["user"]):
			created = supporters.create(self.write_payload("0700000307"))
			interaction = interactions.create(
				frappe.as_json(
					{
						"client_uuid": frappe.generate_hash(length=32),
						"data": {
							"supporter": created["doc"]["name"],
							"interaction_type": "Call",
							"channel": "Phone",
							"occurred_at": add_to_date(now_datetime(), days=-2),
							"follow_up_due": add_to_date(now_datetime(), days=-1),
							"status": "Open",
						},
					}
				)
			)
			followups_data = followups.list_followups()

		self.assertEqual(interaction["status"], "ok")
		self.assertTrue(followups_data["rows"])

	def test_supporter_list_area_filter(self):
		coordinator = self.create_agent(role="Area Coordinator")
		self.assign_area(coordinator["user"], self.hierarchy["sub_county"].name, "Area Coordinator")
		own = self.make_supporter("0700000311")
		outside_sub_county = self.create_area(
			"List Outside Sub-county",
			"Sub-county",
			self.hierarchy["county"].name,
		)
		outside_parish = self.create_area("List Outside Parish", "Parish", outside_sub_county.name)
		outside_village = self.create_area("List Outside Village", "Village", outside_parish.name)
		outside = self.make_supporter("0700000312", outside_village.name)

		with self.set_user(coordinator["user"]):
			result = supporters.list_supporters(area=self.hierarchy["sub_county"].name)

		names = {row["name"] for row in result["rows"]}
		self.assertIn(own, names)
		self.assertNotIn(outside, names)

	def test_analyst_dashboard_aggregates_only(self):
		analyst = self.create_agent(role="Analyst")
		self.assign_area(analyst["user"], self.hierarchy["sub_county"].name, "Analyst")
		self.make_supporter("0700000308")

		with self.set_user(analyst["user"]):
			with self.assertRaises(frappe.PermissionError):
				supporters.list_supporters()
			result = dashboards.summary()

		self.assertGreaterEqual(result["total_active"], 1)
