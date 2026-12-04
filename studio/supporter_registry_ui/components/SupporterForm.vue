<template>
	<form class="flex flex-col gap-6" @submit.prevent="submit">
		<div class="flex flex-col gap-2">
			<div class="flex items-center justify-between">
				<div>
					<h2 class="text-xl font-semibold" style="color: var(--ink-gray-9)">
						Capture supporter
					</h2>
					<p class="text-sm" style="color: var(--ink-gray-5)">Step {{ step }} of 5</p>
				</div>
				<label class="flex items-center gap-2 text-sm" style="color: var(--ink-gray-7)">
					<input v-model="paperMode" type="checkbox" />
					Paper entry
				</label>
			</div>
			<div class="flex gap-2">
				<div
					v-for="index in 5"
					:key="index"
					class="h-1 flex-1 rounded-full"
					:style="{
						background: index <= step ? 'var(--ink-gray-8)' : 'var(--surface-gray-3)',
					}"
				></div>
			</div>
		</div>

		<div
			v-if="!consentText"
			class="rounded-lg p-4 text-sm"
			style="background: var(--surface-orange-2); color: var(--ink-orange-8)"
		>
			No active consent text is configured. Ask an administrator to activate the approved
			consent wording.
		</div>

		<section v-if="step === 1" class="flex flex-col gap-4">
			<h3 class="text-lg font-semibold" style="color: var(--ink-gray-9)">Consent</h3>
			<div
				v-if="consentText"
				class="rounded-lg p-4 text-sm leading-6"
				style="background: var(--surface-gray-2); color: var(--ink-gray-8)"
				v-html="consentText"
			></div>
			<label class="flex items-start gap-3 text-sm" style="color: var(--ink-gray-8)">
				<input v-model="form.consent_given" type="checkbox" class="mt-1" />
				<span>I confirm this person gave consent using the displayed text.</span>
			</label>
			<label class="flex flex-col gap-1 text-sm" style="color: var(--ink-gray-7)">
				Consent method
				<select v-model="form.consent_method" :class="inputClass">
					<option value="">Select method</option>
					<option>Verbal</option>
					<option>Written</option>
					<option>Digital</option>
				</select>
			</label>
		</section>

		<section v-else-if="step === 2" class="grid gap-4 md:grid-cols-2">
			<h3 class="text-lg font-semibold md:col-span-2" style="color: var(--ink-gray-9)">
				Who
			</h3>
			<label
				class="flex flex-col gap-1 text-sm md:col-span-2"
				style="color: var(--ink-gray-7)"
			>
				Full name
				<input v-model="form.full_name" :class="inputClass" autocomplete="name" />
			</label>
			<label class="flex flex-col gap-1 text-sm" style="color: var(--ink-gray-7)">
				Sex
				<select v-model="form.sex" :class="inputClass">
					<option value="">Select</option>
					<option>Female</option>
					<option>Male</option>
					<option>Other</option>
					<option>Prefer not to say</option>
				</select>
			</label>
			<label class="flex flex-col gap-1 text-sm" style="color: var(--ink-gray-7)">
				Age bracket
				<select v-model="form.age_bracket" :class="inputClass">
					<option value="">Select</option>
					<option>18-24</option>
					<option>25-34</option>
					<option>35-44</option>
					<option>45-54</option>
					<option>55-64</option>
					<option>65+</option>
				</select>
			</label>
			<label class="flex flex-col gap-1 text-sm" style="color: var(--ink-gray-7)">
				Date of birth (optional)
				<input v-model="form.date_of_birth" :class="inputClass" type="date" />
			</label>
			<div class="flex flex-col gap-1 text-sm" style="color: var(--ink-gray-7)">
				Phone
				<PhoneInput v-model="form.phone" />
			</div>
			<label class="flex flex-col gap-1 text-sm" style="color: var(--ink-gray-7)">
				Alternate phone (optional)
				<input v-model="form.alt_phone" :class="inputClass" type="tel" />
			</label>
		</section>

		<section v-else-if="step === 3" class="flex flex-col gap-4">
			<h3 class="text-lg font-semibold" style="color: var(--ink-gray-9)">Where</h3>
			<div class="flex flex-col gap-1 text-sm" style="color: var(--ink-gray-7)">
				Village
				<AreaPicker v-model="form.village" />
			</div>
			<label
				v-if="form.village"
				class="flex flex-col gap-1 text-sm"
				style="color: var(--ink-gray-7)"
			>
				Polling station (optional)
				<select v-model="form.polling_station" :class="inputClass">
					<option value="">No polling station selected</option>
					<option v-for="station in stations" :key="station.name" :value="station.name">
						{{ station.station_name }} ({{ station.code }})
					</option>
				</select>
			</label>
			<label class="flex flex-col gap-1 text-sm" style="color: var(--ink-gray-7)">
				Residence note
				<textarea v-model="form.residence_note" :class="inputClass" rows="3"></textarea>
			</label>
		</section>

		<section v-else-if="step === 4" class="grid gap-4 md:grid-cols-2">
			<h3 class="text-lg font-semibold md:col-span-2" style="color: var(--ink-gray-9)">
				Profile
			</h3>
			<label class="flex flex-col gap-1 text-sm" style="color: var(--ink-gray-7)">
				Occupation
				<input v-model="form.occupation" :class="inputClass" />
			</label>
			<label class="flex flex-col gap-1 text-sm" style="color: var(--ink-gray-7)">
				Education level
				<select v-model="form.education_level" :class="inputClass">
					<option value="">Select</option>
					<option>None</option>
					<option>Primary</option>
					<option>Secondary</option>
					<option>Certificate</option>
					<option>Diploma</option>
					<option>Degree</option>
					<option>Postgraduate</option>
				</select>
			</label>
			<label class="flex flex-col gap-1 text-sm" style="color: var(--ink-gray-7)">
				Contact language
				<select v-model="form.contact_language" :class="inputClass">
					<option value="">Select</option>
					<option>English</option>
					<option>Luganda</option>
					<option>Runyankole</option>
					<option>Swahili</option>
					<option>Other</option>
				</select>
			</label>
			<label class="flex flex-col gap-1 text-sm" style="color: var(--ink-gray-7)">
				Community role
				<input v-model="form.community_role" :class="inputClass" />
			</label>
		</section>

		<section v-else class="flex flex-col gap-4">
			<h3 class="text-lg font-semibold" style="color: var(--ink-gray-9)">Views</h3>
			<div class="grid gap-4 md:grid-cols-2">
				<label class="flex flex-col gap-1 text-sm" style="color: var(--ink-gray-7)">
					Registered voter
					<select v-model="form.registered_voter" :class="inputClass">
						<option>Unknown</option>
						<option>Yes</option>
						<option>No</option>
					</select>
				</label>
				<label class="flex flex-col gap-1 text-sm" style="color: var(--ink-gray-7)">
					Voter card seen
					<select v-model="form.voter_card_seen" :class="inputClass">
						<option>Unknown</option>
						<option>Yes</option>
						<option>No</option>
					</select>
				</label>
				<label class="flex flex-col gap-1 text-sm" style="color: var(--ink-gray-7)">
					Support level
					<select v-model="form.support_level" :class="inputClass">
						<option value="">Select</option>
						<option>Strong</option>
						<option>Leaning</option>
						<option>Undecided</option>
						<option>Opposed</option>
						<option>Unknown</option>
					</select>
				</label>
				<label class="flex flex-col gap-1 text-sm" style="color: var(--ink-gray-7)">
					Preferred channel
					<select v-model="form.preferred_channel" :class="inputClass">
						<option value="">Select</option>
						<option>Phone call</option>
						<option>SMS</option>
						<option>WhatsApp</option>
						<option>In person</option>
					</select>
				</label>
			</div>

			<div class="flex flex-col gap-2">
				<p class="text-sm" style="color: var(--ink-gray-7)">Top issues (maximum 3)</p>
				<div v-if="issues.length" class="grid gap-2 md:grid-cols-2">
					<label
						v-for="issue in issues"
						:key="issue.name"
						class="flex items-center gap-2 text-sm"
						style="color: var(--ink-gray-8)"
					>
						<input
							type="checkbox"
							:checked="selectedIssues.includes(issue.name)"
							@change="toggleIssue(issue.name)"
						/>
						{{ issue.issue_name }}
					</label>
				</div>
				<p v-else class="text-sm" style="color: var(--ink-gray-5)">
					No active issues configured.
				</p>
			</div>

			<div class="flex flex-wrap gap-5 text-sm" style="color: var(--ink-gray-8)">
				<label class="flex items-center gap-2"
					><input v-model="form.willing_volunteer" type="checkbox" /> Willing
					volunteer</label
				>
				<label class="flex items-center gap-2"
					><input v-model="form.willing_polling_agent" type="checkbox" /> Willing polling
					agent</label
				>
			</div>
		</section>

		<p
			v-if="stepError"
			class="rounded-md px-3 py-2 text-sm"
			style="background: var(--surface-red-2); color: var(--ink-red-8)"
		>
			{{ stepError }}
		</p>
		<p
			v-if="error"
			class="rounded-md px-3 py-2 text-sm"
			style="background: var(--surface-red-2); color: var(--ink-red-8)"
		>
			{{ error }}
		</p>
		<div
			v-if="duplicate"
			class="flex flex-col gap-3 rounded-lg p-4"
			style="background: var(--surface-orange-2); color: var(--ink-orange-8)"
		>
			<p class="text-sm">
				This phone number is already registered{{
					duplicate.existing ? ` as ${duplicate.existing}` : ""
				}}.
			</p>
			<button
				type="button"
				class="rounded-md px-3 py-2 text-sm font-medium"
				style="background: var(--surface-base); color: var(--ink-orange-8)"
				:disabled="saving"
				@click="saveAsDuplicate"
			>
				Save my entry as a duplicate for review
			</button>
		</div>
		<div
			v-if="savedDuplicate"
			class="rounded-md px-3 py-2 text-sm"
			style="background: var(--surface-green-2); color: var(--ink-green-8)"
		>
			Saved for coordinator review.
		</div>

		<div
			class="flex items-center justify-between gap-3 border-t pt-4"
			style="border-color: var(--outline-gray-1)"
		>
			<button
				type="button"
				class="rounded-md px-3 py-2 text-sm"
				style="color: var(--ink-gray-7)"
				:disabled="step === 1 || saving"
				@click="step -= 1"
			>
				Back
			</button>
			<div class="flex gap-2">
				<button
					v-if="step < 5"
					type="button"
					class="rounded-md px-4 py-2 text-sm font-medium"
					style="background: var(--ink-gray-9); color: var(--surface-base)"
					@click="nextStep"
				>
					Next
				</button>
				<button
					v-else
					type="submit"
					class="rounded-md px-4 py-2 text-sm font-medium"
					style="background: var(--ink-gray-9); color: var(--surface-base)"
					:disabled="saving || !consentText"
				>
					{{ saving ? "Saving..." : "Save supporter" }}
				</button>
			</div>
		</div>
	</form>
