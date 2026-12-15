"""Real B inventory + integrated A/B scope, grounding, and QA validation."""
from copy import deepcopy
import json
from rdflib import Graph,Namespace,RDF,OWL
from rdflib.compare import isomorphic
from pyshacl import validate
from domain import ROOT,load,load_all,query,resolve,decisions
from enrichment import load_knowledge,ROLE_LABEL
from navigation import validate_scope

b=load('HOUSE-B');both=load_all();k=load_knowledge('HOUSE-B');tests={}
def check(name,result):
    assert result,name
    tests[name]=True
bo={o['id']:o for o in b['objects']};all_ids=[o['id'] for o in both['objects']]
check('unique_all_house_ids',len(all_ids)==len(set(all_ids)))
check('four_b_capture_points_not_four_independent_rooms',len(b['scenes'])==len(b['capturePoints'])==4 and all(s['independentRoom'] is None for s in b['spaces']))
check('all_b_objects_scoped_and_observed',all(o['houseId']=='HOUSE-B' and o['id'].startswith('B-') for o in bo.values()) and set(bo)=={o['objectId'] for o in b['observations']})
check('all_b_actual_spaces_unconfirmed',all(o['actualSpaceId'] is None for o in bo.values()))
check('media_not_physical_or_fake_video',not(set(bo)&{m['id'] for m in b['media']}) and all(m['aboutObjectId'] is None and m['url'] is None for m in b['media']) and all(not o['instructionMediaIds'] for o in bo.values()))
validate_scope(both);check('all_combined_references_house_safe',True)
canon=resolve(both,decisions(None))
check('pending_b_identities_separate',all(canon[r['leftId']]!=canon[r['rightId']] for r in b['identityReviews']))
check('virtual_links_only_inside_house',len(both['sceneLinks'])==32 and len(b['sceneLinks'])==12 and all(x['physicalAdjacencyConfirmed'] is False for x in both['sceneLinks']))
check('no_cross_house_id_union',canon['REC-E01']!=canon['B-S01-E02'])
check('all_b_profiles_exist',len(k['profiles'])==len(bo) and {p['objectId'] for p in k['profiles']}==set(bo))
for p in k['profiles']:
    role=p['classification']['value'];assert role in ROLE_LABEL
    assert p['sale']['value']['scope']=='HOUSE-B-demo-handover'
    for field,a in p.items():
        if field in {'id','objectId'}:continue
        assert a['sourceId'].startswith('SRC-B-') and a['status'] in {'unknown','inferredRole','projectPolicy','generatedExample'}
    if role=='decoration':assert p['sale']['value']['included'] is False
    if role=='furniture':
        assert p['sale']['value']['included'] is True and all(p[x]['value'] for x in ['usage','dimensions','valuation'])
        v=p['valuation']['value'];assert 0<v['minTwd']<=v['maxTwd']
    if role=='storage':
        s=p['storage']['value'];d=p['dimensions']['value']
        assert all(0<s[x]<d[y] for x,y in [('innerWidthCm','widthCm'),('innerDepthCm','depthCm'),('innerHeightCm','heightCm')])
        assert abs(s['envelopeLitres']-s['innerWidthCm']*s['innerDepthCm']*s['innerHeightCm']/1000)<.011
        assert s['loadLimitKg'] is None and p['usage']['value']
    if bo[p['objectId']]['kind']=='Wardrobe':assert p['dimensions']['value']['heightCm']==210
check('role_policy_sources_dimensions_and_storage_math',True)
check('confirmed_fields_not_overwritten_by_examples',all(o['price'] is None and o['dimensions'] is None and o['usageSteps'] is None for o in bo.values()))
results=[]
for q in k['questions']:
    result=query(both,q['question'],house='HOUSE-B',scene=q['sceneId'],object_id=q['objectId'])
    assert result['status']==q['expectedStatus'],(q['id'],result)
    if result['status']=='scenario_answer':
        assert any(f in result['knowledge'] for f in q['requiredFields'])
        if any(a['status']=='generatedExample' for a in result['knowledge'].values()):assert '生成示例' in result['message']
    results.append({'id':q['id'],'question':q['question'],'passed':True,'answer':result})
