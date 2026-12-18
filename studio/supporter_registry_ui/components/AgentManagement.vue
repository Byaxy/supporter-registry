<template>
	<div class="flex flex-col gap-5">
		<div class="flex flex-col gap-1">
			<h2 class="text-xl font-semibold" style="color: var(--ink-gray-9)">Agents</h2>
			<p class="text-sm" style="color: var(--ink-gray-5)">
				Coverage, activity, and area assignments.
			</p>
		</div>

		<div class="grid gap-3 md:grid-cols-[minmax(0,1fr)_14rem] md:items-end">
			<div class="flex flex-col gap-1 text-sm" style="color: var(--ink-gray-7)">
				Area
				<AreaPicker
					v-model="area"
					:levels="[1, 2, 3, 4, 5]"
					placeholder="All areas"
					search-placeholder="Search areas"
				/>
			</div>
			<label
				v-if="active === 'coverage'"
				class="flex flex-col gap-1 text-sm"
				style="color: var(--ink-gray-7)"
			>
				Group by
				<select v-model="coverageLevel" :class="inputClass">
					<option value="district">District</option>
					<option value="constituency">Constituency</option>
					<option value="sub_county">Sub-county</option>
					<option value="parish">Parish</option>
					<option value="village">Village</option>
				</select>
			</label>
		</div>

		<div class="flex flex-wrap gap-2">
			<button
				v-for="tab in tabs"
				:key="tab.key"
				type="button"
				class="rounded-md px-4 py-2 text-sm font-medium"
				:style="{
					background: active === tab.key ? 'var(--ink-gray-9)' : 'transparent',
					color: active === tab.key ? 'var(--surface-base)' : 'var(--ink-gray-7)',
					border:
						'1px solid ' +
						(active === tab.key ? 'var(--ink-gray-9)' : 'var(--outline-gray-2)'),
				}"
				@click="switchTab(tab.key)"
			>
				{{ tab.label }}
			</button>
		</div>

		<p
			v-if="error"
			class="rounded-md px-3 py-2 text-sm"
			style="background: var(--surface-red-2); color: var(--ink-red-8)"
		>
			{{ error }}
		</p>
		<p v-if="loading" class="text-sm" style="color: var(--ink-gray-5)">Loading...</p>

		<section v-if="active === 'coverage'" class="flex flex-col gap-4">
			<div class="grid grid-cols-2 gap-3 md:grid-cols-3">
				<div class="rounded-lg p-4" style="background: var(--surface-gray-1)">
					<p class="text-xs" style="color: var(--ink-gray-5)">Covered villages</p>
					<p class="mt-2 text-2xl font-semibold" style="color: var(--ink-gray-9)">
						{{ coverage.covered ?? "—" }}
					</p>
				</div>
				<div class="rounded-lg p-4" style="background: var(--surface-gray-1)">
					<p class="text-xs" style="color: var(--ink-gray-5)">Total villages</p>
					<p class="mt-2 text-2xl font-semibold" style="color: var(--ink-gray-9)">
						{{ coverage.total ?? "—" }}
					</p>
				</div>
				<div class="rounded-lg p-4" style="background: var(--surface-gray-1)">
					<p class="text-xs" style="color: var(--ink-gray-5)">Coverage</p>
					<p class="mt-2 text-2xl font-semibold" style="color: var(--ink-gray-9)">
						{{ coverage.percent == null ? "—" : coverage.percent + "%" }}
					</p>
				</div>
			</div>
			<p v-if="coverage.suppressed" class="text-sm" style="color: var(--ink-gray-5)">
				Summary suppressed because the area is below the privacy threshold.
			</p>
			<div
				class="overflow-hidden rounded-lg"
				style="border: 1px solid var(--outline-gray-1)"
			>
				<div
					class="hidden grid-cols-[minmax(0,1.6fr)_7rem_7rem_7rem] gap-3 px-4 py-2 text-xs font-medium md:grid"
					style="background: var(--surface-gray-1); color: var(--ink-gray-5)"
				>
					<span>Area</span>
					<span>Covered</span>
					<span>Total</span>
					<span>Percent</span>
				</div>
				<div
					v-for="row in coverage.rows"
					:key="row.area"
					class="grid gap-2 border-t px-4 py-3 text-sm md:grid-cols-[minmax(0,1.6fr)_7rem_7rem_7rem] md:items-center"
					style="border-color: var(--outline-gray-1); color: var(--ink-gray-8)"
				>
					<span class="font-medium">{{ row.area_name }}</span>
					<span>{{ row.suppressed ? "Suppressed" : row.covered }}</span>
					<span>{{ row.suppressed ? "Suppressed" : row.total }}</span>
					<span>{{ row.suppressed ? "—" : row.percent + "%" }}</span>
				</div>
				<p
					v-if="!coverage.rows.length"
					class="px-4 py-8 text-sm"
					style="color: var(--ink-gray-5)"
				>
					No area coverage rows.
				</p>
			</div>
		</section>

		<section v-if="active === 'activity'" class="flex flex-col gap-3">
			<div
				class="overflow-hidden rounded-lg"
				style="border: 1px solid var(--outline-gray-1)"
			>
				<div
					class="hidden grid-cols-[minmax(0,1.4fr)_6rem_6rem_7rem_7rem] gap-3 px-4 py-2 text-xs font-medium md:grid"
					style="background: var(--surface-gray-1); color: var(--ink-gray-5)"
				>
					<span>Agent</span>
					<span>Captured 7d</span>
					<span>Captured 30d</span>
					<span>Interactions 7d</span>
					<span>Interactions 30d</span>
				</div>
				<div
					v-for="row in activityRows"
					:key="row.agent"
					class="grid gap-2 border-t px-4 py-3 text-sm md:grid-cols-[minmax(0,1.4fr)_6rem_6rem_7rem_7rem] md:items-center"
					style="border-color: var(--outline-gray-1); color: var(--ink-gray-8)"
				>
					<span class="font-medium">{{ row.full_name }}</span>
					<span>{{ row.captured_7d }}</span>
					<span>{{ row.captured_30d }}</span>
					<span>{{ row.interactions_7d }}</span>
					<span>{{ row.interactions_30d }}</span>
				</div>
				<p
					v-if="!activityRows.length"
					class="px-4 py-8 text-sm"
					style="color: var(--ink-gray-5)"
				>
					No recent agent activity.
				</p>
			</div>
		</section>

		<section v-if="active === 'assignments'" class="flex flex-col gap-5">
			<div class="rounded-lg p-4" style="border: 1px solid var(--outline-gray-1)">
				<h3 class="text-lg font-semibold" style="color: var(--ink-gray-9)">
					Add assignment
				</h3>
				<div class="mt-3 grid gap-3 md:grid-cols-2">
					<label class="flex flex-col gap-1 text-sm" style="color: var(--ink-gray-7)">
						User
						<input
							v-model="form.userQuery"
							:class="inputClass"
							placeholder="Search by name, email, or phone"
							@focus="searchUsers"
							@input="queueUserSearch"
						/>
					</label>
					<label class="flex flex-col gap-1 text-sm" style="color: var(--ink-gray-7)">
						Select user
						<select v-model="form.user" :class="inputClass">
							<option value="">Select user</option>
							<option
								v-for="user in userResults"
								:key="user.name"
								:value="user.name"
							>
								{{ user.full_name || user.name }} ·
								{{ user.mobile_no || user.name }}
							</option>
						</select>
					</label>
					<div class="flex flex-col gap-1 text-sm" style="color: var(--ink-gray-7)">
						Area
						<AreaPicker
							v-model="form.admin_area"
							:levels="[1, 2, 3, 4, 5]"
							placeholder="Select area"
							search-placeholder="Search areas"
						/>
					</div>
					<label class="flex flex-col gap-1 text-sm" style="color: var(--ink-gray-7)">
						Scope role
						<select v-model="form.scope_role" :class="inputClass">
							<option v-for="role in roleOptions" :key="role" :value="role">
								{{ role }}
							</option>
						</select>
					</label>
					<label class="flex flex-col gap-1 text-sm" style="color: var(--ink-gray-7)">
						Active from
						<input v-model="form.active_from" :class="inputClass" type="date" />
					</label>
					<label class="flex flex-col gap-1 text-sm" style="color: var(--ink-gray-7)">
						Active to
						<input v-model="form.active_to" :class="inputClass" type="date" />
					</label>
				</div>
				<div class="mt-4">
					<button
						type="button"
						class="rounded-md px-4 py-2 text-sm font-medium"
						style="background: var(--ink-gray-9); color: var(--surface-base)"
						:disabled="saving"
						@click="createAssignment"
					>
						{{ saving ? "Saving..." : "Add assignment" }}
					</button>
				</div>
				<p v-if="formError" class="mt-3 text-sm" style="color: var(--ink-red-7)">
					{{ formError }}
				</p>
			</div>

			<div
				class="overflow-hidden rounded-lg"
				style="border: 1px solid var(--outline-gray-1)"
			>
				<div
					class="hidden grid-cols-[minmax(0,1.2fr)_minmax(0,1.2fr)_8rem_8rem_6rem] gap-3 px-4 py-2 text-xs font-medium md:grid"
					style="background: var(--surface-gray-1); color: var(--ink-gray-5)"
				>
					<span>User</span>
					<span>Area</span>
					<span>Role</span>
					<span>Dates</span>
					<span></span>
				</div>
				<div
					v-for="row in assignments"
					:key="row.name"
					class="grid gap-2 border-t px-4 py-3 text-sm md:grid-cols-[minmax(0,1.2fr)_minmax(0,1.2fr)_8rem_8rem_6rem] md:items-center"
					style="border-color: var(--outline-gray-1); color: var(--ink-gray-8)"
				>
					<span class="font-medium">{{ row.full_name }}</span>
					<span>{{ row.area_name }}</span>
					<span>{{ row.scope_role }}</span>
					<span class="text-xs" style="color: var(--ink-gray-5)">
						{{ formatDate(row.active_from) }} →
						{{ row.active_to ? formatDate(row.active_to) : "Open" }}
					</span>
					<button
						v-if="row.active && row.active_to !== todayDate"
						type="button"
						class="rounded-md px-2 py-1 text-xs"
						style="color: var(--ink-red-7)"
						@click="endAssignment(row)"
					>
						End
					</button>
				</div>
				<p
					v-if="!assignments.length"
					class="px-4 py-8 text-sm"
					style="color: var(--ink-gray-5)"
				>
					No assignments in this area.
				</p>
			</div>
		</section>
	</div>
