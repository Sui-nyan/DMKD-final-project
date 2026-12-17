"""Schema catalog extracted from the live RDF store for schema-discovery reasoning."""
import re

from kg_store import BASE, NamedNode, reader, query_json
from .domains import (
    DOMAINS,
    GRAPH_OPEN_DATA,
    GRAPH_SCHEMA,
    GRAPH_SHARED,
    OSM_DATA,
    OSM_ONTOLOGY,
    PREFIXES,
    house_graph,
)

RDF_TYPE = 'http://www.w3.org/1999/02/22-rdf-syntax-ns#type'
RDFS_LABEL = 'http://www.w3.org/2000/01/rdf-schema#label'
RDFS_SUBCLASS = 'http://www.w3.org/2000/01/rdf-schema#subClassOf'
OWL_CLASS = 'http://www.w3.org/2002/07/owl#Class'
RDFS_CLASS = 'http://www.w3.org/2000/01/rdf-schema#Class'
STANDARD_PROPERTIES = (
    (RDF_TYPE, 'property', 'type'),
    (RDFS_LABEL, 'datatype', 'label'),
    (RDFS_SUBCLASS, 'object', 'subclass of'),
)
PROPERTY_KINDS = {
    'http://www.w3.org/2002/07/owl#ObjectProperty': 'object',
    'http://www.w3.org/2002/07/owl#DatatypeProperty': 'datatype',
    'http://www.w3.org/1999/02/22-rdf-syntax-ns#Property': 'property',
}

SCOPE_QUERY = '''
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT DISTINCT ?g ?c ?label ?parent WHERE {
  GRAPH ?g {
    { ?c a owl:Class } UNION { ?c a rdfs:Class }
    OPTIONAL { ?c rdfs:label ?label }
    OPTIONAL { ?c rdfs:subClassOf ?parent . FILTER(isIRI(?parent)) }
  }
}
'''

PROPERTY_QUERY = '''
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT DISTINCT ?g ?p ?kind ?label ?domain ?range ?parent WHERE {
  GRAPH ?g {
    VALUES ?kind {
      <http://www.w3.org/2002/07/owl#ObjectProperty>
      <http://www.w3.org/2002/07/owl#DatatypeProperty>
      <http://www.w3.org/1999/02/22-rdf-syntax-ns#Property>
    }
    ?p a ?kind .
    OPTIONAL { ?p rdfs:label ?label }
    OPTIONAL { ?p rdfs:domain ?domain . FILTER(isIRI(?domain)) }
    OPTIONAL { ?p rdfs:range ?range . FILTER(isIRI(?range)) }
    OPTIONAL { ?p rdfs:subPropertyOf ?parent . FILTER(isIRI(?parent)) }
  }
}
'''

OBSERVED_PROPERTY_QUERY = '''
SELECT ?g ?p (MAX(?isLiteral) AS ?literal) WHERE {
  GRAPH ?g {
    ?s ?p ?o .
    BIND(IF(isLiteral(?o), 1, 0) AS ?isLiteral)
    FILTER(!STRSTARTS(STR(?p), "http://www.w3.org/1999/02/22-rdf-syntax-ns#"))
    FILTER(!STRSTARTS(STR(?p), "http://www.w3.org/2000/01/rdf-schema#"))
    FILTER(!STRSTARTS(STR(?p), "http://www.w3.org/2002/07/owl#"))
  }
} GROUP BY ?g ?p LIMIT 800
'''


def _graph_values(store):
    return {graph.value for graph in store.named_graphs()}


def _cell(row, name, default=None):
    value = row.get(name)
    return value.get('value', default) if isinstance(value, dict) else default


def _language(row, key='label'):
    cell = row.get(key)
    if not isinstance(cell, dict):
        return 'plain'
    return cell.get('xml:lang') or cell.get('lang') or 'plain'


