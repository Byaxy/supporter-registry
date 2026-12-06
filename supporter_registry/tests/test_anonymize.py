import frappe
from frappe.utils import now_datetime

from supporter_registry.api.v1 import admin, interactions, supporters

from .plan4_base import Plan4TestBase


class TestAnonymize(Plan4TestBase):
	def registry_admin(self):
		return self.create_agent(role="Registry Admin")

	def test_admin_anonymises_withdrawn_record(self):
		registry_admin = self.registry_admin()
		issue = self.create_issue(f"Anonymise issue {frappe.generate_hash(length=6)}")
		name = self.make_supporter(
			"0700000610",
			residence_note="Sensitive address",
			occupation="Farmer",
			education_level="Primary",
			contact_language="Luganda",
			community_role="Elder",
			polling_station=None,
			top_issues=[{"issue": issue.name, "rank": 1}],
		)
		interaction = interactions.create(
			frappe.as_json(
				{
					"client_uuid": frappe.generate_hash(length=32),
					"data": {
						"supporter": name,
						"interaction_type": "Call",
						"channel": "Phone",
						"occurred_at": now_datetime(),
						"notes": "Sensitive interaction note",
						"status": "Open",
					},
				}
			)
		)["doc"]["name"]
		original_client_uuid = frappe.db.get_value("Supporter", name, "client_uuid")
		supporters.withdraw(name, "Written", "Verified erasure request")

		with self.set_user(registry_admin["user"]):
			result = admin.anonymize_supporter(name, "Erasure request verified")

		doc = frappe.get_doc("Supporter", name)
		self.assertEqual(result["status"], "ok")
		self.assertEqual(doc.status, "Withdrawn")
		self.assertEqual(doc.full_name, "Anonymized Supporter")
		self.assertEqual(doc.phone, "+256700000000")
		self.assertEqual(doc.consent_given, 0)
		self.assertEqual(doc.withdrawal_method, "Admin")
		self.assertIn("Erasure request verified", doc.withdrawal_note)
		self.assertIsNotNone(doc.anonymized_at)
		self.assertIsNone(doc.alt_phone)
		self.assertIsNone(doc.date_of_birth)
		self.assertIsNone(doc.residence_note)
		self.assertIsNone(doc.occupation)
		self.assertIsNone(doc.education_level)
		self.assertIsNone(doc.contact_language)
		self.assertIsNone(doc.community_role)
		self.assertIsNone(doc.polling_station)
		self.assertFalse(doc.gps_lat)
		self.assertFalse(doc.gps_lng)
		self.assertIsNone(doc.device_id)
		self.assertIsNone(doc.app_version)
		self.assertEqual(doc.registered_voter, "Unknown")
		self.assertEqual(doc.voter_card_seen, "Unknown")
		self.assertFalse(doc.willing_volunteer)
		self.assertFalse(doc.willing_polling_agent)
		self.assertEqual(doc.top_issues, [])
		self.assertNotEqual(doc.client_uuid, original_client_uuid)
		self.assertEqual(doc.village, self.hierarchy["village"].name)
		self.assertEqual(doc.support_level, "Strong")
		self.assertEqual(doc.sex, "Female")
		self.assertEqual(doc.age_bracket, "25-34")
		self.assertIsNone(frappe.db.get_value("Interaction", interaction, "notes"))
		comments = frappe.get_all(
			"Comment",
			filters={"reference_doctype": "Supporter", "reference_name": name},
			pluck="content",
		)
		self.assertTrue(any("Erasure request verified" in (comment or "") for comment in comments))

	def test_anonymise_requires_withdrawn_status(self):
		registry_admin = self.registry_admin()
		name = self.make_supporter("0700000611")

		with self.set_user(registry_admin["user"]):
			with self.assertRaises(frappe.ValidationError):
				admin.anonymize_supporter(name, "Erasure request")

	def test_anonymise_is_admin_only(self):
		field_agent = self.create_agent(role="Field Agent")
		name = self.make_supporter("0700000612")
		supporters.withdraw(name, "Written", "Requested")

		with self.set_user(field_agent["user"]):
			with self.assertRaises(frappe.PermissionError):
				admin.anonymize_supporter(name, "Erasure request")

	def test_second_anonymisation_is_rejected(self):
		registry_admin = self.registry_admin()
		name = self.make_supporter("0700000613")
		supporters.withdraw(name, "Written", "Requested")

		with self.set_user(registry_admin["user"]):
			admin.anonymize_supporter(name, "First")
			with self.assertRaises(frappe.ValidationError):
				admin.anonymize_supporter(name, "Second")
