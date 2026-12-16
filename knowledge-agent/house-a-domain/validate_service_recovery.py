"""Transport failures are not semantic ambiguity; request history survives recovery."""
import json,os,socket,urllib.error
from unittest.mock import patch
from query_understanding import understand
from rag import converse
from service_errors import classify
checks=0
def check(v):
 global checks
 assert v
 checks+=1
old={k:os.environ.get(k) for k in ['GEMINI_API_KEY','GEMINI_MODEL','GEMINI_TIMEOUT_SECONDS','RAG_USE_LLM']}
try:
 os.environ.update(GEMINI_API_KEY='SERVICE-TEST-NOT-REAL',GEMINI_MODEL='test',GEMINI_TIMEOUT_SECONDS='37',RAG_USE_LLM='true')
 seen=[]
 def timeout(req,budget):seen.append(budget);raise TimeoutError('TEST secret detail')
 plan,meta=understand('櫃子尺寸','HOUSE-A',None,transport=timeout)
 check(plan is None and seen==[37])
 check(meta['failureKind']=='timeout' and meta['reason']=='planner_timeout' and meta['timeoutSeconds']==37)
 check('secret' not in json.dumps(meta))
 check(classify(urllib.error.HTTPError('test',503,'x',None,None),'query_understanding',1,30)['failureKind']=='provider_http')
 check(classify(urllib.error.HTTPError('test',403,'x',None,None),'query_understanding',1,30)['retryable'] is False)
 check(classify(urllib.error.URLError(socket.gaierror('test')),'query_understanding',1,30)['failureKind']=='dns')
 import rag
 with patch('rag.profiles',wraps=rag.profiles) as facts:
  first=converse('櫃子尺寸多少',scene='A-SC01',plan_transport=timeout)
  second=converse('檯面上方的櫃子',scene='A-SC01',conversation_id=first['conversationId'],plan_transport=timeout)
  check(first['status']==second['status']=='service_unavailable')
  check(facts.call_count==0)
 check(second['retainedTurns']==['櫃子尺寸多少','檯面上方的櫃子'])
 def recovered(req,budget):
  payload=json.loads(json.loads(req.data)['contents'][0]['parts'][0]['text'])
  check(payload['unprocessedTurns']==second['retainedTurns'])
  p={'intent':'facts','target_type':'cabinet','target_text':'櫃子','reference_type':'surface','reference_text':'檯面','relation':'above','position':'none','fields':['dimensions'],'use_previous':False,'clarification':'','operation':'refine','candidate_ids':[]}
  return {'candidates':[{'finishReason':'STOP','content':{'parts':[{'text':json.dumps(p)}]}}]}
 result=converse('檯面上方的櫃子',scene='A-SC01',conversation_id=first['conversationId'],plan_transport=recovered)
 check({c['id'] for c in result['candidates']}=={'REC-C01','REC-C02','REC-C03'})
 check(result['queryUnderstanding']['dialogueContext']['originalQuestion']=='櫃子尺寸多少')
 check(result['queryUnderstanding']['plan']['fields']==['dimensions'])
 def selection(req,budget):
  payload=json.loads(json.loads(req.data)['contents'][0]['parts'][0]['text'])
  return {'candidates':[{'finishReason':'STOP','content':{'parts':[{'text':json.dumps({'selected_ids':payload['required_ids']})}]}}]}
 answer=converse('2',scene='A-SC01',conversation_id=result['conversationId'],transport=selection)
 check(answer['status']=='answered' and answer['object']['id']=='REC-C02')
 check({c['field'] for c in answer['citations']}=={'dimensions'})
 check('SERVICE-TEST-NOT-REAL' not in json.dumps(answer))
 from model_transport import request_json
 calls=[]
 def transient(req,budget):
  calls.append(budget)
  if len(calls)==1:raise urllib.error.HTTPError('test',503,'test',None,None)
  return {'ok':True}
 raw,count=request_json(None,5,transient)
 check(raw=={'ok':True} and count==2 and len(calls)==2 and 0<calls[1]<calls[0])
finally:
 for k,v in old.items():
  if v is None:os.environ.pop(k,None)
  else:os.environ[k]=v
print(json.dumps({'passed':True,'checks':checks,'liveModelCalled':False}))
