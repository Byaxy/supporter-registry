import frappe

from .base import SupporterRegistryTestCase


class TestIssue(SupporterRegistryTestCase):
	def test_issue_creation(self):
		issue = frappe.get_doc(
			{
				"doctype": "Issue",
				"issue_name": f"Issue {frappe.generate_hash(length=8)}",
				"status": "Active",
				"sort_order": 1,
			}
		)
		issue.insert()
		self.assertTrue(frappe.db.exists("Issue", issue.name))
