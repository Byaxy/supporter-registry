import frappe
from frappe import _

from supporter_registry.api.v1.common import log_bulk_view, page_values, require_login, require_roles
from supporter_registry.api.v1.supporters import LIST_FIELDS, REVIEW_FIELDS
from supporter_registry.permissions import REVIEW_ROLES, get_area_scope_names

CATEGORIES = {"unverified", "possible_duplicates", "duplicates", "paper"}


@frappe.whitelist(methods=["GET", "POST"])
def queue(
	category: str = "unverified",
	area: str | None = None,
	search: str | None = None,
	page: int = 1,
	page_size: int = 20,
) -> dict:
	user = require_login()
	require_roles(REVIEW_ROLES)
	if category not in CATEGORIES:
		frappe.throw(_("Invalid review category."), frappe.ValidationError)

	page, page_size = page_values(page, page_size)
	threshold = _duplicate_threshold()
	scope = get_area_scope_names(user, area)
	if scope is not None and not scope:
		return {
			"rows": [],
			"counts": {name: 0 for name in CATEGORIES},
			"threshold": threshold,
			"page": page,
			"page_size": page_size,
			"category": category,
		}

	counts = {
		name: _count(name, scope, threshold)
		for name in ("unverified", "possible_duplicates", "duplicates", "paper")
	}
	filters = _category_filters(category, threshold)
	if scope is not None:
		filters["village"] = ["in", sorted(scope)]

	or_filters = []
	if search:
		term = f"%{search.strip()}%"
		or_filters = [
			["Supporter", "full_name", "like", term],
			["Supporter", "phone", "like", term],
		]

	rows = frappe.get_list(
		"Supporter",
		fields=[*LIST_FIELDS, *REVIEW_FIELDS],
		filters=filters,
		or_filters=or_filters,
		order_by="creation asc",
		limit_start=(page - 1) * page_size,
		limit_page_length=page_size,
	)
	log_bulk_view(
		"Review Queue",
		{"category": category, "area": area, "search": search, "page": page, "page_size": page_size},
		len(rows),
	)
	return {
		"rows": rows,
		"counts": counts,
		"threshold": threshold,
		"page": page,
		"page_size": page_size,
		"category": category,
	}


def _count(category: str, scope: set[str] | None, threshold: float) -> int:
	filters = _category_filters(category, threshold)
	if scope is not None:
		filters["village"] = ["in", sorted(scope)]
	return len(
		frappe.get_list(
			"Supporter",
			fields=["name"],
			filters=filters,
			limit_page_length=0,
		)
	)


def _category_filters(category: str, threshold: float) -> dict:
	if category == "unverified":
		return {"status": "Pending Review"}
	if category == "possible_duplicates":
		return {"status": "Pending Review", "duplicate_score": [">=", threshold]}
	if category == "duplicates":
		return {"status": "Duplicate"}
	return {"capture_mode": "Paper", "status": ["!=", "Withdrawn"]}


def _duplicate_threshold() -> float:
	return float(frappe.db.get_single_value("Registry Settings", "duplicate_name_threshold") or 0.85)


queue_review = queue