</template>

<script setup lang="ts">
import { call } from "frappe-ui";
import { onMounted, reactive, ref, watch } from "vue";

import AreaPicker from "./AreaPicker.vue";

const inputClass =
	"w-full rounded-md px-3 py-2 text-sm outline-none border border-[var(--outline-gray-2)] bg-[var(--surface-base)] text-[var(--ink-gray-8)]";
const tabs = [
	{ key: "coverage", label: "Coverage" },
	{ key: "activity", label: "Activity" },
	{ key: "assignments", label: "Assignments" },
];
const roleOptions = [
	"Registry Admin",
	"Principal",
	"Campaign Manager",
	"Area Coordinator",
	"Field Agent",
	"Analyst",
	"Results Officer",
];
const todayDate = new Date().toISOString().slice(0, 10);
const active = ref("coverage");
const area = ref("");
const coverageLevel = ref("sub_county");
const coverage = ref<any>({ rows: [] });
const activityRows = ref<any[]>([]);
const assignments = ref<any[]>([]);
const userResults = ref<any[]>([]);
const loading = ref(false);
const saving = ref(false);
const error = ref("");
const formError = ref("");
const form = reactive({
	user: "",
	userQuery: "",
	admin_area: "",
	scope_role: "Field Agent",
	active_from: todayDate,
	active_to: "",
});

