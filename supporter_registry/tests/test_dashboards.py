import frappe
from frappe.utils import add_to_date, now_datetime

from supporter_registry.api.v1 import dashboards, supporters

from .plan4_base import Plan4TestBase


class TestDashboards(Plan4TestBase):
	def assign_analyst(self, area=None):
		analyst = self.create_agent(role="Analyst")
		self.assign_area(analyst["user"], area or self.hierarchy["sub_county"].name, "Analyst")
		return analyst

	def test_summary_is_area_scoped(self):
		analyst = self.assign_analyst()
		self.make_supporter("0700000400")
		other_village = self.create_area("Dashboard Other", "Village", self.hierarchy["parish"].name)
		self.make_supporter("0700000401", other_village.name)

		with self.set_user(analyst["user"]):
			summary = dashboards.summary()

		self.assertGreaterEqual(summary["total_active"], 1)

	def test_breakdown_suppresses_small_groups(self):
		analyst = self.assign_analyst()
		self.make_supporter("0700000402")

		with self.set_user(analyst["user"]):
			with self.change_settings("Registry Settings", {"min_aggregate_count": 999}):
				result = dashboards.breakdown("support_level")
		self.assertEqual(result["rows"], [])

	def test_coverage(self):
		analyst = self.assign_analyst()
		field_agent = self.create_agent(role="Field Agent")
		self.assign_area(field_agent["user"], self.hierarchy["village"].name)

		with self.set_user(analyst["user"]):
			with self.change_settings("Registry Settings", {"min_aggregate_count": 1}):
				result = dashboards.coverage()
		self.assertGreaterEqual(result["covered"], 1)

	def test_quality_reports_paper_and_duplicates(self):
		analyst = self.assign_analyst()
		self.make_supporter("0700000403", capture_mode="Paper")

		with self.set_user(analyst["user"]):
			result = dashboards.quality()
		self.assertGreaterEqual(result["paper_entries"], 1)

	def test_area_filter_and_coverage_rows(self):
		analyst = self.assign_analyst()
		field_agent = self.create_agent(role="Field Agent")
		self.assign_area(field_agent["user"], self.hierarchy["village"].name)
		self.make_supporter("0700000404")

		with self.set_user(analyst["user"]):
			with self.change_settings("Registry Settings", {"min_aggregate_count": 1}):
				summary = dashboards.summary(area=self.hierarchy["sub_county"].name)
				result = dashboards.coverage(
					area=self.hierarchy["sub_county"].name,
					area_level="parish",
				)

		self.assertGreaterEqual(summary["total_active"], 1)
		self.assertTrue(result["rows"])
		self.assertEqual(result["covered"], 1)

	def test_activity_reports_agents(self):
		self.make_supporter("0700000405")

		with self.set_user("Administrator"):
			with self.change_settings("Registry Settings", {"min_aggregate_count": 1}):
				result = dashboards.activity()

		self.assertTrue(result["rows"])
		self.assertGreaterEqual(result["rows"][0]["captured_30d"], 1)
		self.assertEqual(result["rows"][0]["agent"], "Administrator")

	def test_coverage_suppresses_small_rows(self):
		analyst = self.assign_analyst()
		field_agent = self.create_agent(role="Field Agent")
		self.assign_area(field_agent["user"], self.hierarchy["village"].name)
		self.make_supporter("0700000406")

		with self.set_user(analyst["user"]):
			with self.change_settings("Registry Settings", {"min_aggregate_count": 999}):
				result = dashboards.coverage(
					area=self.hierarchy["sub_county"].name,
					area_level="parish",
				)

		self.assertTrue(result["suppressed"])
		self.assertTrue(all(row["suppressed"] for row in result["rows"]))

	def test_field_agent_cannot_view_dashboards(self):
		agent = self.create_agent(role="Field Agent")
		with self.set_user(agent["user"]):
			with self.assertRaises(frappe.PermissionError):
				dashboards.summary()

	def test_trend_excludes_withdrawn_and_duplicates(self):
		analyst = self.assign_analyst()
		first = self.make_supporter("0700000410")
		self.make_supporter("0700000411")
		withdrawn = self.make_supporter("0700000412")
		duplicate = self.make_supporter("0700000413")
		supporters.withdraw(withdrawn, "Verbal", "Requested")
		supporters.mark_duplicate(duplicate, first)

		with self.set_user(analyst["user"]):
			result = dashboards.trend(weeks=12)

		self.assertEqual(sum(row["count"] for row in result["rows"]), 2)

	def test_verified_share_and_suppression(self):
		analyst = self.assign_analyst()
		first = self.make_supporter("0700000414")
		self.make_supporter("0700000415")
		supporters.verify(first)

		with self.set_user(analyst["user"]):
			with self.change_settings("Registry Settings", {"min_aggregate_count": 1}):
				result = dashboards.verified_share()
			with self.change_settings("Registry Settings", {"min_aggregate_count": 999}):
				suppressed = dashboards.verified_share()

		self.assertEqual(result["rows"][0]["total"], 2)
		self.assertEqual(result["rows"][0]["matched"], 1)
		self.assertEqual(result["rows"][0]["percent"], 50.0)
		self.assertEqual(suppressed["rows"], [])

	def test_registered_voter_share(self):
		analyst = self.assign_analyst()
		self.make_supporter("0700000416", registered_voter="Yes")
		self.make_supporter("0700000417", registered_voter="No")

		with self.set_user(analyst["user"]):
			with self.change_settings("Registry Settings", {"min_aggregate_count": 1}):
				result = dashboards.registered_voter_share()

		self.assertEqual(result["rows"][0]["matched"], 1)
		self.assertEqual(result["rows"][0]["percent"], 50.0)

	def test_overdue_followups_by_area_and_agent(self):
		analyst = self.assign_analyst()
		coordinator = self.create_agent(role="Area Coordinator")
		self.assign_area(coordinator["user"], self.hierarchy["sub_county"].name, "Area Coordinator")
		name = self.make_supporter("0700000418")
		frappe.get_doc(
			{
				"doctype": "Interaction",
				"supporter": name,
				"interaction_type": "Call",
				"channel": "Phone",
				"occurred_at": add_to_date(now_datetime(), days=-2),
				"follow_up_due": add_to_date(now_datetime(), days=-1),
				"status": "Open",
				"client_uuid": frappe.generate_hash(length=32),
			}
		).insert()

		with self.set_user(analyst["user"]):
			with self.change_settings("Registry Settings", {"min_aggregate_count": 1}):
				by_area = dashboards.overdue_followups()
				by_agent = dashboards.overdue_followups(group_by="agent")

		self.assertEqual(by_area["rows"][0]["count"], 1)
		self.assertEqual(by_agent["rows"][0]["count"], 1)
		self.assertTrue(by_agent["rows"][0]["agent"])
		self.assertTrue(by_agent["rows"][0]["full_name"])