</template>

<script setup lang="ts">
import { call } from "frappe-ui";
import { computed, reactive, ref, watch } from "vue";
import { useRouter } from "vue-router";

import AreaPicker from "./AreaPicker.vue";
import PhoneInput from "./PhoneInput.vue";

const appBoot = (window as any).boot || {};
const router = useRouter();
const inputClass =
	"w-full rounded-md px-3 py-2 text-sm outline-none border border-[var(--outline-gray-2)] bg-[var(--surface-base)] text-[var(--ink-gray-8)]";

const step = ref(1);
const stepError = ref("");
const error = ref("");
const saving = ref(false);
const duplicate = ref<any>(null);
const savedDuplicate = ref(false);
const stations = ref<any[]>([]);
const paperMode = ref(false);
const selectedIssues = ref<string[]>([]);
const clientUuid = ref(crypto.randomUUID());

const consentText = computed(() => appBoot.consent_text?.text || "");
const issues = computed(() => appBoot.issues || []);

const form = reactive({
	consent_given: false,
	consent_method: "Verbal",
	consent_text_version: appBoot.consent_text?.name || "",
	full_name: "",
	sex: "",
	age_bracket: "",
	date_of_birth: "",
	phone: "",
	alt_phone: "",
	village: "",
	polling_station: "",
	residence_note: "",
	occupation: "",
	education_level: "",
	contact_language: "",
	community_role: "",
	registered_voter: "Unknown",
	voter_card_seen: "Unknown",
	support_level: "",
	preferred_channel: "",
	willing_volunteer: false,
	willing_polling_agent: false,
});

