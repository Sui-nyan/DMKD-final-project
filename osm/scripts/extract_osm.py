#!/usr/bin/env python3
"""OSM PBF -> flat CSVs, one file per layer.

Layers can be run together or separately: --layers places,coast,lines,areas.

shortcut: way centroid/midpoint is the mean of its vertices, not area-weighted.
Roads and buildings are small enough for distance queries; switch to polygon
geometry if exact shapes matter.
"""
import argparse
import csv
import os
import sys

import osmium

# tag key -> allowed values (None = keep every value of that key)
POI_TAGS = {
    "amenity": None,
    "shop": None,
    "tourism": None,
    "leisure": None,
    "office": None,
    "healthcare": None,
    "public_transport": None,
    "railway": {"station", "halt", "tram_stop", "subway_entrance"},
    "highway": {"bus_stop", "crossing", "traffic_signals", "street_lamp"},
}

ROAD_CLASSES = {
    "motorway", "trunk", "primary", "secondary", "tertiary",
    "motorway_link", "trunk_link", "primary_link", "secondary_link", "tertiary_link",
    "residential", "unclassified", "living_street", "service", "pedestrian",
    "footway", "path", "steps", "cycleway",
}
RAIL_CLASSES = {"rail", "subway", "light_rail", "narrow_gauge", "tram"}
WATER_CLASSES = {"river", "stream", "canal", "drain", "ditch"}

AREA_TAGS = {
    "building": None,
    "landuse": {
        "residential", "commercial", "retail", "industrial", "construction",
        "farmland", "forest", "cemetery", "religious", "military", "village_green",
    },
    "leisure": {"park", "playground", "garden", "pitch", "sports_centre"},
    "natural": {"water", "wood", "wetland"},
}

LAYERS = ("places", "coast", "lines", "areas")

COLUMNS = {
    "places": ["osm_id", "name", "category", "subtype", "lat", "lon"],
    "coast": ["osm_id", "lat", "lon"],
    "lines": [
        "osm_id", "kind", "subtype", "name", "maxspeed", "lanes", "surface",
        "sidewalk", "lit", "bridge", "tunnel", "lat", "lon",
    ],
    "areas": ["osm_id", "kind", "subtype", "name", "levels", "height", "lat", "lon"],
}


def classify_poi(tags):
    for key, allowed in POI_TAGS.items():
        value = tags.get(key)
        if value and (allowed is None or value in allowed):
            return key, value
    return None


def classify_line(tags):
    for key, allowed in (("highway", ROAD_CLASSES), ("railway", RAIL_CLASSES), ("waterway", WATER_CLASSES)):
        value = tags.get(key)
        if value in allowed:
            kind = {"highway": "road", "railway": "rail", "waterway": "water"}[key]
            return kind, value
    return None


def classify_area(tags):
    for key, allowed in AREA_TAGS.items():
        value = tags.get(key)
        if value and (allowed is None or value in allowed):
            return key, value
    return None


def parse_bbox(text):
    parts = [float(p) for p in text.split(",")]
    if len(parts) != 4:
        raise argparse.ArgumentTypeError("bbox must be minlat,minlon,maxlat,maxlon")
    return tuple(parts)


def centroid(way):
    pts = [(n.location.lat, n.location.lon) for n in way.nodes if n.location.valid()]
    if not pts:
        return None
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def number(tags, key, cast=float):
    try:
        return cast(str(tags.get(key, "")).replace("m", "").strip())
    except ValueError:
        return ""


class Extract(osmium.SimpleHandler):
    def __init__(self, layers, bbox, writers):
        super().__init__()
        self.layers = layers
        self.bbox = bbox
        self.writers = writers
        self.coast_refs = set()

    def in_bbox(self, lat, lon):
        if not self.bbox:
            return True
        minlat, minlon, maxlat, maxlon = self.bbox
        return minlat <= lat <= maxlat and minlon <= lon <= maxlon

    def node(self, n):
        if "places" not in self.layers or not n.location.valid():
            return
        lat, lon = n.location.lat, n.location.lon
        if not self.in_bbox(lat, lon):
            return
        kind = classify_poi(n.tags)
        if kind:
            self.writers["places"].writerow(
                [n.id, n.tags.get("name", ""), kind[0], kind[1], lat, lon]
            )

    def way(self, w):
        tags = w.tags
        # coastline stays full-extent (no bbox), same as before
        if "coast" in self.layers and tags.get("natural") == "coastline":
            for n in w.nodes:
                if n.location.valid() and n.ref not in self.coast_refs:
                    self.coast_refs.add(n.ref)
                    self.writers["coast"].writerow([n.ref, n.location.lat, n.location.lon])

        if "lines" in self.layers:
            kind = classify_line(tags)
            if kind:
                center = centroid(w)
                if center and self.in_bbox(*center):
                    self.writers["lines"].writerow([
                        w.id, kind[0], kind[1], tags.get("name", ""),
                        tags.get("maxspeed", ""), number(tags, "lanes", int),
                        tags.get("surface", ""), tags.get("sidewalk", ""),
                        tags.get("lit", ""), tags.get("bridge", ""),
                        tags.get("tunnel", ""), center[0], center[1],
                    ])

        if "areas" in self.layers:
            kind = classify_area(tags)
            if kind:
                center = centroid(w)
                if center and self.in_bbox(*center):
                    self.writers["areas"].writerow([
                        w.id, kind[0], kind[1], tags.get("name", ""),
                        number(tags, "building:levels", int),
                        number(tags, "height", float),
                        center[0], center[1],
                    ])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pbf")
    ap.add_argument("--out-dir", default="data/out")
    ap.add_argument(
        "--bbox",
        type=parse_bbox,
        help="minlat,minlon,maxlat,maxlon to keep places/lines/areas (coastline is always full)",
    )
    ap.add_argument(
        "--layers",
        default=",".join(LAYERS),
        help="comma-separated subset of: " + ",".join(LAYERS),
    )
    args = ap.parse_args()

    layers = [name.strip() for name in args.layers.split(",") if name.strip()]
    unknown = set(layers) - set(LAYERS)
    if unknown:
        ap.error(f"unknown layers: {', '.join(sorted(unknown))}")

    os.makedirs(args.out_dir, exist_ok=True)
    files = {name: open(os.path.join(args.out_dir, f"{name}.csv"), "w", newline="") for name in layers}
    writers = {}
    for name, f in files.items():
        writers[name] = csv.writer(f)
        writers[name].writerow(COLUMNS[name])

    # locations=True gives way nodes their coordinates; costs memory, drops second pass
    Extract(layers, args.bbox, writers).apply_file(args.pbf, locations=True)

    for f in files.values():
        f.close()
    for name in layers:
        print(f"{name} -> {os.path.join(args.out_dir, name + '.csv')}")


if __name__ == "__main__":
    sys.exit(main())
