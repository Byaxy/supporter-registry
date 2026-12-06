<template>
	<div class="flex flex-col gap-2">
		<input
			v-model="query"
			type="search"
			:placeholder="props.searchPlaceholder"
			class="w-full rounded-md px-3 py-2 text-sm"
			style="
				border: 1px solid var(--outline-gray-2);
				background: var(--surface-base);
				color: var(--ink-gray-8);
			"
		/>
		<select
			:value="modelValue"
			class="w-full rounded-md px-3 py-2 text-sm"
			style="
				border: 1px solid var(--outline-gray-2);
				background: var(--surface-base);
				color: var(--ink-gray-8);
			"
			@change="$emit('update:modelValue', $event.target.value)"
		>
			<option value="">{{ props.placeholder }}</option>
			<option v-for="area in filtered" :key="area.name" :value="area.name">
				{{ path(area) }}
			</option>
		</select>
		<p v-if="loading" class="text-xs" style="color: var(--ink-gray-5)">Loading areas...</p>
		<p v-else-if="error" class="text-xs" style="color: var(--ink-red-6)">{{ error }}</p>
		<p v-else-if="!options.length" class="text-xs" style="color: var(--ink-gray-5)">
			No areas are assigned to this account.
		</p>
	</div>
</template>

<script setup lang="ts">
import { call } from "frappe-ui";
import { computed, onMounted, ref } from "vue";

const props = withDefaults(
	defineProps<{
		modelValue?: string;
		levels?: number[];
		placeholder?: string;
		searchPlaceholder?: string;
	}>(),
	{
		levels: () => [5],
		placeholder: "Select village",
		searchPlaceholder: "Search assigned villages",
	}
);
defineEmits<{ "update:modelValue": [value: string] }>();

const areas = ref<any[]>([]);
const query = ref("");
const loading = ref(true);
const error = ref("");

const byName = computed(() => Object.fromEntries(areas.value.map((area) => [area.name, area])));
const options = computed(() =>
	areas.value.filter((area) => area.selectable && props.levels.includes(area.level))
);
const filtered = computed(() => {
	const term = query.value.trim().toLowerCase();
	if (!term) return options.value;
	return options.value.filter((area) => path(area).toLowerCase().includes(term));
});

function path(area: any) {
	const parts: string[] = [];
	const seen = new Set<string>();
	let node: any = area;
	while (node && !seen.has(node.name)) {
		seen.add(node.name);
		parts.push(node.area_name || node.name);
		node = node.parent_admin_area ? byName.value[node.parent_admin_area] : null;
	}
	return parts.reverse().join(" › ");
}

onMounted(async () => {
	try {
		const result: any = await call("supporter_registry.api.v1.areas.tree");
		areas.value = result?.areas || [];
	} catch (e: any) {
		error.value = e?.message || "Could not load areas.";
	} finally {
		loading.value = false;
	}
});
</script>
