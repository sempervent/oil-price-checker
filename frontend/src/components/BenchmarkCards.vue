<script setup lang="ts">
import type { BenchmarkCurrent } from "../stores/dashboard";

defineProps<{ items: BenchmarkCurrent[] }>();
</script>

<template>
  <div class="card-grid">
    <div v-for="b in items" :key="b.benchmark" class="card">
      <div style="color: var(--muted); font-size: 0.85rem">{{ b.benchmark }}</div>
      <div style="font-size: 1.6rem; font-weight: 700">${{ b.price_usd_per_bbl }} / bbl</div>
      <div style="color: var(--muted); font-size: 0.8rem">as of {{ b.observation_date }}</div>
      <div style="margin-top: 0.35rem; font-size: 0.75rem">source: {{ b.source_code }}</div>
    </div>
  </div>
</template>
