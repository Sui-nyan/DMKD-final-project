"""Generic task and schema coverage; not a claim of perfect natural-language accuracy."""
import json,os
from collections import Counter
from domain import load_all,resolve,decisions
from claims import read,validate_history
from dialogue_task import merge_task
from query_understanding import ground,validate_plan
from rag import converse
from publication import decision
checks=0
def check(v):
 global checks
 assert v
 checks+=1
DATA=load_all();CAN=resolve(DATA,decisions(None))
P={'intent':'facts','target_type':'object','target_text':'x','reference_type':'object','reference_text':'','relation':'none','position':'none','fields':[],'use_previous':False,'clarification':'','operation':'refine','candidate_ids':[]}
# State transitions do not depend on names, room labels or a specific property.
for field in sorted({c['field'] for c in validate_history(read()).values()}):
 prior={'fields':[field],'plan':{**P,'fields':[field]}}
 merged,refine,reset=merge_task(prior,P,same_target=True)
 check(merged['fields']==[field] and refine)
 merged,_,_=merge_task(prior,{**P,'operation':'change_attribute','fields':['warranty']},same_target=True)
 check(merged['fields']==['warranty'])
 merged,refine,_=merge_task(prior,{**P,'operation':'new_task','fields':['material']},same_target=True)
 check(merged['fields']==['material'] and not refine)
 merged,refine,_=merge_task(prior,{**P,'operation':'new_task','reference_text':'reference','relation':'above','fields':[]},same_target=True)
 check(merged['fields']==[field] and refine and merged['operation']=='refine')
# Every currently modeled object kind can be addressed through the same grounding code.
kind_count=Counter()
for obj in DATA['objects']:
 plan={**P,'operation':'new_task','target_type':'kg:'+obj['kind'],'target_text':obj['label']}
 result=ground(plan,DATA,obj['houseId'],None,CAN)
 check(any(o['id']==obj['id'] for o in result))
 kind_count[obj['kind']]+=1
# All released fields on all objects are accessible as field-key records (no noun rules).
heads=validate_history(read());released=Counter()
for c in heads.values():
 if decision(c,'formal')[0]:released[c['field']]+=1
check(bool(released) and 'dimensions' in released and 'backgroundKnowledge' in released)
# KG schema fields beyond the original hand-maintained list validate without code edits.
plan={**P,'operation':'new_task','target_type':'kg:Curtain','target_text':'布簾','fields':['relocation']}
check(validate_plan(plan,'布簾怎麼搬',None,allowed_types={'object','kg:Curtain'},allowed_fields={'relocation'})['fields']==['relocation'])
# Candidate selections must come exclusively from the pending context.
try:validate_plan({**P,'target_text':'x','candidate_ids':['NOT-IN-CANDIDATES']},'x',None)
except ValueError:check(True)
else:raise AssertionError('unverified candidate accepted')
# A schema-derived kind and a schema-derived field pass through the real RAG path.
old={k:os.environ.get(k) for k in ['GEMINI_API_KEY','GEMINI_MODEL','RAG_USE_LLM']}
try:
 os.environ.update(GEMINI_API_KEY='GENERIC-TEST-NOT-REAL',GEMINI_MODEL='test',RAG_USE_LLM='true')
 obj=next(o for o in DATA['objects'] if o['houseId']=='HOUSE-A' and o['kind']=='Curtain')
 plan={**P,'operation':'new_task','target_type':'kg:Curtain','target_text':obj['label'],'fields':['dimensions']}
 def planner(req,t):return {'candidates':[{'finishReason':'STOP','content':{'parts':[{'text':json.dumps(plan)}]}}]}
 def selector(req,t):
  data=json.loads(json.loads(req.data)['contents'][0]['parts'][0]['text'])
  return {'candidates':[{'finishReason':'STOP','content':{'parts':[{'text':json.dumps({'selected_ids':data['required_ids']})}]}}]}
 result=converse(obj['label']+'的尺寸',plan_transport=planner,transport=selector)
 check(result['status']=='answered' and result['object']['id']==obj['id'])
 check(all(c['field']=='dimensions' for c in result['citations']))
 samples={}
 for claim in heads.values():
  if decision(claim,'showroom')[0]:samples.setdefault((claim['houseId'],claim['field']),claim)
 for (home,field),claim in samples.items():
  obj=next(o for o in DATA['objects'] if o['id']==claim['markerId'] and o['houseId']==home)
  plan={**P,'operation':'new_task','target_type':'kg:'+obj['kind'],'target_text':obj['id'],'fields':[field]}
  result=converse(obj['id']+' '+field,house=home,plan_transport=planner,transport=selector)
  check(result['status']=='answered' and any(c.get('field')==field for c in result['citations']))
finally:
 for k,v in old.items():
  if v is None:os.environ.pop(k,None)
  else:os.environ[k]=v
print(json.dumps({'passed':True,'checks':checks,'objectKinds':len(kind_count),'markersCovered':sum(kind_count.values()),'publishedFieldKinds':len(released),'houseFieldQueryCases':len(samples),'liveModelCalled':False}))
