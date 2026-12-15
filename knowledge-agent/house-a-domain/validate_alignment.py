"""Full local OWL-RL + SHACL validation, plus independent negative fixtures."""
import json,hashlib
from copy import deepcopy
from rdflib import Graph,Namespace,RDF,RDFS,OWL,XSD,Literal
from owlrl import DeductiveClosure,OWLRL_Semantics
from pyshacl import validate
from domain import ROOT,load_all,resolve,decisions
from entity_registry import registry,validate_registry
from claims import read,validate_history,revise,current_profiles
from enrichment import load_knowledge
from semantic_checks import validate_profile_values

D=Namespace('https://example.org/taya/domain/');UP=Namespace('https://example.org/taya/ontology/');A=Namespace('https://example.org/taya/house-a/');B=Namespace('https://example.org/taya/house-b/')
out=ROOT/'alignment';tests={}
def check(name,result):
    assert result,name
    tests[name]=True
schema=Graph().parse(out/'joint-schema.ttl');base=Graph().parse(out/'joint-data.ttl')
from raw_validation import require_raw
print(json.dumps({'phase':'raw asserted-data SHACL'}),flush=True)
require_raw(base,schema)
check('raw_asserted_data_shacl',True)
inferred=schema+base
print(json.dumps({'phase':'OWL-RL closure','inputTriples':len(inferred)}),flush=True)
DeductiveClosure(OWLRL_Semantics,axiomatic_triples=False,datatype_axioms=False).expand(inferred)
print(json.dumps({'phase':'joint SHACL','inferredTriples':len(inferred)}),flush=True)
shapes=Graph().parse(ROOT/'shapes.ttl')+Graph().parse(out/'semantic-shapes.ttl')+Graph().parse(out/'upper-shapes-snapshot.ttl')
valid,_,report=validate(inferred,shacl_graph=shapes,inference='none')
(out/'joint-shacl-report.txt').write_text(report,encoding='utf-8')
check('full_joint_shacl',valid)
check('marker_not_physical',(A['REC-E01'],RDF.type,UP.InformationContent) in inferred and (A['REC-E01'],RDF.type,UP.PhysicalObject) not in inferred)
asset=A['A-ASSET-A-OVEN-01']
check('confirmed_asset_infers_physical_appliance',(asset,RDF.type,UP.PhysicalObject) in inferred and (asset,RDF.type,D.Appliance) in inferred and (asset,RDF.type,D.InformationRecord) not in inferred)
check('equipment_level_alignment',(asset,RDF.type,UP.Oven) in inferred and (asset,RDF.type,UP.Appliance) in inferred)
check('table_and_sofa_infer_furniture',(D.Table,RDFS.subClassOf,D.Furniture) in inferred and (D.Sofa,RDFS.subClassOf,D.Furniture) in inferred)
check('wardrobe_infers_storage_furniture',(D.Wardrobe,RDFS.subClassOf,D.Furniture) in inferred)
check('space_record_not_spatial',(B['B-SP04'],RDF.type,UP.InformationContent) in inferred and (B['B-SP04'],RDF.type,UP.SpatialRegion) not in inferred)
check('no_unconfirmed_physical_rooms',len(list(base.subjects(RDF.type,D.PhysicalSpace)))==0)
check('tour_collection_not_building',(A['HOUSE-A'],RDF.type,D.TourCollection) in inferred and (A['HOUSE-A'],RDF.type,UP.PhysicalObject) not in inferred)
check('identified_showroom_is_spatial',(A['A-PLACE-A-SHOWROOM'],RDF.type,UP.SpatialRegion) in inferred)
check('capture_point_is_record',(B['B-CP04'],RDF.type,UP.InformationContent) in inferred and (B['B-CP04'],RDF.type,UP.SpatialRegion) not in inferred)
check('instruction_not_usage_event',all((u,RDF.type,UP.Event) not in inferred for u in base.subjects(RDF.type,D.UsageInstruction)))
check('videos_on_physical_assets',(A['A-ASSET-A-FRIDGE-01'],UP.hasInstructionVideo,A['REC-V01']) in inferred)
check('b_hotspot_not_invented_video',(B['B-M01'],RDF.type,UP.VideoContent) not in inferred)
check('no_legacy_reception_bridge',not any(str(s).startswith('https://example.org/taya-reception/') for s in base.subjects()))
data=load_all();canon=resolve(data,decisions(None));reg=registry();validate_registry(data,reg,canon)
check('registry_and_rdf_physical_bindings_agree',len(list(base.triples((None,D.denotesPhysicalObject,None))))==sum(len(a['markerIds']) for a in data['physicalAssets']))
check('pending_hypotheses_not_sameAs_merged',all(not any((A[o['id']],OWL.sameAs,p) in inferred for p in [asset,B['B-S03-E05']] if p!=A[o['id']]) for o in data['objects'] if o['houseId']=='HOUSE-A'))
check('no_room_or_building_fabrication',not reg['physicalSpaces'] and not reg['buildings'])
history=read();heads=validate_history(history)
check('all_claims_versioned',bool(history['assertions']) and all(c['revision']>=1 and c.get('recordedAt') and c.get('changeReason') for c in history['assertions']))
check('recording_not_observation_date',all(c.get('changeReason','').startswith('Version-2 migration') for c in history['assertions'] if c['recordedBy']=='AGENT-DATA-MIGRATION' and c['revision']==1))
check('unknowns_not_numeric_zero',all(c['value'] is None for c in history['assertions'] if c['status']=='unknown'))
check('all_instructions_ordered',all(list(base.objects(u,D.hasStep)) for u in base.subjects(RDF.type,D.UsageInstruction)))
for u in base.subjects(RDF.type,D.UsageInstruction):
    steps=list(base.objects(u,D.hasStep));orders=[int(base.value(step,D.stepOrder)) for step in steps]
    assert sorted(orders)==list(range(1,len(orders)+1)),u
