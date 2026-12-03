import random
from contextlib import contextmanager
from types import SimpleNamespace

import frappe
from frappe.tests import IntegrationTestCase

from supporter_registry.api.v1.admin import create_agent


class SupporterRegistryTestCase(IntegrationTestCase):
	def setUp(self):
		super().setUp()
		frappe.set_user("Administrator")
		self.addCleanup(frappe.set_user, "Administrator")

	def next_phone(self) -> str:
		while True:
			phone = f"+2567{random.randint(10000000, 99999999)}"
			if not frappe.db.exists("User", {"mobile_no": phone}):
				return phone

	def create_agent(
		self, *, role: str = "Field Agent", email: str | None = None, password: str = "TempPass-43A1W"
	):
		result = create_agent(
			phone=self.next_phone(),
			full_name="Test Agent",
			role=role,
			email=email,
			temporary_password=password,
		)
		self.addCleanup(self.delete_user, result["user"])
		return result

	def delete_user(self, user: str) -> None:
		frappe.set_user("Administrator")
		if frappe.db.exists("User", user):
			frappe.delete_doc("User", user, force=True)

	def create_area(
		self,
		area_name: str,
		unit_type: str,
		parent: str | None = None,
		status: str = "Active",
		valid_to: str | None = None,
	):
		code = f"T-{frappe.generate_hash(length=10)}"
		doc = frappe.get_doc(
			{
				"doctype": "Admin Area",
				"code": code,
				"area_name": area_name,
				"parent_admin_area": parent,
				"unit_type": unit_type,
				"status": status,
				"valid_to": valid_to,
			}
		)
		doc.insert()
		return doc

	def create_hierarchy(self):
		district = self.create_area("Test District", "District")
		county = self.create_area("Test County", "County", district.name)
		sub_county = self.create_area("Test Sub-county", "Sub-county", county.name)
		parish = self.create_area("Test Parish", "Parish", sub_county.name)
		village = self.create_area("Test Village", "Village", parish.name)
		return {
			"district": district,
			"county": county,
			"sub_county": sub_county,
			"parish": parish,
			"village": village,
		}

	@contextmanager
	def request_path(self, path: str):
		original = getattr(frappe.local, "request", None)
		frappe.local.request = SimpleNamespace(path=path)
		try:
			yield
		finally:
			if original is None:
				del frappe.local.request
			else:
				frappe.local.request = original
