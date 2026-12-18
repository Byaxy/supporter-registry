import hashlib
import os

import frappe
from frappe import _
from frappe.utils.nestedset import rebuild_tree


def rebuild_admin_area_nested_set() -> None:
	rebuild_tree("Admin Area")
	validate_nested_set()


def get_reference_data_counts() -> dict:
	by_level = {
		str(row.level): row.count
		for row in frappe.db.sql(
			"select level, count(*) as count from `tabAdmin Area` group by level order by level",
			as_dict=True,
		)
	}
	by_unit_type = {
		row.unit_type: row.count
		for row in frappe.db.sql(
			"select unit_type, count(*) as count from `tabAdmin Area` group by unit_type order by unit_type",
			as_dict=True,
		)
	}
	return {
		"admin_area_total": frappe.db.count("Admin Area"),
		"admin_area_by_level": by_level,
		"admin_area_by_unit_type": by_unit_type,
		"polling_station_total": frappe.db.count("Polling Station"),
		"issue_total": frappe.db.count("Issue"),
		"consent_text_total": frappe.db.count("Consent Text"),
	}


def get_reference_fixture_checksums() -> dict:
	checksums = {}
	for name in ("admin_area", "polling_station", "issue", "consent_text"):
		path = frappe.get_app_path("supporter_registry", "fixtures", f"{name}.json")
		if os.path.exists(path):
			with open(path, "rb") as fixture:
				checksums[f"{name}_fixture_sha256"] = hashlib.sha256(fixture.read()).hexdigest()
		else:
			checksums[f"{name}_fixture_sha256"] = None
	return checksums


def validate_nested_set() -> None:
	nodes = frappe.get_all(
		"Admin Area",
		fields=["name", "parent_admin_area", "lft", "rgt", "is_group"],
		order_by="lft asc",
	)
	if not nodes:
		return

	by_name = {node.name: node for node in nodes}
	roots = [node for node in nodes if not node.parent_admin_area]
	if not roots:
		frappe.throw(_("Admin Area has no root node."), frappe.ValidationError)

	for node in nodes:
		if not node.lft or not node.rgt or node.lft >= node.rgt:
			frappe.throw(
				_("Invalid nested-set bounds on {0}.").format(node.name),
				frappe.ValidationError,
			)
		if not node.parent_admin_area:
			continue
		parent = by_name.get(node.parent_admin_area)
		if not parent:
			frappe.throw(
				_("Admin Area {0} has a missing parent.").format(node.name),
				frappe.ValidationError,
			)
		if not (parent.lft < node.lft < node.rgt < parent.rgt):
			frappe.throw(
				_("Admin Area {0} is outside its parent nested-set interval.").format(node.name),
				frappe.ValidationError,
			)
		if not parent.is_group:
			frappe.throw(
				_("Admin Area {0} has a non-group parent.").format(node.name),
				frappe.ValidationError,
			)


def validate_reference_data(manifest_path: str | None = None) -> dict:
	manifest_path = manifest_path or frappe.get_app_path(
		"supporter_registry", "reference_data", "manifest.json"
	)
	if not os.path.exists(manifest_path):
		frappe.throw(_("Reference data manifest is missing."), frappe.ValidationError)

	manifest = frappe.parse_json(frappe.read_file(manifest_path))
	if manifest.get("status") != "ready":
		frappe.throw(
			_("Reference data manifest is not ready. Load the supplied sample data first."),
			frappe.ValidationError,
		)

	counts = get_reference_data_counts()
	for key, expected in manifest.get("counts", {}).items():
		if counts.get(key) != expected:
			frappe.throw(
				_("Reference data count mismatch for {0}: expected {1}, found {2}.").format(
					key, expected, counts.get(key)
				),
				frappe.ValidationError,
			)

	checksums = get_reference_fixture_checksums()
	for key, expected in manifest.get("checksums", {}).items():
		if checksums.get(key) != expected:
			frappe.throw(
				_("Reference data checksum mismatch for {0}.").format(key),
				frappe.ValidationError,
			)

	validate_nested_set()
	return {"counts": counts, "checksums": checksums}
