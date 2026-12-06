import frappe

from supporter_registry.api.v1 import dashboards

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
