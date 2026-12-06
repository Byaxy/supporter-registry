const ADMIN_ROLES = ["Registry Admin", "System Manager"]
const PUBLIC_PAGES = ["Profile", "No Access", "Not Found"]

function appBoot() {
	return (window as any).boot || {}
}

function hasRole(roles: string[], role: string) {
	return roles.includes(role)
}

function isAdmin(roles: string[]) {
	return ADMIN_ROLES.some((role) => hasRole(roles, role))
}

function homePage(boot: any) {
	const roles = boot.roles || []
	if (isAdmin(roles)) return "Dashboard"
	if (hasRole(roles, "Field Agent")) return "Field Home"
	if (boot.can_review) return "Review Home"
	if (boot.can_view_dashboards) return "Dashboard"
	return "No Access"
}

function canOpen(pageName: string | undefined, boot: any) {
	const roles = boot.roles || []
	if (!pageName || PUBLIC_PAGES.includes(pageName)) return true
	if (pageName === "Field Home") return isAdmin(roles) || hasRole(roles, "Field Agent")
	if (pageName === "New Supporter") return Boolean(boot.can_create_supporter)
	if (["My Supporters", "Supporter", "Follow Ups"].includes(pageName)) {
		return isAdmin(roles) || hasRole(roles, "Field Agent") || Boolean(boot.can_review)
	}
	if (pageName === "Review Home") return Boolean(boot.can_review)
	if (pageName === "Agents") return Boolean(boot.can_manage_agents)
	if (pageName === "Reports") return Boolean(boot.can_view_dashboards)
	if (pageName === "Exports") return Boolean(boot.can_export)
	if (pageName === "Dashboard") return Boolean(boot.can_view_dashboards)
	return true
}

export default {
	routerOptions: {
		scrollBehavior: () => ({ top: 0 }),
	},
	setup(router: any) {
		router.beforeEach((to: any) => {
			const boot = appBoot()
			const roles = boot.roles || []

			if (!roles.length) {
				return to.name === "No Access" ? true : { name: "No Access" }
			}
			if (to.name === "Home") {
				return { name: homePage(boot) }
			}
			if (!canOpen(to.name, boot)) {
				return { name: "No Access" }
			}
			return true
		})
	},
}
