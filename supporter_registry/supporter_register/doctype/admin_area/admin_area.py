import frappe
from frappe import _
from frappe.utils import getdate, today
from frappe.utils.nestedset import NestedSet

LEVEL_UNIT_TYPES = {
	1: {"District"},
	2: {"Constituency", "County"},
	3: {"Sub-county", "Town Council"},
	4: {"Parish", "Ward"},
	5: {"Village", "Zone"},
}
STRUCTURAL_FIELDS = ("code", "area_name", "parent_admin_area", "unit_type")
PRIVILEGED_ROLES = {"System Manager", "Registry Admin"}


class AdminArea(NestedSet):
	def before_validate(self):
		self.code = (self.code or "").strip()
		self.area_name = (self.area_name or "").strip()
		self.status = self.status or "Active"
		self.valid_from = self.valid_from or today()
		self.set_level_and_group()
		self.preserve_retirement_on_import()

	def validate(self):
		self.validate_unit_type()
		self.validate_dates()
		self.validate_parent()
		self.validate_creation_scope()
		self.validate_structural_edit()

	def on_trash(self, allow_root_deletion=False):
		if not self.is_privileged():
			frappe.throw(_("Only Registry Admin can delete areas."), frappe.PermissionError)
		super().on_trash(allow_root_deletion=allow_root_deletion)

	def set_level_and_group(self):
		if self.parent_admin_area:
			parent = frappe.db.get_value(
				"Admin Area", self.parent_admin_area, ["level", "status"], as_dict=True
			)
			if not parent:
				frappe.throw(_("Parent Admin Area does not exist."), frappe.ValidationError)
			self.level = (parent.level or 0) + 1
		else:
			self.level = 1

		if self.level > 5:
			frappe.throw(_("Admin Area cannot be deeper than level 5."), frappe.ValidationError)

		self.is_group = 1 if self.level < 5 else 0

	def validate_unit_type(self):
		allowed = LEVEL_UNIT_TYPES.get(self.level)
		if not allowed:
			frappe.throw(_("Invalid admin area level."), frappe.ValidationError)
		if self.unit_type not in allowed:
			frappe.throw(
				_("{0} is not valid for level {1}.").format(self.unit_type, self.level),
				frappe.ValidationError,
			)

	def validate_dates(self):
		if self.valid_from and self.valid_to and getdate(self.valid_to) < getdate(self.valid_from):
			frappe.throw(_("Valid To cannot be before Valid From."), frappe.ValidationError)
		if self.status == "Retired" and not self.valid_to:
			frappe.throw(_("Retired areas require a Valid To date."), frappe.ValidationError)

	def validate_parent(self):
		if not self.parent_admin_area:
			if self.unit_type != "District":
				frappe.throw(_("Only a District can be a root area."), frappe.ValidationError)
			return

		parent = frappe.get_doc("Admin Area", self.parent_admin_area)
		if parent.level >= 5:
			frappe.throw(_("A leaf area cannot have child areas."), frappe.ValidationError)
		if self.is_new() and self.status == "Active" and parent.status != "Active":
			frappe.throw(_("Cannot add an active area under a retired parent."), frappe.ValidationError)

	def validate_creation_scope(self):
		if not self.is_new() or self.is_privileged():
			return

		if "Campaign Manager" not in frappe.get_roles():
			frappe.throw(_("You are not allowed to create areas."), frappe.PermissionError)
		if self.level != 5:
			frappe.throw(
				_("Campaign Managers may only add village or zone areas."),
				frappe.PermissionError,
			)

	def validate_structural_edit(self):
		if self.is_new() or self.flags_allow_import():
			return

		previous = self.get_doc_before_save()
		if not previous:
			return
		if previous.status == "Retired":
			frappe.throw(_("Retired areas cannot be edited."), frappe.ValidationError)

		for fieldname in STRUCTURAL_FIELDS:
			if self.get(fieldname) != previous.get(fieldname):
				frappe.throw(
					_("Retire this area and create a new one instead of editing {0}.").format(fieldname),
					frappe.ValidationError,
				)

		if previous.status == "Active" and self.status != "Retired":
			frappe.throw(_("Areas can only move from Active to Retired."), frappe.ValidationError)

	def preserve_retirement_on_import(self):
		if not self.flags_allow_import() or self.is_new():
			return
		previous = frappe.db.get_value(self.doctype, self.name, ["status", "valid_to"], as_dict=True)
		if previous and previous.status == "Retired":
			self.status = "Retired"
			self.valid_to = previous.valid_to or self.valid_to

	def flags_allow_import(self):
		return bool(frappe.flags.in_import or frappe.flags.in_patch or frappe.flags.in_install)

	def is_privileged(self):
		return bool(PRIVILEGED_ROLES.intersection(frappe.get_roles()))