watch(paperMode, (value) => {
	if (value) form.polling_station = "";
});

watch(
	() => form.village,
	async (village) => {
		form.polling_station = "";
		stations.value = [];
		if (!village) return;
		try {
			const result: any = await call("supporter_registry.api.v1.areas.stations", {
				village,
			});
			stations.value = result?.stations || [];
		} catch {
			stations.value = [];
		}
	}
);

function validateStep() {
	stepError.value = "";
	if (step.value === 1) {
		if (!consentText.value) return "No active consent text is configured.";
		if (!form.consent_given) return "Consent is required.";
		if (!form.consent_method) return "Select the consent method.";
	}
	if (step.value === 2) {
		if (!form.full_name.trim()) return "Full name is required.";
		if (!form.sex) return "Select sex.";
		if (!form.age_bracket) return "Select age bracket.";
		if (!/^\+2567\d{8}$/.test(form.phone)) return "Enter a valid Ugandan phone number.";
	}
	if (step.value === 3 && !form.village) return "Select a village.";
	if (step.value === 5) {
		if (!form.support_level) return "Select support level.";
		if (selectedIssues.value.length > 3) return "Select at most 3 top issues.";
	}
	return "";
}

function nextStep() {
	const message = validateStep();
	if (message) {
		stepError.value = message;
		return;
	}
	step.value = Math.min(step.value + 1, 5);
}

