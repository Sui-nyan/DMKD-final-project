"""Persistent RDF source and bounded, house-scoped SPARQL SELECT/ASK service."""
import argparse, hashlib, json, re, threading
from datetime import datetime,timezone
from pathlib import Path
from pyoxigraph import Store, NamedNode, RdfFormat, QueryResultsFormat
from rdflib import Graph
from rdflib.plugins.sparql.parser import parseQuery
from rdflib.plugins.sparql.parserutils import CompValue
from raw_validation import require_raw

ROOT = Path(__file__).resolve().parent
STORE = ROOT / 'runtime/rdf-store'
BASE = 'https://example.org/taya/'
HOUSES = {'HOUSE-A':'house-a', 'HOUSE-B':'house-b'}
OSM_GRAPHS = ('https://example.org/dmkd/osm/graph/ontology','https://example.org/dmkd/osm/graph/data')
_reader = None
_reader_generation = None
_reader_lock = threading.RLock()
class SnapshotError(OSError):pass

def input_paths():
    return [ROOT/name for name in ['data/claim-history.json','data/entity-registry.json','data/house-a.json','data/house-b.json',
       'data/identity-decisions.json','data/identity-decisions-b.json','data/documents.json',
       'alignment/joint-data.ttl','alignment/joint-schema.ttl','data/open-data/energy-source.json','data/open-data/energy-catalog.ttl',
       'data/housing-listings.ttl'] if (ROOT/name).exists()]

def ensure_snapshot():
    manifest=json.loads((ROOT/'runtime/store-manifest.json').read_text('utf-8'))
    if not manifest.get('inputs'):raise SnapshotError('RDF snapshot needs rebuilding')
    for name,digest in manifest['inputs'].items():
        path=ROOT/name
        if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise SnapshotError('Data changed: rebuild and restart KG service before answering')
    boundary=manifest.get('publicationValidUntil')
    if boundary and datetime.now(timezone.utc)>=datetime.fromisoformat(boundary):raise SnapshotError('Publication validity boundary passed; rebuild views')

