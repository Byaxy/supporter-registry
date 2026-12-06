<template>
	<div class="flex flex-col gap-5">
		<div class="flex flex-col gap-1">
			<h2 class="text-xl font-semibold" style="color: var(--ink-gray-9)">Exports</h2>
			<p class="text-sm" style="color: var(--ink-gray-5)">
				Controlled Excel and PDF exports. Every export is logged.
			</p>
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
					border: '1px solid ' + (active === tab.key ? 'var(--ink-gray-9)' : 'var(--outline-gray-2)'),
				}"
				@click="switchTab(tab.key)"
			>
				{{ tab.label }}
			</button>
		</div>

		<section v-if="active === 'export'" class="flex flex-col gap-4">
			<div class="grid gap-3 rounded-lg p-4 md:grid-cols-2" style="border: 1px solid var(--outline-gray-1)">
				<label class="flex flex-col gap-1 text-sm" style="color: var(--ink-gray-7)">
					Format
					<select v-model="format" :class="inputClass">
						<option>Excel</option>
						<option>PDF</option>
					</select>
				</label>
				<label class="flex flex-col gap-1 text-sm" style="color: var(--ink-gray-7)">
					Status
					<select v-model="status" :class="inputClass">
						<option>Active</option>
						<option>Pending Review</option>
						<option>Verified</option>
						<option>Duplicate</option>
						<option>Withdrawn</option>
						<option>All</option>
					</select>
				</label>
				<div class="flex flex-col gap-1 text-sm md:col-span-2" style="color: var(--ink-gray-7)">
					Area
					<AreaPicker
						v-model="area"
						:levels="[1, 2, 3, 4, 5]"
						placeholder="All areas"
						search-placeholder="Search areas"
					/>
				</div>
				<label class="flex flex-col gap-1 text-sm md:col-span-2" style="color: var(--ink-gray-7)">
					Search
					<input v-model="search" :class="inputClass" placeholder="Name or phone (optional)" />
				</label>
				<label class="flex flex-col gap-1 text-sm md:col-span-2" style="color: var(--ink-gray-7)">
					Purpose
					<textarea v-model="purpose" :class="inputClass" rows="3" placeholder="Why is this export needed?"></textarea>
				</label>
			</div>

			<p class="text-xs" style="color: var(--ink-gray-5)">
				Exports are capped at 10,000 rows. Narrow the filters if the request is too large.
			</p>
			<p v-if="error" class="rounded-md px-3 py-2 text-sm" style="background: var(--surface-red-2); color: var(--ink-red-8)">
				{{ error }}
			</p>
			<div class="flex flex-wrap items-center gap-3">
				<button
					type="button"
					class="rounded-md px-4 py-2 text-sm font-medium"
					style="background: var(--ink-gray-9); color: var(--surface-base)"
					:disabled="saving"
					@click="exportNow"
				>
					{{ saving ? "Preparing..." : "Create export" }}
				</button>
				<a
					v-if="result?.file"
					:href="result.file"
					target="_blank"
					rel="noopener"
					class="text-sm underline"
					style="color: var(--ink-blue-7)"
				>
					Download {{ result.rows }} rows
				</a>
			</div>
		</section>

		<section v-if="active === 'history'" class="flex flex-col gap-3">
			<p v-if="historyError" class="rounded-md px-3 py-2 text-sm" style="background: var(--surface-red-2); color: var(--ink-red-8)">
				{{ historyError }}
			</p>
			<div class="overflow-hidden rounded-lg" style="border: 1px solid var(--outline-gray-1)">
				<div
					class="hidden grid-cols-[8rem_minmax(0,1.2fr)_6rem_5rem_minmax(0,1.4fr)_8rem] gap-3 px-4 py-2 text-xs font-medium md:grid"
					style="background: var(--surface-gray-1); color: var(--ink-gray-5)"
				>
					<span>Time</span>
					<span>User</span>
					<span>Format</span>
					<span>Rows</span>
					<span>Purpose</span>
					<span>File</span>
				</div>
				<div
					v-for="row in historyRows"
					:key="row.name"
					class="grid gap-2 border-t px-4 py-3 text-sm md:grid-cols-[8rem_minmax(0,1.2fr)_6rem_5rem_minmax(0,1.4fr)_8rem] md:items-center"
					style="border-color: var(--outline-gray-1); color: var(--ink-gray-8)"
				>
					<span class="text-xs" style="color: var(--ink-gray-5)">{{ formatDate(row.timestamp) }}</span>
					<span class="font-medium">{{ row.user_full_name }}</span>
					<span>{{ row.export_format }}</span>
					<span>{{ row.row_count }}</span>
					<span>{{ row.purpose }}</span>
					<a
						v-if="row.file"
						:href="row.file"
						target="_blank"
						rel="noopener"
						class="text-xs underline"
						style="color: var(--ink-blue-7)"
					>
						Download
					</a>
				</div>
				<p v-if="historyLoading" class="px-4 py-8 text-sm" style="color: var(--ink-gray-5)">
					Loading history...
				</p>
				<p v-else-if="!historyRows.length" class="px-4 py-8 text-sm" style="color: var(--ink-gray-5)">
					No exports yet.
				</p>
			</div>
		</section>
	</div>
</template>

<script setup lang="ts">
import { call } from "frappe-ui";
import { onMounted, ref } from "vue";

import AreaPicker from "./AreaPicker.vue";

const inputClass =
	"w-full rounded-md px-3 py-2 text-sm outline-none border border-[var(--outline-gray-2)] bg-[var(--surface-base)] text-[var(--ink-gray-8)]";
const tabs = [
	{ key: "export", label: "Export" },
	{ key: "history", label: "History" },
];
const active = ref("export");
const format = ref("Excel");
const status = ref("Active");
const area = ref("");
const search = ref("");
const purpose = ref("");
const saving = ref(false);
const error = ref("");
const result = ref<any>(null);
const historyRows = ref<any[]>([]);
const historyLoading = ref(false);
const historyError = ref("");

async function exportNow() {
	error.value = "";
	result.value = null;
	if (!purpose.value.trim()) {
		error.value = "Export purpose is required.";
		return;
	}
	saving.value = true;
	try {
		result.value = await call("supporter_registry.api.v1.admin.export_supporters", {
			payload: {
				format: format.value,
				purpose: purpose.value.trim(),
				area: area.value || undefined,
				search: search.value.trim() || undefined,
				filters: filtersForStatus(),
			},
		});
		await loadHistory();
	} catch (e: any) {
		error.value = e?.message || "Could not create the export.";
	} finally {
		saving.value = false;
	}
}

function filtersForStatus() {
	if (status.value === "Active") {
		return { status: ["in", ["Pending Review", "Verified"]] };
	}
	if (status.value === "All") return {};
	return { status: status.value };
}

function switchTab(tab: string) {
	active.value = tab;
	if (tab === "history") loadHistory();
}

async function loadHistory() {
	historyLoading.value = true;
	historyError.value = "";
	try {
		const data: any = await call("supporter_registry.api.v1.admin.export_logs", {
			page: 1,
			page_size: 50,
		});
		historyRows.value = data?.rows || [];
	} catch (e: any) {
		historyError.value = e?.message || "Could not load export history.";
	} finally {
		historyLoading.value = false;
	}
}

function formatDate(value: string) {
	return value ? String(value).replace("T", " ").slice(0, 16) : "";
}

onMounted(loadHistory);
</script>