def _domain_for_graph(graph):
    if graph == GRAPH_SCHEMA:
        return ['schema']
    if graph == GRAPH_SHARED:
        return ['listings']
    if graph == GRAPH_OPEN_DATA:
        return ['energy']
    if graph in {OSM_ONTOLOGY, OSM_DATA}:
        return ['poi_osm', 'showroom_osm']
    if graph.startswith(BASE + 'graph/HOUSE-') and graph.rsplit('/', 1)[-1] in {'formal', 'showroom'}:
        return ['showroom', 'showroom_osm']
    return []


def scope_graph_iris(house='HOUSE-A', mode='formal'):
    return [
        GRAPH_SCHEMA,
        GRAPH_SHARED,
        house_graph(house, mode),
        GRAPH_OPEN_DATA,
        OSM_ONTOLOGY,
        OSM_DATA,
    ]


def _union_domains(graphs):
    domains = set()
    for graph in graphs:
        domains.update(_domain_for_graph(graph))
    return sorted(domains)


def _select(store, query, graphs):
    nodes = [NamedNode(graph) for graph in graphs]
    return query_json(query, nodes[0], allowed=nodes, store=store)['results']['bindings']


def build_catalog(store=None, house='HOUSE-A', mode='formal'):
    active = reader() if store is None else store
    wanted = scope_graph_iris(house, mode)
    existing = _graph_values(active)
    graphs = [graph for graph in wanted if graph in existing]
    classes = {}
    properties = {}

    if graphs:
        for row in _select(active, SCOPE_QUERY, graphs):
            iri = _cell(row, 'c')
            if not iri:
                continue
            entry = classes.setdefault(iri, {
                'iri': iri,
                'labels': {},
                'parents': set(),
                'graphs': set(),
            })
            entry['graphs'].add(_cell(row, 'g'))
            parent = _cell(row, 'parent')
            if parent:
                entry['parents'].add(parent)
            label = _cell(row, 'label')
            if label is not None:
                entry['labels'].setdefault(_language(row), label)

        for row in _select(active, PROPERTY_QUERY, graphs):
            iri = _cell(row, 'p')
            if not iri:
                continue
            entry = properties.setdefault(iri, {
                'iri': iri,
                'kind': PROPERTY_KINDS.get(_cell(row, 'kind'), 'property'),
                'labels': {},
                'rdfsDomains': set(),
                'rdfsRanges': set(),
                'parents': set(),
                'graphs': set(),
                'declared': True,
            })
            entry['graphs'].add(_cell(row, 'g'))
            for key, target in (
                ('domain', 'rdfsDomains'),
                ('range', 'rdfsRanges'),
                ('parent', 'parents'),
            ):
                value = _cell(row, key)
                if value:
                    entry[target].add(value)
            label = _cell(row, 'label')
            if label is not None:
                entry['labels'].setdefault(_language(row), label)

        data_graphs = [graph for graph in graphs if graph not in {GRAPH_SCHEMA, OSM_ONTOLOGY}]
        if data_graphs:
            for row in _select(active, OBSERVED_PROPERTY_QUERY, data_graphs):
                iri = _cell(row, 'p')
                if not iri:
                    continue
                entry = properties.setdefault(iri, {
                    'iri': iri,
                    'kind': 'datatype' if _cell(row, 'literal') == '1' else 'object',
                    'labels': {},
                    'rdfsDomains': set(),
                    'rdfsRanges': set(),
                    'parents': set(),
                    'graphs': set(),
                    'declared': False,
                })
                entry['graphs'].add(_cell(row, 'g'))

    for iri, kind, label in STANDARD_PROPERTIES:
        properties.setdefault(iri, {
            'iri': iri,
            'kind': kind,
            'labels': {'en': label},
            'rdfsDomains': set(),
            'rdfsRanges': set(),
            'parents': set(),
            'graphs': set(),
            'declared': False,
        })

    class_list = []
    for entry in sorted(classes.values(), key=lambda item: item['iri']):
        entries = sorted(entry['graphs'])
        class_list.append({
            'iri': entry['iri'],
            'labels': entry['labels'],
            'parents': sorted(entry['parents']),
            'graphs': entries,
            'knowledgeDomains': _union_domains(entries),
        })
    property_list = []
    for entry in sorted(properties.values(), key=lambda item: item['iri']):
        entries = sorted(entry['graphs'])
        property_list.append({
            'iri': entry['iri'],
            'kind': entry['kind'],
            'labels': entry['labels'],
            'rdfsDomains': sorted(entry['rdfsDomains']),
            'rdfsRanges': sorted(entry['rdfsRanges']),
            'parents': sorted(entry['parents']),
            'graphs': entries,
            'knowledgeDomains': _union_domains(entries),
            'declared': entry['declared'],
        })

    return {
        'scope': {'houseId': house, 'mode': mode},
        'graphs': [
            {'iri': graph, 'domains': _domain_for_graph(graph)}
            for graph in graphs
        ],
        'prefixes': dict(PREFIXES),
        'classes': class_list,
        'properties': property_list,
    }


