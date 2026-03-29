<script setup lang="ts">
import { computed, ref, watch } from "vue";
import GradeSelector from "../components/GradeSelector.vue";
import TimeSeriesChart from "../components/TimeSeriesChart.vue";
import { useApi } from "../composables/useApi";

const api = useApi();
const grade = ref("REGULAR");
const state = ref("TN");
const benchmark = ref("WTI");
const gasSeries = ref<{ date: string; price: string }[]>([]);
const oilSeries = ref<{ date: string; price: string }[]>([]);
async function loadCompare() {
  const c = await api.get<{
    gas: { date: string; price: string }[];
    oil: { date: string; price: string }[];
  }>(
    `/gas/compare/crude-vs-state?state=${state.value}&grade=${grade.value}&benchmark=${benchmark.value}`,
  );
  gasSeries.value = c.gas;
  oilSeries.value = c.oil;
}

watch([grade, state, benchmark], () => {
  void loadCompare();
});

void loadCompare();

const maGas = computed(() => movingAverage(gasSeries.value, 7));
const maOil = computed(() => movingAverage(oilSeries.value, 7));

function movingAverage(pts: { date: string; price: string }[], win: number) {
  const out: { date: string; price: string }[] = [];
  for (let i = 0; i < pts.length; i++) {
    const j0 = Math.max(0, i - win + 1);
    const slice = pts.slice(j0, i + 1);
    const avg = slice.reduce((s, p) => s + Number(p.price), 0) / slice.length;
    out.push({ date: pts[i].date, price: avg.toFixed(4) });
  }
  return out;
}
</script>

<template>
  <div style="display: grid; gap: 1rem">
    <div class="card" style="display: flex; flex-wrap: wrap; gap: 1rem; align-items: end">
      <label>State (postal)<input v-model="state" maxlength="2" style="width: 4rem" /></label>
      <GradeSelector v-model="grade" />
      <label>
        Benchmark
        <select v-model="benchmark">
          <option value="WTI">WTI</option>
          <option value="BRENT">BRENT</option>
          <option value="OPEC_BASKET">OPEC_BASKET</option>
        </select>
      </label>
      <button type="button" @click="loadCompare()">Reload</button>
    </div>

    <div class="card">
      <h3 style="margin-top: 0">Gas vs crude (normalized scales separate)</h3>
      <TimeSeriesChart
        :series-a="gasSeries"
        :series-b="oilSeries"
        label-a="Retail $/gal"
        label-b="Crude $/bbl"
      />
    </div>

    <div class="card">
      <h3 style="margin-top: 0">7-day moving averages</h3>
      <TimeSeriesChart :series-a="maGas" :series-b="maOil" label-a="Gas MA" label-b="Crude MA" />
    </div>
  </div>
</template>
