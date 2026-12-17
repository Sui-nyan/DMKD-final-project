#!/usr/bin/env python3
"""OSM PBF -> typed N-Quads (one named graph) for Oxigraph/SPARQL.

shortcut: each feature gets one representative point (mean of its vertices),
not polygon geometry. Distances computed from it are estimates; add geometry
when exact shapes or extents matter.
"""
import argparse
import gzip
import hashlib
import io
import json
import os
import re
import sys
from datetime import date
from pathlib import Path

import osmium

ONT = "https://example.org/dmkd/osm/ontology/"
DATA_GRAPH = "https://example.org/dmkd/osm/graph/data"
DATASET = "https://example.org/dmkd/osm/dataset"
# Taipei showroom plus Taichung showroom regions.
BBOXES = ((24.9, 121.4, 25.2, 121.7), (24.1, 120.6, 24.2, 120.7))
XML = "http://www.w3.org/XML/1998/namespace"
RDF = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
XSD = "http://www.w3.org/2001/XMLSchema#"
OWL = "http://www.w3.org/2002/07/owl#"
RDFS = "http://www.w3.org/2000/01/rdf-schema#"
DCTERMS = "http://purl.org/dc/terms/"


def _under(parent, names):
    for name in names.split():
        CLASS_PARENTS[name] = parent


CLASS_PARENTS = {"Feature": (), "Dataset": ()}
_under("Feature", "PointOfInterest AreaFeature TransportFeature Coastline")
_under("PointOfInterest", "Amenity Shop Tourism Leisure Office Healthcare PublicTransport StreetFurniture")
_under("AreaFeature", "Building LandUse GreenSpace WaterBody")
_under("TransportFeature", "Road RailLine")
_under("Feature", "Waterway")

_under("Amenity", "Cafe Restaurant FastFood Bar Pub PlaceOfWorship Parking BicycleParking "
        "BicycleRental Recycling WasteBasket Toilets Bank FuelStation School Kindergarten "
        "Library PoliceStation PostOffice Marketplace Cinema Theatre CommunityCentre "
        "VendingMachine Bench Shelter")
_under("Shop", "Supermarket ConvenienceStore HardwareShop Bakery Butcher Greengrocer "
        "ClothingShop FurnitureShop ElectronicsShop BicycleShop BookShop Chemist Florist "
        "Hairdresser Laundry PetShop SportsShop ToyShop DepartmentStore ShoppingCentre "
        "WholesaleShop")
_under("Tourism", "Hotel GuestHouse Hostel Motel Museum Attraction Viewpoint Gallery Campsite")
_under("Leisure", "SportsCentre FitnessCentre SwimmingPool Stadium")
_under("GreenSpace", "Park Playground Garden SportsPitch DogPark Woodland Wetland")
_under("Office", "CompanyOffice GovernmentOffice EstateAgent FinancialOffice InsuranceOffice "
        "LawyerOffice EducationalInstitution CoworkingSpace")
_under("Healthcare", "Doctor Dentist Physiotherapist")
_under("PublicTransport", "BusStop RailwayStation TramStop SubwayEntrance Halt "
        "PublicTransportStation Platform StopPosition")
_under("StreetFurniture", "PedestrianCrossing TrafficSignals StreetLamp")
_under("Road", "Motorway TrunkRoad PrimaryRoad SecondaryRoad TertiaryRoad MotorwayLink "
        "TrunkLink PrimaryLink SecondaryLink TertiaryLink ResidentialRoad UnclassifiedRoad "
        "LivingStreet ServiceRoad PedestrianStreet Footway Path Steps Cycleway")
_under("RailLine", "Railway Subway LightRail NarrowGaugeRail TramLine")
_under("Waterway", "River Stream Canal Drain Ditch")
_under("LandUse", "ResidentialLand CommercialLand RetailLand IndustrialLand ConstructionSite "
        "Farmland ForestLand CemeteryLand ReligiousLand MilitaryLand VillageGreen")

# These are semantically both leisure facilities and public amenities.
for name in ("Hospital", "Clinic", "Pharmacy"):
    CLASS_PARENTS[name] = ("Healthcare", "Amenity")
