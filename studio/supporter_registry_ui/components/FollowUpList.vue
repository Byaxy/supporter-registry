<template>
	<div class="flex flex-col gap-4">
		<div>
			<h2 class="text-xl font-semibold" style="color: var(--ink-gray-9)">Follow-ups due</h2>
			<p class="text-sm" style="color: var(--ink-gray-5)">
				Open interactions with a due or overdue follow-up.
			</p>
		</div>
		<p
			v-if="error"
			class="rounded-md px-3 py-2 text-sm"
			style="background: var(--surface-red-2); color: var(--ink-red-8)"
		>
			{{ error }}
		</p>
		<div class="flex flex-col rounded-lg" style="border: 1px solid var(--outline-gray-1)">
			<button
				v-for="row in rows"
				:key="row.name"
				type="button"
				class="flex flex-col gap-1 border-t px-4 py-3 text-left text-sm"
				style="border-color: var(--outline-gray-1); color: var(--ink-gray-8)"
				@click="router.push({ name: 'Supporter', params: { name: row.supporter } })"
			>
				<span class="flex items-center justify-between gap-3">
					<span class="font-medium">{{ row.interaction_type }} · {{ row.channel }}</span>
					<span
						class="rounded-full px-2 py-0.5 text-xs"
						:style="{
							background: row.overdue
								? 'var(--surface-red-2)'
								: 'var(--surface-gray-2)',
							color: row.overdue ? 'var(--ink-red-8)' : 'var(--ink-gray-7)',
						}"
					>
						{{ row.overdue ? "Overdue" : "Due" }}
					</span>
				</span>
				<span style="color: var(--ink-gray-5)"
					>{{ row.full_name || row.supporter }} · {{ row.village || "No village" }} · due
					{{ formatDate(row.follow_up_due) }}</span
				>
			</button>
			<p
				v-if="!loading && !rows.length"
				class="px-4 py-10 text-center text-sm"
				style="color: var(--ink-gray-5)"
			>
				No follow-ups due.
			</p>
			<p
				v-if="loading"
				class="px-4 py-10 text-center text-sm"
				style="color: var(--ink-gray-5)"
			>
				Loading follow-ups...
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
	</div>
</template>

<script setup lang="ts">
import { call } from "frappe-ui";
import { onMounted, ref } from "vue";
import { useRouter } from "vue-router";

const router = useRouter();
const rows = ref<any[]>([]);
const page = ref(1);
const pageSize = 20;
const loading = ref(false);
const error = ref("");

function formatDate(value: string) {
	return value ? String(value).replace("T", " ").slice(0, 16) : "";
}

function load() {
	loading.value = true;
	error.value = "";
	call("supporter_registry.api.v1.followups.list", { page: page.value, page_size: pageSize })
		.then((result: any) => {
			rows.value = result?.rows || [];
		})
		.catch((e: any) => {
			error.value = e?.message || "Could not load follow-ups.";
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

onMounted(load);
</script>
