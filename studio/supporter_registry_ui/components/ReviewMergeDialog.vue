<template>
	<div
		v-if="open"
		class="fixed inset-0 z-50 flex items-center justify-center p-4"
		style="background: rgba(0, 0, 0, 0.45)"
		@click.self="$emit('close')"
	>
		<div
			role="dialog"
			aria-modal="true"
			class="flex max-h-[90vh] w-full max-w-2xl flex-col overflow-hidden rounded-xl"
			style="background: var(--surface-base); color: var(--ink-gray-8)"
		>
			<div
				class="flex items-start justify-between gap-3 border-b px-5 py-4"
				style="border-color: var(--outline-gray-1)"
			>
				<div>
					<h2 class="text-lg font-semibold" style="color: var(--ink-gray-9)">
						Merge duplicate
					</h2>
					<p class="mt-1 text-sm" style="color: var(--ink-gray-5)">
						{{ source?.full_name || "Supporter" }} · {{ source?.phone || "No phone" }}
					</p>
				</div>
				<button
					type="button"
					class="rounded-md px-2 py-1 text-sm"
					style="color: var(--ink-gray-6)"
					@click="$emit('close')"
				>
					Close
				</button>
			</div>

			<div class="flex flex-col gap-3 overflow-y-auto px-5 py-4">
				<label class="flex flex-col gap-1 text-sm" style="color: var(--ink-gray-7)">
					Find the master record
					<input
						v-model="search"
						:class="inputClass"
						placeholder="Name or phone"
						autofocus
					/>
				</label>

				<p
					v-if="error"
					class="rounded-md px-3 py-2 text-sm"
					style="background: var(--surface-red-2); color: var(--ink-red-8)"
				>
					{{ error }}
				</p>

				<div
					class="flex flex-col overflow-hidden rounded-lg"
					style="border: 1px solid var(--outline-gray-1)"
				>
					<button
						v-for="row in targets"
						:key="row.name"
						type="button"
						class="border-t px-4 py-3 text-left text-sm first:border-t-0"
						:style="{
							background:
								selected?.name === row.name
									? 'var(--surface-gray-2)'
									: 'transparent',
							borderColor: 'var(--outline-gray-1)',
							color: 'var(--ink-gray-8)',
						}"
						@click="selectTarget(row)"
					>
						<span class="flex flex-wrap items-center justify-between gap-2">
							<span class="font-medium">{{ row.full_name }}</span>
							<span class="text-xs" style="color: var(--ink-gray-5)">{{
								row.status
							}}</span>
						</span>
						<span class="mt-1 block text-xs" style="color: var(--ink-gray-5)">
							{{ row.phone }} · {{ row.village }}
						</span>
					</button>
					<p
						v-if="loading"
						class="px-4 py-8 text-center text-sm"
						style="color: var(--ink-gray-5)"
					>
						Searching...
					</p>
					<p
						v-else-if="!targets.length"
						class="px-4 py-8 text-center text-sm"
						style="color: var(--ink-gray-5)"
					>
						No active records match.
					</p>
				</div>

				<div
					v-if="selected"
					class="rounded-lg p-3 text-sm"
					style="background: var(--surface-gray-1)"
				>
					<p class="font-medium" style="color: var(--ink-gray-9)">
						Merge into {{ selected.full_name }}
					</p>
					<p class="mt-1" style="color: var(--ink-gray-5)">
						Interactions move to the master. This record stays hidden as Duplicate.
					</p>
				</div>
			</div>

			<div
				class="flex items-center justify-end gap-2 border-t px-5 py-4"
				style="border-color: var(--outline-gray-1)"
			>
				<button
					type="button"
					class="rounded-md px-4 py-2 text-sm"
					style="border: 1px solid var(--outline-gray-2); color: var(--ink-gray-8)"
					:disabled="saving"
					@click="$emit('close')"
				>
					Cancel
				</button>
				<button
					type="button"
					class="rounded-md px-4 py-2 text-sm font-medium"
					style="background: var(--ink-gray-9); color: var(--surface-base)"
					:disabled="!selected || saving"
					@click="confirmMerge"
				>
					{{ saving ? "Merging..." : "Merge record" }}
				</button>
			</div>
		</div>
	</div>
</template>

<script setup lang="ts">
import { call } from "frappe-ui";
import { ref, watch } from "vue";

const props = defineProps<{ open?: boolean; source?: any }>();
const emit = defineEmits<{ close: []; merged: [] }>();

const inputClass =
	"w-full rounded-md px-3 py-2 text-sm outline-none border border-[var(--outline-gray-2)] bg-[var(--surface-base)] text-[var(--ink-gray-8)]";
const search = ref("");
const targets = ref<any[]>([]);
const selected = ref<any>(null);
const loading = ref(false);
const saving = ref(false);
const error = ref("");
const sourceStatus = ref(props.source?.status || "");

let timer: ReturnType<typeof setTimeout> | null = null;

watch(
	() => props.open,
	(open) => {
		if (!open) return;
		search.value = "";
		targets.value = [];
		selected.value = null;
		error.value = "";
		sourceStatus.value = props.source?.status || "";
		loadTargets();
	}
);

watch(
	() => props.source?.status,
	(status) => {
		if (status) sourceStatus.value = status;
	}
);

watch(search, () => {
	if (timer) clearTimeout(timer);
	timer = setTimeout(loadTargets, 250);
});

async function loadTargets() {
	if (!props.open) return;
	loading.value = true;
	error.value = "";
	try {
		const result: any = await call("supporter_registry.api.v1.supporters.list", {
			search: search.value.trim() || undefined,
			page_size: 20,
		});
		targets.value = (result?.rows || []).filter(
			(row: any) =>
				row.name !== props.source?.name &&
				["Pending Review", "Verified"].includes(row.status)
		);
	} catch (e: any) {
		error.value = e?.message || "Could not search supporters.";
		targets.value = [];
	} finally {
		loading.value = false;
	}
}

function selectTarget(row: any) {
	selected.value = row;
}

async function confirmMerge() {
	if (!selected.value || !props.source?.name) return;
	saving.value = true;
	error.value = "";
	try {
		if (sourceStatus.value !== "Duplicate") {
			await call("supporter_registry.api.v1.supporters.mark_duplicate", {
				name: props.source.name,
				duplicate_of: selected.value.name,
			});
			sourceStatus.value = "Duplicate";
		}
		await call("supporter_registry.api.v1.supporters.merge", {
			name: props.source.name,
			into: selected.value.name,
		});
		emit("merged");
		emit("close");
	} catch (e: any) {
		error.value = e?.message || "Could not merge these records.";
	} finally {
		saving.value = false;
	}
}
</script>
