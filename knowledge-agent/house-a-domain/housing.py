"""Read-only listing retrieval for the recommendation feature.

The checked-in showroom store does not currently contain listing facts. This
module defines the small RDF contract documented in docs/kg-listing-contract.md
and returns a 503-style ``ListingUnavailable`` until a listing graph is loaded.
It never invents fallback listing facts from showroom observations.
"""
import json
import re

from pyoxigraph import NamedNode, QueryResultsFormat

from kg_store import BASE, HOUSES, SnapshotError, reader

H = "https://example.org/dmkd/housing#"
LISTING_PREFIX = "https://example.org/dmkd/housing/listing/"
LISTING_ID = re.compile(r"[A-Za-z0-9_-]{1,80}")
FEATURES = (
    "parking",
    "elevator",
    "balcony",
    "renovated",
    "furnished",
    "petFriendly",
    "nearMrt",
)
INCLUSIONS = ("managementFee", "utilities", "parking")
INTENTS = ("buy", "rent")
AVAILABILITY = ("available", "unavailable", "unknown")
FACT_STATUS = ("confirmed", "estimated", "unknown")


class ListingUnavailable(OSError):
    """The service has no queryable listing graph to serve."""


class ListingStale(OSError):
    """The KG snapshot is stale or its publication boundary passed."""


def _graphs(house):
    # Match kg_store.build: house graphs are keyed by HOUSE-A / HOUSE-B.
    return [
        NamedNode(BASE + "graph/shared"),
        NamedNode(BASE + "graph/" + house + "/formal"),
    ]


def _query(house, query):
    if house not in HOUSES:
        raise ValueError("Unknown house")
    graphs = _graphs(house)
    try:
        store = reader()
        result = store.query(query, default_graph=graphs, named_graphs=graphs)
        try:
            payload = result.serialize(format=QueryResultsFormat.JSON)
        finally:
            del result
    except SnapshotError as error:
        raise ListingStale("Listing snapshot is stale; rebuild the KG views") from error
    except (ValueError, OSError) as error:
        raise ListingUnavailable("Listing graph is not available") from error
    return json.loads(payload)["results"]["bindings"]


def _require_listings(house):
    rows = _query(
        house,
        f"SELECT ?listing WHERE {{ ?listing a <{H}Listing> }} LIMIT 1",
    )
    if not rows:
        raise ListingUnavailable("Listing graph is not loaded")


def _cell(row, name):
    value = row.get(name)
    return value.get("value") if isinstance(value, dict) else None


def _number(text):
    if text is None:
        return None
    try:
        value = float(text)
    except ValueError:
        return None
    if not value == value or value in (float("inf"), float("-inf")):
        return None
    return int(value) if value.is_integer() else value


def _boolean(text):
    if text in ("true", "True", "1"):
        return True
    if text in ("false", "False", "0"):
        return False
    return None


def _intent_filter(intent):
    if intent is None:
        return ""
    if intent not in INTENTS:
        raise ValueError("Invalid intent")
    return f' FILTER(!BOUND(?listingIntent) || ?listingIntent = "{intent}")'


def _house_filter(house):
    # Listings tagged with another house are invisible in this scope.
    return f' FILTER(!BOUND(?listingHouse) || ?listingHouse = "{house}")'


def _listing_subselect(house, intent, limit_clause, listing_id=None):
    if listing_id is not None:
        return (
            "{ SELECT DISTINCT ?listing WHERE { VALUES ?listing { <"
            + listing_id
            + "> } } }"
        )
    return (
        "{ SELECT DISTINCT ?listing WHERE {\n"
        "      ?listing a h:Listing ; rdfs:label ?listingLabel .\n"
        "      OPTIONAL { ?listing h:intent ?listingIntent }\n"
        "      OPTIONAL { ?listing h:house ?listingHouse }"
        + _intent_filter(intent)
        + _house_filter(house)
        + "\n    } ORDER BY STR(?listing) "
        + limit_clause
        + " }"
    )


