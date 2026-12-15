"""Policy, leakage, identity and real-open-data regression checks."""
import json,tempfile,hashlib
from pathlib import Path
from datetime import datetime,timezone
from copy import deepcopy
from rdflib import Graph,Namespace,RDF,Literal
from domain import ROOT,load_all
from publication import decision,gate_answer
from publication_view import build_view,D
from scope_validation import require_rdf_scope
from claims import read,revise,validate_history
from answer_service import ask
from kg_store import sparql
from retrieval import retrieve
from identity_review import queue,propose
from open_data import lookup,DIR

checks={}
def check(name,result):
    assert result,name
    checks[name]=True
def rejects(name,fn):
    try:fn()
    except Exception:checks[name]=True
    else:raise AssertionError(name)

base={'value':123,'status':'confirmed','sourceId':'SRC-A-USER','evidence':'TEST fixture document p1','lifecycleState':'active'}
check('confirmed_fact_allowed',decision(base,'formal')[0])
for status in ['unknown','pending','generatedExample','projectPolicy','inferredRole','withdrawn','refuted']:
    check('formal_withholds_'+status,not decision({**base,'status':status},'formal')[0])
for status in ['pending','unknown','withdrawn','refuted']:
    check('showroom_withholds_'+status,not decision({**base,'status':status},'showroom')[0])
