from pathlib import Path
import json
from rdflib import Graph, Namespace, RDF, RDFS, OWL, Literal, BNode, XSD
from rdflib.compare import isomorphic
from rdflib.collection import Collection
from owlrl import DeductiveClosure, OWLRL_Semantics
from pyshacl import validate

root=Path(__file__).resolve().parent
T=Namespace('https://example.org/taya/ontology/')
R=Namespace('https://example.org/taya-reception/')
PROV=Namespace('http://www.w3.org/ns/prov#')
schema=Graph().parse(root/'ontology-all.ttl')
jsonld=Graph().parse(root/'ontology-all.jsonld',format='json-ld')
assert isomorphic(schema,jsonld),'Serializations differ'
base=schema+Graph().parse(root/'reception-v1.ttl')
shapes=Graph().parse(root/'07-shapes.ttl')
g=Graph()
for triple in base:g.add(triple)
DeductiveClosure(OWLRL_Semantics).expand(g)
ok,_,report=validate(g,shacl_graph=shapes,inference='none')
assert ok,report
# Verify explicit class disjointness against inferred individuals.
disjoint_pairs=[]
for group in schema.subjects(RDF.type,OWL.AllDisjointClasses):
    items=list(Collection(schema,schema.value(group,OWL.members)))
    disjoint_pairs.extend((a,b)for i,a in enumerate(items)for b in items[i+1:])
for a,b in disjoint_pairs:
    assert not(set(g.subjects(RDF.type,a))&set(g.subjects(RDF.type,b))),('Disjoint type collision',a,b)
assert (R['REC-V01'],RDF.type,T.PhysicalObject)not in g
assert (R['REC-SCENE01'],RDF.type,T.SpatialRegion)not in g
assert not list(g.triples((R['REC-FR01'],T.locatedIn,None)))
assert (R['REC-C06'],RDF.type,T.PhysicalObject)not in g
assert not list(base.triples((None,OWL.sameAs,None))),'No unreviewed identity merge expected'
assert not list(g.query('PREFIX taya: <https://example.org/taya/ontology/> SELECT ?x WHERE { ?x taya:partOf+ ?x }')),'Part hierarchy cycle'
expected={'01-cabinets.rq':6,'02-instruction-videos.rq':2,'03-parts.rq':4,'04-physical-only.rq':36,'05-legacy-resolution.rq':2,'06-term-candidates.rq':6,'07-real-space-known.rq':False,'08-legal-articles.rq':0}
results={}
for name,want in expected.items():
    q=g.query((root/'queries'/name).read_text(encoding='utf-8'))
    actual=bool(q.askAnswer)if q.type=='ASK'else len(list(q))
    assert actual==want,(name,actual,want)
    results[name]={'expected':want,'actual':actual,'passed':True}

tests={}
def clone(original):
    result=Graph()
    for t in original:result.add(t)
    return result
def rejected(graph):
    DeductiveClosure(OWLRL_Semantics).expand(graph)
    valid,_,_=validate(graph,shacl_graph=shapes,inference='none')
    return not valid
# These are synthetic test fixtures only; they are never merged into the deliverable data.
h=clone(base)
h.add((T.TEST_A,T.directPartOf,T.TEST_B));h.add((T.TEST_B,T.directPartOf,T.TEST_C))
DeductiveClosure(OWLRL_Semantics).expand(h)
assert (T.TEST_A,T.partOf,T.TEST_C)in h
assert (T.TEST_C,T.hasPart,T.TEST_A)in h
assert (T.TEST_A,T.directPartOf,T.TEST_C)not in h
tests['part_transitivity_and_inverse_without_direct_transitivity']=True
h=clone(base);h.add((R['REC-V01'],T.visibleIn,R['REC-SCENE01']))
assert rejected(h);tests['media_as_physical_rejected']=True
h=clone(base);h.add((R['REC-SCENE01'],RDF.type,T.RoomSpace))
assert rejected(h);tests['scene_as_actual_space_rejected']=True
h=clone(base);h.add((T.TEST_CLAIM,RDF.type,T.Claim));h.add((T.TEST_CLAIM,T.claimAbout,R['REC-FR01']))
h.add((T.TEST_CLAIM,T.assertionText,Literal('Synthetic unsupported test claim')))
assert rejected(h);tests['claim_without_evidence_rejected']=True
h=clone(base);h.add((T.TEST_LAW,RDF.type,T.StatuteVersion))
assert rejected(h);tests['statute_without_jurisdiction_and_source_rejected']=True
h=clone(base)
for t in [(T.TEST_CLAIM,RDF.type,T.Claim),(T.TEST_CLAIM,T.claimAbout,R['REC-FR01']),
          (T.TEST_CLAIM,T.assertionText,Literal('Synthetic supported test claim')),
          (T.TEST_CLAIM,T.supportedBy,R['SRC-USER'])]:h.add(t)
DeductiveClosure(OWLRL_Semantics).expand(h)
supported,_,text=validate(h,shacl_graph=shapes,inference='none')
assert supported,text;tests['supported_claim_accepted']=True

g.serialize(root/'validated-inferred.ttl',format='turtle')
result={'passed':True,'scope':'Local OWL RL closure plus SHACL only. Full upstream BFO/IAO/BOT/LKIF import closure and OWL DL satisfiability were not tested. No field factual or legal applicability verification.',
 'local_classes':len(set(schema.subjects(RDF.type,OWL.Class))),
 'local_object_properties':len(set(schema.subjects(RDF.type,OWL.ObjectProperty))),
 'local_datatype_properties':len(set(schema.subjects(RDF.type,OWL.DatatypeProperty))),
 'schema_triples':len(schema),'asserted_combined_triples':len(base),'inferred_combined_triples':len(g),
 'serializations_isomorphic':True,'shacl_conforms':True,'explicit_disjoint_types_consistent':True,
 'unreviewed_identity_merges':0,'queries':results,'behavior_tests':tests}
(root/'validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(result,ensure_ascii=False))
