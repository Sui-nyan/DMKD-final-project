"""Observable provenance, including scope/withholding and mocked Gemini selection."""
import json,os,threading,urllib.request
from http.server import ThreadingHTTPServer
from rag import converse
from app import Handler
checks=0
def check(value):
 global checks
 assert value
 checks+=1
r=converse('REC-F01的尺寸與價格？',mode='formal',use_llm=False)
t=r['evidenceTrace'];nodes={n['id']:n for n in t['nodes']}
check(t['kind']=='observable_evidence_provenance' and t['liveProgress'] is False)
check(t['inferenceMode']=='asserted_graph_lookup')
check({s['stage'] for s in t['steps']}=={'scope','understanding','identify','kg_lookup','publication','retrieval','related_evidence','selection','model','answer'})
check(len([n for n in t['nodes'] if n['kind']=='claim'])==2)
check(all('evidence:'+c['id'] in nodes for c in r['citations']))
check(all(e['from'] in nodes and e['to'] in nodes for e in t['edges']))
check(any(n.get('provenanceKind')=='userAttestation' for n in t['nodes']))
check(any(e['to']=='answer' for e in t['edges']))
check(next(s for s in t['steps'] if s['stage']=='selection')['details']['geminiUsed'] is False)
check([s['elapsedMs'] for s in t['steps']]==sorted(s['elapsedMs'] for s in t['steps']))
held=converse('REC-E01的背景？',mode='formal',use_llm=False)
check(held['status']=='insufficient_evidence')
check('BOSCH' not in json.dumps(held['evidenceTrace'],ensure_ascii=False))
check(not any(n['kind']=='claim' for n in held['evidenceTrace']['nodes']))
check(next(s for s in held['evidenceTrace']['steps'] if s['stage']=='publication')['details']['withheldFields'])
ambiguous=converse('接待廳的櫃子尺寸？',use_llm=False)
check(ambiguous['status']=='answered' and len(ambiguous['candidates'])==6 and ambiguous['selection']['status']=='ambiguous')
check(next(s for s in ambiguous['evidenceTrace']['steps'] if s['stage']=='identify')['details']['requiresClarification'])
nav=converse('這裡看不到烤箱，要去哪個場景？',scene='A-SC05',use_llm=False)
check(any(n['kind']=='observation' for n in nav['evidenceTrace']['nodes']))
check(any(e['relation']=='observedInScene' for e in nav['evidenceTrace']['edges']))
scope=converse('房屋A和房屋B的尺寸？',use_llm=False)
check(scope['status']=='clarify_scope' and scope['evidenceTrace']['steps'][0]['details']['queryExecuted'] is False)
old={k:os.environ.get(k) for k in ['GEMINI_API_KEY','GEMINI_MODEL','RAG_USE_LLM']}
try:
 os.environ.update(GEMINI_API_KEY='TRACE-TEST-NOT-REAL',GEMINI_MODEL='trace-test',RAG_USE_LLM='true')
 def transport(request,timeout):
  payload=json.loads(request.data);prompt=json.loads(payload['contents'][0]['parts'][0]['text'])
  return {'candidates':[{'finishReason':'STOP','content':{'parts':[{'text':json.dumps({'selected_ids':prompt['required_ids']})}]}}]}
 def planning(req,t):
  p={'intent':'facts','target_type':'object','target_text':'REC-F01','reference_type':'object','reference_text':'','relation':'none','position':'none','fields':['dimensions'],'use_previous':False,'clarification':'','operation':'new_task','candidate_ids':[]}
  return {'candidates':[{'finishReason':'STOP','content':{'parts':[{'text':json.dumps(p)}]}}]}
 model=converse('REC-F01的尺寸？',mode='formal',transport=transport,plan_transport=planning)
 selection=next(s for s in model['evidenceTrace']['steps'] if s['stage']=='selection')['details']
 check(selection['geminiUsed'] and selection['selectedEvidenceIds']==[c['id'] for c in model['citations']])
 check('TRACE-TEST-NOT-REAL' not in json.dumps(model))
 check('systemInstruction' not in json.dumps(model) and 'contents' not in json.dumps(model))
finally:
 for k,v in old.items():
  if v is None:os.environ.pop(k,None)
  else:os.environ[k]=v
server=ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start()
try:
 req=urllib.request.Request(f'http://127.0.0.1:{server.server_port}/api/rag/chat',data=json.dumps({'question':'REC-F01的尺寸？','useLlm':False}).encode(),headers={'Content-Type':'application/json'})
 response=json.load(urllib.request.urlopen(req));check(bool(response['evidenceTrace']['traceId']))
finally:server.shutdown();server.server_close()
print(json.dumps({'passed':True,'checks':checks,'liveModelCalled':False}))
