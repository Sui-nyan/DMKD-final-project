"""Step-1 checks for the NL->Query foundation: registry, runner, catalog, probes."""
import json
import shutil
import tempfile
from pathlib import Path

from pyoxigraph import Literal, NamedNode, Quad, Store

from nl_query.capabilities import probe_domains
from nl_query.domains import (
    D,
    GRAPH_OPEN_DATA,
    GRAPH_SCHEMA,
    GRAPH_SHARED,
    H,
    OD,
    OSM_DATA,
    OSM_ONTOLOGY,
    domain_graph_iris,
    house_graph,
    resolve_domain,
)
from nl_query.query_runner import (
    DomainUnavailableError,
    QueryExecutionError,
    QueryValidationError,
    run_query,
    validate_query,
)
from nl_query.schema_catalog import build_catalog

RDF = 'http://www.w3.org/1999/02/22-rdf-syntax-ns#'
RDFS = 'http://www.w3.org/2000/01/rdf-schema#'
OWL = 'http://www.w3.org/2002/07/owl#'
XSD = 'http://www.w3.org/2001/XMLSchema#'
checks = 0


def check(condition):
    global checks
    assert condition
    checks += 1


def add(store, graph, subject, predicate, obj):
    s = NamedNode(subject)
    p = NamedNode(predicate)
    if isinstance(obj, tuple):
        if obj[1].startswith('http://') or obj[1].startswith('https://'):
            o = Literal(obj[0], datatype=NamedNode(obj[1]))
        else:
            o = Literal(obj[0], language=obj[1])
    elif obj.startswith('http://') or obj.startswith('https://'):
        o = NamedNode(obj)
    else:
        o = Literal(obj)
    store.add(Quad(s, p, o, NamedNode(graph)))


def build_store(tmp):
    store = Store(str(tmp))
    add(store, GRAPH_SCHEMA, D + 'Thing', RDF + 'type', OWL + 'Class')
    add(store, GRAPH_SCHEMA, D + 'Thing', RDFS + 'label', ('Thing', 'en'))
    add(store, GRAPH_SCHEMA, D + 'Thing', RDFS + 'label', ('物品', 'zh-Hant'))
    add(store, GRAPH_SCHEMA, D + 'Thing', RDFS + 'subClassOf', D + 'Parent')
    add(store, GRAPH_SCHEMA, H + 'house', RDF + 'type', OWL + 'DatatypeProperty')
    add(store, GRAPH_SCHEMA, H + 'house', RDFS + 'label', ('House scope', 'en'))
    add(store, GRAPH_SCHEMA, H + 'house', RDFS + 'domain', D + 'Thing')
    add(store, GRAPH_SCHEMA, H + 'house', RDFS + 'range', XSD + 'string')

    add(store, GRAPH_SHARED, H + 'Listing', RDF + 'type', OWL + 'Class')
    add(store, GRAPH_SHARED, H + 'Listing', RDFS + 'label', ('Housing listing', 'en'))
    add(store, GRAPH_SHARED, H + 'house', RDF + 'type', OWL + 'DatatypeProperty')
    for listing, house in [('L-A01', 'HOUSE-A'), ('L-A02', 'HOUSE-A'), ('L-A03', 'HOUSE-A'), ('L-B01', 'HOUSE-B')]:
        iri = H.replace('#', '/listing/') + listing
        add(store, GRAPH_SHARED, iri, RDF + 'type', H + 'Listing')
        add(store, GRAPH_SHARED, iri, RDFS + 'label', listing)
        add(store, GRAPH_SHARED, iri, H + 'house', house)

    house_a = house_graph('HOUSE-A', 'formal')
    house_b = house_graph('HOUSE-B', 'formal')
    add(store, house_a, 'https://example.org/taya/house-a/REC-1', RDF + 'type', D + 'Oven')
    add(store, house_a, 'https://example.org/taya/house-a/REC-1', RDFS + 'label', ('Oven A', 'en'))
    add(store, house_a, 'https://example.org/taya/house-a/HOUSE-A', RDF + 'type', D + 'TourCollection')
    add(store, house_a, 'https://example.org/taya/house-a/HOUSE-A', D + 'latitude', ('25.0830', XSD + 'decimal'))
    add(store, house_a, 'https://example.org/taya/house-a/HOUSE-A', D + 'longitude', ('121.5680', XSD + 'decimal'))
    add(store, house_b, 'https://example.org/taya/house-b/REC-2', RDF + 'type', D + 'Oven')
    add(store, house_b, 'https://example.org/taya/house-b/REC-2', RDFS + 'label', ('Oven B', 'en'))

    add(store, GRAPH_OPEN_DATA, OD + 'record-1', RDF + 'type', D + 'EnergyRegistration')
    add(store, GRAPH_OPEN_DATA, OD + 'record-1', OD + 'energyGrade', ('1', XSD + 'integer'))
    add(store, GRAPH_OPEN_DATA, OD + 'record-1', OD + 'model', 'TEST-MODEL')
    return store


