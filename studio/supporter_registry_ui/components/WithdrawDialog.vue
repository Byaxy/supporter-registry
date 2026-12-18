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
						Withdraw consent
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
					style="background: var(--surface-orange-2); color: var(--ink-orange-8)"
				>
					Withdrawal hides this record from normal views. The audit trail remains.
				</p>
				<label class="flex flex-col gap-1 text-sm" style="color: var(--ink-gray-7)">
					Method
					<select v-model="method" :class="inputClass">
						<option>Verbal</option>
						<option>Written</option>
						<option>Digital</option>
						<option v-if="allowAdmin">Admin</option>
					</select>
				</label>
				<label class="flex flex-col gap-1 text-sm" style="color: var(--ink-gray-7)">
					Reason
					<textarea
						v-model="note"
						:class="inputClass"
						rows="3"
						placeholder="Record the request and any verification"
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
					{{ saving ? "Withdrawing..." : "Withdraw consent" }}
				</button>
			</div>
		</div>
	</div>
</template>

<script setup lang="ts">
import { call } from "frappe-ui";
import { ref, watch } from "vue";

const props = defineProps<{ open?: boolean; source?: any; allowAdmin?: boolean }>();
const emit = defineEmits<{ close: []; withdrawn: [] }>();

const inputClass =
	"w-full rounded-md px-3 py-2 text-sm outline-none border border-[var(--outline-gray-2)] bg-[var(--surface-base)] text-[var(--ink-gray-8)]";
const method = ref("Verbal");
const note = ref("");
const saving = ref(false);
const error = ref("");

watch(
	() => props.open,
	(open) => {
		if (!open) return;
		method.value = "Verbal";
		note.value = "";
		error.value = "";
	}
);

async function submit() {
	if (!note.value.trim()) {
		error.value = "Record a reason for withdrawal.";
		return;
	}
	if (!props.source?.name) return;
	saving.value = true;
	error.value = "";
	try {
		await call("supporter_registry.api.v1.supporters.withdraw", {
			name: props.source.name,
			method: method.value,
			note: note.value.trim(),
		});
		emit("withdrawn");
		emit("close");
	} catch (e: any) {
		error.value = e?.message || "Could not withdraw this record.";
	} finally {
		saving.value = false;
	}
}
</script>
