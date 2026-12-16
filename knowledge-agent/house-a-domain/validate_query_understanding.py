"""Query planning is validated before grounding/fact lookup; only mocked API calls."""
import os,json,copy,urllib.error
from unittest.mock import patch
from rag import converse
from query_understanding import validate_plan
checks=0
def check(v):
 global checks
 assert v
 checks+=1
BASE={'intent':'facts','target_type':'cabinet','target_text':'櫃子','reference_type':'refrigerator','reference_text':'冰箱','relation':'near','position':'none','fields':['dimensions'],'use_previous':False,'clarification':''}
def response(plan):return {'candidates':[{'finishReason':'STOP','content':{'parts':[{'text':json.dumps(plan)}]}}]}
def select_transport(req,timeout):
 prompt=json.loads(json.loads(req.data)['contents'][0]['parts'][0]['text'])
 return response({'selected_ids':prompt['required_ids']})
def execute(question,plan,**kwargs):return converse(question,transport=select_transport,plan_transport=lambda req,t:response(plan),**kwargs)
old={k:os.environ.get(k) for k in ['GEMINI_API_KEY','GEMINI_MODEL','RAG_USE_LLM']}
try:
 os.environ.update(GEMINI_API_KEY='QUERY-TEST-NOT-REAL',GEMINI_MODEL='query-test',RAG_USE_LLM='true')
 import rag
 original=rag.profiles
 with patch('rag.profiles',wraps=original) as facts:
  def planner(req,t):
   check(facts.call_count==0)
   payload=json.loads(json.loads(req.data)['contents'][0]['parts'][0]['text'])
   check(payload['question']=='冰箱旁的櫃子有多大' and 'evidence' not in payload)
   return response(BASE)
  r=converse('冰箱旁的櫃子有多大',plan_transport=planner,transport=select_transport)
  check(facts.call_count==0)
 check(r['status']=='answered' and {c['id'] for c in r['candidates']}=={'REC-C01','REC-C04'})
 check({e['objectId'] for e in r['citations']}=={'REC-C01','REC-C04'})
 check(r['queryUnderstanding']['generation']['used'])
 pending_id=r['conversationId']
 clarification={**BASE,'operation':'refine','target_text':'下面','reference_type':'object','reference_text':'','relation':'none','position':'lower','fields':[]}
 follow=execute('下面那個',clarification,conversation_id=pending_id)
 check(follow['status']=='answered' and follow['object']['id']=='REC-C04' and {c['field'] for c in follow['citations']}=={'dimensions'})
 check(follow['queryUnderstanding']['inheritedPendingContext'])
 new_pending=execute('冰箱旁的櫃子有多大',BASE)
 chosen=converse('1',conversation_id=new_pending['conversationId'],use_llm=False)
 check(chosen['status']=='answered' and {c['field'] for c in chosen['citations']}=={'dimensions'})
 p={**BASE,'position':'lower'}
 r=execute('冰箱旁下方的櫃子有多大',p)
 check(r['status']=='answered' and r['object']['id']=='REC-C04')
 check({c['field'] for c in r['citations']}=={'dimensions'})
 check(r['generation']['used'] and r['queryUnderstanding']['generation']['used'])
 stages=[s['stage'] for s in r['evidenceTrace']['steps']]
 check(stages.index('understanding')<stages.index('identify')<stages.index('kg_lookup'))
 p={**BASE,'target_text':'收納高櫃','reference_type':'oven','reference_text':'烤箱','position':'tall'}
 r=execute('烤箱旁的收納高櫃有多大',p)
 check(r['object']['id']=='REC-C07' and {c['field'] for c in r['citations']}=={'dimensions'})
 # Canonical type normalizes colloquial names, while the original spans remain visible.
 p={**BASE,'reference_text':'冷藏機'}
 r=execute('冷藏機旁的櫃子有多大',p)
 check({c['id'] for c in r['candidates']}=={'REC-C01','REC-C04'})
 p={**BASE,'reference_type':'oven','reference_text':'烤箱','relation':'left','position':'tall','target_text':'高櫃'}
 r=execute('烤箱左側的高櫃有多大',p)
 check(r['status']=='not_found' and not r['citations'])
 p={**BASE,'intent':'navigate','target_type':'oven','target_text':'烤箱','reference_type':'object','reference_text':'','relation':'none','fields':[]}
 r=execute('這個地方怎麼沒看到烤箱',p,scene='A-SC05')
 check(r['status']=='scene_navigation' and r['object']['id']=='REC-E01')
 p={**BASE,'target_type':'object','target_text':'它','reference_type':'object','reference_text':'','relation':'none','fields':['valuation'],'use_previous':True}
 known=converse('REC-F01尺寸',use_llm=False)
 r=execute('它多少錢',p,conversation_id=known['conversationId'])
 check(r['object']['id']=='REC-F01' and {c['field'] for c in r['citations']}=={'valuation'})
 with patch('rag.profiles',wraps=original) as facts:
  def failure(req,t):raise urllib.error.HTTPError('https://example.test',503,'test',None,None)
  r=converse('冰箱旁的櫃子有多大',plan_transport=failure,transport=select_transport)
  check(r['status']=='service_unavailable' and facts.call_count==0 and not r['citations'])
  check(r['queryUnderstanding']['generation']['reason']=='planner_http_503')
 with patch('rag.profiles',wraps=original) as facts:
  r=execute('冰箱旁的櫃子有多大',{**BASE,'sql':'SELECT *'})
  check(r['status']=='processing_error' and facts.call_count==0)
 r=execute('冰箱旁的櫃子有多大',{**BASE,'reference_text':'不存在於提問的物件'})
 check(r['status']=='processing_error')
 check('QUERY-TEST-NOT-REAL' not in json.dumps(r))
 r=execute('冰箱旁的櫃子有多大',BASE,house='HOUSE-B')
 check(all(c['houseId']=='HOUSE-B' for c in r.get('candidates',[])))
finally:
 for k,v in old.items():
  if v is None:os.environ.pop(k,None)
  else:os.environ[k]=v
print(json.dumps({'passed':True,'checks':checks,'liveModelCalled':False}))
