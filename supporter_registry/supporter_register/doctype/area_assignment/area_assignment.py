import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate

from supporter_registry.auth import APP_ROLES


class AreaAssignment(Document):
	def validate(self):
		if self.scope_role not in APP_ROLES:
			frappe.throw(_("Invalid scope role."), frappe.ValidationError)
		if self.active_to and getdate(self.active_to) < getdate(self.active_from):
			frappe.throw(_("Active To cannot be before Active From."), frappe.ValidationError)
