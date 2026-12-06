from unittest.mock import patch

import frappe

from supporter_registry.api.v1 import admin, exports

from .plan4_base import Plan4TestBase


class TestExports(Plan4TestBase):
	def admin(self):
		return self.create_agent(role="Registry Admin")

	def test_excel_export_writes_log(self):
		admin = self.admin()
		self.make_supporter("0700000500")
		baseline = frappe.db.count("Export Log")

		with self.set_user(admin["user"]):
			result = exports.export_supporters(
				frappe.as_json(
					{
						"format": "Excel",
						"purpose": "Unit test export",
						"filters": {},
					}
				)
			)

		self.assertEqual(result["status"], "ok")
		self.assertTrue(result["file"].endswith(".xlsx"))
		self.assertEqual(frappe.db.count("Export Log"), baseline + 1)
		log = frappe.get_doc("Export Log", result["export_log"])
		self.assertEqual(log.file, result["file"])
		self.assertEqual(log.purpose, "Unit test export")

	def test_admin_wrapper(self):
		admin_agent = self.admin()
		self.make_supporter("0700000504")

		with self.set_user(admin_agent["user"]):
			result = admin.export_supporters(frappe.as_json({"format": "Excel", "purpose": "Wrapper test"}))

		self.assertEqual(result["status"], "ok")

	def test_pdf_export_writes_log(self):
		admin = self.admin()
		self.make_supporter("0700000501")

		with self.set_user(admin["user"]):
			result = exports.export_supporters(
				frappe.as_json(
					{
						"format": "PDF",
						"purpose": "Unit test PDF export",
					}
				)
			)

		self.assertEqual(result["status"], "ok")
		self.assertTrue(result["file"].endswith(".pdf"))

	def test_purpose_is_required(self):
		admin = self.admin()
		with self.set_user(admin["user"]):
			with self.assertRaises(frappe.ValidationError):
				exports.export_supporters(frappe.as_json({"format": "Excel"}))

	def test_unauthorised_role_is_blocked(self):
		agent = self.create_agent(role="Field Agent")
		with self.set_user(agent["user"]):
			with self.assertRaises(frappe.PermissionError):
				exports.export_supporters(frappe.as_json({"format": "Excel", "purpose": "Blocked"}))

	def test_list_logs(self):
		admin_agent = self.admin()
		self.make_supporter("0700000505")

		with self.set_user(admin_agent["user"]):
			exported = exports.export_supporters(
				frappe.as_json({"format": "Excel", "purpose": "Log list test"})
			)
			result = admin.export_logs()

		self.assertTrue(any(row["name"] == exported["export_log"] for row in result["rows"]))
		row = next(row for row in result["rows"] if row["name"] == exported["export_log"])
		self.assertEqual(row["purpose"], "Log list test")
		self.assertEqual(
			row["user_full_name"],
			frappe.db.get_value("User", admin_agent["user"], "full_name"),
		)

	def test_area_filtered_export(self):
		admin = self.admin()
		self.make_supporter("0700000506")
		other_village = self.create_area("Export Other Village", "Village", self.hierarchy["parish"].name)
		self.make_supporter("0700000507", other_village.name)

		with self.set_user(admin["user"]):
			result = exports.export_supporters(
				frappe.as_json(
					{
						"format": "Excel",
						"purpose": "Area export test",
						"area": self.hierarchy["sub_county"].name,
					}
				)
			)

		self.assertGreaterEqual(result["rows"], 2)

	def test_export_logs_are_blocked_for_field_agents(self):
		agent = self.create_agent(role="Field Agent")
		with self.set_user(agent["user"]):
			with self.assertRaises(frappe.PermissionError):
				exports.list_logs()

	def test_row_limit_is_enforced(self):
		admin = self.admin()
		self.make_supporter("0700000502")
		self.make_supporter("0700000503")

		with self.set_user(admin["user"]), patch.object(exports, "MAX_EXPORT_ROWS", 1):
			with self.assertRaises(frappe.ValidationError):
				exports.export_supporters(frappe.as_json({"format": "Excel", "purpose": "Too many"}))
