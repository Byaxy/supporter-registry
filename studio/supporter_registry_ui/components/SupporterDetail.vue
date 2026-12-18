<template>
	<div class="flex flex-col gap-6">
		<div class="flex items-center justify-between gap-3">
			<div>
				<h2 class="text-xl font-semibold" style="color: var(--ink-gray-9)">
					{{ supporter?.full_name || "Supporter" }}
				</h2>
				<p class="text-sm" style="color: var(--ink-gray-5)">
					{{ supporter?.phone || "" }}
				</p>
			</div>
			<div class="flex flex-wrap items-center gap-2">
				<button
					v-if="canReview && supporter?.status === 'Pending Review'"
					class="rounded-md px-3 py-2 text-sm font-medium"
					style="background: var(--surface-green-2); color: var(--ink-green-8)"
					:disabled="reviewLoading"
					@click="verifySupporter"
				>
					Verify
				</button>
				<button
					v-if="canReview && ['Pending Review', 'Duplicate'].includes(supporter?.status)"
					class="rounded-md px-3 py-2 text-sm"
					style="border: 1px solid var(--outline-gray-2); color: var(--ink-gray-8)"
					:disabled="reviewLoading"
					@click="mergeOpen = true"
				>
					{{ supporter?.status === "Duplicate" ? "Merge" : "Duplicate" }}
				</button>
				<button
					v-if="canWithdraw"
					class="rounded-md px-3 py-2 text-sm"
					style="color: var(--ink-red-7)"
					:disabled="reviewLoading"
					@click="withdrawOpen = true"
				>
					Withdraw consent
				</button>
				<button
					v-if="canAnonymize"
					class="rounded-md px-3 py-2 text-sm"
					style="background: var(--surface-red-2); color: var(--ink-red-8)"
					:disabled="reviewLoading"
					@click="anonymizeOpen = true"
				>
					Anonymise
				</button>
				<button
					class="rounded-md px-3 py-2 text-sm"
					style="border: 1px solid var(--outline-gray-2); color: var(--ink-gray-8)"
					@click="router.push({ name: 'My Supporters' })"
				>
					Back to list
				</button>
			</div>
		</div>

		<p
			v-if="error"
			class="rounded-md px-3 py-2 text-sm"
			style="background: var(--surface-red-2); color: var(--ink-red-8)"
		>
			{{ error }}
		</p>
		<p
			v-if="reviewError"
			class="rounded-md px-3 py-2 text-sm"
			style="background: var(--surface-red-2); color: var(--ink-red-8)"
		>
			{{ reviewError }}
		</p>
		<p v-if="loading" class="text-sm" style="color: var(--ink-gray-5)">Loading supporter...</p>

		<template v-if="supporter">
			<div
				class="grid gap-3 rounded-lg p-4 md:grid-cols-2"
				style="background: var(--surface-gray-1)"
			>
				<div>
					<p class="text-xs" style="color: var(--ink-gray-5)">Status</p>
					<p class="mt-1 text-sm" style="color: var(--ink-gray-8)">
						{{ supporter.status }}
					</p>
				</div>
				<div>
					<p class="text-xs" style="color: var(--ink-gray-5)">Village</p>
					<p class="mt-1 text-sm" style="color: var(--ink-gray-8)">
						{{ supporter.village }}
					</p>
				</div>
				<div>
					<p class="text-xs" style="color: var(--ink-gray-5)">Support level</p>
					<p class="mt-1 text-sm" style="color: var(--ink-gray-8)">
						{{ supporter.support_level || "—" }}
					</p>
				</div>
				<div>
					<p class="text-xs" style="color: var(--ink-gray-5)">Polling station</p>
					<p class="mt-1 text-sm" style="color: var(--ink-gray-8)">
						{{ supporter.polling_station || "Not recorded" }}
					</p>
				</div>
				<div>
					<p class="text-xs" style="color: var(--ink-gray-5)">Registered voter</p>
					<p class="mt-1 text-sm" style="color: var(--ink-gray-8)">
						{{ supporter.registered_voter || "Unknown" }}
					</p>
				</div>
				<div>
					<p class="text-xs" style="color: var(--ink-gray-5)">Capture mode</p>
					<p class="mt-1 text-sm" style="color: var(--ink-gray-8)">
						{{ supporter.capture_mode || "—" }}
					</p>
				</div>
				<div v-if="supporter.anonymized_at">
					<p class="text-xs" style="color: var(--ink-gray-5)">Anonymised</p>
					<p class="mt-1 text-sm" style="color: var(--ink-gray-8)">
						{{ formatDate(supporter.anonymized_at) }}
					</p>
				</div>
				<div class="md:col-span-2">
					<p class="text-xs" style="color: var(--ink-gray-5)">Top issues</p>
					<p class="mt-1 text-sm" style="color: var(--ink-gray-8)">{{ issueText }}</p>
				</div>
			</div>

			<section class="flex flex-col gap-3">
				<h3 class="text-lg font-semibold" style="color: var(--ink-gray-9)">
					Interactions
				</h3>
				<div
					v-if="withdrawn"
					class="rounded-md px-3 py-2 text-sm"
					style="background: var(--surface-gray-2); color: var(--ink-gray-6)"
				>
					Interactions are disabled for withdrawn supporters.
				</div>
				<div
					v-else-if="canInteract"
					class="grid gap-3 rounded-lg p-4 md:grid-cols-2"
					style="border: 1px solid var(--outline-gray-1)"
				>
					<label class="flex flex-col gap-1 text-sm" style="color: var(--ink-gray-7)"
						>Type
						<select v-model="interaction.interaction_type" :class="inputClass">
							<option>Call</option>
							<option>SMS</option>
							<option>WhatsApp</option>
							<option>Visit</option>
							<option>Meeting</option>
							<option>Other</option>
						</select>
					</label>
					<label class="flex flex-col gap-1 text-sm" style="color: var(--ink-gray-7)"
						>Channel
						<select v-model="interaction.channel" :class="inputClass">
							<option>Phone</option>
							<option>SMS</option>
							<option>WhatsApp</option>
							<option>In person</option>
							<option>Other</option>
						</select>
					</label>
					<label class="flex flex-col gap-1 text-sm" style="color: var(--ink-gray-7)"
						>Outcome
						<select v-model="interaction.outcome" :class="inputClass">
							<option value="">Select</option>
							<option>Connected</option>
							<option>No answer</option>
							<option>Call back</option>
							<option>Refused</option>
							<option>Follow-up needed</option>
							<option>Other</option>
						</select>
					</label>
					<label class="flex flex-col gap-1 text-sm" style="color: var(--ink-gray-7)"
						>Follow-up due
						<input
							v-model="interaction.follow_up_due"
							:class="inputClass"
							type="datetime-local"
						/>
					</label>
					<label
						class="flex flex-col gap-1 text-sm md:col-span-2"
						style="color: var(--ink-gray-7)"
						>Notes
						<textarea
							v-model="interaction.notes"
							:class="inputClass"
							rows="3"
						></textarea>
					</label>
					<div class="md:col-span-2">
						<button
							class="rounded-md px-4 py-2 text-sm font-medium"
							style="background: var(--ink-gray-9); color: var(--surface-base)"
							:disabled="savingInteraction"
							@click="submitInteraction"
						>
							{{ savingInteraction ? "Saving..." : "Add interaction" }}
						</button>
					</div>
				</div>
				<div
					v-else
					class="rounded-md px-3 py-2 text-sm"
					style="background: var(--surface-gray-2); color: var(--ink-gray-6)"
				>
					Read-only access. You can view interactions but cannot add them.
				</div>
				<p
					v-if="interactionError"
					class="rounded-md px-3 py-2 text-sm"
					style="background: var(--surface-red-2); color: var(--ink-red-8)"
				>
					{{ interactionError }}
				</p>

				<div class="flex flex-col">
					<button
						v-for="row in interactions"
						:key="row.name"
						type="button"
						class="flex items-start justify-between gap-3 border-t py-3 text-left text-sm"
						style="border-color: var(--outline-gray-1); color: var(--ink-gray-8)"
					>
						<span class="flex flex-col gap-1">
							<span class="font-medium"
								>{{ row.interaction_type }} · {{ row.channel }}</span
							>
							<span style="color: var(--ink-gray-5)"
								>{{ row.outcome || "No outcome"
								}}{{ row.notes ? ` — ${row.notes}` : "" }}</span
							>
						</span>
						<span class="whitespace-nowrap text-xs" style="color: var(--ink-gray-5)">{{
							formatDate(row.occurred_at)
						}}</span>
					</button>
					<p
						v-if="!interactions.length"
						class="text-sm"
						style="color: var(--ink-gray-5)"
					>
						No interactions recorded.
					</p>
				</div>
			</section>
		</template>

		<ReviewMergeDialog
			:open="mergeOpen"
			:source="supporter"
			@close="mergeOpen = false"
			@merged="onMerged"
		/>
		<WithdrawDialog
			:open="withdrawOpen"
			:source="supporter"
			:allow-admin="Boolean(appBoot.can_anonymize)"
			@close="withdrawOpen = false"
			@withdrawn="onWithdrawn"
		/>
		<AnonymiseDialog
			:open="anonymizeOpen"
			:source="supporter"
			@close="anonymizeOpen = false"
			@anonymised="onAnonymised"
		/>
	</div>
