<script setup lang="ts">
import * as d3 from "d3";
import { onMounted, ref, watch } from "vue";

const props = defineProps<{
  seriesA: { date: string; price: string }[];
  seriesB?: { date: string; price: string }[];
  labelA?: string;
  labelB?: string;
}>();

const host = ref<HTMLDivElement | null>(null);

function draw() {
  if (!host.value) return;
  const margin = { top: 16, right: 24, bottom: 32, left: 48 };
  const width = host.value.clientWidth || 800;
  const height = 320;
  const innerW = width - margin.left - margin.right;
  const innerH = height - margin.top - margin.bottom;

  const parse = (d: string) => new Date(d);
  const all = [
    ...props.seriesA.map((d) => ({ t: parse(d.date), v: Number(d.price), s: "a" as const })),
    ...(props.seriesB ?? []).map((d) => ({ t: parse(d.date), v: Number(d.price), s: "b" as const })),
  ].filter((d) => !Number.isNaN(d.v));

  d3.select(host.value).selectAll("svg").remove();
  if (!all.length) return;

  const svg = d3
    .select(host.value)
    .append("svg")
    .attr("width", "100%")
    .attr("viewBox", `0 0 ${width} ${height}`);

  const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

  const x = d3
    .scaleTime()
    .domain(d3.extent(all, (d) => d.t) as [Date, Date])
    .range([0, innerW]);
  const y = d3
    .scaleLinear()
    .domain(d3.extent(all, (d) => d.v) as [number, number])
    .nice()
    .range([innerH, 0]);

  const line = d3
    .line<{ t: Date; v: number }>()
    .x((d) => x(d.t))
    .y((d) => y(d.v))
    .curve(d3.curveMonotoneX);

  g.append("g")
    .attr("transform", `translate(0,${innerH})`)
    .call(d3.axisBottom(x).ticks(6).tickFormat(d3.timeFormat("%b %d") as never));

  g.append("g").call(d3.axisLeft(y).ticks(5));

  const aPts = all.filter((d) => d.s === "a");
  const bPts = all.filter((d) => d.s === "b");

  if (aPts.length) {
    g.append("path")
      .datum(aPts)
      .attr("fill", "none")
      .attr("stroke", "#3dd6c6")
      .attr("stroke-width", 2)
      .attr("d", line as never);
  }
  if (bPts.length) {
    g.append("path")
      .datum(bPts)
      .attr("fill", "none")
      .attr("stroke", "#ffb86b")
      .attr("stroke-width", 2)
      .attr("stroke-dasharray", "4 3")
      .attr("d", line as never);
  }

  g.append("text")
    .attr("x", 0)
    .attr("y", -4)
    .attr("fill", "#9db0c8")
    .attr("font-size", "0.75rem")
    .text(`${props.labelA ?? "A"} / ${props.labelB ?? "B"}`);
}

onMounted(draw);
watch(
  () => [props.seriesA, props.seriesB],
  () => draw(),
  { deep: true },
);
</script>

<template>
  <div ref="host" style="width: 100%"></div>
</template>
