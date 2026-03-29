<script setup lang="ts">
import { ref } from "vue";
import { useApi } from "../composables/useApi";

const email = ref("");
const password = ref("");
const fullName = ref("");
const done = ref(false);
const error = ref<string | null>(null);

async function submit() {
  error.value = null;
  try {
    const api = useApi();
    await api.post("/auth/signup", {
      email: email.value,
      password: password.value,
      full_name: fullName.value || null,
    });
    done.value = true;
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Signup failed";
  }
}
</script>

<template>
  <div v-if="!done" class="card" style="max-width: 480px">
    <h2>Request access</h2>
    <p style="color: var(--muted)">
      Accounts require admin approval before you can sign in.
    </p>
    <form style="display: grid; gap: 0.75rem" @submit.prevent="submit">
      <label>Full name<input v-model="fullName" type="text" /></label>
      <label>Email<input v-model="email" type="email" required /></label>
      <label>Password<input v-model="password" type="password" minlength="8" required /></label>
      <button type="submit">Submit</button>
    </form>
    <p v-if="error" style="color: var(--danger)">{{ error }}</p>
  </div>
  <div v-else class="card" style="max-width: 520px">
    <h2>Thanks — pending approval</h2>
    <p style="color: var(--muted)">
      An administrator must approve your account before login is enabled.
    </p>
    <RouterLink to="/login">Back to login</RouterLink>
  </div>
</template>
