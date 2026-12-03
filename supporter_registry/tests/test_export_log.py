import frappe
from frappe.tests import IntegrationTestCase


class TestExportLog(IntegrationTestCase):
	def test_export_log_creation(self):
		doc = frappe.get_doc(
			{
				"doctype": "Export Log",
				"user": "Administrator",
				"export_type": "Supporters",
				"export_format": "Excel",
				"filters": '{"status": "Verified"}',
				"row_count": 10,
				"purpose": "Test export",
			}
		)
		doc.insert()

		self.assertTrue(doc.name)
		self.assertEqual(doc.timestamp is not None, True)
