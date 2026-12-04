<template>
	<div class="flex flex-col gap-6">
		<div class="flex flex-col gap-1">
			<h2 class="text-xl font-semibold" style="color: var(--ink-gray-9)">
				Welcome, {{ appBoot.user?.full_name || "Agent" }}
			</h2>
			<p class="text-sm" style="color: var(--ink-gray-5)">
				Your assigned villages and field activity.
			</p>
		</div>

		<p v-if="loading" class="text-sm" style="color: var(--ink-gray-5)">
			Loading field summary...
		</p>
		<div class="grid grid-cols-2 gap-3 md:grid-cols-5">
			<div
				v-for="stat in stats"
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

		<div class="flex flex-wrap gap-2">
			<button
				class="rounded-md px-4 py-2 text-sm font-medium"
				style="background: var(--ink-gray-9); color: var(--surface-base)"
				@click="router.push({ name: 'New Supporter' })"
			>
				New supporter
			</button>
			<button
				class="rounded-md px-4 py-2 text-sm"
				style="border: 1px solid var(--outline-gray-2); color: var(--ink-gray-8)"
				@click="router.push({ name: 'My Supporters' })"
			>
				My supporters
			</button>
			<button
				class="rounded-md px-4 py-2 text-sm"
				style="border: 1px solid var(--outline-gray-2); color: var(--ink-gray-8)"
				@click="router.push({ name: 'Follow Ups' })"
			>
				Follow-ups
			</button>
		</div>

		<section class="flex flex-col gap-2">
			<h3 class="text-lg font-semibold" style="color: var(--ink-gray-9)">Assigned areas</h3>
			<div v-if="assignments.length" class="flex flex-wrap gap-2">
				<span
					v-for="assignment in assignments"
					:key="assignment.name"
					class="rounded-full px-3 py-1 text-sm"
					style="background: var(--surface-gray-2); color: var(--ink-gray-7)"
				>
					{{ assignment.area_name || assignment.admin_area }}
				</span>
			</div>
			<p v-else class="text-sm" style="color: var(--ink-gray-5)">No areas assigned yet.</p>
		</section>

		<section class="flex flex-col gap-2">
			<h3 class="text-lg font-semibold" style="color: var(--ink-gray-9)">
				Recent supporters
			</h3>
			<button
				v-for="row in recent"
				:key="row.name"
				type="button"
				class="flex items-center justify-between gap-3 border-t py-3 text-left text-sm"
				style="border-color: var(--outline-gray-1); color: var(--ink-gray-8)"
				@click="router.push({ name: 'Supporter', params: { name: row.name } })"
			>
				<span>
					<span class="font-medium">{{ row.full_name }}</span>
					<span class="ml-2" style="color: var(--ink-gray-5)">{{ row.phone }}</span>
				</span>
				<span
					class="rounded-full px-2 py-0.5 text-xs"
					style="background: var(--surface-gray-2); color: var(--ink-gray-7)"
					>{{ row.status }}</span
				>
			</button>
			<p v-if="!recent.length" class="text-sm" style="color: var(--ink-gray-5)">
				No recent supporters.
			</p>
		</section>

		<p
			v-if="error"
			class="rounded-md px-3 py-2 text-sm"
			style="background: var(--surface-red-2); color: var(--ink-red-8)"
		>
			{{ error }}
		</p>
	</div>
</template>

<script setup lang="ts">
import { call } from "frappe-ui";
import { computed, onMounted, ref } from "vue";
import { useRouter } from "vue-router";

const appBoot = (window as any).boot || {};
const router = useRouter();
const loading = ref(true);
const error = ref("");
const total = ref(0);
const pending = ref(0);
const verified = ref(0);
const followupsDue = ref(0);
const paper = ref(0);
const assignments = ref<any[]>([]);
const recent = ref<any[]>([]);

const stats = computed(() => [
	{ label: "Supporters", value: total.value },
	{ label: "Pending review", value: pending.value },
	{ label: "Verified", value: verified.value },
	{ label: "Follow-ups due", value: followupsDue.value },
	{ label: "Paper entries", value: paper.value },
]);

onMounted(async () => {
	try {
		const result: any = await call("supporter_registry.api.v1.field.home");
		total.value = result?.total || 0;
		pending.value = result?.pending_review || 0;
		verified.value = result?.verified || 0;
		followupsDue.value = result?.followups_due || 0;
		paper.value = result?.paper_entries || 0;
		assignments.value = result?.assignments || [];
		recent.value = result?.recent_supporters || [];
	} catch (e: any) {
		error.value = e?.message || "Could not load your field summary.";
	} finally {
		loading.value = false;
	}
});
</script>
