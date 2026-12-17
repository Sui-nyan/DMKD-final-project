"""Validate scenario provenance, plausible arithmetic, and 50 customer questions."""
import json
from rdflib import Graph,Namespace,RDF
from domain import ROOT,load,query
from enrichment import load_knowledge,ROLE_LABEL

d=load();k=load_knowledge();byid={o['id']:o for o in d['objects']}
profiles={p['objectId']:p for p in k['profiles']};sources={s['id'] for s in k['sources']}
checks={}
def check(name,condition):
    assert condition,name
    checks[name]=True
check('all_markers_classified_once',len(profiles)==len(k['profiles'])==len(byid) and set(profiles)==set(byid))
check('fifty_unique_questions',len(k['questions'])==len({q['id'] for q in k['questions']})==50)
for p in profiles.values():
    role=p['classification']['value'];assert role in ROLE_LABEL
    for field,v in p.items():
        if field in {'id','objectId'}:continue
        assert v['sourceId'] in sources and v['status'] in {'generatedExample','projectPolicy','inferredRole','unknown'}
        if v['value'] is None:assert v['status']=='unknown'
    if role=='decoration':assert p['sale']['value']['included'] is False and p['purpose']['value']=='showroomDecoration'
    if role=='furniture':
        assert p['sale']['value']['included'] is True
        assert all(p[f]['value'] is not None for f in ['dimensions','valuation','usage'])
        val=p['valuation']['value'];assert 0<val['minTwd']<=val['maxTwd'] and val['isAdditionalCharge'] is False
    if role=='storage':
        s=p['storage']['value'];outer=p['dimensions']['value']
        assert all(0<s[a]<outer[b] for a,b in [('innerWidthCm','widthCm'),('innerDepthCm','depthCm'),('innerHeightCm','heightCm')])
        assert abs(s['envelopeLitres']-s['innerWidthCm']*s['innerDepthCm']*s['innerHeightCm']/1000)<.011
        assert abs(s['planningUsableLitres']-s['envelopeLitres']*s['usableFactor'])<.011
        assert s['loadLimitKg'] is None and s['capacityBasis']=='hypotheticalModuleNotMeasured'
    if role not in {'furniture','decoration'}:assert p['sale']['value']['included'] is None
check('provenance_policy_furniture_storage_arithmetic',True)
check('confirmed_specs_still_not_overwritten',all(o['price'] is None and o['dimensions'] is None and o['usageSteps'] is None for o in byid.values()))
results=[]
for q in k['questions']:
    r=query(d,q['question'],scene=q['sceneId'],object_id=q['objectId'])
    assert r['status']==q['expectedStatus'],(q['id'],q['question'],r)
    if r['status']=='scenario_answer':
        assert any(f in r['knowledge'] for f in q['requiredFields']),(q,r)
        if any(v['status']=='generatedExample' for v in r['knowledge'].values()):assert '生成示例' in r['message']
    results.append({**q,'actualStatus':r['status'],'answer':r,'passed':True})
check('customer_questions_answer_expected_fields_with_status',True)
amb=query(d,'這個置物櫃多少錢？',scene='A-SC01');check('ambiguity_before_generated_answer',amb['status']=='clarify' and len(amb['candidates'])>1)
check('wrong_scene_rejected',query(d,'尺寸',scene='A-SC02',object_id='REC-F01')['status']=='object_not_visible')
check('unconfirmed_equipment_not_included',profiles['REC-FR01']['sale']['value']['included'] is None)
check('safety_fixture_not_decoration',profiles['REC-B05']['classification']['value']=='fixture')
check('material_unknown_not_inferred',query(d,'材質',object_id='A-S02-F03')['knowledge']['material']['value'] is None)
check('no_guaranteed_fit', '不能只看示例公升數' in query(d,'放得下嗎',object_id='REC-C07')['message'])
g=Graph().parse(ROOT/'house-a.ttl');D=Namespace('https://example.org/taya/domain/')
check('profiles_and_questions_in_rdf',len(list(g.subjects(RDF.type,D.KnowledgeProfile)))==170 and len(list(g.subjects(RDF.type,D.CompetencyQuestion)))==50)
check('assertion_sources_complete',all(len(list(g.objects(a,D.assertionSource)))==1 for a in g.subjects(RDF.type,D.KnowledgeAssertion)))
for name,n in [('09-decor-excluded.rq',61),('10-furniture-estimates.rq',0),('11-storage-examples.rq',0)]:
    check(name,len(list(g.query((ROOT/'queries'/name).read_text(encoding='utf-8'))))==n)
counts={role:sum(p['classification']['value']==role for p in profiles.values()) for role in ROLE_LABEL}
report={'passed':True,'checks':checks,'roleCounts':counts,'customerQuestions':results,'notice':k['notice']}
(ROOT/'enrichment-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'passed':True,'checks':len(checks),'customerQuestions':len(results),'roleCounts':counts}))