def _search_text(question, intent_plan):
    parts = [question]
    for entity in intent_plan.get('entities') or []:
        parts.append(entity.get('text', ''))
    for relationship in intent_plan.get('relationships') or []:
        parts.extend([
            relationship.get('subject', ''),
            relationship.get('relation', ''),
            relationship.get('object', ''),
        ])
    for constraint in intent_plan.get('constraints') or []:
        parts.extend([
            constraint.get('attribute', ''),
            constraint.get('value', ''),
        ])
    return ' '.join(parts).lower()


def _term_score(entry, search, intent_domains):
    score = 0
    for label in entry.get('labels', {}).values():
        lowered = label.lower()
        if len(lowered) >= 2 and lowered in search:
            score += 20 + len(lowered)
        for word in re.split(r'[^0-9a-zA-Z\u4e00-\u9fff]+', lowered):
            if len(word) >= 3 and word in search:
                score += 3
    local = re.split(r'[#/]', entry['iri'])[-1]
    for word in re.split(r'(?=[A-Z])', local):
        if len(word) >= 3 and word.lower() in search:
            score += 3
    domains = set(entry.get('knowledgeDomains') or [])
    if domains & intent_domains:
        score += 5
    if 'energy' in intent_domains and (entry['iri'].startswith('https://example.org/taya/open-data/') or 'Energy' in local):
        score += 8
    return score


def select_schema_slice(catalog, intent_plan, question, max_classes=60, max_properties=80):
    search = _search_text(question, intent_plan)
    intent_domains = set(intent_plan.get('domains') or [])
    scored_classes = [
        (_term_score(entry, search, intent_domains), entry)
        for entry in catalog.get('classes', [])
    ]
    scored_classes.sort(key=lambda item: (-item[0], item[1]['iri']))
    selected_classes = {
        entry['iri']: entry
        for score, entry in scored_classes[:max_classes]
    }
    baseline_class = next(
        (entry for score, entry in scored_classes if score > 0), None)
    if baseline_class:
        selected_classes.setdefault(baseline_class['iri'], baseline_class)

    by_iri = {entry['iri']: entry for entry in catalog.get('classes', [])}
    for entry in list(selected_classes.values()):
        for parent in entry.get('parents', []):
            if parent in by_iri and len(selected_classes) < max_classes + 10:
                selected_classes.setdefault(parent, by_iri[parent])

    scored_properties = [
        (_term_score(entry, search, intent_domains), entry)
        for entry in catalog.get('properties', [])
    ]
    scored_properties.sort(key=lambda item: (-item[0], item[1]['iri']))
    selected_properties = {
        entry['iri']: entry
        for score, entry in scored_properties[:max_properties]
    }
    for entry in selected_properties.values():
        for related in (entry.get('rdfsDomains') or []) + (entry.get('rdfsRanges') or []):
            if related in by_iri and len(selected_classes) < max_classes + 15:
                selected_classes.setdefault(related, by_iri[related])

    return {
        'prefixes': dict(catalog.get('prefixes') or {}),
        'classes': sorted(selected_classes.values(), key=lambda item: item['iri']),
        'properties': sorted(selected_properties.values(), key=lambda item: item['iri']),
        'totals': {
            'classes': len(catalog.get('classes', [])),
            'properties': len(catalog.get('properties', [])),
        },
    }
