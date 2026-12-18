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
			class="flex w-full max-w-lg flex-col overflow-hidden rounded-xl"
			style="background: var(--surface-base); color: var(--ink-gray-8)"
		>
			<div
				class="flex items-start justify-between gap-3 border-b px-5 py-4"
				style="border-color: var(--outline-gray-1)"
			>
				<div>
					<h2 class="text-lg font-semibold" style="color: var(--ink-gray-9)">
						Anonymise supporter
					</h2>
					<p class="mt-1 text-sm" style="color: var(--ink-gray-5)">
						{{ source?.full_name || "Supporter" }} · {{ source?.phone || "No phone" }}
					</p>
				</div>
				<button
					type="button"
					class="text-sm"
					style="color: var(--ink-gray-6)"
					@click="$emit('close')"
				>
					Close
				</button>
			</div>

			<div class="flex flex-col gap-4 px-5 py-4">
				<p
					class="rounded-md px-3 py-2 text-sm"
					style="background: var(--surface-red-2); color: var(--ink-red-8)"
				>
					This permanently clears identity, contact, notes, GPS, device, and interaction
					notes. Area and aggregate demographics remain. This cannot be undone.
				</p>
				<label class="flex flex-col gap-1 text-sm" style="color: var(--ink-gray-7)">
					Erasure verification note
					<textarea
						v-model="note"
						:class="inputClass"
						rows="3"
						placeholder="Record how the erasure request was verified"
					></textarea>
				</label>
				<p v-if="error" class="text-sm" style="color: var(--ink-red-7)">{{ error }}</p>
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
					style="background: var(--ink-red-7); color: var(--surface-base)"
					:disabled="saving"
					@click="submit"
				>
					{{ saving ? "Anonymising..." : "Anonymise permanently" }}
				</button>
			</div>
		</div>
	</div>
</template>

<script setup lang="ts">
import { call } from "frappe-ui";
import { ref, watch } from "vue";

const props = defineProps<{ open?: boolean; source?: any }>();
const emit = defineEmits<{ close: []; anonymised: [] }>();

const inputClass =
	"w-full rounded-md px-3 py-2 text-sm outline-none border border-[var(--outline-gray-2)] bg-[var(--surface-base)] text-[var(--ink-gray-8)]";
const note = ref("");
const saving = ref(false);
const error = ref("");

watch(
	() => props.open,
	(open) => {
		if (!open) return;
		note.value = "";
		error.value = "";
	}
);

async function submit() {
	if (!note.value.trim()) {
		error.value = "Record the erasure verification note.";
		return;
	}
	if (!props.source?.name) return;
	saving.value = true;
	error.value = "";
	try {
		await call("supporter_registry.api.v1.admin.anonymize_supporter", {
			name: props.source.name,
			note: note.value.trim(),
		});
		emit("anonymised");
		emit("close");
	} catch (e: any) {
		error.value = e?.message || "Could not anonymise this record.";
	} finally {
		saving.value = false;
	}
}
</script>
