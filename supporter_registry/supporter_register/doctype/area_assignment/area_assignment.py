import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate

from supporter_registry.auth import APP_ROLES
from supporter_registry.permissions import sync_user_permissions


class AreaAssignment(Document):
	def validate(self):
		if self.scope_role not in APP_ROLES:
			frappe.throw(_("Invalid scope role."), frappe.ValidationError)
		if self.active_to and getdate(self.active_to) < getdate(self.active_from):
			frappe.throw(_("Active To cannot be before Active From."), frappe.ValidationError)

	def after_insert(self):
		sync_user_permissions(self.user)

	def on_update(self):
		previous = self.get_doc_before_save()
		if previous and previous.user != self.user:
			sync_user_permissions(previous.user)
		sync_user_permissions(self.user)

	def after_delete(self):
		sync_user_permissions(self.user)
