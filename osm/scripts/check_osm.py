#!/usr/bin/env python3
"""Check an extracted OSM dataset by loading it into a temporary Oxigraph store."""
import argparse
import gzip
import json
from pathlib import Path

from pyoxigraph import NamedNode, RdfFormat, Store

from extract_osm import (
    BBOXES, CLASS_PARENTS, DATA_GRAPH, DCTERMS, ONT, PROPERTIES, RDF, RDFS,
    ontology_turtle,
)

ONT_GRAPH = "https://example.org/dmkd/osm/graph/ontology"
TEST_GRAPH = "https://example.org/dmkd/osm/graph/validation"
PREFIXES = """
PREFIX osm: <https://example.org/dmkd/osm/ontology/>
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
"""


def count(store, query):
    rows = list(store.query(PREFIXES + query))
    return int(rows[0]["count"].value)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    root = Path(__file__).resolve().parents[1]
    parser.add_argument("data", nargs="?", default=str(root / "data/out/osm.nq.gz"))
    parser.add_argument("--ontology", default=str(root / "ontology/osm.ttl"))
    args = parser.parse_args()

    ontology_path = Path(args.ontology)
    assert ontology_path.read_text(encoding="utf-8") == ontology_turtle(), \
        "ontology.ttl is stale; regenerate with --ontology-out"

    store = Store()
    store.load(path=ontology_path, format=RdfFormat.TURTLE,
               to_graph=NamedNode(ONT_GRAPH))
    with gzip.open(args.data, "rb") as data:
        store.load(input=data, format=RdfFormat.N_QUADS)

    ont_graph = f"<{ONT_GRAPH}>"
    data_graph = f"<{DATA_GRAPH}>"

    features = count(store, f"""
        SELECT (COUNT(DISTINCT ?feature) AS ?count) WHERE {{
            GRAPH {ont_graph} {{ ?type rdfs:subClassOf* osm:Feature }}
            GRAPH {data_graph} {{ ?feature a ?type }}
        }}""")
    assert features > 0, "no features found"

    unknown = count(store, f"""
        SELECT (COUNT(*) AS ?count) WHERE {{
            GRAPH {data_graph} {{ ?feature a ?type }}
            FILTER NOT EXISTS {{ GRAPH {ont_graph} {{ ?type a owl:Class }} }}
        }}""")
    assert unknown == 0, f"{unknown} instances have an undefined class"

    missing = count(store, f"""
        SELECT (COUNT(*) AS ?count) WHERE {{
            GRAPH {ont_graph} {{ ?type rdfs:subClassOf* osm:Feature }}
            GRAPH {data_graph} {{ ?feature a ?type }}
            FILTER NOT EXISTS {{
                GRAPH {data_graph} {{
                    ?feature osm:latitude ?lat ; osm:longitude ?lon ; osm:tags ?tags
                }}
            }}
        }}""")
    assert missing == 0, f"{missing} feature rows are missing point data"

    allowed_predicates = ({iri(RDF + name) for name in ("type",)} |
                          {iri(ONT + name) for name in PROPERTIES} |
                          {iri(RDFS + "label")} |
                          {iri(DCTERMS + name) for name in
                           ("title", "rights", "license", "source")})
    predicates = {row["predicate"].value for row in store.query(f"""
        SELECT DISTINCT ?predicate WHERE {{ GRAPH {data_graph} {{ ?s ?predicate ?o }} }}""")}
    unexpected = predicates - allowed_predicates
    assert not unexpected, f"unexpected predicates: {sorted(unexpected)}"

    coords = list(store.query(PREFIXES + f"""
        SELECT ?feature ?lat ?lon ?tags WHERE {{
            GRAPH {ont_graph} {{ ?type rdfs:subClassOf* osm:Feature }}
            GRAPH {data_graph} {{
                ?feature a ?type ; osm:latitude ?lat ; osm:longitude ?lon ; osm:tags ?tags
            }}
        }}"""))
    for row in coords:
        lat, lon = float(row["lat"].value), float(row["lon"].value)
        assert any(minlat <= lat <= maxlat and minlon <= lon <= maxlon
                   for minlat, minlon, maxlat, maxlon in BBOXES), \
            f"coordinate outside extract boxes: {row['feature'].value}"
        assert isinstance(json.loads(row["tags"].value), dict), \
            f"tags is not a JSON object: {row['feature'].value}"

    roads = count(store, f"""
        SELECT (COUNT(DISTINCT ?feature) AS ?count) WHERE {{
            GRAPH {ont_graph} {{ ?type rdfs:subClassOf* osm:Road }}
            GRAPH {data_graph} {{ ?feature a ?type }}
        }}""")
    assert roads > 0, "subclass query found no roads"

    mixed = count(store, f"""
        SELECT (COUNT(*) AS ?count) WHERE {{
            SELECT ?feature (COUNT(DISTINCT ?type) AS ?types) WHERE {{
                GRAPH {data_graph} {{ ?feature a ?type }}
            }} GROUP BY ?feature HAVING (COUNT(DISTINCT ?type) > 1)
        }}""")
    assert mixed > 0, "no multi-type features found"

    store.load(input=f"""
<https://example.org/test/home> <{ONT}latitude> "25.0478"^^<http://www.w3.org/2001/XMLSchema#double> <{TEST_GRAPH}> .
<https://example.org/test/home> <{ONT}longitude> "121.5170"^^<http://www.w3.org/2001/XMLSchema#double> <{TEST_GRAPH}> .
""".encode(), format=RdfFormat.N_QUADS)
    nearest = list(store.query(PREFIXES + f"""
        SELECT DISTINCT ?shop ?d2 WHERE {{
            GRAPH <{TEST_GRAPH}> {{
                <https://example.org/test/home> osm:latitude ?hlat ; osm:longitude ?hlon .
            }}
            GRAPH {ont_graph} {{ ?type rdfs:subClassOf* osm:Shop }}
            GRAPH {data_graph} {{
                ?shop a ?type ; osm:latitude ?lat ; osm:longitude ?lon .
            }}
            BIND((?lat - ?hlat) * 111.0 AS ?north)
            BIND((?lon - ?hlon) * 101.0 AS ?east)
            BIND(?north * ?north + ?east * ?east AS ?d2)
            FILTER(?d2 < 25.0)
        }} ORDER BY ?d2 LIMIT 3"""))
    assert nearest, "cross-graph distance query found no shops near Taipei Main Station"

    print(f"OK: {features} features, {len(store)} quads, {roads} roads, "
          f"{mixed} multi-type features, nearest shop {nearest[0]['d2'].value} km^2")


def iri(value):
    return value


if __name__ == "__main__":
    main()
