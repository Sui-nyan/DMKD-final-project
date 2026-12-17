"""Knowledge-domain registry: queryable graph sets, scope rules and limitations."""
from kg_store import BASE, HOUSES, OSM_GRAPHS
from publication import MODES

H = 'https://example.org/dmkd/housing#'
D = 'https://example.org/taya/domain/'
OD = 'https://example.org/taya/open-data/'
OSM_ONTOLOGY, OSM_DATA = OSM_GRAPHS
GRAPH_SCHEMA = BASE + 'graph/schema'
GRAPH_SHARED = BASE + 'graph/shared'
GRAPH_OPEN_DATA = BASE + 'graph/open-data'

PREFIXES = {
    'rdf': 'http://www.w3.org/1999/02/22-rdf-syntax-ns#',
    'rdfs': 'http://www.w3.org/2000/01/rdf-schema#',
    'owl': 'http://www.w3.org/2002/07/owl#',
    'xsd': 'http://www.w3.org/2001/XMLSchema#',
    'skos': 'http://www.w3.org/2004/02/skos/core#',
    'prov': 'http://www.w3.org/ns/prov#',
    'dcterms': 'http://purl.org/dc/terms/',
    'bot': 'https://w3id.org/bot#',
    'taya': 'https://example.org/taya/ontology/',
    'd': D,
    'mid': 'https://example.org/taya/middle/',
    'h': H,
    'od': OD,
    'osm': 'https://example.org/dmkd/osm/ontology/',
}


def house_graph(house, mode='formal'):
    if house not in HOUSES:
        raise ValueError('Unknown house')
    if mode not in MODES:
        raise ValueError('Invalid publication mode')
    return BASE + 'graph/' + house + '/' + mode


DOMAINS = {
    'showroom': {
        'id': 'showroom',
        'label': 'Showroom knowledge graph',
        'description': 'House A/B showroom objects, observations, scenes and claims.',
        'capability': 'data',
        'houseScoped': True,
        'dynamicGraphs': 'showroom',
        'graphs': (),
        'limitation': None,
    },
    'listings': {
        'id': 'listings',
        'label': 'Housing listings',
        'description': 'Synthetic prototype housing listings (buy and rent).',
        'capability': 'data',
        'houseScoped': True,
        'graphs': (GRAPH_SHARED,),
        'scopeFilter': {'predicate': H + 'house', 'valueFromScope': True},
        'limitation': None,
    },
    'energy': {
        'id': 'energy',
        'label': 'Refrigerator energy efficiency catalog',
        'description': 'MOEA refrigerator energy-efficiency registration catalog.',
        'capability': 'data',
        'houseScoped': False,
        'graphs': (GRAPH_OPEN_DATA,),
        'limitation': None,
    },
    'poi_osm': {
        'id': 'poi_osm',
        'label': 'OpenStreetMap points of interest',
        'description': 'Taipei and Taichung OSM features with coordinates and tags.',
        'capability': 'data',
        'houseScoped': False,
        'graphs': (OSM_ONTOLOGY, OSM_DATA),
        'requiresAllGraphs': True,
        'limitation': 'OSM data is optional and may not be loaded into the store.',
    },
    'showroom_osm': {
        'id': 'showroom_osm',
        'label': 'Showroom neighbourhood and nearby amenities',
        'description': 'Nearby OSM amenities, shops, transit and streets around the current showroom address and coordinates.',
        'capability': 'data',
        'houseScoped': True,
        'graphs': (OSM_ONTOLOGY, OSM_DATA),
        'includeHouseGraph': True,
        'requiresAllGraphs': True,
        'limitation': 'OSM data or the showroom address coordinates are not loaded; nearby amenities cannot be answered.',
    },
    'legal': {
        'id': 'legal',
        'label': 'Legal knowledge',
        'description': 'Foundation legal ontology concepts.',
        'capability': 'ontology_only',
        'houseScoped': False,
        'graphs': (),
        'limitation': 'Legal concepts exist in the ontology, but no legal dataset is loaded; legal facts cannot be answered.',
    },
    'housing_stats': {
        'id': 'housing_stats',
        'label': 'Housing and real-estate statistics',
        'description': 'General market, transaction and statistics data.',
        'capability': 'unavailable',
        'houseScoped': False,
        'graphs': (),
        'limitation': 'Housing/statistics sources are listed in docs/data-sources.md but no dataset has been ingested.',
    },
}

ALIASES = {
    'housing-listings': 'listings',
    'housing_listings': 'listings',
    'poi': 'poi_osm',
    'osm': 'poi_osm',
    'nearby': 'showroom_osm',
    'neighbourhood': 'showroom_osm',
    'neighborhood': 'showroom_osm',
    'open-data': 'energy',
    'open_data': 'energy',
    'stats': 'housing_stats',
    'housing-statistics': 'housing_stats',
}


def resolve_domain(name):
    key = ALIASES.get(name, name)
    if key not in DOMAINS:
        raise ValueError('Unknown knowledge domain: ' + str(name))
    return key


def get_domain(name):
    return DOMAINS[resolve_domain(name)]


def domain_ids():
    return list(DOMAINS)


def domain_graph_iris(name, house=None, mode='formal'):
    domain = get_domain(name)
    if domain['capability'] != 'data':
        return []
    if domain.get('dynamicGraphs') == 'showroom':
        if house not in HOUSES:
            raise ValueError('House scope is required for showroom queries')
        return [house_graph(house, mode)]
    graphs = list(domain['graphs'])
    if domain.get('includeHouseGraph'):
        if house not in HOUSES:
            raise ValueError('House scope is required for domain: ' + domain['id'])
        graphs.insert(0, house_graph(house, mode))
    return graphs


def required_house_filter(name, house):
    domain = get_domain(name)
    if not domain.get('houseScoped') or not domain.get('scopeFilter'):
        return None
    if house not in HOUSES:
        raise ValueError('House scope is required for domain: ' + domain['id'])
    spec = domain['scopeFilter']
    return {
        'predicate': spec['predicate'],
        'value': house,
        'reason': 'shared graph listings are isolated by the house predicate',
    }


def registry_graph_iris():
    graphs = [GRAPH_SCHEMA, GRAPH_SHARED, GRAPH_OPEN_DATA, OSM_ONTOLOGY, OSM_DATA]
    for house in HOUSES:
        for mode in sorted(MODES):
            graphs.append(house_graph(house, mode))
    return list(dict.fromkeys(graphs))
