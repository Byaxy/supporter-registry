import { call } from "frappe-ui"

const appBoot = (window as any).boot || {}
const roles = (appBoot.roles || []).filter((role: string) => role !== "All" && role !== "Guest").join(", ")
const assignments =
	(appBoot.assignments || []).map((assignment: any) => assignment.admin_area).join(", ") ||
	"No assignments"

async function logout() {
	await call("frappe.handler.logout")
	window.location.href = "/login"
}

export default function setup() {
	return { roles_text: roles, assignments_text: assignments, logout }
}
