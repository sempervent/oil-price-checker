# Bundled map data (optional)

For offline/air-gapped deployments, place **TopoJSON** here as `states-10m.json`.

From the repo root:

```bash
make vendor-map
```

The choropleth loads `/data/states-10m.json` first, then falls back to the jsDelivr CDN.
