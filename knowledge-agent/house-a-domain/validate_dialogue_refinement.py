"""Three-turn task preservation across spatial clarification; mocked model only."""
import os,json
from unittest.mock import patch
from rag import converse,PIPELINE_VERSION
checks=0
def check(value):
 global checks
 assert value
 checks+=1
P={'intent':'facts','target_type':'cabinet','target_text':'櫃子','reference_type':'object','reference_text':'','relation':'none','position':'none','fields':['dimensions'],'use_previous':False,'clarification':''}
def mock(plan):
 return lambda req,t:{'candidates':[{'finishReason':'STOP','content':{'parts':[{'text':json.dumps(plan)}]}}]}
def select(req,t):
 payload=json.loads(json.loads(req.data)['contents'][0]['parts'][0]['text'])
 return {'candidates':[{'finishReason':'STOP','content':{'parts':[{'text':json.dumps({'selected_ids':payload['required_ids']})}]}}]}
def ask(q,plan,conversation=None):return converse(q,scene='A-SC01',conversation_id=conversation,plan_transport=mock(plan),transport=select)
expected={'REC-C01','REC-C02','REC-C03'}
# Offline rule mode still preserves the task across a description with no question verb.
r=converse('櫃子有多大',scene='A-SC01',use_llm=False)
s=converse('我是說檯面上方的收納櫃',scene='A-SC01',conversation_id=r['conversationId'],use_llm=False)
check({c['id'] for c in s['candidates']}==expected)
check(s['queryUnderstanding']['dialogueContext']['effectiveFields']==['dimensions'])
t=converse('2',scene='A-SC01',conversation_id=s['conversationId'],use_llm=False)
check(t['status']=='answered' and t['object']['id']=='REC-C02' and {c['field'] for c in t['citations']}=={'dimensions'})
old={k:os.environ.get(k) for k in ['GEMINI_API_KEY','GEMINI_MODEL','RAG_USE_LLM']}
try:
 os.environ.update(GEMINI_API_KEY='DIALOGUE-TEST-NOT-REAL',GEMINI_MODEL='test',RAG_USE_LLM='true')
 import rag
 for fields in [[],['storage']]:
  first=ask('櫃子有多大',P)
  second_plan={**P,'operation':'refine','target_text':'收納櫃','fields':fields,'reference_text':'檯面','relation':'above'}
  with patch('rag.profiles',wraps=rag.profiles) as facts:
   second=ask('檯面上方的收納櫃',second_plan,first['conversationId'])
   check(facts.call_count==0)
  check({c['id'] for c in second['candidates']}==expected)
  check(second['queryUnderstanding']['plan']['fields']==['dimensions'])
  check(second['queryUnderstanding']['dialogueContext']['originalQuestion']=='櫃子有多大')
  third=converse('2',scene='A-SC01',conversation_id=second['conversationId'],transport=select)
  check(third['status']=='answered' and third['object']['id']=='REC-C02')
  check({c['field'] for c in third['citations']}=={'dimensions'})
 first=ask('櫃子有多大',P)
 second=ask('檯面上方的收納櫃',{**P,'operation':'refine','target_text':'收納櫃','fields':[],'reference_text':'檯面','relation':'above'},first['conversationId'])
 third=ask('中間那個',{**P,'operation':'refine','target_text':'中間','position':'center','fields':[],'candidate_ids':['REC-C02']},second['conversationId'])
 check(third['object']['id']=='REC-C02')
 first=ask('櫃子有多大',P)
 changed=ask('那個櫃子能塞A4資料夾嗎',{**P,'operation':'change_attribute','fields':['storage']},first['conversationId'])
 check(changed['queryUnderstanding']['dialogueContext']['effectiveFields']==['storage'])
 first=ask('櫃子有多大',P)
 changed=ask('烤箱估價多少',{**P,'target_type':'oven','target_text':'烤箱','fields':['valuation']},first['conversationId'])
 check(changed['object']['id']=='REC-E01' and {c['field'] for c in changed['citations']}=={'valuation'})
 first=ask('櫃子有多大',P)
 def fail(req,t):raise OSError('TEST ONLY')
 failed=converse('檯面上方的櫃子',scene='A-SC01',conversation_id=first['conversationId'],plan_transport=fail)
 check(failed['status']=='service_unavailable' and not failed['citations'])
 recovered=ask('檯面上方的收納櫃',{**P,'operation':'refine','target_text':'收納櫃','fields':[],'reference_text':'檯面','relation':'above'},first['conversationId'])
 check(recovered['queryUnderstanding']['plan']['fields']==['dimensions'])
 check({c['id'] for c in recovered['candidates']}==expected)
 check('DIALOGUE-TEST-NOT-REAL' not in json.dumps(recovered))
finally:
 for k,v in old.items():
  if v is None:os.environ.pop(k,None)
  else:os.environ[k]=v
print(json.dumps({'passed':True,'checks':checks,'liveModelCalled':False,'pipelineVersion':PIPELINE_VERSION}))
