import frappe

from supporter_registry.api.v1 import interactions, review, supporters

from .plan4_base import Plan4TestBase


class TestPrincipalAccess(Plan4TestBase):
	def principal(self):
		principal = self.create_agent(role="Principal")
		self.assign_area(principal["user"], self.hierarchy["county"].name, "Principal")
		return principal

	def test_assigned_principal_reads_supporters_in_scope(self):
		principal = self.principal()
		name = self.make_supporter("0700000301")

		with self.set_user(principal["user"]):
			rows = supporters.list_supporters()
			doc = supporters.get(name)["doc"]

		self.assertIn(name, [row["name"] for row in rows["rows"]])
		self.assertNotIn("verification_note", doc)
		self.assertNotIn("duplicate_of", doc)
		self.assertNotIn("duplicate_score", doc)

	def test_unassigned_principal_sees_nothing(self):
		principal = self.create_agent(role="Principal")
		name = self.make_supporter("0700000302")

		with self.set_user(principal["user"]):
			rows = supporters.list_supporters()
			with self.assertRaises(frappe.PermissionError):
				supporters.get(name)

		self.assertEqual(rows["rows"], [])

	def test_principal_cannot_create_update_withdraw_or_verify(self):
		principal = self.principal()
		name = self.make_supporter("0700000303")

		with self.set_user(principal["user"]):
			with self.assertRaises(frappe.PermissionError):
				supporters.create(self.write_payload("0700000304"))
			with self.assertRaises(frappe.PermissionError):
				supporters.update(name, frappe.as_json({"data": {"support_level": "Leaning"}}))
			with self.assertRaises(frappe.PermissionError):
				supporters.withdraw(name, "Written", "Principal should not withdraw")
			with self.assertRaises(frappe.PermissionError):
				supporters.verify(name)

	def test_principal_reads_interactions_but_cannot_create(self):
		principal = self.principal()
		name = self.make_supporter("0700000305")
		frappe.get_doc(
			{
				"doctype": "Interaction",
				"supporter": name,
				"interaction_type": "Call",
				"channel": "Phone",
				"occurred_at": "2026-01-01 10:00:00",
				"status": "Open",
				"client_uuid": frappe.generate_hash(length=32),
			}
		).insert()

		with self.set_user(principal["user"]):
			rows = interactions.list_interactions(supporter=name)["rows"]
			with self.assertRaises(frappe.PermissionError):
				interactions.create(
					frappe.as_json(
						{
							"client_uuid": frappe.generate_hash(length=32),
							"data": {
								"supporter": name,
								"interaction_type": "Call",
								"channel": "Phone",
								"occurred_at": "2026-01-02 10:00:00",
								"status": "Open",
							},
						}
					)
				)

		self.assertEqual(len(rows), 1)

	def test_principal_cannot_open_review(self):
		principal = self.principal()

		with self.set_user(principal["user"]):
			with self.assertRaises(frappe.PermissionError):
				review.queue()