check('showroom_default_allowed',decision({**base,'status':'generatedExample'},'showroom')[0])
check('missing_confirmation_evidence_rejected',not decision({**base,'evidence':None},'formal')[0])
check('future_fact_not_published',not decision({**base,'effectiveFrom':'2099-01-01T00:00:00+00:00'},'formal')[0])
check('expired_fact_not_published',not decision({**base,'effectiveUntil':'2000-01-01T00:00:00+00:00'},'formal')[0])
check('superseded_fact_not_published',not decision({**base,'lifecycleState':'superseded'},'formal')[0])
r=gate_answer({'status':'scenario_answer','message':'unsafe old 123','knowledge':{'dimensions':{**base,'status':'withdrawn'}}},'showroom')
check('withheld_message_cannot_leak_old_value','123' not in r['message'] and not r['knowledge'])
history=read();new,e=revise(history,'REC-F01','dimensions',None,'withdrawn','SRC-A-USER',None,'TEST ONLY withdrawal')
check('withdrawal_preserves_history',len(new['assertions'])==len(history['assertions'])+1 and validate_history(new)[('REC-F01','dimensions')]['status']=='withdrawn')
rejects('refutation_needs_evidence',lambda:revise(history,'REC-F01','dimensions',None,'refuted','SRC-A-USER',None,'TEST ONLY'))
check('refutation_supported',validate_history(revise(history,'REC-F01','dimensions',None,'refuted','SRC-A-USER','TEST ONLY evidence','TEST ONLY')[0])[('REC-F01','dimensions')]['status']=='refuted')
rejects('claim_rejects_other_house_source',lambda:revise(history,'REC-F01','dimensions',123,'confirmed','SRC-B-USER','test','TEST ONLY'))
A=Namespace('https://example.org/taya/house-a/');B=Namespace('https://example.org/taya/house-b/')
bad=Graph();bad.add((A.marker,D.observedInScene,B.scene))
rejects('cross_house_rdf_before_reasoning',lambda:require_rdf_scope(bad))
check('formal_answer_abstains_on_default',ask('使用','HOUSE-A',object_id='REC-F01',mode='formal')['status']=='insufficient_evidence')
check('showroom_answer_uses_defaults',ask('尺寸','HOUSE-A',object_id='REC-F01',mode='showroom')['status']=='scenario_answer')
check('formal_rdf_has_no_generated_claims',not sparql('PREFIX d: <https://example.org/taya/domain/> ASK { ?s d:knowledgeStatus "generatedExample" }','HOUSE-A')['boolean'])
check('formal_rdf_has_no_generated_values',not sparql('PREFIX d: <https://example.org/taya/domain/> ASK { <https://example.org/taya/house-a/KP-REC-F01-dimensions> d:valueJson ?value }','HOUSE-A')['boolean'])
check('showroom_rdf_exposes_default_explicitly',sparql('PREFIX d: <https://example.org/taya/domain/> ASK { ?s d:knowledgeStatus "generatedExample" }','HOUSE-A','showroom')['boolean'])
check('formal_retrieval_filters_defaults',all(c.get('status')!='generatedExample' for c in retrieve('尺寸','HOUSE-A','REC-F01',mode='formal')['chunks']))
check('showroom_retrieval_preserves_defaults',bool(retrieve('尺寸','HOUSE-A','REC-F01',mode='showroom')['chunks']))
check('named_graph_cannot_escape_house',not sparql('ASK { GRAPH <https://example.org/taya/graph/HOUSE-B/showroom> { ?s ?p ?o }}','HOUSE-A','showroom')['boolean'])
rows=queue();check('identity_counts_not_inflated',len(rows)==344 and sum(bool(r['physicalAssetId']) for r in rows)==3)
check('pending_referents_retained',sum(not r['physicalAssetId'] for r in rows)==341)
data=load_all();pair=data['identityReviews'][0]
rejects('identity_review_needs_evidence',lambda:propose(pair['id'],'same','Reviewer','SRC-A-USER',''))
rejects('identity_review_rejects_generated_source',lambda:propose(pair['id'],'same','Reviewer','SRC-A-GENERATED','test'))
_,event=propose(pair['id'],'pending','TEST reviewer','SRC-A-USER','TEST ONLY unresolved')
check('pending_review_does_not_create_asset',event['decision']=='pending' and len(load_all()['physicalAssets'])==3)
meta=json.loads((DIR/'energy-source.json').read_text('utf-8'))
check('open_data_raw_hash_verified',hashlib.sha256((DIR/'refrigerator-energy.csv').read_bytes()).hexdigest()==meta['sha256'])
check('open_data_has_real_rows_and_license',meta['rowCount']>0 and meta['licenseUrl']=='https://data.gov.tw/license')
hit=lookup('HOUSE-A','TR-B1142GD','大同綜合訊電股份有限公司')
check('open_data_exact_lookup_from_rdf',hit['status']=='catalog_match' and hit['matches'][0]['energyGrade']==1)
check('open_data_does_not_bind_display_asset',hit['installedProductConfirmed'] is False)
check('open_data_requires_manufacturer',lookup('HOUSE-A','TR-B1142GD')['status']=='clarify_manufacturer')
check('unidentified_fridge_does_not_get_random_grade',lookup('HOUSE-A',object_id='REC-FR01')['status']=='needs_product_model')
rejects('open_data_rejects_wrong_house_object',lambda:lookup('HOUSE-B','TR-B1142GD',object_id='REC-FR01'))
check('open_data_no_match_not_false_fact',lookup('HOUSE-A','NOT-A-REAL-REGISTERED-MODEL','unknown')['status']=='catalog_not_found')
# Snapshot invalidation is checked in a separate temporary fixture, never editing live data.
import kg_store
oldroot=kg_store.ROOT
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp);(p/'runtime').mkdir();(p/'input.json').write_text('one')
    (p/'runtime/store-manifest.json').write_text(json.dumps({'inputs':{'input.json':hashlib.sha256(b'one').hexdigest()}}))
    try:
        kg_store.ROOT=p;kg_store.ensure_snapshot();(p/'input.json').write_text('two')
        rejects('changed_or_revoked_data_invalidates_snapshot',kg_store.ensure_snapshot)
    finally:kg_store.ROOT=oldroot
(ROOT/'release-validation.json').write_text(json.dumps({'passed':True,'checks':checks},indent=2),'utf-8')
print(json.dumps({'passed':True,'checks':len(checks)}))