for name in ("Park", "Playground", "Garden", "SportsPitch", "DogPark"):
    CLASS_PARENTS[name] = ("Leisure", "GreenSpace")

AMENITY = {name.lower(): name for name in (
    "Cafe Restaurant FastFood Bar Pub PlaceOfWorship Parking BicycleParking BicycleRental "
    "Recycling WasteBasket Toilets Bank FuelStation Hospital Clinic Pharmacy School "
    "Kindergarten Library PoliceStation PostOffice Marketplace Cinema Theatre "
    "CommunityCentre VendingMachine Bench Shelter").split()}
AMENITY["fast_food"] = "FastFood"
AMENITY["place_of_worship"] = "PlaceOfWorship"
AMENITY["bicycle_parking"] = "BicycleParking"
AMENITY["bicycle_rental"] = "BicycleRental"
AMENITY["waste_basket"] = "WasteBasket"
AMENITY["fuel"] = "FuelStation"
AMENITY["post_office"] = "PostOffice"
AMENITY["community_centre"] = "CommunityCentre"
AMENITY["vending_machine"] = "VendingMachine"
AMENITY.update({"police": "PoliceStation", "doctors": "Doctor", "dentist": "Dentist"})

SHOP = {name.lower().removesuffix("shop"): name for name in (
    "Supermarket ConvenienceStore HardwareShop Bakery Butcher Greengrocer ClothingShop "
    "FurnitureShop ElectronicsShop BicycleShop BookShop Chemist Florist Hairdresser "
    "Laundry PetShop SportsShop ToyShop DepartmentStore ShoppingCentre WholesaleShop"
).split()}
SHOP.update({"convenience": "ConvenienceStore", "hardware": "HardwareShop",
             "clothes": "ClothingShop", "furniture": "FurnitureShop",
             "electronics": "ElectronicsShop", "bicycle": "BicycleShop",
             "books": "BookShop", "pet": "PetShop", "sports": "SportsShop",
             "toys": "ToyShop", "department_store": "DepartmentStore",
             "mall": "ShoppingCentre", "wholesale": "WholesaleShop"})

TOURISM = {
    "hotel": "Hotel", "guest_house": "GuestHouse", "hostel": "Hostel",
    "motel": "Motel", "museum": "Museum", "attraction": "Attraction",
    "viewpoint": "Viewpoint", "gallery": "Gallery", "camp_site": "Campsite",
}
LEISURE = {
    "park": "Park", "playground": "Playground", "garden": "Garden",
    "pitch": "SportsPitch", "sports_centre": "SportsCentre",
    "fitness_centre": "FitnessCentre", "swimming_pool": "SwimmingPool",
    "stadium": "Stadium", "dog_park": "DogPark",
}
OFFICE = {
    "company": "CompanyOffice", "government": "GovernmentOffice",
    "estate_agent": "EstateAgent", "financial": "FinancialOffice",
    "insurance": "InsuranceOffice", "lawyer": "LawyerOffice",
    "educational_institution": "EducationalInstitution",
    "coworking": "CoworkingSpace",
}
HEALTHCARE = {
    "doctor": "Doctor", "clinic": "Clinic", "dentist": "Dentist",
    "pharmacy": "Pharmacy", "hospital": "Hospital",
    "physiotherapist": "Physiotherapist",
}
PUBLIC_TRANSPORT = {
    "station": "PublicTransportStation", "platform": "Platform",
    "stop_position": "StopPosition",
}
RAILWAY_POI = {
    "station": "RailwayStation", "halt": "Halt", "tram_stop": "TramStop",
    "subway_entrance": "SubwayEntrance",
}
HIGHWAY_POI = {
    "bus_stop": "BusStop", "crossing": "PedestrianCrossing",
    "traffic_signals": "TrafficSignals", "street_lamp": "StreetLamp",
}
ROAD = {
    "motorway": "Motorway", "trunk": "TrunkRoad", "primary": "PrimaryRoad",
    "secondary": "SecondaryRoad", "tertiary": "TertiaryRoad",
    "motorway_link": "MotorwayLink", "trunk_link": "TrunkLink",
    "primary_link": "PrimaryLink", "secondary_link": "SecondaryLink",
    "tertiary_link": "TertiaryLink", "residential": "ResidentialRoad",
    "unclassified": "UnclassifiedRoad", "living_street": "LivingStreet",
    "service": "ServiceRoad", "pedestrian": "PedestrianStreet",
    "footway": "Footway", "path": "Path", "steps": "Steps",
    "cycleway": "Cycleway",
}
RAIL = {
    "rail": "Railway", "subway": "Subway", "light_rail": "LightRail",
    "narrow_gauge": "NarrowGaugeRail", "tram": "TramLine",
}
WATERWAY = {
    "river": "River", "stream": "Stream", "canal": "Canal",
    "drain": "Drain", "ditch": "Ditch",
}
LANDUSE = {
    "residential": "ResidentialLand", "commercial": "CommercialLand",
    "retail": "RetailLand", "industrial": "IndustrialLand",
    "construction": "ConstructionSite", "farmland": "Farmland",
    "forest": "ForestLand", "cemetery": "CemeteryLand",
    "religious": "ReligiousLand", "military": "MilitaryLand",
    "village_green": "VillageGreen",
}
NATURAL = {"water": "WaterBody", "wood": "Woodland", "wetland": "Wetland",
           "coastline": "Coastline"}

