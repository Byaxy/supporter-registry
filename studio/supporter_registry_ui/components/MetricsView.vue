<template>
	<div class="flex flex-col gap-5">
		<div class="flex flex-col gap-1">
			<h2 class="text-xl font-semibold" style="color: var(--ink-gray-9)">
				{{ props.detailed ? "Registry reports" : "Executive overview" }}
			</h2>
			<p class="text-sm" style="color: var(--ink-gray-5)">
				Aggregate results only. Small groups are suppressed.
			</p>
		</div>

		<div class="grid gap-3 md:grid-cols-[minmax(0,1fr)_13rem_13rem] md:items-end">
			<div class="flex flex-col gap-1 text-sm" style="color: var(--ink-gray-7)">
				Area
				<AreaPicker
					v-model="area"
					:levels="[1, 2, 3, 4, 5]"
					placeholder="All areas"
					search-placeholder="Search areas"
				/>
			</div>
			<label class="flex flex-col gap-1 text-sm" style="color: var(--ink-gray-7)">
				Group areas by
				<select v-model="areaLevel" :class="inputClass">
					<option value="district">District</option>
					<option value="constituency">Constituency</option>
					<option value="sub_county">Sub-county</option>
					<option value="parish">Parish</option>
					<option value="village">Village</option>
				</select>
			</label>
			<label class="flex flex-col gap-1 text-sm" style="color: var(--ink-gray-7)">
				Breakdown
				<select v-model="breakdownField" :class="inputClass">
					<option value="support_level">Support level</option>
					<option value="sex">Sex</option>
					<option value="age_bracket">Age bracket</option>
					<option value="occupation">Occupation</option>
					<option value="education_level">Education</option>
					<option value="registered_voter">Registered voter</option>
				</select>
			</label>
		</div>

		<div v-if="area" class="flex items-center gap-2 text-sm" style="color: var(--ink-gray-5)">
			<span>Filtered by selected area.</span>
			<button type="button" class="underline" @click="area = ''">Clear</button>
		</div>

		<p
			v-if="error"
			class="rounded-md px-3 py-2 text-sm"
			style="background: var(--surface-red-2); color: var(--ink-red-8)"
		>
			{{ error }}
		</p>
		<p v-if="loading" class="text-sm" style="color: var(--ink-gray-5)">Loading metrics...</p>

		<div class="grid grid-cols-2 gap-3 md:grid-cols-4">
			<div
				v-for="stat in summaryStats"
				:key="stat.label"
				class="rounded-lg p-4"
				style="background: var(--surface-gray-1)"
			>
				<p class="text-xs" style="color: var(--ink-gray-5)">{{ stat.label }}</p>
				<p class="mt-2 text-2xl font-semibold" style="color: var(--ink-gray-9)">
					{{ stat.value }}
				</p>
			</div>
		</div>

		<section class="flex flex-col gap-3">
			<h3 class="text-lg font-semibold" style="color: var(--ink-gray-9)">Growth</h3>
			<div class="flex flex-col rounded-lg" style="border: 1px solid var(--outline-gray-1)">
				<div
					v-for="row in trendRows"
					:key="row.week"
					class="flex items-center justify-between gap-3 border-t px-4 py-2 text-sm first:border-t-0"
					style="border-color: var(--outline-gray-1); color: var(--ink-gray-8)"
				>
					<span style="color: var(--ink-gray-5)">Week {{ row.week }}</span>
					<span>{{ row.count }} new · {{ row.cumulative }} total</span>
				</div>
				<p
					v-if="!trendRows.length"
					class="px-4 py-8 text-sm"
					style="color: var(--ink-gray-5)"
				>
					No growth data yet.
				</p>
			</div>
		</section>

		<section class="flex flex-col gap-3">
			<h3 class="text-lg font-semibold" style="color: var(--ink-gray-9)">
				{{ breakdownLabels[breakdownField] || "Breakdown" }}
			</h3>
			<div class="flex flex-col rounded-lg" style="border: 1px solid var(--outline-gray-1)">
				<button
					v-for="row in breakdownRows"
					:key="rowKey(row)"
					type="button"
					class="flex flex-col gap-2 border-t px-4 py-3 text-left text-sm first:border-t-0"
					style="border-color: var(--outline-gray-1); color: var(--ink-gray-8)"
					@click="row.area && drill(row.area)"
				>
					<span class="flex items-center justify-between gap-3">
						<span class="font-medium">{{
							row.area_name || row.area || row.label || "Not recorded"
						}}</span>
						<span>{{ row.count }}</span>
					</span>
					<span
						class="h-2 w-full overflow-hidden rounded-full"
						style="background: var(--surface-gray-2)"
					>
						<span
							class="block h-full rounded-full"
							:style="{
								width: barWidth(row.count),
								background: 'var(--ink-gray-8)',
							}"
						></span>
					</span>
				</button>
				<p
					v-if="!breakdownRows.length"
					class="px-4 py-8 text-sm"
					style="color: var(--ink-gray-5)"
				>
					No groups meet the privacy threshold.
				</p>
			</div>
		</section>

		<section class="flex flex-col gap-3">
			<h3 class="text-lg font-semibold" style="color: var(--ink-gray-9)">Verified share</h3>
			<div class="flex flex-col rounded-lg" style="border: 1px solid var(--outline-gray-1)">
				<div
					v-for="row in verifiedRows"
					:key="row.area || 'all'"
					class="flex items-center justify-between gap-3 border-t px-4 py-2 text-sm first:border-t-0"
					style="border-color: var(--outline-gray-1); color: var(--ink-gray-8)"
				>
					<span>{{ row.area_name || "All areas" }}</span>
					<span style="color: var(--ink-gray-5)">
						{{ row.matched }}/{{ row.total }} · {{ row.percent }}%
					</span>
				</div>
				<p
					v-if="!verifiedRows.length"
					class="px-4 py-8 text-sm"
					style="color: var(--ink-gray-5)"
				>
					No groups meet the privacy threshold.
				</p>
			</div>
		</section>

		<section class="flex flex-col gap-3">
			<h3 class="text-lg font-semibold" style="color: var(--ink-gray-9)">
				Registered-voter share
			</h3>
			<div class="flex flex-col rounded-lg" style="border: 1px solid var(--outline-gray-1)">
				<div
					v-for="row in voterShareRows"
					:key="row.area || 'all'"
					class="flex items-center justify-between gap-3 border-t px-4 py-2 text-sm first:border-t-0"
					style="border-color: var(--outline-gray-1); color: var(--ink-gray-8)"
				>
					<span>{{ row.area_name || "All areas" }}</span>
					<span style="color: var(--ink-gray-5)">
						{{ row.matched }}/{{ row.total }} · {{ row.percent }}%
					</span>
				</div>
				<p
					v-if="!voterShareRows.length"
					class="px-4 py-8 text-sm"
					style="color: var(--ink-gray-5)"
				>
					No groups meet the privacy threshold.
				</p>
			</div>
		</section>

		<section class="flex flex-col gap-3">
			<h3 class="text-lg font-semibold" style="color: var(--ink-gray-9)">
				Overdue follow-ups
			</h3>
			<div class="flex flex-col rounded-lg" style="border: 1px solid var(--outline-gray-1)">
				<div
					v-for="row in overdueRows"
					:key="row.area || 'all'"
					class="flex items-center justify-between gap-3 border-t px-4 py-2 text-sm first:border-t-0"
					style="border-color: var(--outline-gray-1); color: var(--ink-gray-8)"
				>
					<span>{{ row.area_name || "All areas" }}</span>
					<span style="color: var(--ink-gray-5)">{{ row.count }}</span>
				</div>
				<p
					v-if="!overdueRows.length"
					class="px-4 py-8 text-sm"
					style="color: var(--ink-gray-5)"
				>
					No groups meet the privacy threshold.
				</p>
			</div>
		</section>

		<section class="flex flex-col gap-3">
			<h3 class="text-lg font-semibold" style="color: var(--ink-gray-9)">Agent coverage</h3>
			<div class="grid grid-cols-2 gap-3 md:grid-cols-3">
				<div class="rounded-lg p-4" style="background: var(--surface-gray-1)">
					<p class="text-xs" style="color: var(--ink-gray-5)">Covered</p>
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
					<p class="text-xs" style="color: var(--ink-gray-5)">Percent</p>
					<p class="mt-2 text-2xl font-semibold" style="color: var(--ink-gray-9)">
						{{ coverage.percent == null ? "—" : coverage.percent + "%" }}
					</p>
				</div>
			</div>
			<div class="flex flex-col rounded-lg" style="border: 1px solid var(--outline-gray-1)">
				<button
					v-for="row in coverage.rows"
					:key="row.area"
					type="button"
					class="flex items-center justify-between gap-3 border-t px-4 py-2 text-left text-sm first:border-t-0"
					style="border-color: var(--outline-gray-1); color: var(--ink-gray-8)"
					@click="drill(row.area)"
				>
					<span>{{ row.area_name }}</span>
					<span style="color: var(--ink-gray-5)">
						{{
							row.suppressed
								? "Suppressed"
								: `${row.covered}/${row.total} · ${row.percent}%`
						}}
					</span>
				</button>
				<p
					v-if="!coverage.rows.length"
					class="px-4 py-8 text-sm"
					style="color: var(--ink-gray-5)"
				>
					No coverage rows.
				</p>
			</div>
		</section>

		<section class="flex flex-col gap-3">
			<h3 class="text-lg font-semibold" style="color: var(--ink-gray-9)">Data quality</h3>
			<div class="grid grid-cols-2 gap-3 md:grid-cols-5">
				<div
					v-for="stat in qualityStats"
					:key="stat.label"
					class="rounded-lg p-4"
					style="background: var(--surface-gray-1)"
				>
					<p class="text-xs" style="color: var(--ink-gray-5)">{{ stat.label }}</p>
					<p class="mt-2 text-2xl font-semibold" style="color: var(--ink-gray-9)">
						{{ stat.value }}
					</p>
				</div>
			</div>
		</section>

		<section v-if="props.detailed && canSeeActivity" class="flex flex-col gap-3">
			<h3 class="text-lg font-semibold" style="color: var(--ink-gray-9)">Agent activity</h3>
			<div class="flex flex-col rounded-lg" style="border: 1px solid var(--outline-gray-1)">
				<div
					v-for="row in activityRows"
					:key="row.agent"
					class="flex flex-wrap items-center justify-between gap-3 border-t px-4 py-2 text-sm first:border-t-0"
					style="border-color: var(--outline-gray-1); color: var(--ink-gray-8)"
				>
					<span class="font-medium">{{ row.full_name }}</span>
					<span style="color: var(--ink-gray-5)">
						{{ row.captured_30d }} captured · {{ row.interactions_30d }} interactions
						(30d)
					</span>
				</div>
				<p
					v-if="!activityRows.length"
					class="px-4 py-8 text-sm"
					style="color: var(--ink-gray-5)"
				>
					No activity meets the privacy threshold.
				</p>
			</div>
			<div class="flex flex-col rounded-lg" style="border: 1px solid var(--outline-gray-1)">
				<div
					v-for="row in overdueAgentRows"
					:key="row.agent"
					class="flex items-center justify-between gap-3 border-t px-4 py-2 text-sm first:border-t-0"
					style="border-color: var(--outline-gray-1); color: var(--ink-gray-8)"
				>
					<span>{{ row.full_name || row.agent }}</span>
					<span style="color: var(--ink-gray-5)">{{ row.count }} overdue</span>
				</div>
				<p
					v-if="!overdueAgentRows.length"
					class="px-4 py-8 text-sm"
					style="color: var(--ink-gray-5)"
				>
					No overdue follow-ups by agent meet the privacy threshold.
				</p>
			</div>
		</section>
	</div>
