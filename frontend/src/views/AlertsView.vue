<script setup lang="ts">
import { onMounted, ref } from "vue";
import { useApi } from "../composables/useApi";

const api = useApi();
const rules = ref<
  { id: number; name: string; rule_type: string; is_enabled: boolean; config: Record<string, unknown> }[]
>([]);
const events = ref<
  { id: number; triggered_at: string; severity: string; message: string }[]
>([]);

const name = ref("TN regular cap");
const ruleType = ref("threshold_state_price");
const configJson = ref('{"state_postal":"TN","grade":"REGULAR","max_price_per_gallon":"4.50"}');

async function refresh() {
  rules.value = await api.get("/alerts/rules");
  events.value = await api.get("/alerts/events?page=1&page_size=50");
}

async function createRule() {
  const cfg = JSON.parse(configJson.value) as Record<string, unknown>;
  await api.post("/alerts/rules", {
    name: name.value,
    rule_type: ruleType.value,
    config: cfg,
    is_enabled: true,
  });
  await refresh();
}

onMounted(refresh);
</script>

<template>
  <div style="display: grid; gap: 1rem">
    <div class="card">
      <h3 style="margin-top: 0">New rule</h3>
      <div style="display: grid; gap: 0.5rem; max-width: 640px">
        <label>Name <input v-model="name" /></label>
        <label>
          Type
          <select v-model="ruleType">
            <option value="threshold_state_price">threshold_state_price</option>
            <option value="pct_change_dod">pct_change_dod</option>
            <option value="source_stale">source_stale</option>
            <option value="benchmark_spike">benchmark_spike</option>
            <option value="anomaly_zscore">anomaly_zscore</option>
            <option value="cross_source_divergence">cross_source_divergence</option>
            <option value="scheduled_comparison">scheduled_comparison</option>
          </select>
        </label>
        <label>Config (JSON)<textarea v-model="configJson" rows="5" style="width: 100%"></textarea></label>
        <button type="button" @click="createRule()">Create</button>
      </div>
    </div>

    <div class="card">
      <h3 style="margin-top: 0">Rules</h3>
      <table>
        <thead>
          <tr>
            <th>ID</th>
            <th>Name</th>
            <th>Type</th>
            <th>Enabled</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="r in rules" :key="r.id">
            <td>{{ r.id }}</td>
            <td>{{ r.name }}</td>
            <td>{{ r.rule_type }}</td>
            <td>{{ r.is_enabled }}</td>
          </tr>
        </tbody>
      </table>
    </div>

    <div class="card">
      <h3 style="margin-top: 0">Recent events</h3>
      <table>
        <thead>
          <tr>
            <th>When</th>
            <th>Severity</th>
            <th>Message</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="e in events" :key="e.id">
            <td>{{ e.triggered_at }}</td>
            <td>{{ e.severity }}</td>
            <td>{{ e.message }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
