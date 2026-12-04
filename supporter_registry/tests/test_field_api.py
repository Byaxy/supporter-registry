import frappe

from supporter_registry.api.v1 import areas, field

from .plan4_base import Plan4TestBase


class TestFieldApi(Plan4TestBase):
	def make_station(self, parish, village=None):
		doc = frappe.get_doc(
			{
				"doctype": "Polling Station",
				"code": f"PS-{frappe.generate_hash(length=10)}",
				"station_name": "Field Station",
				"parish": parish,
				"village": village,
			}
		)
		doc.insert()
		return doc

	def test_field_home_for_agent(self):
		agent = self.create_agent(role="Field Agent")
		self.assign_area(agent["user"], self.hierarchy["village"].name)
		self.make_supporter("0700000700", user=agent["user"])

		with self.set_user(agent["user"]):
			result = field.home()

		self.assertGreaterEqual(result["total"], 1)
		self.assertGreaterEqual(result["pending_review"], 1)

	def test_field_home_for_admin(self):
		admin = self.create_agent(role="Registry Admin")
		self.make_supporter("0700000701")

		with self.set_user(admin["user"]):
			result = field.home()

		self.assertGreaterEqual(result["total"], 1)

	def test_field_home_blocks_non_field_roles(self):
		principal = self.create_agent(role="Principal")
		with self.set_user(principal["user"]):
			with self.assertRaises(frappe.PermissionError):
				field.home()

	def test_stations_are_scoped_by_village(self):
		agent = self.create_agent(role="Field Agent")
		other_village = self.create_area("Station Other", "Village", self.hierarchy["parish"].name)
		self.assign_area(agent["user"], self.hierarchy["village"].name)
		first = self.make_station(self.hierarchy["parish"].name, self.hierarchy["village"].name)
		second = self.make_station(self.hierarchy["parish"].name, other_village.name)

		with self.set_user(agent["user"]):
			result = areas.stations(village=self.hierarchy["village"].name)
			all_stations = areas.stations()

		self.assertEqual([row.name for row in result["stations"]], [first.name])
		self.assertEqual([row.name for row in all_stations["stations"]], [first.name])
		self.assertNotIn(second.name, [row.name for row in all_stations["stations"]])

	def test_stations_reject_outside_village(self):
		agent = self.create_agent(role="Field Agent")
		other_village = self.create_area("Station Outside", "Village", self.hierarchy["parish"].name)
		self.assign_area(agent["user"], self.hierarchy["village"].name)

		with self.set_user(agent["user"]):
			with self.assertRaises(frappe.PermissionError):
				areas.stations(village=other_village.name)
