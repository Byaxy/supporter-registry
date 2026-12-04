import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate, now_datetime, today

from supporter_registry.auth import normalise_phone
from supporter_registry.permissions import REVIEW_ROLES
from supporter_registry.registry import (
	get_active_consent_text,
	get_area_ancestors,
)

ALLOWED_TRANSITIONS = {
	"Pending Review": {"Verified", "Duplicate", "Withdrawn"},
	"Verified": {"Withdrawn"},
	"Duplicate": set(),
	"Withdrawn": set(),
}
PRIVILEGED_ROLES = {"System Manager", "Registry Admin"}


class Supporter(Document):
	def before_validate(self):
		self.full_name = (self.full_name or "").strip()
		self.phone = normalise_phone(self.phone)
		if self.alt_phone:
			self.alt_phone = normalise_phone(self.alt_phone)
		self.status = self.status or "Pending Review"
		self.capture_mode = self.capture_mode or "Online"
		if not self.client_uuid:
			self.client_uuid = frappe.generate_hash(length=32)
		if not self.captured_by:
			self.captured_by = frappe.session.user
		if not self.captured_at:
			self.captured_at = now_datetime()
		if self.consent_given and not self.consent_captured_at:
			self.consent_captured_at = now_datetime()
		self.set_ancestors()

	def validate(self):
		self.validate_consent()
		self.validate_age()
		self.validate_top_issues()
		self.validate_polling_station()
		self.validate_status()
		self.validate_duplicate_reference()
		self.set_phone_key()

	def on_trash(self):
		if not PRIVILEGED_ROLES.intersection(frappe.get_roles()):
			frappe.throw(_("Only Registry Admin can delete supporters."), frappe.PermissionError)

	def set_ancestors(self):
		ancestors = get_area_ancestors(self.village)
		for fieldname, value in ancestors.items():
			self.set(fieldname, value)
		if self.is_new():
			village_status = frappe.db.get_value("Admin Area", self.village, "status")
			if village_status != "Active":
				frappe.throw(_("Cannot capture in a retired village."), frappe.ValidationError)

	def validate_consent(self):
		if self.is_new():
			if not self.consent_given:
				frappe.throw(_("Consent is required."), frappe.ValidationError)
			if not self.consent_method:
				frappe.throw(_("Consent method is required."), frappe.ValidationError)
			self.validate_active_consent_version()
		elif self.has_value_changed("consent_text_version"):
			self.validate_active_consent_version()

	def validate_active_consent_version(self):
		active = get_active_consent_text()
		if not active:
			frappe.throw(_("No active Consent Text is configured."), frappe.ValidationError)
		if self.consent_text_version != active.name:
			frappe.throw(
				_("Consent Text Version must be the active version {0}.").format(active.name),
				frappe.ValidationError,
			)

	def validate_age(self):
		if not self.date_of_birth:
			return

		dob = getdate(self.date_of_birth)
		current = getdate(today())
		age = current.year - dob.year - ((current.month, current.day) < (dob.month, dob.day))
		if age < 18:
			frappe.throw(_("Supporter must be 18 or older."), frappe.ValidationError)

	def validate_top_issues(self):
		issues = [row.issue for row in (self.top_issues or []) if row.issue]
		if len(issues) > 3:
			frappe.throw(_("Select at most 3 top issues."), frappe.ValidationError)
		if len(issues) != len(set(issues)):
			frappe.throw(_("Top issues cannot contain duplicates."), frappe.ValidationError)

	def validate_polling_station(self):
		if not self.polling_station:
			return

		station = frappe.db.get_value(
			"Polling Station",
			self.polling_station,
			["parish", "village", "status"],
			as_dict=True,
		)
		if not station:
			frappe.throw(_("Polling Station does not exist."), frappe.ValidationError)
		if station.parish != self.parish:
			frappe.throw(_("Polling Station must belong to the selected parish."), frappe.ValidationError)
		if station.village and station.village != self.village:
			frappe.throw(_("Polling Station must belong to the selected village."), frappe.ValidationError)

	def validate_status(self):
		if self.is_new():
			if self.status not in ("Pending Review", "Duplicate"):
				frappe.throw(_("New supporter must be Pending Review or Duplicate."), frappe.ValidationError)
			if self.status == "Duplicate" and not self.duplicate_of:
				frappe.throw(
					_("Duplicate supporter must reference the existing record."), frappe.ValidationError
				)
			return

		previous = self.get_doc_before_save()
		if previous and previous.status != self.status:
			roles = frappe.get_roles()
			if "Field Agent" in roles and not REVIEW_ROLES.intersection(roles) and self.status != "Withdrawn":
				frappe.throw(_("Field Agents cannot change supporter status."), frappe.PermissionError)
			if self.status not in ALLOWED_TRANSITIONS.get(previous.status, set()):
				frappe.throw(
					_("Cannot change status from {0} to {1}.").format(previous.status, self.status),
					frappe.ValidationError,
				)

		if self.status == "Verified":
			if not self.verified_by:
				self.verified_by = frappe.session.user
			if not self.verified_at:
				self.verified_at = now_datetime()
		elif self.status == "Withdrawn":
			if not self.withdrawal_method:
				frappe.throw(_("Withdrawal method is required."), frappe.ValidationError)
			if not self.consent_withdrawn_at:
				self.consent_withdrawn_at = now_datetime()
		elif self.status == "Duplicate" and not self.duplicate_of:
			frappe.throw(_("Duplicate supporter must reference the existing record."), frappe.ValidationError)

	def validate_duplicate_reference(self):
		if not self.duplicate_of:
			return
		if self.duplicate_of == self.name:
			frappe.throw(_("A supporter cannot be a duplicate of itself."), frappe.ValidationError)
		if not frappe.db.exists("Supporter", self.duplicate_of):
			frappe.throw(_("Duplicate reference does not exist."), frappe.ValidationError)
		target_status = frappe.db.get_value("Supporter", self.duplicate_of, "status")
		if target_status in ("Duplicate", "Withdrawn"):
			frappe.throw(_("Duplicate reference must be an active supporter."), frappe.ValidationError)

	def set_phone_key(self):
		if self.status in ("Pending Review", "Verified"):
			self.phone_key = normalise_phone(self.phone)
		else:
			self.phone_key = None
