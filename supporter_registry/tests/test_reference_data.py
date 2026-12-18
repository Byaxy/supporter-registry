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
		self.assertIn("issue_fixture_sha256", checksums)
		self.assertIn("consent_text_fixture_sha256", checksums)
		self.assertTrue(all(checksums.values()))

	def test_fixture_manifest_is_ready(self):
		manifest = frappe.parse_json(
			frappe.read_file(frappe.get_app_path("supporter_registry", "reference_data", "manifest.json"))
		)
		self.assertEqual(manifest["status"], "ready")
		self.assertEqual(manifest["counts"]["admin_area_total"], 445)
		self.assertEqual(manifest["counts"]["polling_station_total"], 193)
		self.assertEqual(manifest["counts"]["issue_total"], 9)
		self.assertEqual(manifest["counts"]["consent_text_total"], 1)

	def test_import_is_enabled(self):
		self.assertTrue(frappe.get_meta("Admin Area").allow_import)
		self.assertTrue(frappe.get_meta("Polling Station").allow_import)
		self.assertTrue(frappe.get_meta("Consent Text").allow_import)
		self.assertTrue(frappe.get_meta("Issue").allow_import)
