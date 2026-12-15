"""Bounded ReAct actions, release scope, evidence lineage and adaptive observations."""
import os,json,threading,urllib.request
from http.server import ThreadingHTTPServer
from app import Handler
from unittest.mock import patch
from domain import load_all,resolve,decisions
from react_agent import ToolSession,MAX_TOOLS
from rag import converse
checks=0
def check(v):
 global checks
 assert v
 checks+=1
D=load_all();C=resolve(D,decisions(None));obj=next(o for o in D['objects'] if o['id']=='REC-F01')
t=ToolSession('尺寸','HOUSE-A','A-SC01','formal',D,[obj],['dimensions'],C,None)
for action,args in [('get_object_facts',{'objectId':'B-S01-F01','fields':['dimensions']}),('get_object_facts',{'objectId':'REC-F01','fields':['DROP']}),('get_object_facts',{'objectId':'REC-F01','fields':['dimensions'],'houseId':'HOUSE-B'}),('find_objects',{'descriptor':'不存在於原問題','position':'none'})]:
 try:t.execute(action,args)
 except ValueError:check(True)
 else:raise AssertionError('Unsafe action accepted')
t.fields=['warranty']
check(t.execute('get_object_facts',{'objectId':'REC-F01','fields':['warranty']})['evidence']==[])
upper_objects=[o for o in D['objects'] if o['id'] in {'REC-C01','REC-C02','REC-C03','REC-C04','REC-C05','REC-C07'}]
scope=ToolSession('上方櫃子的尺寸','HOUSE-A','A-SC01','formal',D,upper_objects,['dimensions'],C,None)
check(set(scope.execute('find_objects',{'position':'upper'})['candidateIds'])=={'REC-C01','REC-C02','REC-C03'})
old={k:os.environ.get(k) for k in ['GEMINI_API_KEY','GEMINI_MODEL','RAG_USE_LLM']}
def wrap(action):return {'candidates':[{'finishReason':'STOP','content':{'parts':[{'text':json.dumps(action)}]}}]}
def parse(req):return json.loads(json.loads(req.data)['contents'][0]['parts'][0]['text'])
try:
 os.environ.update(GEMINI_API_KEY='REACT-TEST-NOT-REAL',GEMINI_MODEL='test',RAG_USE_LLM='true')
 def facts_then_answer(req,timeout):
  p=parse(req);obs=p['observations']
  if not obs:return wrap({'tool':'get_object_facts','arguments':{'objectId':p['candidates'][0]['id'],'fields':['dimensions']}})
  return wrap({'tool':'answer_with_sources','arguments':{'evidenceIds':[e['id'] for e in obs[-1]['result']['evidence']]}})
 r=converse('尺寸',object_id='REC-F01',mode='formal',use_react=True,agent_transport=facts_then_answer)
 check(r['status']=='answered' and '160×65×105' in r['message'])
 check(r['agent']['toolCalls']==1 and len(r['agent']['decisions'])==2)
 check(r['agent']['architecture']=='bounded_react' and r['agent']['hiddenReasoningExposed'] is False)
 check(all(c['houseId']=='HOUSE-A' and c['objectId']=='REC-F01' for c in r['citations']))
 check(any(s['stage']=='react_observation' for s in r['evidenceTrace']['steps']))
 check('REACT-TEST-NOT-REAL' not in json.dumps(r))
 other=next(o for o in D['objects'] if o['houseId']=='HOUSE-B' and o['kind']=='CabinetFront')
 other_answer=converse('尺寸',house='HOUSE-B',object_id=other['id'],use_react=True,agent_transport=facts_then_answer)
 check(other_answer['status']=='answered' and all(c['houseId']=='HOUSE-B' for c in other_answer['citations']))
 def related_then_stop(req,timeout):
  obs=parse(req)['observations']
  if not obs:return wrap({'tool':'get_object_facts','arguments':{'objectId':'REC-F01','fields':['warranty']}})
  if len(obs)==1:
   check(obs[0]['result']['withheldFields'] and not obs[0]['result']['evidence'])
   return wrap({'tool':'search_related_evidence','arguments':{'objectId':'REC-F01'}})
  return wrap({'tool':'abstain','arguments':{}})
 r=converse('保固',object_id='REC-F01',mode='formal',use_react=True,agent_transport=related_then_stop)
 check(r['status']=='insufficient_evidence' and r['agent']['toolCalls']==2 and not r['citations'])
 check(all(e['status']=='confirmed' for e in r['agent']['observations'][1]['result']['evidence'] if e['kind']=='claim'))
 def nav(req,timeout):
  obs=parse(req)['observations']
  if not obs:return wrap({'tool':'get_scene_routes','arguments':{'objectId':'REC-E01'}})
  return wrap({'tool':'answer_with_sources','arguments':{'evidenceIds':[e['id'] for e in obs[-1]['result']['evidence']]}})
 r=converse('在哪裡',object_id='REC-E01',scene='A-SC05',use_react=True,agent_transport=nav)
 check(r['status']=='scene_navigation' and r['routes'][0]['sceneId']=='A-SC01')
 check(all(c['kind']=='observation' and c['houseId']=='HOUSE-A' for c in r['citations']))
 def invented(req,t):return wrap({'tool':'answer_with_sources','arguments':{'evidenceIds':['MADE-UP']}})
 r=converse('尺寸',object_id='REC-F01',use_react=True,agent_transport=invented)
 check(r['status']=='processing_error' and not r['citations'])
 def repeat(req,t):return wrap({'tool':'get_object_facts','arguments':{'objectId':'REC-F01','fields':['dimensions']}})
 r=converse('尺寸',object_id='REC-F01',use_react=True,agent_transport=repeat)
 check(r['status']=='processing_error' and r['agent']['toolCalls']==1)
 def escape(req,t):return wrap({'tool':'get_object_facts','arguments':{'objectId':'B-S01-F01','fields':['dimensions']}})
 r=converse('尺寸',object_id='REC-F01',use_react=True,agent_transport=escape)
 check(r['agent']['observations'][0].get('error') and not r['citations'])
 p={'intent':'facts','target_type':'cabinet','target_text':'櫃子','reference_type':'object','reference_text':'','relation':'none','position':'none','fields':['dimensions'],'use_previous':False,'clarification':'','operation':'new_task','candidate_ids':[]}
 def planner(req,t):return wrap(p)
 def clarify(req,t):return wrap({'tool':'ask_clarification','arguments':{}})
 import kg_store
 with patch('kg_store.profiles',wraps=kg_store.profiles) as queries:
  r=converse('櫃子尺寸',scene='A-SC01',use_react=True,plan_transport=planner,agent_transport=clarify)
  check(r['status']=='clarify' and len(r['candidates'])==6 and queries.call_count==0)
 check(r['agent']['toolCalls']<=MAX_TOOLS)
 server=ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start()
 try:
  def decisions(payload,transport=None):
   if not payload['observations']:return {'tool':'get_object_facts','arguments':{'objectId':'REC-F01','fields':['dimensions']}},{'used':True,'provider':'gemini','model':'MOCK'}
   return {'tool':'answer_with_sources','arguments':{'evidenceIds':[e['id'] for e in payload['observations'][-1]['result']['evidence']]}},{'used':True,'provider':'gemini','model':'MOCK'}
  with patch('react_agent.decide',side_effect=decisions):
   req=urllib.request.Request('http://127.0.0.1:'+str(server.server_port)+'/api/rag/chat',data=json.dumps({'question':'尺寸','objectId':'REC-F01','mode':'formal'}).encode(),headers={'Content-Type':'application/json'})
   http_result=json.load(urllib.request.urlopen(req))
   check(http_result['agent']['architecture']=='bounded_react' and http_result['status']=='answered')
 finally:server.shutdown();server.server_close()
finally:
 for k,v in old.items():
  if v is None:os.environ.pop(k,None)
  else:os.environ[k]=v
print(json.dumps({'passed':True,'checks':checks,'liveModelCalled':False}))
