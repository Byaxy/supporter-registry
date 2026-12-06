<template>
	<div class="flex flex-col gap-4">
		<div class="flex flex-col gap-3 md:flex-row md:items-end">
			<label class="flex flex-1 flex-col gap-1 text-sm" style="color: var(--ink-gray-7)">
				Search
				<input v-model="search" :class="inputClass" placeholder="Name or phone" />
			</label>
			<div class="flex flex-col gap-1 text-sm md:w-64" style="color: var(--ink-gray-7)">
				Area
				<AreaPicker
					v-model="area"
					:levels="[1, 2, 3, 4, 5]"
					placeholder="All areas"
					search-placeholder="Search areas"
				/>
			</div>
			<label class="flex flex-col gap-1 text-sm md:w-48" style="color: var(--ink-gray-7)">
				Status
				<select v-model="status" :class="inputClass">
					<option value="">All</option>
					<option>Pending Review</option>
					<option>Verified</option>
					<option>Duplicate</option>
					<option v-if="canAnonymize">Withdrawn</option>
				</select>
			</label>
			<button
				v-if="canCreate"
				class="rounded-md px-4 py-2 text-sm font-medium"
				style="background: var(--ink-gray-9); color: var(--surface-base)"
				@click="router.push({ name: 'New Supporter' })"
			>
				New supporter
			</button>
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
				class="hidden grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)_minmax(0,1fr)_8rem] gap-3 px-4 py-2 text-xs font-medium md:grid"
				style="background: var(--surface-gray-1); color: var(--ink-gray-5)"
			>
				<span>Name</span>
				<span>Phone</span>
				<span>Village</span>
				<span>Status</span>
			</div>
			<button
				v-for="row in rows"
				:key="row.name"
				type="button"
				class="grid w-full grid-cols-1 gap-1 border-t px-4 py-3 text-left text-sm md:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)_minmax(0,1fr)_8rem] md:gap-3"
				style="border-color: var(--outline-gray-1); color: var(--ink-gray-8)"
				@click="open(row)"
			>
				<span class="font-medium">{{ row.full_name }}</span>
				<span>{{ row.phone }}</span>
				<span>{{ row.village }}</span>
				<span
					class="justify-self-start rounded-full px-2 py-0.5 text-xs"
					style="background: var(--surface-gray-2); color: var(--ink-gray-7)"
				>
					{{ row.status }}
				</span>
			</button>
			<div
				v-if="!loading && !rows.length"
				class="px-4 py-10 text-center text-sm"
				style="color: var(--ink-gray-5)"
			>
				No supporters found.
			</div>
			<div
				v-if="loading"
				class="px-4 py-10 text-center text-sm"
				style="color: var(--ink-gray-5)"
			>
				Loading supporters...
			</div>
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
	</div>
</template>

<script setup lang="ts">
import { call } from "frappe-ui";
import { onMounted, ref, watch } from "vue";
import { useRouter } from "vue-router";

import AreaPicker from "./AreaPicker.vue";

const router = useRouter();
const appBoot = (window as any).boot || {};
const canCreate = Boolean(appBoot.can_create_supporter);
const canAnonymize = Boolean(appBoot.can_anonymize);
const search = ref("");
const area = ref("");
const status = ref("");
const rows = ref<any[]>([]);
const page = ref(1);
const pageSize = 20;
const loading = ref(false);
const error = ref("");
const inputClass =
	"w-full rounded-md px-3 py-2 text-sm outline-none border border-[var(--outline-gray-2)] bg-[var(--surface-base)] text-[var(--ink-gray-8)]";

let timer: ReturnType<typeof setTimeout> | null = null;

function load() {
	loading.value = true;
	error.value = "";
	call("supporter_registry.api.v1.supporters.list", {
		page: page.value,
		page_size: pageSize,
		status: status.value || undefined,
		area: area.value || undefined,
		search: search.value || undefined,
	})
		.then((result: any) => {
			rows.value = result?.rows || [];
		})
		.catch((e: any) => {
			error.value = e?.message || "Could not load supporters.";
			rows.value = [];
		})
		.finally(() => {
			loading.value = false;
		});
}

function changePage(delta: number) {
	page.value = Math.max(1, page.value + delta);
	load();
}

function open(row: any) {
	router.push({ name: "Supporter", params: { name: row.name } });
}

watch(search, () => {
	if (timer) clearTimeout(timer);
	timer = setTimeout(() => {
		page.value = 1;
		load();
	}, 250);
});
watch(status, () => {
	page.value = 1;
	load();
});
watch(area, () => {
	page.value = 1;
	load();
});
onMounted(load);
</script>