check('unique_contiguous_step_orders',True)
for p in base.subjects(RDF.type,D.KnowledgeProfile):
    current=list(base.objects(p,D.hasCurrentAssertion));fields=[str(base.value(a,D.fieldName)) for a in current]
    assert len(fields)==len(set(fields)) and current,p
check('one_active_head_per_profile_field',True)
for home in ['HOUSE-A','HOUSE-B']:validate_profile_values(current_profiles(load_knowledge(home)['profiles']))
check('current_values_valid',True)
before=hashlib.sha256((ROOT/'data/claim-history.json').read_bytes()).hexdigest()
new,e=revise(history,'REC-F01','dimensions',{'widthCm':190,'depthCm':65,'heightCm':105},'confirmed','SRC-A-TEST-MEASUREMENT','SYNTHETIC TEST ONLY','Synthetic revision, never applied')
check('confirmed_revision_preserves_old',len(new['assertions'])==len(history['assertions'])+1 and e['supersedes']==heads[('REC-F01','dimensions')]['id'] and history['assertions']!=new['assertions'])
profile=next(p for p in current_profiles(load_knowledge('HOUSE-A')['profiles'],new) if p['objectId']=='REC-F01')
check('current_profile_prefers_latest_confirmed',profile['dimensions']['status']=='confirmed' and profile['dimensions']['value']['widthCm']==190)
check('revision_does_not_keep_stale_example_note',profile['dimensions']['note'].startswith('修訂主張：'))
from domain import query
fixture_data=deepcopy(data)
next(o for o in fixture_data['objects'] if o['id']=='REC-F01')['scenarioKnowledge']=profile
answer=query(fixture_data,'尺寸',house='HOUSE-A',object_id='REC-F01')
check('query_uses_latest_confirmed_version',answer['knowledge']['dimensions']['revision']==heads[('REC-F01','dimensions')]['revision']+1 and '已確認資料' in answer['message'])
def reject(name,fn):
    try:fn()
    except ValueError:tests[name]=True
    else:raise AssertionError(name)
reject('generated_source_cannot_confirm',lambda:revise(history,'REC-F01','dimensions',{'widthCm':190},'confirmed','SRC-A-GENERATED','test','test'))
reject('confirmed_requires_evidence',lambda:revise(history,'REC-F01','dimensions',{'widthCm':190},'confirmed','SRC-A-TEST',None,'test'))
branch=deepcopy(new);duplicate=deepcopy(e);duplicate['id']='SYNTHETIC-BRANCH';branch['assertions'].append(duplicate)
reject('branching_history_rejected',lambda:validate_history(branch))
bad=deepcopy(new);bad['assertions'][-1]['markerId']='B-S01-F01'
reject('cross_subject_revision_rejected',lambda:validate_history(bad))
bad=deepcopy(reg);bad['physicalAssets'][0]['markerIds']=['B-S01-E02']
reject('cross_tour_binding_rejected',lambda:validate_registry(data,bad,canon))
check('test_revisions_not_committed',before==hashlib.sha256((ROOT/'data/claim-history.json').read_bytes()).hexdigest())

