<script setup lang="ts">
import { onMounted, ref } from "vue";
import { useRoute } from "vue-router";
import GradeSelector from "../components/GradeSelector.vue";
import TimeSeriesChart from "../components/TimeSeriesChart.vue";
import { useApi } from "../composables/useApi";

const route = useRoute();
const api = useApi();
const grade = ref("REGULAR");
const series = ref<{ date: string; price: string }[]>([]);

async function load() {
  const postal = String(route.params.postal).toUpperCase();
  series.value = await api.get(`/gas/historical?state=${postal}&grade=${grade.value}`);
}

onMounted(load);
</script>

<template>
  <div class="card">
    <h2>State {{ route.params.postal }}</h2>
    <div style="margin: 1rem 0">
      <GradeSelector v-model="grade" />
      <button type="button" style="margin-left: 0.5rem" @click="load()">Load</button>
    </div>
    <TimeSeriesChart :series-a="series" label-a="Retail" />
  </div>
</template>
