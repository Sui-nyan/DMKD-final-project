"""User-attested reception import checks; no live model calls."""
import json
from domain import load,load_all
from claims import read,validate_history
from publication import decision
from kg_store import profiles,ensure_snapshot,sparql
from rag import converse
checks=0
def check(v):
 global checks
 assert v
 checks+=1
heads=validate_history(read());data=load();source='SRC-A-USER-RECEPTION-20261214'
received=[c for c in heads.values() if c['sourceId']==source]
check(len(received)==156)
check(len({c['markerId'] for c in received})==39)
check(all(c['houseId']=='HOUSE-A' for c in received))
check(sum(c['status']=='pending' for c in received)==19)
check(all(not decision(c,'formal')[0] for c in received if c['status']=='pending'))
check(heads[('REC-F01','dimensions')]['value']['widthCm']==160)
check(heads[('REC-C07','dimensions')]['value']['widthCm']==30)
check(heads[('REC-C04-D01','dimensions')]['value']['basis']=='userConfirmedInnerDimensions')
check('widthCm' not in heads[('REC-C04-D01','dimensions')]['value'])
check(heads[('REC-B07','valuation')]['value']['pricingUnit']=='perPing')
check(heads[('REC-C05-D01','valuation')]['value']['minTwd'] is None)
check(heads[('REC-C05-D01','valuation')]['value']['includedInParentId']=='REC-C05')
check(len(data['objects'])==170)
check(heads[('REC-E01','backgroundKnowledge')]['status']=='pending')
check(heads[('REC-C04-P01','storage')]['status']=='pending')
ensure_snapshot()
r=converse('REC-F01的尺寸？',mode='formal',use_llm=False)
check(r['status']=='answered' and '160×65×105' in r['message'] and '180×65×105' not in r['message'])
r=converse('REC-FR01的容量？',mode='formal',use_llm=False)
check(r['status']=='answered' and '260–280L' in r['message'])
r=converse('REC-C07的估價？',mode='formal',use_llm=False)
check(r['status']=='answered' and '45,000' in r['message'] and all(c['sourceId']==source for c in r['citations']))
r=converse('REC-E01的背景？',mode='formal',use_llm=False)
check(r['status']=='insufficient_evidence' and 'BOSCH' not in r['message'])
r=converse('REC-E02的背景？',mode='showroom',use_llm=False)
check(r['status']=='insufficient_evidence')
r=converse('REC-C04-D01的尺寸？',mode='formal',use_llm=False)
check('內徑54×50×12' in r['message'] and '外觀尺寸' not in r['message'])
check(all(p['sourceId']!=source for p in profiles('HOUSE-B')))
from answer_service import ask
for q,marker,expected in [('尺寸','REC-O02','直徑18×高30'),('容量','REC-FR01','260–280L'),('估價','REC-C05-D01','未提供獨立售價')]:
    result=ask(q,'HOUSE-A',object_id=marker,mode='formal')
    check(result['status']=='scenario_answer' and expected in result['message'])
print(json.dumps({'passed':True,'checks':checks,'liveModelCalled':False}))
