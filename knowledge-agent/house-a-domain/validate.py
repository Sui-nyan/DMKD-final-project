from pathlib import Path
from copy import deepcopy
import json
from rdflib import Graph, Namespace, RDF, OWL
from rdflib.compare import isomorphic
from pyshacl import validate
from domain import ROOT,load,decisions,resolve,query

data=load();actions=decisions();checks={}
def check(name,condition):
    assert condition,name
    checks[name]=True
objects={o['id']:o for o in data['objects']}
scenes={s['id']:s for s in data['scenes']};spaces={s['id']:s for s in data['spaces']}
check('unique_marker_ids',len(objects)==len(data['objects']))
check('five_scene_capture_points',len(scenes)==5 and len(data['capturePoints'])==5)
check('one_capture_point_per_area',len({p['spaceId']for p in data['capturePoints']})==len(spaces))
check('no_asserted_independent_room_count',all(s['independentRoom']is None for s in spaces.values()))
check('every_marker_has_observation',set(objects)=={o['objectId']for o in data['observations']})
check('no_media_counted_as_physical',not(set(objects)&{m['id']for m in data['media']}))
for observation in data['observations']:
    assert observation['objectId']in objects and observation['sceneId']in scenes
    assert observation['houseId']==objects[observation['objectId']]['houseId']==scenes[observation['sceneId']]['houseId']
    assert observation['hotspotId']is None and observation['sphericalCoordinates']is None
for o in objects.values():
    assert o['actualSpaceId']is None or spaces[o['actualSpaceId']]['houseId']==o['houseId']
    assert o['partOf']is None or o['partOf']in objects
    assert o['placedOn']is None or o['placedOn']in objects
    seen=set();current=o
    while current['partOf']:
        assert current['id']not in seen,'Part cycle';seen.add(current['id']);current=objects[current['partOf']]
check('references_house_scope_and_parts_valid',True)
check('no_invented_specs',all(o['price']is None and o['productModelId']is None and o['dimensions']is None and o['usageSteps']is None for o in objects.values()))
canon=resolve(data,actions)
for pair in data['identityReviews']:
    if not any(a['id']==pair['id']for a in actions):assert canon[pair['leftId']]!=canon[pair['rightId']]
check('pending_identity_not_merged',True)
check('reception_ids_preserved',all(x in objects for x in ['REC-FR01','REC-C07','REC-E01','REC-S01']))
check('legacy_duplicate_oven_absent','REC-C06'not in objects)

qa=[]
def case(name,q,scene,expected,object_id=None,house='HOUSE-A'):
    r=query(data,q,house,scene,object_id,actions)
    assert r['status']==expected,(name,r)
    qa.append({'name':name,'question':q,'scene':scene,'objectId':object_id,'expectedStatus':expected,'actualStatus':r['status'],'passed':True})
case('ambiguous_cabinet','這個置物櫃多少錢？','A-SC01','clarify')
case('ambiguous_upper_cabinets','上櫃怎麼使用？','A-SC01','clarify')
case('selected_price_unknown','多少錢？','A-SC01','scenario_answer','REC-C01')
case('selected_fridge_video','怎麼使用？','A-SC01','scenario_answer','REC-FR01')
case('selected_tall_cabinet_video','怎麼打開？','A-SC01','scenario_answer','REC-C07')
case('selected_unknown_manual','怎麼使用？','A-SC02','scenario_answer','A-S02-E01')
case('actual_location_not_inferred','在哪裡？','A-SC01','scene_navigation','REC-FR01')
case('other_scene_selection_rejected','多少錢？','A-SC02','object_not_visible','REC-FR01')
case('invalid_house','冰箱','A-SC01','invalid_house',house='HOUSE-B')
case('invalid_scene','冰箱','A-SC99','invalid_scene')
case('nonexistent_object','什麼規格？','A-SC01','invalid_object','NOT-AN-ID')
case('media_not_an_asset','怎麼使用？','A-SC01','invalid_object','REC-V01')
case('brand_unknown','品牌型號？','A-SC01','unknown','REC-FR01')
case('legacy_oven_resolves','多少錢？','A-SC01','scenario_answer','REC-C06')
case('child_id_not_parent_prefix_match','REC-C04-D01','A-SC01','identified')
case('unknown_not_absence','游泳池','A-SC01','not_found')
case('cabinet_scene_scope','置物櫃','A-SC03','clarify')
case('kitchen_jar_ambiguity','罐子多少錢？','A-SC05','clarify')
check('qa_scene_scope',all(objects[c['id']]['firstSceneId']=='A-SC03'for c in query(data,'置物櫃',scene='A-SC03')['candidates']))

