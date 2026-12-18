<template>
	<div class="flex flex-col gap-5">
		<div class="flex flex-col gap-1">
			<h2 class="text-xl font-semibold" style="color: var(--ink-gray-9)">
				Coordinator review
			</h2>
			<p class="text-sm" style="color: var(--ink-gray-5)">
				Verify records, resolve duplicates, and check paper entries in your area.
			</p>
		</div>

		<div class="grid grid-cols-2 gap-3 md:grid-cols-4">
			<button
				v-for="category in categories"
				:key="category.key"
				type="button"
				class="rounded-lg p-4 text-left"
				:style="{
					background:
						active === category.key
							? 'var(--surface-gray-3)'
							: 'var(--surface-gray-1)',
					border:
						'1px solid ' +
						(active === category.key ? 'var(--outline-gray-3)' : 'transparent'),
				}"
				@click="switchCategory(category.key)"
			>
				<p class="text-xs" style="color: var(--ink-gray-5)">{{ category.label }}</p>
				<p class="mt-2 text-2xl font-semibold" style="color: var(--ink-gray-9)">
					{{ counts[category.key] || 0 }}
				</p>
			</button>
		</div>

		<div class="grid gap-3 md:grid-cols-[minmax(0,1fr)_minmax(0,16rem)_12rem] md:items-end">
			<label class="flex flex-col gap-1 text-sm" style="color: var(--ink-gray-7)">
				Search
				<input v-model="search" :class="inputClass" placeholder="Name or phone" />
			</label>
			<div class="flex flex-col gap-1 text-sm" style="color: var(--ink-gray-7)">
				Area
				<AreaPicker
					v-model="area"
					:levels="[1, 2, 3, 4, 5]"
					placeholder="All areas"
					search-placeholder="Search areas"
				/>
			</div>
			<div class="flex flex-col gap-1 text-sm" style="color: var(--ink-gray-7)">
				Category
				<select v-model="active" :class="inputClass" @change="switchCategory(active)">
					<option
						v-for="category in categories"
						:key="category.key"
						:value="category.key"
					>
						{{ category.label }}
					</option>
				</select>
			</div>
		</div>

		<p
			v-if="error"
			class="rounded-md px-3 py-2 text-sm"
			style="background: var(--surface-red-2); color: var(--ink-red-8)"
		>
			{{ error }}
		</p>

		<div class="overflow-hidden rounded-lg" style="border: 1px solid var(--outline-gray-1)">
			<div
				class="hidden grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)_minmax(0,1fr)_7rem_7rem] gap-3 px-4 py-2 text-xs font-medium md:grid"
				style="background: var(--surface-gray-1); color: var(--ink-gray-5)"
			>
				<span>Name</span>
				<span>Phone</span>
				<span>Village</span>
				<span>Duplicate score</span>
				<span>Actions</span>
			</div>
			<div
				v-for="row in rows"
				:key="row.name"
				class="grid gap-2 border-t px-4 py-3 text-sm md:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)_minmax(0,1fr)_7rem_7rem] md:items-center md:gap-3"
				style="border-color: var(--outline-gray-1); color: var(--ink-gray-8)"
			>
				<button type="button" class="text-left" @click="open(row)">
					<span class="block font-medium">{{ row.full_name }}</span>
					<span class="text-xs" style="color: var(--ink-gray-5)">
						{{ row.status }} · {{ row.capture_mode || "Online" }}
					</span>
				</button>
				<span>{{ row.phone }}</span>
				<span>{{ row.village }}</span>
				<span class="text-xs" style="color: var(--ink-gray-5)">
					{{ score(row.duplicate_score) }}
				</span>
				<div class="flex flex-wrap gap-2">
					<button
						v-if="row.status === 'Pending Review'"
						type="button"
						class="rounded-md px-2 py-1 text-xs font-medium"
						style="background: var(--surface-green-2); color: var(--ink-green-8)"
						@click="verify(row)"
					>
						Verify
					</button>
					<button
						v-if="['Pending Review', 'Duplicate'].includes(row.status)"
						type="button"
						class="rounded-md px-2 py-1 text-xs"
						style="border: 1px solid var(--outline-gray-2); color: var(--ink-gray-8)"
						@click="openMerge(row)"
					>
						{{ row.status === "Duplicate" ? "Merge" : "Duplicate" }}
					</button>
					<button
						v-if="row.status !== 'Withdrawn'"
						type="button"
						class="rounded-md px-2 py-1 text-xs"
						style="color: var(--ink-red-7)"
						@click="openWithdraw(row)"
					>
						Withdraw
					</button>
				</div>
			</div>
			<p
				v-if="loading"
				class="px-4 py-10 text-center text-sm"
				style="color: var(--ink-gray-5)"
			>
				Loading review queue...
			</p>
			<p
				v-else-if="!rows.length"
				class="px-4 py-10 text-center text-sm"
				style="color: var(--ink-gray-5)"
			>
				Nothing in this queue.
			</p>
		</div>

		<div class="flex items-center justify-between text-sm" style="color: var(--ink-gray-5)">
			<span>Page {{ page }}</span>
			<div class="flex gap-2">
				<button
					type="button"
					class="rounded-md px-3 py-1.5"
					style="border: 1px solid var(--outline-gray-2)"
					:disabled="page === 1 || loading"
					@click="changePage(-1)"
				>
					Previous
				</button>
				<button
					type="button"
					class="rounded-md px-3 py-1.5"
					style="border: 1px solid var(--outline-gray-2)"
					:disabled="rows.length < pageSize || loading"
					@click="changePage(1)"
				>
					Next
				</button>
			</div>
		</div>

		<ReviewMergeDialog
			:open="mergeOpen"
			:source="mergeSource"
			@close="closeMerge"
			@merged="onMerged"
		/>
		<WithdrawDialog
			:open="withdrawOpen"
			:source="withdrawSource"
			:allow-admin="Boolean(appBoot.can_anonymize)"
			@close="closeWithdraw"
			@withdrawn="onWithdrawn"
		/>
	</div>