def _facts_query(house, intent, limit_clause, listing_id=None):
    return (
        "PREFIX h: <" + H + ">\n"
        "PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>\n"
        "SELECT ?listing ?label ?labelLang ?intent ?priceAmount ?currency ?period "
        "?include ?location ?bedrooms ?bathrooms ?squareFeet ?availability "
        "?featureCode ?featurePresent ?tourId ?tourUrl ?summary ?lastVerified "
        "?sourceId ?factStatus WHERE {\n  "
        + _listing_subselect(house, intent, limit_clause, listing_id)
        + "\n"
        "  ?listing a h:Listing .\n"
        "  OPTIONAL { ?listing h:intent ?intent }\n"
        "  OPTIONAL { ?listing rdfs:label ?label . BIND(LANG(?label) AS ?labelLang) }\n"
        "  OPTIONAL { ?listing h:priceAmount ?priceAmount }\n"
        "  OPTIONAL { ?listing h:currency ?currency }\n"
        "  OPTIONAL { ?listing h:period ?period }\n"
        "  OPTIONAL { ?listing h:priceIncludes ?include }\n"
        "  OPTIONAL { ?listing h:location ?location }\n"
        "  OPTIONAL { ?listing h:bedrooms ?bedrooms }\n"
        "  OPTIONAL { ?listing h:bathrooms ?bathrooms }\n"
        "  OPTIONAL { ?listing h:squareFeet ?squareFeet }\n"
        "  OPTIONAL { ?listing h:availability ?availability }\n"
        "  OPTIONAL { ?listing h:feature ?feature . "
        "OPTIONAL { ?feature h:code ?featureCode } "
        "OPTIONAL { ?feature h:present ?featurePresent } }\n"
        "  OPTIONAL { ?listing h:tourId ?tourId }\n"
        "  OPTIONAL { ?listing h:tourUrl ?tourUrl }\n"
        "  OPTIONAL { ?listing h:summary ?summary }\n"
        "  OPTIONAL { ?listing h:lastVerified ?lastVerified }\n"
        "  OPTIONAL { ?listing h:sourceId ?sourceId }\n"
        "  OPTIONAL { ?listing h:factStatus ?factStatus }\n"
        "  OPTIONAL { ?listing h:house ?listingHouse }\n"
        + _house_filter(house)
        + "\n}"
    )


def _raw_entries(rows):
    entries = {}
    for row in rows:
        listing = _cell(row, "listing")
        if not listing:
            continue
        entry = entries.setdefault(
            listing,
            {
                "labels": {},
                "plainLabels": set(),
                "includes": set(),
                "features": {},
                "tourId": None,
                "tourUrl": None,
                "sourceId": None,
                "lastVerified": None,
                "factStatus": None,
                "scalars": {},
            },
        )
        label = _cell(row, "label")
        if label is not None:
            lang = _cell(row, "labelLang")
            if lang:
                entry["labels"]["zh-TW" if lang.startswith("zh") else lang] = label
            else:
                entry["plainLabels"].add(label)
        for scalar in (
            "intent",
            "location",
            "availability",
            "summary",
        ):
            value = _cell(row, scalar)
            if value is not None and scalar not in entry["scalars"]:
                entry["scalars"][scalar] = value
        for scalar in ("priceAmount", "currency", "period", "bedrooms", "bathrooms", "squareFeet"):
            value = _cell(row, scalar)
            if value is not None and scalar not in entry["scalars"]:
                entry["scalars"][scalar] = value
        include = _cell(row, "include")
        if include is not None:
            entry["includes"].add(include)
        code = _cell(row, "featureCode")
        present = _boolean(_cell(row, "featurePresent"))
        if code in FEATURES and present is not None:
            entry["features"][code] = present
        for field in ("tourId", "tourUrl", "sourceId", "lastVerified", "factStatus"):
            value = _cell(row, field)
            if value is not None and entry[field] is None:
                if field == "tourUrl" and value.startswith("https://tour.istaging.com/"):
                    value = value.replace("https://tour.istaging.com/", "https://livetour.istaging.com/", 1)
                entry[field] = value
    return entries


