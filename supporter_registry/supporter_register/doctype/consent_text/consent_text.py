import frappe
from frappe import _
from frappe.model.document import Document


class ConsentText(Document):
	def before_validate(self):
		self.version = (self.version or "").strip()

	def validate(self):
		self.validate_single_active()

	def validate_single_active(self):
		if not self.is_active:
			return

		active = frappe.db.get_value(
			"Consent Text",
			{"is_active": 1, "name": ("!=", self.name)},
			"name",
		)
		if active:
			frappe.throw(
				_("Deactivate consent text {0} before activating this version.").format(active),
				frappe.ValidationError,
			)
