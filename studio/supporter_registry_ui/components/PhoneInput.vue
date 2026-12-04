<template>
	<div class="flex flex-col gap-1">
		<div
			class="flex items-stretch overflow-hidden rounded-md"
			style="border: 1px solid var(--outline-gray-2)"
		>
			<span
				class="flex items-center px-3 text-sm"
				style="background: var(--surface-gray-2); color: var(--ink-gray-6)"
			>
				+256
			</span>
			<input
				v-model="digits"
				inputmode="numeric"
				autocomplete="tel-national"
				placeholder="700 000 000"
				class="min-w-0 flex-1 px-3 py-2 text-sm outline-none"
				style="background: var(--surface-base); color: var(--ink-gray-8)"
				@input="onInput"
			/>
		</div>
		<p v-if="error" class="text-xs" style="color: var(--ink-red-6)">{{ error }}</p>
	</div>
</template>

<script setup lang="ts">
import { ref, watch } from "vue";

const props = defineProps<{ modelValue?: string }>();
const emit = defineEmits<{ "update:modelValue": [value: string] }>();

const digits = ref("");
const error = ref("");

function clean(value: string | undefined) {
	let next = String(value || "").replace(/\D/g, "");
	if (next.startsWith("256")) next = next.slice(3);
	if (next.startsWith("0")) next = next.slice(1);
	return next.slice(0, 9);
}

function sync(value: string | undefined) {
	const next = clean(value);
	if (next !== digits.value) digits.value = next;
}

watch(() => props.modelValue, sync, { immediate: true });

function onInput() {
	digits.value = clean(digits.value);
	error.value = digits.value && digits.value.length !== 9 ? "Enter 9 digits after +256." : "";
	emit("update:modelValue", digits.value ? `+256${digits.value}` : "");
}
</script>