def _candidate(listing, entry):
    scalars = entry["scalars"]
    option = {"id": listing}
    if entry["labels"]:
        option["title"] = entry["labels"]
    elif entry["plainLabels"]:
        option["title"] = sorted(entry["plainLabels"])[0]
    else:
        return None

    price_amount = _number(scalars.get("priceAmount"))
    currency = scalars.get("currency")
    if price_amount is not None and currency:
        price = {"amount": price_amount, "currency": currency}
        if scalars.get("period") in ("total", "month"):
            price["period"] = scalars["period"]
        if entry["includes"]:
            if "none" in entry["includes"]:
                price["includes"] = []
            else:
                price["includes"] = [
                    item for item in INCLUSIONS if item in entry["includes"]
                ]
        option["price"] = price

    if scalars.get("location"):
        option["location"] = scalars["location"]
    if scalars.get("summary"):
        option["summary"] = scalars["summary"]
    if entry["tourUrl"]:
        option["tourUrl"] = entry["tourUrl"]

    attributes = {}
    for key in ("bedrooms", "bathrooms", "squareFeet"):
        value = _number(scalars.get(key))
        if value is not None:
            attributes[key] = value
    if attributes:
        option["attributes"] = attributes

    candidate = {"option": option}
    if scalars.get("intent") in INTENTS:
        candidate["intent"] = scalars["intent"]
    if scalars.get("availability") in AVAILABILITY:
        candidate["availability"] = scalars["availability"]
    if entry["features"]:
        candidate["features"] = {
            feature: entry["features"][feature]
            for feature in FEATURES
            if feature in entry["features"]
        }
    provenance = {}
    if entry["sourceId"]:
        provenance["sourceId"] = entry["sourceId"]
    if entry["lastVerified"]:
        provenance["verifiedAt"] = entry["lastVerified"]
    if entry["factStatus"] in FACT_STATUS:
        provenance["factStatus"] = entry["factStatus"]
    if provenance:
        candidate["provenance"] = provenance

    tour = None
    if entry["tourUrl"]:
        tour = {
            "url": entry["tourUrl"],
            "embedUrl": entry["tourUrl"],
            "provider": "istaging",
        }
        if entry["tourId"]:
            tour["tourId"] = entry["tourId"]
    return candidate, tour


def candidates(house, intent=None, limit=200):
    if house not in HOUSES:
        raise ValueError("Unknown house")
    if not isinstance(limit, int) or not 1 <= limit <= 200:
        raise ValueError("limit must be between 1 and 200")
    _require_listings(house)
    rows = _query(house, _facts_query(house, intent, f"LIMIT {int(limit)}"))
    entries = _raw_entries(rows)
    items = []
    for listing, entry in entries.items():
        parsed = _candidate(listing, entry)
        if parsed is not None:
            items.append(parsed[0])

    total_query = (
        "PREFIX h: <" + H + ">\n"
        "PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>\n"
        "SELECT (COUNT(DISTINCT ?listing) AS ?total) WHERE {\n"
        "  ?listing a h:Listing ; rdfs:label ?label .\n"
        "  OPTIONAL { ?listing h:intent ?listingIntent }\n"
        "  OPTIONAL { ?listing h:house ?listingHouse }"
        + _intent_filter(intent)
        + _house_filter(house)
        + "\n}"
    )
    total_rows = _query(house, total_query)
    total = _number(_cell(total_rows[0], "total")) if total_rows else 0
    return {"items": items, "total": int(total or 0)}


def listing(house, listing_id):
    if house not in HOUSES:
        raise ValueError("Unknown house")
    if not isinstance(listing_id, str) or not listing_id.startswith(LISTING_PREFIX):
        raise ValueError("Invalid listing id")
    local_id = listing_id[len(LISTING_PREFIX):]
    if not LISTING_ID.fullmatch(local_id):
        raise ValueError("Invalid listing id")
    _require_listings(house)
    rows = _query(house, _facts_query(house, None, "", listing_id))
    entries = _raw_entries(rows)
    entry = entries.get(listing_id)
    if entry is None:
        return {"candidate": None, "tour": None}

    parsed = _candidate(listing_id, entry)
    if parsed is None:
        return {"candidate": None, "tour": None}
    candidate, tour = parsed
    return {"candidate": candidate, "tour": tour}