# property -> (domain, range)
PROPERTIES = {
    "tags": ("Feature", "rdf:JSON"),
    "latitude": ("Feature", "xsd:double"),
    "longitude": ("Feature", "xsd:double"),
    "maxSpeedKmh": ("Road", "xsd:double"),
    "lanes": ("Road", "xsd:integer"),
    "surface": ("Road", "xsd:string"),
    "sidewalk": ("Road", "xsd:string"),
    "lit": ("Feature", "xsd:boolean"),
    "bridge": ("Feature", "xsd:boolean"),
    "tunnel": ("Feature", "xsd:boolean"),
    "buildingLevels": ("Building", "xsd:integer"),
    "heightM": ("Building", "xsd:double"),
    "sourceFile": ("Dataset", "xsd:string"),
    "sourceSha256": ("Dataset", "xsd:string"),
    "extractBBox": ("Dataset", "xsd:string"),
    "generator": ("Dataset", "xsd:string"),
    "snapshotDate": ("Dataset", "xsd:date"),
}


def ontology_turtle():
    lines = [
        "@prefix osm: <" + ONT + "> .",
        "@prefix owl: <" + OWL + "> .",
        "@prefix rdf: <" + RDF + "> .",
        "@prefix rdfs: <" + RDFS + "> .",
        "@prefix xsd: <" + XSD + "> .",
        "",
        "osm:ontology a owl:Ontology ;",
        '    rdfs:label "DMKD OpenStreetMap ontology" ;',
        '    owl:versionInfo "0.1.0" .',
    ]
    for name in sorted(CLASS_PARENTS):
        label = re.sub(r"(?<!^)(?=[A-Z])", " ", name).lower()
        lines.append("")
        lines.append(f"osm:{name} a owl:Class ;")
        body = [f'    rdfs:label "{label}"']
        parents = (CLASS_PARENTS[name],) if isinstance(CLASS_PARENTS[name], str) else CLASS_PARENTS[name]
        if parents:
            body.append("    rdfs:subClassOf " + ",\n        ".join(f"osm:{p}" for p in parents))
        lines.append(" ;\n".join(body) + " .")
    for name in sorted(PROPERTIES):
        domain, range_ = PROPERTIES[name]
        lines.extend([
            "",
            f"osm:{name} a owl:DatatypeProperty ;",
            f"    rdfs:domain osm:{domain} ;",
            f"    rdfs:range {range_} .",
        ])
    return "\n".join(lines) + "\n"


def tag_dict(tags):
    return {tag.k: tag.v for tag in tags}