</template>

<script setup lang="ts">
import { call } from "frappe-ui";
import { computed, onMounted, reactive, ref } from "vue";
import { useRoute, useRouter } from "vue-router";

import AnonymiseDialog from "./AnonymiseDialog.vue";
import ReviewMergeDialog from "./ReviewMergeDialog.vue";
import WithdrawDialog from "./WithdrawDialog.vue";

const route = useRoute();
const router = useRouter();
const appBoot = (window as any).boot || {};
const canReview = Boolean(appBoot.can_review);
const isFieldAgent = (appBoot.roles || []).includes("Field Agent");
const canInteract = canReview || isFieldAgent;
const mergeOpen = ref(false);
const withdrawOpen = ref(false);
const anonymizeOpen = ref(false);
const reviewLoading = ref(false);
const reviewError = ref("");
const inputClass =
	"w-full rounded-md px-3 py-2 text-sm outline-none border border-[var(--outline-gray-2)] bg-[var(--surface-base)] text-[var(--ink-gray-8)]";
const supporter = ref<any>(null);
const interactions = ref<any[]>([]);
const loading = ref(true);
const error = ref("");
const interactionError = ref("");
const savingInteraction = ref(false);
const interaction = reactive({
	interaction_type: "Call",
	channel: "Phone",
	outcome: "",
	follow_up_due: "",
	notes: "",
});

