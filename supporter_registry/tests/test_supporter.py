import frappe
from frappe.utils import add_to_date, now_datetime, today

from supporter_registry.registry import (
	create_supporter,
	update_supporter,
	withdraw_supporter,
)

from .base import SupporterRegistryTestCase


class SupporterTestBase(SupporterRegistryTestCase):
	def setUp(self):
		super().setUp()
		self.hierarchy = self.create_hierarchy()
		self.consent = self.create_active_consent()

	def create_active_consent(self):
		active = frappe.db.get_value("Consent Text", {"is_active": 1}, "name")
		if active:
			return frappe.get_doc("Consent Text", active)

		doc = frappe.get_doc(
			{
				"doctype": "Consent Text",
				"version": f"test-consent-{frappe.generate_hash(length=8)}",
				"effective_from": today(),
				"is_active": 1,
				"text": "<p>Test consent wording</p>",
			}
		)
		doc.insert()
		return doc

	def create_issue(self, name: str):
		doc = frappe.get_doc(
			{
				"doctype": "Issue",
				"issue_name": name,
				"status": "Active",
			}
		)
		doc.insert()
		return doc

	def supporter_data(self, **overrides):
		data = {
			"consent_given": 1,
			"consent_method": "Verbal",
			"consent_text_version": self.consent.name,
			"full_name": "Test Supporter",
			"sex": "Female",
			"age_bracket": "25-34",
			"phone": self.next_phone(),
			"village": self.hierarchy["village"].name,
			"support_level": "Strong",
		}
		data.update(overrides)
		return data


