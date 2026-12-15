"""Regression tests for pre-inference errors, persistence and retrieval isolation."""
import json
from rdflib import Graph,Namespace,RDF,RDFS
from raw_validation import validate_raw,D
from domain import ROOT,load_all,query,decisions
from kg_store import sparql,profiles,hydrate_answer
from presentation import customer_answer
from retrieval import retrieve

tests={}
def check(name,result):
    assert result,name
    tests[name]=True

F=Namespace('https://example.org/raw-test/')
schema=Graph().parse(ROOT/'alignment/joint-schema.ttl')
fixture=Graph()
for node,kind in [('obs',D.Observation),('marker',D.OvenMarker),('scene',D.Scene)]:fixture.add((F[node],RDF.type,kind))
fixture.add((F.obs,D.observedObject,F.marker));fixture.add((F.obs,D.observedInScene,F.scene))
check('raw_valid_observation',validate_raw(fixture,schema)[0])
missing=Graph()
for t in fixture:missing.add(t)
missing.remove((F.obs,RDF.type,D.Observation))
check('raw_rejects_missing_subject_type_before_domain_inference',not validate_raw(missing,schema)[0])
wrong=Graph()
for t in fixture:wrong.add(t)
wrong.remove((F.marker,RDF.type,D.OvenMarker));wrong.add((F.marker,RDF.type,D.Media))
check('raw_rejects_media_before_range_inference',not validate_raw(wrong,schema)[0])
reverse=Graph()
for t in fixture:reverse.add(t)
reverse.add((F.scene,D.observedObject,F.marker))
check('raw_rejects_reverse_edge_subject',not validate_raw(reverse,schema)[0])
q='SELECT (COUNT(*) AS ?n) WHERE { ?s ?p ?o }'
check('persistent_store_has_house_a',int(sparql(q,'HOUSE-A')['results']['bindings'][0]['n']['value'])>1000)
check('persistent_store_has_house_b',int(sparql(q,'HOUSE-B')['results']['bindings'][0]['n']['value'])>1000)
check('a_does_not_see_b_graph',not sparql('ASK { GRAPH <https://example.org/taya/graph/HOUSE-B> { ?s ?p ?o }}','HOUSE-A')['boolean'])
check('b_does_not_see_a_object',not sparql('ASK { <https://example.org/taya/house-a/REC-F01> ?p ?o }','HOUSE-B')['boolean'])
for name,text in [('update','DELETE WHERE { ?s ?p ?o }'),('service','SELECT * WHERE { SERVICE <http://example.org/> { ?s ?p ?o }}'),('from','SELECT * FROM <https://example.org/taya/graph/HOUSE-B> WHERE { ?s ?p ?o }')]:
    try:sparql(text,'HOUSE-A')
    except Exception:tests['reject_'+name]=True
    else:raise AssertionError(name)
records=profiles('HOUSE-A','REC-F01')
check('structured_current_fields_read_from_rdf',any(r['field']=='dimensions' and r['value']['widthCm']>0 for r in records))
data=load_all();original=query(data,'尺寸',house='HOUSE-A',object_id='REC-F01',actions=decisions(None))
answer=customer_answer(hydrate_answer(original,'HOUSE-A'),'尺寸')
check('customer_message_omits_generation_label','生成' not in answer['message'] and '示例' not in answer['message'])
check('internal_provenance_preserved',answer['knowledge']['dimensions']['status']=='confirmed' and answer['knowledge']['dimensions']['sourceId']=='SRC-A-USER-RECEPTION-20261214')
check('no_false_measured_claim','實測' not in answer['message'] and '已確認' not in answer['message'])
hits=retrieve('尺寸','HOUSE-A','REC-F01')
check('retrieval_returns_matching_object',bool(hits['chunks']) and all(c['objectId']=='REC-F01' for c in hits['chunks']))
check('retrieval_has_kg_context',bool(hits['kg']['results']['bindings']))
check('retrieval_house_isolation',not retrieve('尺寸','HOUSE-B','REC-F01')['chunks'])
(ROOT/'service-validation.json').write_text(json.dumps({'passed':True,'checks':tests},indent=2),encoding='utf-8')
print(json.dumps({'passed':True,'checkCount':len(tests),'checks':tests},indent=2))