def must_reject(name,test_data,test_actions):
    try:resolve(test_data,test_actions)
    except ValueError:checks[name]=True
    else:raise AssertionError(name)
p=data['identityReviews'][0]
same={'id':p['id'],'leftId':p['leftId'],'rightId':p['rightId'],'decision':'same','evidence':'SYNTHETIC TEST ONLY'}
test=resolve(data,[same]);check('approved_same_unifies_canonical',test[p['leftId']]==test[p['rightId']])
different={**same,'decision':'different'}
test=resolve(data,[different]);check('approved_different_keeps_ids',test[p['leftId']]!=test[p['rightId']])
must_reject('evidence_required',data,[{**same,'evidence':''}])
must_reject('contradictory_decisions_rejected',data,[same,different])
fixture=deepcopy(data);copy=deepcopy(objects[p['rightId']]);copy['id']='B-TEST-001';copy['houseId']='HOUSE-B';fixture['objects'].append(copy)
must_reject('cross_house_merge_rejected',fixture,[{**same,'rightId':'B-TEST-001'}])
must_reject('whole_part_merge_rejected',data,[{**same,'leftId':'REC-C04','rightId':'REC-C04-D01'}])
third='A-S03-E03'
must_reject('transitive_identity_conflict_rejected',data,[different,
 {**same,'rightId':third}, {**same,'leftId':third}])
check('review_dry_runs_did_not_write',decisions()==actions)

D=Namespace('https://example.org/taya/domain/');A=Namespace('https://example.org/taya/house-a/')
schema=Graph().parse(ROOT/'domain.ttl');g=Graph().parse(ROOT/'house-a.ttl')
j=Graph().parse(ROOT/'house-a.jsonld',format='json-ld')
check('rdf_jsonld_equivalent',isomorphic(g,j))
check('no_upper_import_or_mapping',not list(schema.triples((None,OWL.imports,None))))
check('no_sameAs_identity_guess',not list(g.triples((None,OWL.sameAs,None))))
shape=Graph().parse(ROOT/'shapes.ttl')
valid,_,report=validate(g,shacl_graph=shape,ont_graph=schema,inference='rdfs')
assert valid,report;check('shacl_conforms',True)
# After RDFS inference a medium erroneously used as an observed object creates a disjoint conflict.
negative=Graph().parse(ROOT/'house-a.ttl')
negative.add((A['OBS-REC-V01'],RDF.type,D.Observation));negative.add((A['OBS-REC-V01'],D.observedObject,A['REC-V01']))
negative.add((A['OBS-REC-V01'],D.observedInScene,A['A-SC01']))
valid,_,_=validate(negative,shacl_graph=shape,ont_graph=schema,inference='rdfs')
check('media_as_observed_object_rejected',not valid)
# Ensure a direct media-as-marker assertion is also rejected by explicit application integrity.
check('media_not_in_object_registry',all(m['id']not in objects for m in data['media']))
expected={'01-scenes.rq':5,'02-scene-markers.rq':38,'03-pending-identity.rq':len(data['identityReviews'])-len(actions),
          '04-videos.rq':2,'05-confirmed-location.rq':0,'06-open-gaps.rq':22,'07-candidates.rq':6,'08-media-not-physical.rq':False}
query_results={}
for file,want in expected.items():
    r=g.query((ROOT/'queries'/file).read_text(encoding='utf-8'))
    actual=bool(r.askAnswer)if r.type=='ASK'else len(list(r))
    assert actual==want,(file,actual,want)
    query_results[file]={'expected':want,'actual':actual,'passed':True}
report={'passed':True,'markerCount':len(objects),'sceneCount':5,'mediaCount':len(data['media']),
 'pendingIdentityCount':len(data['identityReviews'])-len(actions),'openGapCount':len(data['gaps']),
 'confirmedIndependentPhysicalCount':None,'checks':checks,'qa':qa,'sparql':query_results,
 'limitations':'Structural and rule-based QA only. Not all real-world objects identified. Physical room boundaries, exact cabinet structure, actual locations and cross-scene identity remain subject to human confirmation. No LLM or iStaging write integration.'}
(ROOT/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'passed':True,'checks':len(checks),'qa_cases':len(qa),'sparql_queries':len(query_results),'markers':len(objects),'gaps':len(data['gaps'])}))
