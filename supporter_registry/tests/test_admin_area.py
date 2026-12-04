import frappe
from frappe.utils import today

from supporter_registry.setup.reference_data import (
	get_reference_data_counts,
	rebuild_admin_area_nested_set,
)

from .base import SupporterRegistryTestCase


class TestAdminArea(SupporterRegistryTestCase):
	def test_level_and_group_are_derived(self):
		data = self.create_hierarchy()

		self.assertEqual(data["district"].level, 1)
		self.assertTrue(data["district"].is_group)
		self.assertEqual(data["county"].level, 2)
		self.assertTrue(data["county"].is_group)
		self.assertEqual(data["sub_county"].level, 3)
		self.assertTrue(data["sub_county"].is_group)
		self.assertEqual(data["parish"].level, 4)
		self.assertTrue(data["parish"].is_group)
		self.assertEqual(data["village"].level, 5)
		self.assertFalse(data["village"].is_group)

	def test_invalid_unit_type_for_level(self):
		district = self.create_area("Test District", "District")
		with self.assertRaises(frappe.ValidationError):
			self.create_area("Wrong Child", "Village", district.name)

	def test_only_district_can_be_root(self):
		with self.assertRaises(frappe.ValidationError):
			self.create_area("Root County", "County")

	def test_missing_parent_rejected(self):
		with self.assertRaises(frappe.ValidationError):
			self.create_area("Missing Parent", "County", "DOES-NOT-EXIST")

	def test_structural_edit_requires_retire_and_new(self):
		area = self.create_area("Original District", "District")
		area.area_name = "Changed District"

		with self.assertRaises(frappe.ValidationError):
			area.save()

	def test_retire_sets_valid_to_and_blocks_future_edits(self):
		area = self.create_area("Retire District", "District")
		area.status = "Retired"
		area.valid_to = today()
		area.save()

		self.assertEqual(frappe.db.get_value("Admin Area", area.name, "status"), "Retired")
		area.area_name = "Changed After Retire"
		with self.assertRaises(frappe.ValidationError):
			area.save()

	def test_retired_requires_valid_to(self):
		area = self.create_area("Retire No Date", "District")
		area.status = "Retired"

		with self.assertRaises(frappe.ValidationError):
			area.save()

	def test_fixture_import_preserves_retirement(self):
		area = self.create_area("Fixture Retire", "District")
		area.status = "Retired"
		area.valid_to = today()
		area.save()
		retired_on = area.valid_to

		area.status = "Active"
		area.valid_to = None
		frappe.flags.in_import = True
		try:
			area.save()
		finally:
			frappe.flags.in_import = False

		area.reload()
		self.assertEqual(area.status, "Retired")
		self.assertEqual(str(area.valid_to), str(retired_on))

	def test_active_child_under_retired_parent_rejected(self):
		data = self.create_hierarchy()
		data["sub_county"].status = "Retired"
		data["sub_county"].valid_to = today()
		data["sub_county"].save()

		with self.assertRaises(frappe.ValidationError):
			self.create_area("Blocked Parish", "Parish", data["sub_county"].name)

	def test_campaign_manager_can_only_add_leaf(self):
		data = self.create_hierarchy()
		manager = self.create_agent(role="Campaign Manager")
		frappe.get_doc(
			{
				"doctype": "Area Assignment",
				"user": manager["user"],
				"admin_area": data["sub_county"].name,
				"scope_role": "Campaign Manager",
				"active_from": today(),
			}
		).insert()

		with self.set_user(manager["user"]):
			leaf = self.create_area("Agent Village", "Village", data["parish"].name)
			self.assertEqual(leaf.level, 5)

			with self.assertRaises(frappe.PermissionError):
				self.create_area("Agent Parish", "Parish", data["sub_county"].name)

	def test_campaign_manager_cannot_edit_existing_area(self):
		data = self.create_hierarchy()
		manager = self.create_agent(role="Campaign Manager")

		with self.set_user(manager["user"]):
			village = frappe.get_doc("Admin Area", data["village"].name)
			village.area_name = "Changed Village"
			with self.assertRaises((frappe.PermissionError, frappe.ValidationError)):
				village.save()

	def test_nested_set_rebuild_and_counts(self):
		data = self.create_hierarchy()

		rebuild_admin_area_nested_set()
		for area in data.values():
			area.reload()
			self.assertLess(area.lft, area.rgt)

		counts = get_reference_data_counts()
		self.assertGreaterEqual(counts["admin_area_total"], 5)
		self.assertGreaterEqual(counts["admin_area_by_level"]["1"], 1)
		self.assertGreaterEqual(counts["admin_area_by_level"]["5"], 1)