class TestSupporter(SupporterTestBase):
	def test_create_supporter_defaults_and_ancestors(self):
		data = self.supporter_data(phone="0700000100")
		result = create_supporter(data)
		doc = frappe.get_doc("Supporter", result["doc"]["name"])

		self.assertEqual(result["status"], "ok")
		self.assertEqual(doc.status, "Pending Review")
		self.assertEqual(doc.phone, "+256700000100")
		self.assertEqual(doc.phone_key, "+256700000100")
		self.assertEqual(doc.parish, self.hierarchy["parish"].name)
		self.assertEqual(doc.sub_county, self.hierarchy["sub_county"].name)
		self.assertEqual(doc.constituency, self.hierarchy["county"].name)
		self.assertEqual(doc.district, self.hierarchy["district"].name)
		self.assertEqual(doc.captured_by, "Administrator")
		self.assertTrue(doc.client_uuid)
		self.assertTrue(doc.consent_captured_at)

	def test_consent_is_required(self):
		with self.assertRaises(frappe.ValidationError):
			create_supporter(self.supporter_data(consent_given=0))

	def test_consent_version_must_be_active(self):
		with self.assertRaises(frappe.ValidationError):
			create_supporter(self.supporter_data(consent_text_version="draft-v1"))

	def test_age_must_be_18_or_older(self):
		with self.assertRaises(frappe.ValidationError):
			create_supporter(self.supporter_data(date_of_birth=add_to_date(today(), years=-10)))

	def test_top_issues_maximum_and_unique(self):
		issue = self.create_issue(f"Issue {frappe.generate_hash(length=6)}")
		with self.assertRaises(frappe.ValidationError):
			create_supporter(
				self.supporter_data(
					top_issues=[
						{"issue": issue.name, "rank": 1},
						{"issue": issue.name, "rank": 2},
					]
				)
			)

		issues = [self.create_issue(f"Issue {frappe.generate_hash(length=6)}") for _ in range(4)]
		with self.assertRaises(frappe.ValidationError):
			create_supporter(
				self.supporter_data(
					top_issues=[
						{"issue": issue.name, "rank": index + 1} for index, issue in enumerate(issues)
					]
				)
			)

	def test_village_must_be_leaf(self):
		with self.assertRaises(frappe.ValidationError):
			create_supporter(self.supporter_data(village=self.hierarchy["parish"].name))

	def test_polling_station_must_match_parish(self):
		other_parish = self.create_area("Other Parish", "Parish", self.hierarchy["sub_county"].name)
		station = frappe.get_doc(
			{
				"doctype": "Polling Station",
				"code": f"PS-{frappe.generate_hash(length=8)}",
				"station_name": "Other Station",
				"parish": other_parish.name,
			}
		)
		station.insert()

		with self.assertRaises(frappe.ValidationError):
			create_supporter(self.supporter_data(polling_station=station.name))

	def test_duplicate_phone_returns_existing(self):
		baseline = frappe.db.count("Supporter")
		first = create_supporter(self.supporter_data(phone="0700000101"))
		second = create_supporter(self.supporter_data(phone="+256700000101", full_name="Different Person"))

		self.assertEqual(first["doc"]["name"], second["doc"]["name"])
		self.assertEqual(second["status"], "duplicate")
		self.assertEqual(second["existing"], first["doc"]["name"])
		self.assertEqual(frappe.db.count("Supporter"), baseline + 1)

	def test_preserve_work_creates_duplicate(self):
		baseline = frappe.db.count("Supporter")
		first = create_supporter(self.supporter_data(phone="0700000102"))
		second = create_supporter(
			self.supporter_data(phone="0700000102", full_name="Preserved Work"),
			preserve_work=True,
		)
		doc = frappe.get_doc("Supporter", second["doc"]["name"])

		self.assertEqual(second["status"], "duplicate")
		self.assertEqual(doc.status, "Duplicate")
		self.assertEqual(doc.duplicate_of, first["doc"]["name"])
		self.assertIsNone(doc.phone_key)
		self.assertEqual(frappe.db.count("Supporter"), baseline + 2)

	def test_client_uuid_is_idempotent(self):
		baseline = frappe.db.count("Supporter")
		client_uuid = frappe.generate_hash(length=32)
		first = create_supporter(self.supporter_data(client_uuid=client_uuid))
		second = create_supporter(
			self.supporter_data(
				client_uuid=client_uuid,
				full_name="Different Name",
				phone="0700000103",
			)
		)

		self.assertEqual(first["doc"]["name"], second["doc"]["name"])
		self.assertEqual(frappe.db.count("Supporter"), baseline + 1)

	def test_conflict_aware_update(self):
		result = create_supporter(self.supporter_data(phone="0700000104"))
		doc = frappe.get_doc("Supporter", result["doc"]["name"])

		conflict = update_supporter(
			doc.name,
			{"full_name": "Changed Name"},
			base_modified=str(add_to_date(doc.modified, seconds=-1)),
		)
		self.assertEqual(conflict["status"], "conflict")
		self.assertEqual(frappe.db.get_value("Supporter", doc.name, "full_name"), "Test Supporter")

		updated = update_supporter(
			doc.name,
			{"full_name": "Updated Name"},
			base_modified=str(doc.modified),
		)
		self.assertEqual(updated["status"], "ok")
		self.assertEqual(frappe.db.get_value("Supporter", doc.name, "full_name"), "Updated Name")

	def test_withdrawal_clears_phone_key(self):
		baseline = frappe.db.count("Supporter")
		result = create_supporter(self.supporter_data(phone="0700000105"))
		withdraw_supporter(result["doc"]["name"], "Verbal", "Requested removal")
		doc = frappe.get_doc("Supporter", result["doc"]["name"])

		self.assertEqual(doc.status, "Withdrawn")
		self.assertIsNone(doc.phone_key)
		self.assertEqual(doc.withdrawal_method, "Verbal")
		self.assertEqual(doc.withdrawal_note, "Requested removal")
		self.assertTrue(doc.consent_withdrawn_at)

		create_supporter(self.supporter_data(phone="0700000105"))
		self.assertEqual(frappe.db.count("Supporter"), baseline + 2)

	def test_status_transition_to_verified(self):
		result = create_supporter(self.supporter_data(phone="0700000106"))
		doc = frappe.get_doc("Supporter", result["doc"]["name"])
		doc.status = "Verified"
		doc.save()

		self.assertEqual(doc.status, "Verified")
		self.assertEqual(doc.verified_by, "Administrator")
		self.assertTrue(doc.verified_at)

	def test_invalid_status_transition(self):
		result = create_supporter(self.supporter_data(phone="0700000107"))
		doc = frappe.get_doc("Supporter", result["doc"]["name"])
		doc.status = "Verified"
		doc.save()

		doc.status = "Pending Review"
		with self.assertRaises(frappe.ValidationError):
			doc.save()

	def test_paper_capture(self):
		result = create_supporter(self.supporter_data(phone="0700000108", capture_mode="Paper"))
		self.assertEqual(
			frappe.db.get_value("Supporter", result["doc"]["name"], "capture_mode"),
			"Paper",
		)

	def test_fuzzy_duplicate_score(self):
		create_supporter(self.supporter_data(full_name="John Doe", phone="0700000109"))
		result = create_supporter(self.supporter_data(full_name="Jon Doe", phone="0700000110"))

		self.assertGreater(result["doc"]["duplicate_score"] or 0, 0)
