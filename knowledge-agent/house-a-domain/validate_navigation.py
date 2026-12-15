from copy import deepcopy
import json
from domain import load,query,resolve,ROOT
from navigation import validate_scope,scene_links
from rdflib import Graph,Namespace

d=load();tests={}
def check(name,result):
    assert result,name
    tests[name]=True
r=query(d,'為什麼沒有看到烤箱？',scene='A-SC03')
check('missing_oven_routes_to_reception',r['status']=='scene_navigation' and r['routes'][0]['sceneId']=='A-SC01' and r['object']['id']=='REC-E01')
check('target_url_and_observation_evidence',r['routes'][0]['url'].endswith('index=1') and bool(r['routes'][0]['evidenceObservationIds']))
check('no_absence_or_room_claim',r['actualSpaceId'] is None and r['routes'][0]['physicalRoute'] is None and not r['visibleInCurrentScene'])
check('bare_oven_lookup_falls_back_same_house',query(d,'烤箱',scene='A-SC03')['status']=='scene_navigation')
check('visible_oven_identified',query(d,'烤箱在哪裡？',scene='A-SC01')['visibleInCurrentScene'])
check('all_five_same_house_scenes_linked',len(scene_links(d))==20)
check('stale_selection_does_not_override_named_oven',query(d,'找不到烤箱',scene='A-SC03',object_id='A-S03-C01')['object']['id']=='REC-E01')
check('ambiguous_faucets_require_choice',query(d,'水龍頭在哪裡',scene='A-SC03')['status']=='navigation_clarify')
check('unidentified_appliances_not_assumed_ovens',len(query(d,'烤箱在哪裡',scene='A-SC02')['routes'])==1)
check('unknown_house_not_borrowed',query(d,'烤箱在哪裡',house='HOUSE-B')['status']=='invalid_house')
pair=d['identityReviews'][0]
action={**pair,'decision':'same','evidence':'SYNTHETIC TEST ONLY'}
merged=query(d,'這個物件在哪裡',object_id=pair['leftId'],scene='A-SC03',actions=[action])
check('approved_same_collects_multiple_scene_observations',len(merged['routes'])==2)
check('pending_markers_not_combined',len(query(d,'這個物件在哪裡',object_id=pair['leftId'],scene='A-SC03')['routes'])==1)

# Synthetic second house only for isolation tests. This is not a House B inventory.
b=deepcopy(d);b['houses'].append({'id':'HOUSE-B','label':'TEST ONLY'})
scene=deepcopy(d['scenes'][0]);scene.update(id='B-SC01',houseId='HOUSE-B',capturePointId='B-CP01',url='https://example.invalid/test-only');b['scenes'].append(scene)
space=deepcopy(d['spaces'][0]);space.update(id='B-SP01',houseId='HOUSE-B',capturePointId='B-CP01');b['spaces'].append(space)
point=deepcopy(d['capturePoints'][0]);point.update(id='B-CP01',houseId='HOUSE-B',spaceId='B-SP01');b['capturePoints'].append(point)
o=deepcopy(next(o for o in d['objects'] if o['id']=='REC-E01'));o.update(id='B-OVEN',houseId='HOUSE-B',firstSceneId='B-SC01',suggestedSpaceId='B-SP01',instructionMediaIds=[],scenarioKnowledge=None);b['objects'].append(o)
obs=deepcopy(d['observations'][0]);obs.update(id='OBS-B-OVEN',houseId='HOUSE-B',sceneId='B-SC01',objectId='B-OVEN');b['observations'].append(obs)
validate_scope(b)
for home,sid,target in [('HOUSE-A','A-SC03','REC-E01'),('HOUSE-B','B-SC01','B-OVEN')]:
    result=query(b,'烤箱在哪裡',house=home,scene=sid)
    check('navigation_isolated_'+home,result['object']['id']==target and all(x['houseId']==home for x in result['routes']))
check('no_cross_house_virtual_link',all(x['houseId']=='HOUSE-A' for x in scene_links(b)))
check('wrong_house_scene_rejected',query(b,'烤箱在哪裡',house='HOUSE-A',scene='B-SC01')['status']=='invalid_scene')
check('wrong_house_object_rejected',query(b,'烤箱在哪裡',house='HOUSE-A',scene='A-SC03',object_id='B-OVEN')['status']=='invalid_object')
check('aggregate_isolation',all(not x.startswith('B-') for x in query(b,'哪些家具',house='HOUSE-A')['objectIds']))
for field in ['observation','part','media','identity']:
    bad=deepcopy(b)
    if field=='observation':bad['observations'][-1]['sceneId']='A-SC01'
    if field=='part':bad['objects'][-1]['partOf']='REC-E01'
    if field=='media':bad['objects'][-1]['instructionMediaIds']=['REC-V01']
    if field=='identity':bad['identityReviews'].append({'leftId':'REC-E01','rightId':'B-OVEN'})
    try:validate_scope(bad)
    except ValueError:tests['reject_cross_house_'+field]=True
    else:raise AssertionError(field)
g=Graph().parse(ROOT/'house-a.ttl');D=Namespace('https://example.org/taya/domain/');A=Namespace('https://example.org/taya/house-a/')
check('rdf_visual_oven_chain',(A['HOUSE-A'],D.hasScene,A['A-SC01']) in g and (A['REC-E01'],D.visibleInScene,A['A-SC01']) in g)
check('rdf_virtual_links',len(list(g.triples((None,D.virtuallyLinksToScene,None))))==20)
check('house_scoped_sparql_oven',len(list(g.query((ROOT/'queries/12-house-oven-destinations.rq').read_text(encoding='utf-8'))))==1)
report={'passed':True,'checks':tests,'example':r,'notes':'House B fixture is test-only; physical adjacency and platform teleport API are not implemented.'}
(ROOT/'navigation-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'passed':True,'navigation_checks':len(tests)}))
