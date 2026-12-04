import frappe
from frappe.utils import today

from .base import SupporterRegistryTestCase


class TestPollingStation(SupporterRegistryTestCase):
	def create_station(self, parish, village=None, station_name="Test Station", status="Active"):
		doc = frappe.get_doc(
			{
				"doctype": "Polling Station",
				"code": f"PS-{frappe.generate_hash(length=10)}",
				"station_name": station_name,
				"parish": parish,
				"village": village,
				"status": status,
			}
		)
		doc.insert()
		return doc

	def test_station_under_parish(self):
		data = self.create_hierarchy()
		station = self.create_station(data["parish"].name, data["village"].name)
		self.assertEqual(station.parish, data["parish"].name)
		self.assertEqual(station.village, data["village"].name)

	def test_parish_must_be_parish_or_ward(self):
		data = self.create_hierarchy()
		with self.assertRaises(frappe.ValidationError):
			self.create_station(data["sub_county"].name)

	def test_village_must_belong_to_parish(self):
		data = self.create_hierarchy()
		other_parish = self.create_area("Other Parish", "Parish", data["sub_county"].name)

		with self.assertRaises(frappe.ValidationError):
			self.create_station(other_parish.name, data["village"].name)

	def test_active_station_under_retired_parish_rejected(self):
		data = self.create_hierarchy()
		data["parish"].status = "Retired"
		data["parish"].valid_to = today()
		data["parish"].save()

		with self.assertRaises(frappe.ValidationError):
			self.create_station(data["parish"].name)

	def test_active_station_under_retired_village_rejected(self):
		data = self.create_hierarchy()
		data["village"].status = "Retired"
		data["village"].valid_to = today()
		data["village"].save()

		with self.assertRaises(frappe.ValidationError):
			self.create_station(data["parish"].name, data["village"].name)

	def test_campaign_manager_can_add_station(self):
		data = self.create_hierarchy()
		manager = self.create_agent(role="Campaign Manager")
		frappe.get_doc(
			{
				"doctype": "Area Assignment",
				"user": manager["user"],
				"admin_area": data["parish"].name,
				"scope_role": "Campaign Manager",
				"active_from": today(),
			}
		).insert()

		with self.set_user(manager["user"]):
			station = self.create_station(data["parish"].name)

		self.assertTrue(frappe.db.exists("Polling Station", station.name))