check('fifty_customer_questions',len(results)==len({q['id'] for q in k['questions']})==50)
r=query(both,'為什麼沒有看到烤箱？',house='HOUSE-B',scene='B-SC04')
check('multiple_b_ovens_clarify_without_a',r['status']=='navigation_clarify' and {o['id'] for o in r['candidates']}=={'B-S01-E02','B-S03-E05'})
r=query(both,'帶我看這個烤箱',house='HOUSE-B',scene='B-SC04',object_id='B-S03-E05')
check('chosen_candidate_resolves_repeated_navigation',r['status']=='scene_navigation' and r['object']['id']=='B-S03-E05')
# A precise marker in the question also selects one without a selected UI object.
r=query(both,'帶我看 B-S03-E05',house='HOUSE-B',scene='B-SC04')
check('selected_b_oven_routes_to_kitchen',r['status']=='scene_navigation' and r['routes'][0]['sceneId']=='B-SC03')
check('b_closets_disambiguate',query(both,'衣櫃多少錢',house='HOUSE-B',scene='B-SC04')['status']=='clarify')
check('cross_house_object_rejected',query(both,'烤箱在哪裡',house='HOUSE-B',scene='B-SC04',object_id='REC-E01')['status']=='invalid_object')
check('cross_house_scene_rejected',query(both,'烤箱在哪裡',house='HOUSE-B',scene='A-SC01')['status']=='invalid_scene')
check('missing_b_fridge_not_replaced_with_a',query(both,'冰箱在哪裡',house='HOUSE-B',scene='B-SC04')['status']=='house_target_unknown')
check('a_navigation_still_only_a',query(both,'烤箱在哪裡',house='HOUSE-A',scene='A-SC03')['object']['id']=='REC-E01')
check('b_decoration_list_scope',all(i.startswith('B-') for i in query(both,'全部擺設',house='HOUSE-B')['objectIds']))
check('b_furniture_list_scope',all(i.startswith('B-') for i in query(both,'哪些家具',house='HOUSE-B')['objectIds']))
bad=deepcopy(both);bad['observations'][-1]['sceneId']='A-SC01'
try:validate_scope(bad)
except ValueError:tests['malformed_cross_house_observation_rejected']=True
else:raise AssertionError('cross-house observation accepted')
g=Graph().parse(ROOT/'house-all.ttl');j=Graph().parse(ROOT/'house-all.jsonld',format='json-ld')
D=Namespace('https://example.org/taya/domain/');A=Namespace('https://example.org/taya/house-a/');B=Namespace('https://example.org/taya/house-b/')
check('combined_rdf_jsonld_equivalent',isomorphic(g,j))
check('separate_b_iris', (B['B-S03-E05'],D.inHouse,B['HOUSE-B']) in g and (A['REC-E01'],D.inHouse,A['HOUSE-A']) in g)
check('houses_explicitly_different',(A['HOUSE-A'],OWL.differentFrom,B['HOUSE-B']) in g)
check('combined_nine_scenes',len(list(g.subjects(RDF.type,D.Scene)))==9)
check('combined_100_questions',len(list(g.subjects(RDF.type,D.CompetencyQuestion)))==100)
valid,_,report=validate(g,shacl_graph=Graph().parse(ROOT/'shapes.ttl'),ont_graph=Graph().parse(ROOT/'domain.ttl'),inference='rdfs')
assert valid,report;check('combined_shacl_conforms',True)
counts={role:sum(p['classification']['value']==role for p in k['profiles']) for role in ROLE_LABEL}
report={'passed':True,'checks':tests,'houseB':{'markers':len(bo),'observations':len(b['observations']),'scenes':4,'media':len(b['media']),'identityReviews':len(b['identityReviews']),'gaps':len(b['gaps']),'roles':counts},'customerQuestions':results,'note':'Visual first inventory with explicit gaps. Test results do not certify all physical objects or actual measurements.'}
(ROOT/'house-b-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'passed':True,'checks':len(tests),'questions':len(results),'roles':counts,'bMarkers':len(bo),'combinedMarkers':len(all_ids)}))