def classify(tags):
    classes = set()
    amenity = tags.get("amenity")
    if amenity:
        classes.add(AMENITY.get(amenity, "Amenity"))
    shop = tags.get("shop")
    if shop:
        classes.add(SHOP.get(shop, "Shop"))
    tourism = tags.get("tourism")
    if tourism:
        classes.add(TOURISM.get(tourism, "Tourism"))
    leisure = tags.get("leisure")
    if leisure:
        classes.add(LEISURE.get(leisure, "Leisure"))
    office = tags.get("office")
    if office:
        classes.add(OFFICE.get(office, "Office"))
    healthcare = tags.get("healthcare")
    if healthcare:
        classes.add(HEALTHCARE.get(healthcare, "Healthcare"))
    public_transport = tags.get("public_transport")
    if public_transport:
        classes.add(PUBLIC_TRANSPORT.get(public_transport, "PublicTransport"))

    railway = tags.get("railway")
    if railway in RAILWAY_POI:
        classes.add(RAILWAY_POI[railway])
    elif railway in RAIL:
        classes.add(RAIL[railway])
    highway = tags.get("highway")
    if highway in HIGHWAY_POI:
        classes.add(HIGHWAY_POI[highway])
    elif highway in ROAD:
        classes.add(ROAD[highway])
    waterway = tags.get("waterway")
    if waterway in WATERWAY:
        classes.add(WATERWAY[waterway])

    if tags.get("building"):
        classes.add("Building")
    if tags.get("landuse") in LANDUSE:
        classes.add(LANDUSE[tags["landuse"]])
    if tags.get("natural") in NATURAL:
        classes.add(NATURAL[tags["natural"]])
    return classes


def bbox() -> str:
    return ";".join(",".join(str(v) for v in box) for box in BBOXES)


def in_bbox(lat, lon):
    return any(minlat <= lat <= maxlat and minlon <= lon <= maxlon
               for minlat, minlon, maxlat, maxlon in BBOXES)


def number(tags, key, cast, minimum=None):
    try:
        value = cast(tags[key].strip())
    except (KeyError, ValueError):
        return None
    if value != value or (minimum is not None and value < minimum):
        return None
    return value


def boolean(tags, key):
    value = tags.get(key)
    if value == "yes":
        return "true"
    if value == "no":
        return "false"
    return None


def speed_kmh(tags):
    match = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*(km/h|kmh|mph)?\s*",
                         tags.get("maxspeed", ""), re.IGNORECASE)
    if not match:
        return None
    value = float(match.group(1))
    if match.group(2) and match.group(2).lower() == "mph":
        value *= 1.609344
    return repr(value)


def height_m(tags):
    match = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*m?\s*", tags.get("height", ""),
                         re.IGNORECASE)
    return repr(float(match.group(1))) if match else None


def escape(text):
    out = []
    for char in text:
        if char == "\\":
            out.append("\\\\")
        elif char == '"':
            out.append('\\"')
        elif char == "\n":
            out.append("\\n")
        elif char == "\r":
            out.append("\\r")
        elif char == "\t":
            out.append("\\t")
        elif ord(char) < 32:
            out.append(f"\\u{ord(char):04x}")
        else:
            out.append(char)
    return "".join(out)


def literal(value, datatype=None, lang=None):
    suffix = f"@{lang}" if lang else f"^^<{datatype}>" if datatype else ""
    return f'"{escape(value)}"{suffix}'


def iri(value):
    return f"<{value}>"