def build():
    schema = Graph().parse(ROOT/'alignment/joint-schema.ttl')
    data = Graph().parse(ROOT/'alignment/joint-data.ttl')
    require_raw(data, schema)
    STORE.parent.mkdir(exist_ok=True)
    store = Store(str(STORE))
    # Stage the complete new dataset and replace it in one transaction.
    from pyoxigraph import Quad
    quads = []
    from pyoxigraph import parse
    files = {'schema':ROOT/'alignment/joint-schema.ttl'}
    shared=Graph()
    for triple in data:
        if not any(str(triple[0]).startswith(BASE+slug+'/') for slug in HOUSES.values()):shared.add(triple)
    listings=ROOT/'data/housing-listings.ttl'
    if listings.exists():
        for triple in Graph().parse(listings):shared.add(triple)
    shared.serialize(ROOT/'runtime/shared-asserted.ttl',format='turtle')
    files['shared']=ROOT/'runtime/shared-asserted.ttl'
    for house, slug in HOUSES.items():
        # Preserve structured alignment statements belonging to this house.
        graph = Graph()
        prefix = BASE+slug+'/'
        for triple in data:
            if str(triple[0]).startswith(prefix): graph.add(triple)
        graph.serialize(ROOT/f'runtime/{slug}-asserted.ttl',format='turtle')
        files[house] = ROOT/f'runtime/{slug}-asserted.ttl'
        from publication_view import build_view
        for mode in ['formal','showroom']:
            view=build_view(data,house,mode)
            path=ROOT/f'runtime/{slug}-{mode}.ttl';view.serialize(path,format='turtle')
            files[house+'/'+mode]=path
    catalog=ROOT/'data/open-data/energy-catalog.ttl'
    if catalog.exists():files['open-data']=catalog
    stages=[]
    for key, path in files.items():
        stage=NamedNode(BASE+'graph/staging/'+key)
        store.clear_graph(stage)
        store.load(path=path,format=RdfFormat.TURTLE,to_graph=stage)
        stages.append((stage,NamedNode(BASE+'graph/'+key)))
    store.update('; '.join(f'MOVE GRAPH {a} TO GRAPH {b}' for a,b in stages))
    store.flush()
    from claims import validate_history,read as read_history
    boundaries=[];stamp=datetime.now(timezone.utc)
    for claim in validate_history(read_history()).values():
        for key in ['effectiveFrom','effectiveUntil']:
            if claim.get(key) and datetime.fromisoformat(claim[key])>stamp:boundaries.append(claim[key])
    manifest={'engine':'Oxigraph','model':'RDF/OWL','query':'SPARQL 1.1',
              'inputs':{p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in input_paths()},
              'publicationValidUntil':min(boundaries,key=datetime.fromisoformat) if boundaries else None,
              'graphs':{key:BASE+'graph/'+key for key in files},
              'files':{key:hashlib.sha256(path.read_bytes()).hexdigest() for key,path in files.items()},
              'quads':len(store),'inference':'Separate offline OWL-RL validation; service uses asserted house graphs.'}
    (ROOT/'runtime/store-manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print(json.dumps(manifest,indent=2))

def reader():
    global _reader, _reader_generation
    with _reader_lock:
        ensure_snapshot()
        generation=hashlib.sha256((ROOT/'runtime/store-manifest.json').read_bytes()).hexdigest()
        if _reader is None or generation != _reader_generation:
            if not STORE.exists(): raise ValueError('RDF store not built; run kg_store.py build')
            fresh=Store.read_only(str(STORE))
            _reader=fresh
            _reader_generation=generation
        return _reader

def walk(value):
    if isinstance(value,CompValue):
        yield value.name
        for child in value.values(): yield from walk(child)
    elif isinstance(value,(list,tuple)) or hasattr(value,'asList'):
        for child in value: yield from walk(child)

def query_json(query,graph,allowed=None,store=None):
    # Rust query iterators must be consumed and released in their creating thread.
    defaults=list(graph) if isinstance(graph,(list,tuple)) else [graph]
    allowed_graphs=(list(allowed) if allowed is not None
        else [*defaults,*(NamedNode(g) for g in OSM_GRAPHS)])
    active=reader() if store is None else store
    result=active.query(query,default_graph=defaults,named_graphs=allowed_graphs)
    try:payload=result.serialize(format=QueryResultsFormat.JSON)
    finally:del result
    return json.loads(payload)

def sparql(query,house,mode='formal'):
    from publication import MODES
    if mode not in MODES:raise ValueError('Invalid publication mode')
    if house not in HOUSES: raise ValueError('Unknown house')
    if not query or len(query)>12000: raise ValueError('Query length out of range')
    tree=parseQuery(query)
    if tree[1].name not in {'SelectQuery','AskQuery'}: raise ValueError('Only SELECT/ASK allowed')
    if any(x in {'DatasetClause','ServiceGraphPattern'} for x in walk(tree)):
        raise ValueError('FROM and SERVICE are not permitted')
    graph=NamedNode(BASE+'graph/'+house+'/'+mode)
    # Explicit GRAPH clauses see the selected house and shared OSM graphs, never other houses.
    result=query_json(query,graph)
    if 'results' in result:result['results']['bindings']=result['results']['bindings'][:500]
    return result

def object_facts(house,object_id,mode='formal'):
    if house not in HOUSES or not re.fullmatch(r'[A-Za-z0-9_-]+',object_id): raise ValueError('Invalid house/object')
    iri=BASE+HOUSES[house]+'/'+object_id
    return sparql(f'SELECT ?predicate ?value WHERE {{ <{iri}> ?predicate ?value }} LIMIT 150',house,mode)

def profiles(house,object_id=None):
    if house not in HOUSES:raise ValueError('Unknown house')
    if object_id and not re.fullmatch(r'[A-Za-z0-9_-]+',object_id):raise ValueError('Invalid object')
    prefix=BASE+HOUSES[house]+'/'
    restriction=f'VALUES ?object {{ <{prefix+object_id}> }}' if object_id else ''
    query='''PREFIX d: <https://example.org/taya/domain/>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
    SELECT ?object ?label ?field ?value ?status ?source ?claim ?evidence ?lifecycle ?start ?end WHERE {
      '''+restriction+'''
      ?object d:hasKnowledgeProfile ?profile ; rdfs:label ?label .
      ?profile d:hasCurrentAssertion ?claim .
      ?claim d:fieldName ?field ; d:valueJson ?value ; d:knowledgeStatus ?status ; d:assertionSource ?source .
      OPTIONAL { ?claim d:confirmationEvidence ?evidence }
      OPTIONAL { ?claim d:lifecycleState ?lifecycle }
      OPTIONAL { ?claim d:effectiveFrom ?start }
      OPTIONAL { ?claim d:effectiveUntil ?end }
    }'''
    records=[]
    graph=NamedNode(BASE+'graph/'+house)
    for row in query_json(query,graph)['results']['bindings']:
        def value(name,default=None):return row.get(name,{}).get('value',default)
        records.append({'objectId':value('object').removeprefix(prefix),'label':value('label'),
                        'field':value('field'),'value':json.loads(value('value')),
                        'status':value('status'),'sourceId':value('source').removeprefix(prefix),
                        'assertionId':value('claim').removeprefix(prefix),
                        'evidence':value('evidence'),'lifecycleState':value('lifecycle','active'),
                        'effectiveFrom':value('start'),'effectiveUntil':value('end')})
    return records

def hydrate_answer(result,house):
    if result.get('status')!='scenario_answer':return result
    current={r['field']:r for r in profiles(house,result['objectId'])}
    fields=result['knowledge']
    if any(k not in current for k in fields):raise ValueError('RDF snapshot lacks requested current fields; rebuild store')
    knowledge={k:{**fields[k],**{key:value for key,value in current[k].items() if key not in {'objectId','field','label'}}} for k in fields}
    return {**result,'knowledge':knowledge,'sourceIds':sorted({v['sourceId'] for v in knowledge.values()}),
            'dataBackend':'RDF/Oxigraph/SPARQL'}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=['build','query']);p.add_argument('--house',default='HOUSE-A');p.add_argument('--sparql')
    args=p.parse_args()
    if args.command=='build': build()
    else: print(json.dumps(sparql(args.sparql,args.house),ensure_ascii=False,indent=2))
