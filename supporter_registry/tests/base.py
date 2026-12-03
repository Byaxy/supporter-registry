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
