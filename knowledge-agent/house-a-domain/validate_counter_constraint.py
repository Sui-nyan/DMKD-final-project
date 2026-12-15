"""Explicit counter/upper restriction survives rule and LLM planning routes."""
import os,json,threading,urllib.request
from http.server import ThreadingHTTPServer
from unittest.mock import patch
from rag import converse,PIPELINE_VERSION
from app import Handler
checks=0
def check(v):
 global checks
 assert v
 checks+=1
q='檯面上方的收納櫃多大';expected={'REC-C01','REC-C02','REC-C03'}
r=converse(q,scene='A-SC01',use_llm=False)
check({c['id'] for c in r['candidates']}==expected)
check(r['pipelineVersion']==PIPELINE_VERSION)
chosen=converse('2',scene='A-SC01',conversation_id=r['conversationId'],use_llm=False)
check(chosen['status']=='answered' and chosen['object']['id']=='REC-C02')
check(not converse(q,scene='A-SC05',use_llm=False).get('candidates'))
old={k:os.environ.get(k) for k in ['GEMINI_API_KEY','GEMINI_MODEL','RAG_USE_LLM']}
try:
 os.environ.update(GEMINI_API_KEY='COUNTER-TEST-NOT-REAL',GEMINI_MODEL='test',RAG_USE_LLM='true')
 import rag
 for target_type,target_text,relation,ref in [('cabinet','收納櫃','none',''),('surface','檯面','none',''),('cabinet','收納櫃','below','檯面')]:
  plan={'intent':'facts','target_type':target_type,'target_text':target_text,'reference_type':'object','reference_text':ref,'relation':relation,'position':'none','fields':['dimensions'],'use_previous':False,'clarification':''}
  def transport(req,t):return {'candidates':[{'finishReason':'STOP','content':{'parts':[{'text':json.dumps(plan)}]}}]}
  with patch('rag.profiles',wraps=rag.profiles) as facts:
   r=converse(q,scene='A-SC01',plan_transport=transport)
   check({c['id'] for c in r['candidates']}==expected and facts.call_count==0)
   check(r['queryUnderstanding']['plan']['relation']=='above' and r['queryUnderstanding']['constraintAdjustments'])
finally:
 for k,v in old.items():
  if v is None:os.environ.pop(k,None)
  else:os.environ[k]=v
server=ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start()
try:
 base='http://127.0.0.1:'+str(server.server_port)
 req=urllib.request.Request(base+'/api/rag/chat',data=json.dumps({'question':q,'houseId':'HOUSE-A','sceneId':'A-SC01','useLlm':False}).encode(),headers={'Content-Type':'application/json'})
 r=json.load(urllib.request.urlopen(req));check({c['id'] for c in r['candidates']}==expected)
 status=json.load(urllib.request.urlopen(base+'/api/rag/status'));check(status['pipelineVersion']==PIPELINE_VERSION)
finally:server.shutdown();server.server_close()
print(json.dumps({'passed':True,'checks':checks,'liveModelCalled':False}))
