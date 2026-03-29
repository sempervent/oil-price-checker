<script setup lang="ts">
import * as d3 from "d3";
import { feature } from "topojson-client";
import type { Topology } from "topojson-specification";
import { onMounted, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { useApi } from "../composables/useApi";
import { NAME_TO_POSTAL } from "../data/stateNames";

const props = defineProps<{ grade: string }>();
const host = ref<HTMLDivElement | null>(null);
const router = useRouter();

type MapResponse = {
  type: "FeatureCollection";
  features: {
    properties: { name: string; postal: string; price: string | null };
  }[];
};

async function loadTopo(): Promise<Topology> {
  const local = "/data/states-10m.json";
  let res = await fetch(local, { cache: "force-cache" });
  if (!res.ok) {
    res = await fetch("https://cdn.jsdelivr.net/npm/us-atlas@3.0.1/states-10m.json");
  }
  return (await res.json()) as Topology;
}

async function draw() {
  if (!host.value) return;
  const api = useApi();
  const mapData = await api.get<MapResponse>(`/map/states?grade=${encodeURIComponent(props.grade)}`);
  const priceByName = new Map<string, number>();
  const postalByName = new Map<string, string>();
  for (const f of mapData.features) {
    const key = f.properties.name.toLowerCase();
    postalByName.set(key, f.properties.postal);
    if (f.properties.price) {
      priceByName.set(key, Number.parseFloat(f.properties.price));
    }
  }

  const topo = await loadTopo();
  const states = feature(topo, topo.objects.states) as GeoJSON.FeatureCollection;

  const width = host.value.clientWidth || 900;
  const height = Math.round(width * 0.62);
  d3.select(host.value).selectAll("svg").remove();
  d3.select(host.value).selectAll("div.tooltip").remove();
  const svg = d3
    .select(host.value)
    .append("svg")
    .attr("viewBox", `0 0 ${width} ${height}`)
    .attr("width", "100%")
    .attr("height", height);

  const projection = d3.geoAlbersUsa().fitSize([width, height], states);
  const path = d3.geoPath(projection);
  const values = Array.from(priceByName.values());
  const [min, max] = values.length ? (d3.extent(values) as [number, number]) : [3, 5];
  const color = d3.scaleSequential(d3.interpolateYlOrRd).domain([min, max || min + 0.01]);

  const tip = d3
    .select(host.value)
    .append("div")
    .attr("class", "tooltip")
    .style("position", "absolute")
    .style("pointer-events", "none")
    .style("background", "rgba(15,20,25,0.92)")
    .style("border", "1px solid rgba(255,255,255,0.12)")
    .style("padding", "0.35rem 0.5rem")
    .style("border-radius", "8px")
    .style("font-size", "0.8rem")
    .style("opacity", "0");

  svg
    .append("g")
    .selectAll("path")
    .data(states.features)
    .join("path")
    .attr("d", (d) => path(d as GeoJSON.Feature) ?? "")
    .attr("stroke", "rgba(255,255,255,0.12)")
    .attr("fill", (d) => {
      const nm = String((d.properties as { name?: string }).name ?? "").toLowerCase();
      const p = priceByName.get(nm);
      return p != null && !Number.isNaN(p) ? String(color(p)) : "rgba(255,255,255,0.06)";
    })
    .on("mousemove", (event, d) => {
      const nm = String((d.properties as { name?: string }).name ?? "").toLowerCase();
      const price = priceByName.get(nm);
      const postal = postalByName.get(nm) ?? NAME_TO_POSTAL[nm] ?? "";
      tip
        .style("opacity", "1")
        .style("left", `${event.offsetX + 12}px`)
        .style("top", `${event.offsetY + 12}px`)
        .html(
          `<div><strong>${(d.properties as { name?: string }).name ?? ""}</strong></div>` +
            `<div>${price != null ? `$${price.toFixed(3)}` : "no price"}</div>` +
            `<div style="color:#9db0c8">${postal}</div>`,
        );
    })
    .on("mouseleave", () => tip.style("opacity", "0"))
    .on("click", (_event, d) => {
      const nm = String((d.properties as { name?: string }).name ?? "").toLowerCase();
      const postal = postalByName.get(nm) ?? NAME_TO_POSTAL[nm];
      if (postal) router.push(`/states/${postal}`);
    });

  const legend = svg.append("g").attr("transform", `translate(16,${height - 70})`);
  const legendScale = d3.scaleLinear().domain([min, max || min + 0.01]).range([0, 180]);
  const legendAxis = d3.axisBottom(legendScale).ticks(4).tickFormat((d) => `$${d}`);
  legend.append("g").call(legendAxis as never);
  legend
    .selectAll("rect")
    .data(d3.range(0, 180))
    .join("rect")
    .attr("x", (d) => d)
    .attr("y", -10)
    .attr("width", 1)
    .attr("height", 10)
    .attr("fill", (d) => String(color(legendScale.invert(d))));
}

onMounted(draw);
watch(
  () => props.grade,
  () => {
    void draw();
  },
);
</script>

<template>
  <div ref="host" style="position: relative; width: 100%; min-height: 420px"></div>
</template>
