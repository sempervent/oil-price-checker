import { defineStore } from "pinia";
import { ref } from "vue";
import { useApi } from "../composables/useApi";

export type BenchmarkCurrent = {
  benchmark: string;
  price_usd_per_bbl: string;
  observation_date: string;
  source_code: string;
  fetched_at: string | null;
};

export type StatePriceCurrent = {
  state_postal: string;
  state_name: string;
  fuel_grade: string;
  price_per_gallon: string;
  price_date: string;
  source_code: string;
};

export const useDashboardStore = defineStore("dashboard", () => {
  const grade = ref("REGULAR");
  const benchmarks = ref<BenchmarkCurrent[]>([]);
  const statePrices = ref<StatePriceCurrent[]>([]);
  const movers = ref<
    { state_postal: string; state_name: string; change_abs: string; change_pct: string | null }[]
  >([]);
  const loading = ref(false);
  const error = ref<string | null>(null);

  async function refresh() {
    const api = useApi();
    loading.value = true;
    error.value = null;
    try {
      benchmarks.value = await api.get<BenchmarkCurrent[]>("/benchmarks/current");
      statePrices.value = await api.get<StatePriceCurrent[]>(
        `/gas/current?grade=${encodeURIComponent(grade.value)}`,
      );
      movers.value = await api.get(
        `/benchmarks/movers?grade=${encodeURIComponent(grade.value)}&window_days=7`,
      );
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to load dashboard";
    } finally {
      loading.value = false;
    }
  }

  return { grade, benchmarks, statePrices, movers, loading, error, refresh };
});