</template>

<script setup lang="ts">
import { call } from "frappe-ui";
import { computed, onMounted, ref, watch } from "vue";

import AreaPicker from "./AreaPicker.vue";

const props = defineProps<{ detailed?: boolean }>();
const appBoot = (window as any).boot || {};
const canSeeActivity = Boolean(appBoot.can_manage_agents);

const inputClass =
	"w-full rounded-md px-3 py-2 text-sm outline-none border border-[var(--outline-gray-2)] bg-[var(--surface-base)] text-[var(--ink-gray-8)]";
const area = ref("");
const areaLevel = ref("sub_county");
const breakdownField = ref("support_level");
const breakdownLabels: Record<string, string> = {
	support_level: "Support mix",
	sex: "Sex",
	age_bracket: "Age bracket",
	occupation: "Occupation",
	education_level: "Education",
	registered_voter: "Registered-voter status",
};
const loading = ref(false);
const error = ref("");
const summary = ref<any>({
	total_active: 0,
	verified: 0,
	pending_review: 0,
	duplicates: 0,
});
const trendRows = ref<any[]>([]);
const breakdownRows = ref<any[]>([]);
const verifiedRows = ref<any[]>([]);
const voterShareRows = ref<any[]>([]);
const overdueRows = ref<any[]>([]);
const overdueAgentRows = ref<any[]>([]);
const coverage = ref<any>({ rows: [] });
const quality = ref<any>({});
const activityRows = ref<any[]>([]);

