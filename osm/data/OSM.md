# OSM layers for the home-buying questions

Source: `data/taiwan-261207.osm.pbf` -> `scripts/extract_osm.py` -> `data/out/*.csv`.

© OpenStreetMap contributors, ODbL 1.0. The CSVs are the intermediate format for
the project's RDF/SPARQL store (Oxigraph); nothing loads them yet.

```sh
uv run --with osmium scripts/extract_osm.py data/taiwan-261207.osm.pbf \
  --bbox 24.9,121.4,25.2,121.7 --layers places,coast,lines,areas
```

`--bbox` limits `places`/`lines`/`areas` (coastline is always full extent). `--layers` accepts any subset (each layer writes its own CSV). One pass with `locations=True`, ~2 min for the full PBF (64 MB RAM peak here).

| File | Class | Columns | OSM tags | Answers |
| --- | --- | --- | --- | --- |
| `places.csv` | `Place` | osm_id, name, category, subtype, lat, lon | `amenity`, `shop`, `tourism`, `leisure`, `office`, `healthcare`, `public_transport`, `railway` station/subway_entrance, `highway` bus_stop/crossing/traffic_signals/street_lamp | `shops` (supermarket, convenience, hardware), `transit` (bus stop, MRT entrance, YouBike), `area-safety` (crossings, signals, lamps), `garbage` / `area-parking` (recycling, parking) |
| `coast.csv` | `CoastPoint` | osm_id, lat, lon | `natural=coastline` | distance to coast |
| `lines.csv` | `Line` | osm_id, kind, subtype, name, maxspeed, lanes, surface, sidewalk, lit, bridge, tunnel, lat, lon | `highway` road/footway classes, `railway` rail/subway/light_rail/tram, `waterway` river/stream/canal/drain | `ambient-noise` (source list + class + maxspeed), `area-safety` (footways, lit, sidewalk) |
| `areas.csv` | `Area` | osm_id, kind, subtype, name, levels, height, lat, lon | `building`, `landuse` (industrial, construction, residential, …), `leisure` (park, playground), `natural` (water, wood, wetland) | `original-10` (adjacent building massing), `development` (construction land proxy), green space |

## Limits

- Noise and safety are **proxies** (what is nearby and how big), not measured dBA or traffic counts.
- Commute times, bus route numbers, official flood/slope hazards (DS-16/18) and development permits are not in OSM; they stay refused or require the other sources.
- Locations are vertex-mean centroids, not polygons; a building's centroid is not its footprint edge.
- Indoor questions (rooms, daylight orientation, temperature, humidity, defects, lease terms) are covered by the branch data, not OSM.
