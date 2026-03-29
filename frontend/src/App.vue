<script setup lang="ts">
import { RouterLink, RouterView } from "vue-router";
import { useSessionStore } from "./stores/session";

const session = useSessionStore();
</script>

<template>
  <div class="layout">
    <header class="nav">
      <strong style="margin-right: 1rem">Oil Price Tracker</strong>
      <RouterLink to="/">Dashboard</RouterLink>
      <RouterLink to="/trends">Trends</RouterLink>
      <RouterLink to="/alerts">Alerts</RouterLink>
      <RouterLink v-if="session.user?.role === 'admin'" to="/admin">Admin</RouterLink>
      <RouterLink v-if="session.user?.role === 'admin'" to="/ops">Ops</RouterLink>
      <span style="flex: 1" />
      <RouterLink v-if="!session.token" to="/login">Login</RouterLink>
      <button v-else type="button" @click="session.logout()">Logout</button>
    </header>
    <RouterView />
  </div>
</template>