# A small, valid, separate fixture ensures each deliberate semantic violation fails.
F=Namespace('https://example.org/semantic-test/')
def fixture():
    g=Graph()
    for u,kind in [('tour',D.House),('place',D.ShowroomPlace),('marker',D.OvenMarker),('hyp',D.PhysicalObjectHypothesis),('space-record',D.SpaceRecord),('space-hyp',D.SpatialRegionHypothesis),('asset',D.Oven),('quantity',D.QuantityValue)]:g.add((F[u],RDF.type,kind))
    g.add((F.tour,D.depictsPlace,F.place));g.add((F.marker,D.inHouse,F.tour));g.add((F.marker,D.proposesObject,F.hyp))
    g.add((F['space-record'],D.proposesRegion,F['space-hyp']));g.add((F.asset,D.inHouse,F.tour));g.add((F.asset,RDFS.label,Literal('TEST ONLY')))
    g.add((F.quantity,D.numericValue,Literal('12',datatype=XSD.decimal)));g.add((F.quantity,D.unit,D.Centimetre))
    return g
core_shapes=Graph().parse(out/'semantic-shapes.ttl')
valid,_,_=validate(fixture(),shacl_graph=core_shapes,ont_graph=schema,inference='rdfs');check('negative_test_fixture_valid',valid)
chain=fixture()
for item in [F.partA,F.partB]:
    chain.add((item,RDF.type,D.PhysicalObject));chain.add((item,D.inHouse,F.tour));chain.add((item,RDFS.label,Literal('TEST ONLY')))
chain.add((F.asset,D.physicalPartOf,F.partA));chain.add((F.partA,D.physicalPartOf,F.partB))
closed=chain+schema;DeductiveClosure(OWLRL_Semantics).expand(closed)
check('physical_part_chain_infers_upper_transitivity',(F.asset,UP.partOf,F.partB) in closed)
check('documentary_part_relation_not_promoted',(D.partOf,RDFS.subPropertyOf,UP.partOf) not in closed)
for name,mutate in [
 ('reject_marker_as_physical',lambda g:g.add((F.marker,RDF.type,D.PhysicalObject))),
 ('reject_space_record_as_region',lambda g:g.add((F['space-record'],RDF.type,D.SpatialRegion))),
 ('reject_tour_as_building',lambda g:g.add((F.tour,RDF.type,D.Building))),
 ('reject_nonpositive_quantity',lambda g:g.set((F.quantity,D.numericValue,Literal('-1',datatype=XSD.decimal)))),
 ('reject_unknown_unit',lambda g:g.set((F.quantity,D.unit,F.UnspecifiedUnit))),
 ('reject_marker_with_two_reference_modes',lambda g:g.add((F.marker,D.denotesPhysicalObject,F.asset)))]:
    negative=fixture();mutate(negative);valid,_,_=validate(negative,shacl_graph=core_shapes,ont_graph=schema,inference='rdfs');check(name,not valid)

inferred.serialize(out/'joint-inferred.ttl',format='turtle')
report={'passed':True,'checks':tests,'counts':{'markers':len(data['objects']),'confirmedPhysicalBindings':len(data['physicalAssets']),'unconfirmedMarkerReferences':len(data['objects'])-len(data['physicalAssets']),'tourCollections':2,'identifiedPlaces':2,'confirmedRoomRegions':0,'buildings':0,'versionedClaims':len(history['assertions']),'jointInferredTriples':len(inferred)},
 'scope':'Local upper modules 01–05 + independent bridge; full local OWL-RL closure and SHACL, plus application-level history/order invariants. External BFO/IAO/BOT/LKIF axioms are not imported. This is not an unrestricted OWL-DL consistency proof.',
 'negativeFixturesOnly':True,'productionRevisionsApplied':False}
(out/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'passed':True,'checks':len(tests),'counts':report['counts']}),flush=True)
