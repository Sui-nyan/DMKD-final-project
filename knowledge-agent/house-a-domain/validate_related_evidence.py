"""Missing a field must trigger relevant released KG evidence search, not a false absence claim."""
import json,os
from rag import converse
checks=0
def check(v):
 global checks
 assert v
 checks+=1
old={k:os.environ.get(k) for k in ['GEMINI_API_KEY','GEMINI_MODEL','RAG_USE_LLM']}
try:
 os.environ.update(GEMINI_API_KEY='RELATED-TEST-NOT-REAL',GEMINI_MODEL='test',RAG_USE_LLM='true')
 def planner(req,t):
  q=json.loads(json.loads(req.data)['contents'][0]['parts'][0]['text'])['question']
  plan={'intent':'facts','target_type':'object','target_text':'REC-F01','reference_type':'object','reference_text':'','relation':'none','position':'none','fields':['warranty' if '保固' in q else 'material'],'use_previous':False,'clarification':'','operation':'new_task','candidate_ids':[]}
  return {'candidates':[{'finishReason':'STOP','content':{'parts':[{'text':json.dumps(plan)}]}}]}
 seen=[]
 def select_background(req,t):
  data=json.loads(json.loads(req.data)['contents'][0]['parts'][0]['text']);seen.extend(data['evidence'])
  background=next(e for e in data['evidence'] if e.get('field')=='backgroundKnowledge')
  return {'candidates':[{'finishReason':'STOP','content':{'parts':[{'text':json.dumps({'selected_ids':[background['id']]})}]}}]}
 r=converse('REC-F01的材質',mode='formal',plan_transport=planner,transport=select_background)
 check(r['status']=='answered' and any(c.get('field')=='backgroundKnowledge' for c in r['citations']))
 check('木作石紋' in r['message'])
 check(all(c['houseId']=='HOUSE-A' and c['objectId']=='REC-F01' for c in r['citations']))
 check(all(e['status']=='confirmed' for e in seen if e['kind']=='claim'))
 def abstain(req,t):return {'candidates':[{'finishReason':'STOP','content':{'parts':[{'text':'{"selected_ids":[]}' }]}}]}
 r=converse('REC-F01的保固',mode='formal',plan_transport=planner,transport=abstain)
 check(r['status']=='insufficient_evidence' and not r['citations'])
 def fail(req,t):raise OSError('TEST ONLY')
 r=converse('REC-F01的材質',mode='formal',plan_transport=planner,transport=fail)
 check(r['status']=='insufficient_evidence' and not r['citations'])
 check(r['generation']['used'] is False)
finally:
 for k,v in old.items():
  if v is None:os.environ.pop(k,None)
  else:os.environ[k]=v
print(json.dumps({'passed':True,'checks':checks,'liveModelCalled':False}))