function toggleIssue(issue: string) {
	if (selectedIssues.value.includes(issue)) {
		selectedIssues.value = selectedIssues.value.filter((current) => current !== issue);
		return;
	}
	if (selectedIssues.value.length >= 3) {
		stepError.value = "Select at most 3 top issues.";
		return;
	}
	selectedIssues.value = [...selectedIssues.value, issue];
}

function payload(preserveWork = false) {
	return {
		client_uuid: clientUuid.value,
		data: {
			consent_given: form.consent_given ? 1 : 0,
			consent_method: form.consent_method,
			consent_text_version: form.consent_text_version,
			full_name: form.full_name,
			sex: form.sex,
			age_bracket: form.age_bracket,
			date_of_birth: form.date_of_birth || undefined,
			phone: form.phone,
			alt_phone: form.alt_phone || undefined,
			village: form.village,
			polling_station: form.polling_station || undefined,
			residence_note: form.residence_note || undefined,
			occupation: form.occupation || undefined,
			education_level: form.education_level || undefined,
			contact_language: form.contact_language || undefined,
			community_role: form.community_role || undefined,
			registered_voter: form.registered_voter,
			voter_card_seen: form.voter_card_seen,
			support_level: form.support_level,
			top_issues: selectedIssues.value.map((issue, index) => ({ issue, rank: index + 1 })),
			willing_volunteer: form.willing_volunteer ? 1 : 0,
			willing_polling_agent: form.willing_polling_agent ? 1 : 0,
			preferred_channel: form.preferred_channel || undefined,
			capture_mode: paperMode.value ? "Paper" : "Online",
			app_version: appBoot.app_version || undefined,
			preserve_work: preserveWork || undefined,
		},
	};
}

async function submit(preserveWork = false) {
	const message = validateStep();
	if (message) {
		stepError.value = message;
		return;
	}
	if (step.value < 5) {
		nextStep();
		return;
	}

	saving.value = true;
	error.value = "";
	duplicate.value = null;
	savedDuplicate.value = false;
	try {
		const result: any = await call("supporter_registry.api.v1.supporters.create", {
			payload: payload(preserveWork),
		});
		if (result.status === "duplicate") {
			if (preserveWork) {
				savedDuplicate.value = true;
				clientUuid.value = crypto.randomUUID();
			} else {
				duplicate.value = result;
			}
			return;
		}
		if (result.status === "conflict") {
			error.value = "This record changed on the server. Retry after refreshing.";
			return;
		}
		router.push({ name: "Supporter", params: { name: result.doc.name } });
	} catch (e: any) {
		error.value = e?.message || "Could not save. Check the connection and retry.";
	} finally {
		saving.value = false;
	}
}

function saveAsDuplicate() {
	submit(true);
}
</script>
