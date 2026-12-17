"""Runtime capability probes: which ontology domains are queryable right now."""
from kg_store import HOUSES, reader
from publication import MODES
from .domains import (
    DOMAINS,
    D,
    H,
    OSM_DATA,
    OSM_ONTOLOGY,
    domain_graph_iris,
)
from .query_runner import run_query


def _graph_values(store):
    return {graph.value for graph in store.named_graphs()}


def _count(result):
    rows = result['result'].get('results', {}).get('bindings', [])
    if not rows:
        return 0
    value = rows[0].get('count', {}).get('value', '0')
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return 0


def _probe_data_domain(domain_id, house, mode, store):
    graphs = domain_graph_iris(domain_id, house=house, mode=mode)
    if domain_id == 'showroom':
        result = run_query('ASK { ?s ?p ?o }', domain_id, house=house, mode=mode, store=store)
        has_data = bool(result['result'].get('boolean'))
        if not has_data:
            return 'not_loaded', False, 'Showroom graph is loaded but empty', {}
        return 'available', True, None, {'hasTriples': True}
    if domain_id == 'listings':
        query = (
            'PREFIX h: <' + H + '>\n'
            'SELECT (COUNT(DISTINCT ?listing) AS ?count) WHERE {\n'
            '  ?listing a h:Listing .\n'
            '  ?listing h:house "' + house + '" .\n'
            '}'
        )
        result = run_query(query, domain_id, house=house, mode=mode, store=store)
        count = _count(result)
        if count == 0:
            return 'not_loaded', False, 'No listings found in house scope', {'listingCount': 0}
        return 'available', True, None, {'listingCount': count}
    if domain_id == 'energy':
        query = (
            'SELECT (COUNT(DISTINCT ?record) AS ?count) WHERE {\n'
            '  ?record a <' + D + 'EnergyRegistration> .\n'
            '}'
        )
        result = run_query(query, domain_id, house=house, mode=mode, store=store)
        count = _count(result)
        if count == 0:
            return 'not_loaded', False, 'Energy catalog graph is loaded but empty', {'registrationCount': 0}
        return 'available', True, None, {'registrationCount': count}
    if domain_id == 'poi_osm':
        ontology = run_query(
            'ASK { GRAPH <' + OSM_ONTOLOGY + '> { ?s ?p ?o } }',
            domain_id, store=store,
        )
        data = run_query(
            'ASK { GRAPH <' + OSM_DATA + '> { ?s ?p ?o } }',
            domain_id, store=store,
        )
        ontology_present = bool(ontology['result'].get('boolean'))
        data_present = bool(data['result'].get('boolean'))
        evidence = {'ontologyLoaded': ontology_present, 'dataLoaded': data_present}
        if not (ontology_present and data_present):
            return 'not_loaded', False, 'OSM ontology and data graphs are not both loaded', evidence
        return 'available', True, None, evidence
    if domain_id == 'showroom_osm':
        ontology = run_query(
            'ASK { GRAPH <' + OSM_ONTOLOGY + '> { ?s ?p ?o } }',
            domain_id, house=house, mode=mode, store=store,
        )
        data = run_query(
            'ASK { GRAPH <' + OSM_DATA + '> { ?s ?p ?o } }',
            domain_id, house=house, mode=mode, store=store,
        )
        location = run_query(
            'SELECT ?lat ?lon WHERE { ?house <' + D + 'latitude> ?lat ; <' + D + 'longitude> ?lon . } LIMIT 1',
            domain_id, house=house, mode=mode, store=store,
        )
        ontology_present = bool(ontology['result'].get('boolean'))
        data_present = bool(data['result'].get('boolean'))
        located = bool(location['result']['results']['bindings'])
        evidence = {'ontologyLoaded': ontology_present, 'dataLoaded': data_present, 'showroomLocated': located}
        if not (ontology_present and data_present):
            return 'not_loaded', False, 'OSM ontology and data graphs are not both loaded', evidence
        if not located:
            return 'not_loaded', False, 'Showroom address coordinates are not loaded', evidence
        return 'available', True, None, evidence
    return 'unavailable', False, 'No capability probe implemented', {}


def probe_domains(house='HOUSE-A', mode='formal', store=None):
    if house not in HOUSES:
        raise ValueError('Unknown house')
    if mode not in MODES:
        raise ValueError('Invalid publication mode')
    active = reader() if store is None else store
    existing = _graph_values(active)
    results = {}
    for domain_id, definition in DOMAINS.items():
        capability = definition['capability']
        if capability != 'data':
            results[domain_id] = {
                'status': capability,
                'queryable': False,
                'capability': capability,
                'graphs': [],
                'presentGraphs': [],
                'reason': definition.get('limitation'),
                'evidence': {},
            }
            continue
        graphs = domain_graph_iris(domain_id, house=house, mode=mode)
        present = [graph for graph in graphs if graph in existing]
        missing = [graph for graph in graphs if graph not in existing]
        if missing:
            reason = 'Expected graph(s) not loaded: ' + ', '.join(missing)
            if definition.get('limitation'):
                reason += '. ' + definition['limitation']
            results[domain_id] = {
                'status': 'not_loaded',
                'queryable': False,
                'capability': capability,
                'graphs': graphs,
                'presentGraphs': present,
                'reason': reason,
                'evidence': {'missingGraphs': missing},
            }
            continue
        status, queryable, reason, evidence = _probe_data_domain(
            domain_id, house, mode, active)
        results[domain_id] = {
            'status': status,
            'queryable': queryable,
            'capability': capability,
            'graphs': graphs,
            'presentGraphs': present,
            'reason': reason,
            'evidence': evidence,
        }
    return {'houseId': house, 'mode': mode, 'domains': results}
