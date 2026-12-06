import frappe

from supporter_registry.api.v1 import review, supporters

from .plan4_base import Plan4TestBase


class TestReviewQueue(Plan4TestBase):
	def coordinator(self, area=None):
		coordinator = self.create_agent(role="Area Coordinator")
		self.assign_area(
			coordinator["user"],
			area or self.hierarchy["sub_county"].name,
			"Area Coordinator",
		)
		return coordinator

	def test_categories_and_scope(self):
		coordinator = self.coordinator()
		target = self.make_supporter("0700000500", full_name="Same Person")
		possible_name = self.make_supporter("0700000501", full_name="Same Person")
		duplicate_source = self.make_supporter("0700000502", full_name="Duplicate Person")
		paper = self.make_supporter("0700000503", capture_mode="Paper")
		outside_sub_county = self.create_area(
			"Review Outside Sub-county",
			"Sub-county",
			self.hierarchy["county"].name,
		)
		outside_parish = self.create_area("Review Outside Parish", "Parish", outside_sub_county.name)
		outside_village = self.create_area("Review Outside Village", "Village", outside_parish.name)
		outside = self.make_supporter("0700000504", outside_village.name)
		supporters.mark_duplicate(duplicate_source, target)

		with self.set_user(coordinator["user"]):
			unverified = review.queue("unverified")
			possible = review.queue("possible_duplicates")
			duplicates = review.queue("duplicates")
			paper_rows = review.queue("paper")

		unverified_names = {row["name"] for row in unverified["rows"]}
		self.assertIn(target, unverified_names)
		self.assertIn(paper, unverified_names)
		self.assertNotIn(outside, unverified_names)
		self.assertIn(possible_name, {row["name"] for row in possible["rows"]})
		self.assertIn(duplicate_source, {row["name"] for row in duplicates["rows"]})
		self.assertIn(paper, {row["name"] for row in paper_rows["rows"]})
		self.assertGreaterEqual(unverified["counts"]["unverified"], 3)

	def test_analyst_cannot_read_review_queue(self):
		analyst = self.create_agent(role="Analyst")
		with self.set_user(analyst["user"]):
			with self.assertRaises(frappe.PermissionError):
				review.queue()