def rejects(query, allowed=(), exception=QueryValidationError):
    try:
        validate_query(query, allowed)
    except exception:
        return True
    return False


def main():
    global checks
    root = Path(tempfile.mkdtemp())
    try:
        store = build_store(root / 'store')

        # Registry and graph resolution.
        check(resolve_domain('osm') == 'poi_osm')
        check(domain_graph_iris('showroom', 'HOUSE-A', 'showroom') == [house_graph('HOUSE-A', 'showroom')])
        check(domain_graph_iris('listings', 'HOUSE-A') == [GRAPH_SHARED])
        check(domain_graph_iris('poi_osm') == [OSM_ONTOLOGY, OSM_DATA])
        check(domain_graph_iris('showroom_osm', 'HOUSE-A', 'formal') ==
              [house_graph('HOUSE-A', 'formal'), OSM_ONTOLOGY, OSM_DATA])
        check(domain_graph_iris('nearby', 'HOUSE-A', 'showroom') ==
              [house_graph('HOUSE-A', 'showroom'), OSM_ONTOLOGY, OSM_DATA])
        try:
            domain_graph_iris('showroom_osm')
        except ValueError:
            checks += 1
        else:
            raise AssertionError('showroom_osm without house scope was accepted')
        check(domain_graph_iris('legal') == [])
        try:
            domain_graph_iris('showroom')
        except ValueError:
            checks += 1
        else:
            raise AssertionError('showroom without house scope was accepted')

        # Bounded multi-graph runner and house isolation.
        listing_query = (
            'PREFIX h: <' + H + '>\n'
            'SELECT ?listing WHERE {\n'
            '  ?listing a h:Listing .\n'
            '  ?listing h:house "HOUSE-A" .\n'
            '} ORDER BY ?listing'
        )
        result = run_query(listing_query, 'listings', house='HOUSE-A', store=store, limit=2)
        check(result['kind'] == 'SELECT' and len(result['result']['results']['bindings']) == 2)
        check(result['truncated'] is True and result['graphs'] == [GRAPH_SHARED])
        all_a = run_query(listing_query, 'listings', house='HOUSE-A', store=store)
        values = [row['listing']['value'] for row in all_a['result']['results']['bindings']]
        check(len(values) == 3 and all(value.endswith(('L-A01', 'L-A02', 'L-A03')) for value in values))

        # Listings require the house predicate and the scoped literal.
        no_filter = 'PREFIX h: <' + H + '> SELECT ?l WHERE { ?l a h:Listing . }'
        try:
            run_query(no_filter, 'listings', house='HOUSE-A', store=store)
        except QueryValidationError:
            checks += 1
        else:
            raise AssertionError('listing query without house filter was accepted')
        wrong_house = (
            'PREFIX h: <' + H + '>\n'
            'SELECT ?l WHERE { ?l a h:Listing . ?l h:house "HOUSE-B" . }'
        )
        try:
            run_query(wrong_house, 'listings', house='HOUSE-A', store=store)
        except QueryValidationError:
            checks += 1
        else:
            raise AssertionError('listing query with wrong house value was accepted')

        # Explicit graph clauses cannot escape scope; default graph is house-scoped.
        house_b = house_graph('HOUSE-B', 'formal')
        try:
            run_query('ASK { GRAPH <' + house_b + '> { ?s ?p ?o } }', 'showroom', house='HOUSE-A', store=store)
        except QueryValidationError:
            checks += 1
        else:
            raise AssertionError('cross-house GRAPH clause was accepted')
        own = run_query('ASK { <https://example.org/taya/house-a/REC-1> ?p ?o }', 'showroom', house='HOUSE-A', store=store)
        other = run_query('ASK { <https://example.org/taya/house-b/REC-2> ?p ?o }', 'showroom', house='HOUSE-A', store=store)
        check(own['result']['boolean'] is True and other['result']['boolean'] is False)
        explicit_energy = run_query(
            'ASK { GRAPH <' + GRAPH_OPEN_DATA + '> { ?s ?p ?o } }', 'energy', store=store)
        check(explicit_energy['result']['boolean'] is True)

        # Unsafe query forms are rejected before execution.
        for unsafe in [
            'DELETE WHERE { ?s ?p ?o }',
            'SELECT * WHERE { SERVICE <http://example.org/> { ?s ?p ?o } }',
            'SELECT * FROM <https://example.org/taya/graph/HOUSE-B> WHERE { ?s ?p ?o }',
            'CONSTRUCT { ?s ?p ?o } WHERE { ?s ?p ?o }',
            'DESCRIBE <https://example.org/taya/house-a/REC-1>',
        ]:
            check(rejects(unsafe))
        check(rejects('SELECT ?s WHERE { ?s ?p ?o } ' + ' ' * 12000))

        # Unavailable domains fail explicitly.
        try:
            run_query('ASK { ?s ?p ?o }', 'legal', store=store)
        except DomainUnavailableError:
            checks += 1
        else:
            raise AssertionError('legal domain was queryable without data')
        try:
            run_query('SELECT ?x WHERE {', 'energy', store=store)
        except QueryExecutionError:
            checks += 1
        else:
            raise AssertionError('invalid SPARQL syntax did not raise execution error')

        # Schema catalog contains declared and observed terms with labels/domains.
        catalog = build_catalog(store=store, house='HOUSE-A')
        listing_class = next(item for item in catalog['classes'] if item['iri'] == H + 'Listing')
        check(listing_class['labels'].get('en') == 'Housing listing')
        check('listings' in listing_class['knowledgeDomains'])
        thing = next(item for item in catalog['classes'] if item['iri'] == D + 'Thing')
        check('物品' in thing['labels'].values() and thing['parents'] == [D + 'Parent'])
        house_property = next(item for item in catalog['properties'] if item['iri'] == H + 'house')
        check(house_property['declared'] is True and house_property['kind'] == 'datatype')
        check(house_property['rdfsDomains'] == [D + 'Thing'])
        energy_grade = next(item for item in catalog['properties'] if item['iri'] == OD + 'energyGrade')
        check(energy_grade['declared'] is False and energy_grade['kind'] == 'datatype')
        check('energy' in energy_grade['knowledgeDomains'])

        # Capability probes distinguish available, not loaded, ontology-only and unavailable.
        probe = probe_domains('HOUSE-A', 'formal', store=store)
        domains = probe['domains']
        check(domains['showroom']['status'] == 'available' and domains['showroom']['queryable'])
        check(domains['listings']['status'] == 'available' and domains['listings']['evidence']['listingCount'] == 3)
        check(domains['energy']['status'] == 'available' and domains['energy']['evidence']['registrationCount'] == 1)
        check(domains['poi_osm']['status'] == 'not_loaded' and not domains['poi_osm']['queryable'])
        check(domains['legal']['status'] == 'ontology_only' and not domains['legal']['queryable'])
        check(domains['housing_stats']['status'] == 'unavailable' and not domains['housing_stats']['queryable'])

        check(domains['showroom_osm']['status'] == 'not_loaded' and not domains['showroom_osm']['queryable'])
        add(store, OSM_ONTOLOGY, 'https://example.org/dmkd/osm/ontology/Cafe', RDF + 'type', OWL + 'Class')
        add(store, OSM_DATA, 'https://www.openstreetmap.org/node/1', RDF + 'type', 'https://example.org/dmkd/osm/ontology/Cafe')
        add(store, OSM_DATA, 'https://www.openstreetmap.org/node/1',
            'https://example.org/dmkd/osm/ontology/latitude', ('25.0831', XSD + 'decimal'))
        add(store, OSM_DATA, 'https://www.openstreetmap.org/node/1',
            'https://example.org/dmkd/osm/ontology/longitude', ('121.5681', XSD + 'decimal'))
        probe = probe_domains('HOUSE-A', 'formal', store=store)
        check(probe['domains']['poi_osm']['status'] == 'available' and probe['domains']['poi_osm']['queryable'])
        check(probe['domains']['showroom_osm']['status'] == 'available' and
              probe['domains']['showroom_osm']['queryable'] and
              probe['domains']['showroom_osm']['evidence']['showroomLocated'])

        # Nearby-amenity query joins showroom coordinates to OSM features.
        nearby_query = (
            'PREFIX dom: <' + D + '>\n'
            'PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>\n'
            'PREFIX osm: <https://example.org/dmkd/osm/ontology/>\n'
            'SELECT ?shop ?distance2 WHERE {\n'
            '  ?house a dom:TourCollection ; dom:latitude ?hlat ; dom:longitude ?hlon .\n'
            '  GRAPH <' + OSM_ONTOLOGY + '> { ?type rdfs:subClassOf* osm:Cafe . }\n'
            '  GRAPH <' + OSM_DATA + '> { ?shop a ?type ; osm:latitude ?lat ; osm:longitude ?lon . }\n'
            '  BIND((?lat - ?hlat) * 111.0 AS ?north)\n'
            '  BIND((?lon - ?hlon) * 101.0 AS ?east)\n'
            '  BIND(?north * ?north + ?east * ?east AS ?distance2)\n'
            '} ORDER BY ?distance2'
        )
        nearby = run_query(nearby_query, 'showroom_osm', house='HOUSE-A', mode='formal', store=store)
        rows = nearby['result']['results']['bindings']
        check(len(rows) == 1 and rows[0]['shop']['value'] == 'https://www.openstreetmap.org/node/1')
        check(float(rows[0]['distance2']['value']) < 1.0)
    finally:
        shutil.rmtree(root, ignore_errors=True)
    print(json.dumps({'passed': True, 'checks': checks, 'store': 'temporary'}))


if __name__ == '__main__':
    main()
