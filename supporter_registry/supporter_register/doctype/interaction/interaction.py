import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import get_datetime


class Interaction(Document):
	def before_validate(self):
		if not self.client_uuid:
			self.client_uuid = frappe.generate_hash(length=32)

	def validate(self):
		self.validate_supporter()

	def validate_supporter(self):
		status = frappe.db.get_value("Supporter", self.supporter, "status")
		if not status:
			frappe.throw(_("Supporter does not exist."), frappe.ValidationError)
		if status == "Withdrawn":
			frappe.throw(_("Cannot add an interaction to a withdrawn supporter."), frappe.ValidationError)
		if (
			self.follow_up_due
			and self.occurred_at
			and get_datetime(self.follow_up_due) < get_datetime(self.occurred_at)
		):
			frappe.throw(
				_("Follow-up due cannot be before the interaction time."),
				frappe.ValidationError,
			)