</template>

<script setup lang="ts">
import { call } from "frappe-ui";
import { onMounted, ref, watch } from "vue";
import { useRouter } from "vue-router";

import AreaPicker from "./AreaPicker.vue";
import ReviewMergeDialog from "./ReviewMergeDialog.vue";
import WithdrawDialog from "./WithdrawDialog.vue";

const router = useRouter();
const appBoot = (window as any).boot || {};
const inputClass =
	"w-full rounded-md px-3 py-2 text-sm outline-none border border-[var(--outline-gray-2)] bg-[var(--surface-base)] text-[var(--ink-gray-8)]";
const categories = [
	{ key: "unverified", label: "Unverified" },
	{ key: "possible_duplicates", label: "Possible duplicates" },
	{ key: "duplicates", label: "Duplicates" },
	{ key: "paper", label: "Paper entries" },
];
const active = ref("unverified");
const area = ref("");
const search = ref("");
const rows = ref<any[]>([]);
const counts = ref<Record<string, number>>({});
const page = ref(1);
const pageSize = 20;
const loading = ref(false);
const error = ref("");
const mergeOpen = ref(false);
const mergeSource = ref<any>(null);
const withdrawOpen = ref(false);
const withdrawSource = ref<any>(null);

let timer: ReturnType<typeof setTimeout> | null = null;

async function load() {
	loading.value = true;
	error.value = "";
	try {
		const result: any = await call("supporter_registry.api.v1.review.queue", {
			category: active.value,
			area: area.value || undefined,
			search: search.value || undefined,
			page: page.value,
			page_size: pageSize,
		});
		rows.value = result?.rows || [];
		counts.value = result?.counts || {};
	} catch (e: any) {
		error.value = e?.message || "Could not load the review queue.";
		rows.value = [];
	} finally {
		loading.value = false;
	}
}

function switchCategory(category: string) {
	active.value = category;
	page.value = 1;
	load();
}

function changePage(delta: number) {
	page.value = Math.max(1, page.value + delta);
	load();
}

function open(row: any) {
	router.push({ name: "Supporter", params: { name: row.name } });
}

function score(value: number | null) {
	return value ? Number(value).toFixed(2) : "—";
}

async function verify(row: any) {
	try {
		await call("supporter_registry.api.v1.supporters.verify", { name: row.name });
		await load();
	} catch (e: any) {
		error.value = e?.message || "Could not verify this record.";
	}
}

function openMerge(row: any) {
	mergeSource.value = row;
	mergeOpen.value = true;
}

function closeMerge() {
	mergeOpen.value = false;
	mergeSource.value = null;
}

function onMerged() {
	closeMerge();
	load();
}

function openWithdraw(row: any) {
	withdrawSource.value = row;
	withdrawOpen.value = true;
}

function closeWithdraw() {
	withdrawOpen.value = false;
	withdrawSource.value = null;
}

function onWithdrawn() {
	closeWithdraw();
	load();
}

watch(area, () => {
	page.value = 1;
	load();
});
watch(search, () => {
	if (timer) clearTimeout(timer);
	timer = setTimeout(() => {
		page.value = 1;
		load();
	}, 250);
});
onMounted(load);
</script>
