<script setup lang="ts">
import { onMounted, ref, watch } from "vue";
import { RouterLink } from "vue-router";
import BenchmarkCards from "../components/BenchmarkCards.vue";
import FreshnessBadge from "../components/FreshnessBadge.vue";
import GradeSelector from "../components/GradeSelector.vue";
import StateChoropleth from "../components/StateChoropleth.vue";
import { useApi } from "../composables/useApi";
import { useDashboardStore } from "../stores/dashboard";

const dash = useDashboardStore();
const api = useApi();
const providers = ref<{ code: string; last_successful_fetch_at: string | null }[]>([]);

onMounted(async () => {
  await dash.refresh();
  providers.value = await api.get("/providers/status");
});

watch(
  () => dash.grade,
  () => {
    void dash.refresh();
  },
);
</script>

<template>
  <section style="display: grid; gap: 1.25rem">
    <div style="display: flex; flex-wrap: wrap; gap: 1rem; align-items: center">
      <GradeSelector v-model="dash.grade" />
      <button type="button" @click="dash.refresh()">Refresh</button>
      <span v-if="dash.loading" style="color: var(--muted)">Loading…</span>
      <span v-if="dash.error" style="color: var(--danger)">{{ dash.error }}</span>
    </div>

    <BenchmarkCards :items="dash.benchmarks" />

    <div class="card">
      <h3 style="margin-top: 0">U.S. gasoline — {{ dash.grade }}</h3>
      <StateChoropleth :grade="dash.grade" />
    </div>

    <div class="card">
      <h3 style="margin-top: 0">Movers (7d)</h3>
      <table>
        <thead>
          <tr>
            <th>State</th>
            <th>Δ $</th>
            <th>Δ %</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="m in dash.movers" :key="m.state_postal">
            <td>
              <RouterLink :to="`/states/${m.state_postal}`">{{ m.state_name }}</RouterLink>
            </td>
            <td>{{ m.change_abs }}</td>
            <td>{{ m.change_pct ?? "—" }}</td>
          </tr>
        </tbody>
      </table>
    </div>

    <div class="card">
      <h3 style="margin-top: 0">Source freshness</h3>
      <div style="display: flex; flex-wrap: wrap; gap: 0.5rem">
        <FreshnessBadge
          v-for="p in providers"
          :key="p.code"
          :label="p.code"
          :last="p.last_successful_fetch_at"
        />
      </div>
    </div>
  </section>
</template>