let userTimer: ReturnType<typeof setTimeout> | null = null;

async function load() {
	error.value = "";
	if (active.value === "coverage") return loadCoverage();
	if (active.value === "activity") return loadActivity();
	return loadAssignments();
}

async function loadCoverage() {
	loading.value = true;
	try {
		const result: any = await call("supporter_registry.api.v1.dashboards.coverage", {
			area: area.value || undefined,
			area_level: coverageLevel.value,
		});
		coverage.value = result || { rows: [] };
	} catch (e: any) {
		error.value = e?.message || "Could not load coverage.";
	} finally {
		loading.value = false;
	}
}

async function loadActivity() {
	loading.value = true;
	try {
		const result: any = await call("supporter_registry.api.v1.dashboards.activity", {
			area: area.value || undefined,
		});
		activityRows.value = result?.rows || [];
	} catch (e: any) {
		error.value = e?.message || "Could not load agent activity.";
	} finally {
		loading.value = false;
	}
}

async function loadAssignments() {
	loading.value = true;
	try {
		const result: any = await call("supporter_registry.api.v1.agents.assignments", {
			area: area.value || undefined,
		});
		assignments.value = result?.rows || [];
	} catch (e: any) {
		error.value = e?.message || "Could not load assignments.";
	} finally {
		loading.value = false;
	}
}

function switchTab(tab: string) {
	active.value = tab;
	load();
}

function searchUsers() {
	call("supporter_registry.api.v1.agents.search_users", { q: form.userQuery || undefined })
		.then((result: any) => {
			userResults.value = result?.users || [];
		})
		.catch(() => {
			userResults.value = [];
		});
}

function queueUserSearch() {
	if (userTimer) clearTimeout(userTimer);
	userTimer = setTimeout(searchUsers, 250);
}

async function createAssignment() {
	saving.value = true;
	formError.value = "";
	try {
		await call("supporter_registry.api.v1.agents.create_assignment", {
			payload: {
				data: {
					user: form.user,
					admin_area: form.admin_area,
					scope_role: form.scope_role,
					active_from: form.active_from,
					active_to: form.active_to || undefined,
				},
			},
		});
		form.user = "";
		form.userQuery = "";
		form.admin_area = "";
		await loadAssignments();
	} catch (e: any) {
		formError.value = e?.message || "Could not create the assignment.";
	} finally {
		saving.value = false;
	}
}

async function endAssignment(row: any) {
	if (!window.confirm(`End ${row.full_name}'s assignment in ${row.area_name}?`)) return;
	try {
		await call("supporter_registry.api.v1.agents.update_assignment", {
			name: row.name,
			payload: { data: { active_to: todayDate } },
		});
		await loadAssignments();
	} catch (e: any) {
		error.value = e?.message || "Could not end the assignment.";
	}
}

function formatDate(value: string | null) {
	return value ? String(value).slice(0, 10) : "";
}

watch(area, load);
watch(coverageLevel, () => {
	if (active.value === "coverage") loadCoverage();
});
onMounted(load);
</script>