class Writer:
    def __init__(self, stream):
        self.stream = stream

    def triple(self, subject, predicate, obj):
        self.stream.write(f"{subject} {predicate} {obj} <{DATA_GRAPH}> .\n")

    def feature(self, kind, osm_id, tags, lat, lon):
        classes = classify(tags)
        if not classes:
            return False
        subject = iri(f"https://www.openstreetmap.org/{kind}/{osm_id}")
        statements = [(iri(RDF + "type"), iri(ONT + name)) for name in sorted(classes)]
        statements.extend([
            (iri(ONT + "latitude"), literal(repr(lat), XSD + "double")),
            (iri(ONT + "longitude"), literal(repr(lon), XSD + "double")),
            (iri(ONT + "tags"), literal(
                json.dumps(dict(sorted(tags.items())), ensure_ascii=False,
                           separators=(",", ":")), RDF + "JSON")),
        ])
        labels = set()
        for key, value in tags.items():
            if key == "name" and value:
                labels.add(literal(value))
            elif key.startswith("name:") and value:
                lang = key[5:].replace("_", "-")
                if re.fullmatch(r"[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*", lang):
                    labels.add(literal(value, lang=lang))
        statements.extend((iri(RDFS + "label"), label) for label in sorted(labels))

        if classes & set(ROAD.values()):
            for key, property_name, value, datatype in (
                ("maxspeed", "maxSpeedKmh", speed_kmh(tags), XSD + "double"),
                ("lanes", "lanes", number(tags, "lanes", int, 0), XSD + "integer"),
                ("surface", "surface", tags.get("surface") or None, XSD + "string"),
                ("sidewalk", "sidewalk", tags.get("sidewalk") or None, XSD + "string"),
            ):
                if value is not None:
                    statements.append((iri(ONT + property_name),
                                       literal(str(value), datatype)))
        if "Building" in classes:
            for property_name, value, datatype in (
                ("buildingLevels", number(tags, "building:levels", int, 0), XSD + "integer"),
                ("heightM", height_m(tags), XSD + "double"),
            ):
                if value is not None:
                    statements.append((iri(ONT + property_name),
                                       literal(str(value), datatype)))
        for key in ("lit", "bridge", "tunnel"):
            value = boolean(tags, key)
            if value is not None:
                statements.append((iri(ONT + key), literal(value, XSD + "boolean")))

        for predicate, obj in statements:
            self.triple(subject, predicate, obj)
        return True


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def write_metadata(writer, pbf, source_url, snapshot):
    subject = iri(DATASET)
    statements = [
        (iri(RDF + "type"), iri(ONT + "Dataset")),
        (iri(DCTERMS + "title"), literal("OpenStreetMap extract (Taipei and Taichung)")),
        (iri(DCTERMS + "rights"), literal("© OpenStreetMap contributors")),
        (iri(DCTERMS + "license"), iri("https://opendatacommons.org/licenses/odbl/1-0/")),
        (iri(ONT + "sourceFile"), literal(os.path.basename(pbf))),
        (iri(ONT + "sourceSha256"), literal(sha256(pbf))),
        (iri(ONT + "extractBBox"), literal(bbox())),
        (iri(ONT + "generator"), literal("osm/scripts/extract_osm.py")),
    ]
    if source_url:
        statements.append((iri(DCTERMS + "source"), iri(source_url)))
    if snapshot:
        statements.append((iri(ONT + "snapshotDate"), literal(snapshot, XSD + "date")))
    for predicate, obj in statements:
        writer.triple(subject, predicate, obj)


class Extract(osmium.SimpleHandler):
    def __init__(self, writer):
        super().__init__()
        self.writer = writer
        self.count = 0

    def node(self, node):
        location = node.location
        if not location.valid() or not in_bbox(location.lat, location.lon):
            return
        tags = tag_dict(node.tags)
        if self.writer.feature("node", node.id, tags, location.lat, location.lon):
            self.count += 1

    def way(self, way):
        tags = tag_dict(way.tags)
        if not classify(tags):
            return
        points = [(node.location.lat, node.location.lon) for node in way.nodes
                  if node.location.valid()]
        if not points:
            return
        lat = sum(p[0] for p in points) / len(points)
        lon = sum(p[1] for p in points) / len(points)
        if not in_bbox(lat, lon):
            return
        if self.writer.feature("way", way.id, tags, lat, lon):
            self.count += 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pbf")
    root = Path(__file__).resolve().parents[1]
    parser.add_argument("--out", default=str(root / "data/out/osm.nq.gz"))
    parser.add_argument("--source-url", help="where this PBF snapshot can be fetched")
    parser.add_argument("--snapshot-date", type=date.fromisoformat,
                        help="source snapshot date, YYYY-MM-DD")
    parser.add_argument("--ontology-out", help="write the ontology Turtle here")
    args = parser.parse_args()

    if args.ontology_out:
        os.makedirs(os.path.dirname(args.ontology_out) or ".", exist_ok=True)
        with open(args.ontology_out, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(ontology_turtle())

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "wb") as raw:
        with gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as gz:
            with io.TextIOWrapper(gz, encoding="utf-8", newline="\n") as stream:
                writer = Writer(stream)
                write_metadata(writer, args.pbf, args.source_url,
                               args.snapshot_date.isoformat() if args.snapshot_date else None)
                extract = Extract(writer)
                extract.apply_file(args.pbf, locations=True)
    print(f"{extract.count} features -> {args.out}")


if __name__ == "__main__":
    sys.exit(main())