const withdrawn = computed(() => supporter.value?.status === "Withdrawn");
const canWithdraw = computed(() => {
	if (!supporter.value || supporter.value.status === "Withdrawn") return false;
	return canReview || (isFieldAgent && supporter.value.captured_by === appBoot.user?.name);
});
const canAnonymize = computed(
	() =>
		Boolean(appBoot.can_anonymize) &&
		supporter.value?.status === "Withdrawn" &&
		!supporter.value?.anonymized_at
);
const issueText = computed(() => {
	const issues = supporter.value?.top_issues || [];
	return issues.length ? issues.map((row: any) => row.issue).join(", ") : "None recorded";
});

function localDateTime(value: Date) {
	return value.toISOString().slice(0, 19).replace("T", " ");
}

function formatDate(value: string) {
	return value ? String(value).replace("T", " ").slice(0, 16) : "";
}

async function load() {
	loading.value = true;
	error.value = "";
	try {
		const result: any = await call("supporter_registry.api.v1.supporters.get", {
			name: route.params.name,
		});
		supporter.value = result?.doc || null;
		await loadInteractions();
	} catch (e: any) {
		error.value = e?.message || "Could not load this supporter.";
	} finally {
		loading.value = false;
	}
}

async function loadInteractions() {
	const result: any = await call("supporter_registry.api.v1.interactions.list", {
		supporter: route.params.name,
		page: 1,
		page_size: 100,
	});
	interactions.value = result?.rows || [];
}

async function submitInteraction() {
	savingInteraction.value = true;
	interactionError.value = "";
	try {
		await call("supporter_registry.api.v1.interactions.create", {
			payload: {
				client_uuid: crypto.randomUUID(),
				data: {
					supporter: route.params.name,
					interaction_type: interaction.interaction_type,
					channel: interaction.channel,
					occurred_at: localDateTime(new Date()),
					outcome: interaction.outcome || undefined,
					notes: interaction.notes || undefined,
					follow_up_due: interaction.follow_up_due
						? interaction.follow_up_due.replace("T", " ")
						: undefined,
					status: "Open",
				},
			},
		});
		interaction.outcome = "";
		interaction.follow_up_due = "";
		interaction.notes = "";
		await loadInteractions();
	} catch (e: any) {
		interactionError.value = e?.message || "Could not save the interaction.";
	} finally {
		savingInteraction.value = false;
	}
}

async function verifySupporter() {
	reviewLoading.value = true;
	reviewError.value = "";
	try {
		await call("supporter_registry.api.v1.supporters.verify", {
			name: supporter.value?.name,
		});
		await load();
	} catch (e: any) {
		reviewError.value = e?.message || "Could not verify this record.";
	} finally {
		reviewLoading.value = false;
	}
}

function onWithdrawn() {
	withdrawOpen.value = false;
	if (appBoot.can_anonymize) {
		load();
	} else {
		router.push({ name: "My Supporters" });
	}
}

function onAnonymised() {
	anonymizeOpen.value = false;
	load();
}

function onMerged() {
	mergeOpen.value = false;
	load();
}

onMounted(load);
</script>
