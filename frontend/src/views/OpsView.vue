<script setup lang="ts">
import { onMounted, ref } from "vue";
import { useApi } from "../composables/useApi";

const api = useApi();
const jobs = ref<
  {
    id: number;
    provider_code: string;
    status: string;
    started_at: string;
    records_ingested: number;
    error_message: string | null;
    correlation_id?: string | null;
    trigger_source?: string | null;
  }[]
>([]);
const health = ref<unknown>(null);
const providers = ref<
  {
    code: string;
    is_enabled: boolean;
    consecutive_failures?: number;
    circuit_open_until?: string | null;
    last_error?: string | null;
    schema_drift_failures?: number;
    auto_disabled_at?: string | null;
    auto_disabled_reason?: string | null;
  }[]
>([]);
const dqOpenOnly = ref(true);
const dqFindings = ref<
  {
    id: number;
    finding_type: string;
    severity: string;
    summary: string;
    detail: string | null;
    context: Record<string, unknown> | null;
    dedup_fingerprint: string;
    created_at: string;
    cleared_at: string | null;
    acknowledged_at: string | null;
    source_provider_id: number | null;
  }[]
>([]);

async function refresh() {
  jobs.value = await api.get("/jobs/ingestion?page=1&page_size=25");
  health.value = await api.get("/health/full");
  providers.value = await api.get("/providers/status");
  const o = dqOpenOnly.value ? "true" : "false";
  dqFindings.value = await api.get(`/ops/data-quality/findings?open_only=${o}&limit=100`);
}

async function acknowledgeFinding(id: number) {
  await api.patch(`/ops/data-quality/findings/${id}/acknowledge`, {});
  await refresh();
}

async function runDataQualityNow() {
  await api.post("/ops/data-quality/run-now", {});
  await refresh();
}

async function trigger(code: string) {
  await api.post(`/jobs/ingestion/trigger?provider_code=${encodeURIComponent(code)}`, {});
  await refresh();
}

async function toggleProvider(code: string, enabled: boolean) {
  await api.patch(`/ops/providers/${encodeURIComponent(code)}`, { is_enabled: enabled });
  await refresh();
}

onMounted(refresh);
</script>

<template>
  <div style="display: grid; gap: 1rem">
    <div class="card">
      <h3 style="margin-top: 0">Manual ingestion</h3>
      <p style="color: var(--muted); font-size: 0.9rem">
        Rate-limited per IP. AAA respects server-side feature flag <code>AAA_INGESTION_ENABLED</code>.
      </p>
      <div style="display: flex; gap: 0.5rem; flex-wrap: wrap">
        <button type="button" @click="trigger('eia')">Run EIA</button>
        <button type="button" @click="trigger('opec')">Run OPEC</button>
        <button type="button" @click="trigger('aaa')">Run AAA</button>
        <button type="button" @click="refresh()">Refresh</button>
      </div>
    </div>

    <div class="card">
      <h3 style="margin-top: 0">Data quality (suspect values)</h3>
      <p style="color: var(--muted); font-size: 0.9rem">
        Non-destructive flags from cross-source and sanity rules. Acknowledge after triage; ingestion data is not auto-corrected.
      </p>
      <div style="display: flex; gap: 0.75rem; flex-wrap: wrap; align-items: center">
        <label style="display: flex; gap: 0.35rem; align-items: center; font-size: 0.9rem">
          <input v-model="dqOpenOnly" type="checkbox" @change="refresh()" />
          Open only (hide acknowledged)
        </label>
        <button type="button" @click="runDataQualityNow()">Queue full check (Celery)</button>
        <button type="button" @click="refresh()">Refresh findings</button>
      </div>
      <table style="margin-top: 0.75rem">
        <thead>
          <tr>
            <th>ID</th>
            <th>Type</th>
            <th>Severity</th>
            <th>Summary</th>
            <th>Created</th>
            <th>Action</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="f in dqFindings" :key="f.id">
            <td>{{ f.id }}</td>
            <td>{{ f.finding_type }}</td>
            <td>{{ f.severity }}</td>
            <td style="max-width: 18rem; font-size: 0.85rem">{{ f.summary }}</td>
            <td style="font-size: 0.8rem">{{ f.created_at }}</td>
            <td>
              <button
                v-if="!f.acknowledged_at"
                type="button"
                @click="acknowledgeFinding(f.id)"
              >
                Acknowledge
              </button>
              <span v-else style="color: var(--muted); font-size: 0.85rem">Ack’d</span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <div class="card">
      <h3 style="margin-top: 0">Providers</h3>
      <table>
        <thead>
          <tr>
            <th>Code</th>
            <th>Enabled</th>
            <th>Failures</th>
            <th>Drift</th>
            <th>Circuit</th>
            <th>Parser / quarantine</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="p in providers" :key="p.code">
            <td>{{ p.code }}</td>
            <td>{{ p.is_enabled }}</td>
            <td>{{ p.consecutive_failures ?? 0 }}</td>
            <td>{{ p.schema_drift_failures ?? 0 }}</td>
            <td>{{ p.circuit_open_until ?? "—" }}</td>
            <td style="max-width: 14rem; font-size: 0.85rem; color: var(--muted)">
              <span v-if="p.auto_disabled_reason">{{ p.auto_disabled_reason }}</span>
              <span v-else-if="p.last_error">{{ p.last_error }}</span>
              <span v-else>—</span>
            </td>
            <td>
              <button type="button" @click="toggleProvider(p.code, !p.is_enabled)">
                {{ p.is_enabled ? "Disable" : "Enable" }}
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <div class="card">
      <h3 style="margin-top: 0">Health</h3>
      <pre style="white-space: pre-wrap; color: var(--muted)">{{ JSON.stringify(health, null, 2) }}</pre>
    </div>

    <div class="card">
      <h3 style="margin-top: 0">Ingestion history</h3>
      <table>
        <thead>
          <tr>
            <th>ID</th>
            <th>Provider</th>
            <th>Status</th>
            <th>Rows</th>
            <th>Started</th>
            <th>Correlation</th>
            <th>Error</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="j in jobs" :key="j.id">
            <td>{{ j.id }}</td>
            <td>{{ j.provider_code }}</td>
            <td>{{ j.status }}</td>
            <td>{{ j.records_ingested }}</td>
            <td>{{ j.started_at }}</td>
            <td style="font-size: 0.8rem">{{ j.correlation_id ?? "—" }}</td>
            <td>{{ j.error_message }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
