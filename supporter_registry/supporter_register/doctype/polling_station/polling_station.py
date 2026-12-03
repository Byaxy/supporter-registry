import frappe
from frappe import _
from frappe.model.document import Document


class PollingStation(Document):
	def before_validate(self):
		self.code = (self.code or "").strip()
		self.station_name = (self.station_name or "").strip()
		self.status = self.status or "Active"
		self.preserve_retirement_on_import()

	def validate(self):
		self.validate_parish()
		self.validate_village()
		self.validate_active_status()

	def validate_parish(self):
		if not self.parish:
			frappe.throw(_("Parish is required."), frappe.ValidationError)

		parish = frappe.get_doc("Admin Area", self.parish)
		if parish.level != 4 or parish.unit_type not in ("Parish", "Ward"):
			frappe.throw(_("Polling Station parish must be a Parish or Ward."), frappe.ValidationError)

	def validate_village(self):
		if not self.village:
			return

		village = frappe.get_doc("Admin Area", self.village)
		if village.level != 5 or village.unit_type not in ("Village", "Zone"):
			frappe.throw(_("Polling Station village must be a Village or Zone."), frappe.ValidationError)
		if village.parent_admin_area != self.parish:
			frappe.throw(
				_("Polling Station village must belong to the selected parish."),
				frappe.ValidationError,
			)

	def validate_active_status(self):
		if self.status != "Active":
			return

		parish = frappe.get_doc("Admin Area", self.parish)
		if parish.status != "Active":
			frappe.throw(_("Cannot add an active station under a retired parish."), frappe.ValidationError)
		if self.village:
			village = frappe.get_doc("Admin Area", self.village)
			if village.status != "Active":
				frappe.throw(
					_("Cannot add an active station under a retired village."),
					frappe.ValidationError,
				)

	def preserve_retirement_on_import(self):
		if not (frappe.flags.in_import or frappe.flags.in_patch or frappe.flags.in_install):
			return
		if self.is_new():
			return
		previous_status = frappe.db.get_value(self.doctype, self.name, "status")
		if previous_status == "Retired":
			self.status = "Retired"
