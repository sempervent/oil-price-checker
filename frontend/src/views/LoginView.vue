<script setup lang="ts">
import { ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { useSessionStore } from "../stores/session";

const email = ref("");
const password = ref("");
const error = ref<string | null>(null);
const session = useSessionStore();
const router = useRouter();
const route = useRoute();

async function submit() {
  error.value = null;
  try {
    await session.login(email.value, password.value);
    const redirect = (route.query.redirect as string) || "/";
    await router.push(redirect);
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Login failed";
  }
}
</script>

<template>
  <div class="card" style="max-width: 420px">
    <h2>Login</h2>
    <p style="color: var(--muted)">Approved accounts only.</p>
    <form style="display: grid; gap: 0.75rem" @submit.prevent="submit">
      <label>Email<input v-model="email" type="email" autocomplete="username" required /></label>
      <label
        >Password<input v-model="password" type="password" autocomplete="current-password" required
      /></label>
      <button type="submit">Sign in</button>
    </form>
    <p v-if="error" style="color: var(--danger)">{{ error }}</p>
    <p><RouterLink to="/signup">Create an account</RouterLink></p>
  </div>
</template>