const summaryStats = computed(() => [
	{ label: "Active supporters", value: summary.value.total_active ?? 0 },
	{ label: "Verified", value: summary.value.verified ?? 0 },
	{ label: "Pending review", value: summary.value.pending_review ?? 0 },
	{ label: "Duplicates", value: summary.value.duplicates ?? 0 },
]);
const qualityStats = computed(() => [
	{ label: "Missing phone", value: quality.value.missing_phone ?? 0 },
	{ label: "Missing polling station", value: quality.value.missing_polling_station ?? 0 },
	{ label: "Open duplicates", value: quality.value.open_duplicates ?? 0 },
	{ label: "Paper entries", value: quality.value.paper_entries ?? 0 },
	{
		label: "Oldest unsynced",
		value: quality.value.oldest_unsynced
			? String(quality.value.oldest_unsynced).slice(0, 10)
			: "None",
	},
]);
const maxBreakdown = computed(() =>
	Math.max(1, ...breakdownRows.value.map((row) => Number(row.count) || 0))
);

async function load() {
	loading.value = true;
	error.value = "";
	try {
		const params = { area: area.value || undefined };
		const groupedParams = { ...params, area_level: areaLevel.value };
		const [
			summaryResult,
			trendResult,
			breakdownResult,
			coverageResult,
			qualityResult,
			verifiedResult,
			voterShareResult,
			overdueResult,
		] = await Promise.all([
			call("supporter_registry.api.v1.dashboards.summary", params),
			call("supporter_registry.api.v1.dashboards.trend", {
				weeks: 12,
				...params,
			}),
			call("supporter_registry.api.v1.dashboards.breakdown", {
				field: breakdownField.value,
				...groupedParams,
			}),
			call("supporter_registry.api.v1.dashboards.coverage", groupedParams),
			call("supporter_registry.api.v1.dashboards.quality", params),
			call("supporter_registry.api.v1.dashboards.verified_share", {
				group_by: "area",
				...groupedParams,
			}),
			call("supporter_registry.api.v1.dashboards.registered_voter_share", {
				group_by: "area",
				...groupedParams,
			}),
			call("supporter_registry.api.v1.dashboards.overdue_followups", {
				group_by: "area",
				...groupedParams,
			}),
		]);
		summary.value = summaryResult || summary.value;
		trendRows.value = trendResult?.rows || [];
		breakdownRows.value = breakdownResult?.rows || [];
		verifiedRows.value = verifiedResult?.rows || [];
		voterShareRows.value = voterShareResult?.rows || [];
		overdueRows.value = overdueResult?.rows || [];
		coverage.value = coverageResult || { rows: [] };
		quality.value = qualityResult || {};
		if (props.detailed && canSeeActivity) {
			const [activityResult, overdueAgentResult]: any = await Promise.all([
				call("supporter_registry.api.v1.dashboards.activity", params),
				call("supporter_registry.api.v1.dashboards.overdue_followups", {
					group_by: "agent",
					...params,
				}),
			]);
			activityRows.value = activityResult?.rows || [];
			overdueAgentRows.value = overdueAgentResult?.rows || [];
		}
	} catch (e: any) {
		error.value = e?.message || "Could not load metrics.";
	} finally {
		loading.value = false;
	}
}

function drill(areaName: string) {
	area.value = areaName;
}

function rowKey(row: any) {
	return `${row.area || ""}:${row.label || ""}`;
}

function barWidth(count: number) {
	return `${Math.round((Number(count) / maxBreakdown.value) * 100)}%`;
}

watch(area, load);
watch(areaLevel, load);
watch(breakdownField, load);
onMounted(load);
</script>
