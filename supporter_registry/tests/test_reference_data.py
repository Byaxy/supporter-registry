import frappe

from supporter_registry.setup.reference_data import (
	get_reference_data_counts,
	get_reference_fixture_checksums,
	rebuild_admin_area_nested_set,
	validate_nested_set,
)

from .base import SupporterRegistryTestCase


class TestReferenceData(SupporterRegistryTestCase):
	def test_counts_and_nested_set(self):
		data = self.create_hierarchy()

		rebuild_admin_area_nested_set()
		validate_nested_set()

		counts = get_reference_data_counts()
		self.assertGreaterEqual(counts["admin_area_total"], 5)
		self.assertGreaterEqual(counts["admin_area_by_level"]["1"], 1)
		self.assertGreaterEqual(counts["admin_area_by_level"]["3"], 1)
		self.assertGreaterEqual(counts["admin_area_by_unit_type"]["Parish"], 1)

		for area in data.values():
			area.reload()
			self.assertLess(area.lft, area.rgt)

	def test_fixture_checksum_keys_exist(self):
		checksums = get_reference_fixture_checksums()
		self.assertIn("admin_area_fixture_sha256", checksums)
		self.assertIn("polling_station_fixture_sha256", checksums)

	def test_import_is_enabled(self):
		self.assertTrue(frappe.get_meta("Admin Area").allow_import)
		self.assertTrue(frappe.get_meta("Polling Station").allow_import)
		self.assertTrue(frappe.get_meta("Consent Text").allow_import)
		self.assertTrue(frappe.get_meta("Issue").allow_import)
