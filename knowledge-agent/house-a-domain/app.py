"""Read-only local review UI. Only explicit CLI review --apply persists decisions."""
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse,parse_qs
from pathlib import Path
import argparse,json,os
from domain import ROOT,load,load_all,decisions,query,resolve
from request_errors import KgRequestError

# Metadata only: never log question text, answers, claim values or keys.
def _log_event(event,**fields):
    print(f'[kg] {event} '+json.dumps(fields,ensure_ascii=False,default=str),flush=True)

def _pick(mapping,keys):
    return {key:mapping.get(key) for key in keys if mapping.get(key) is not None}

def _log_model_config():
    from gemini_client import status as model_status
    try:
        state=model_status()
    except ValueError as error:
        _log_event('config',provider='gemini',configured=False,reason='invalid_configuration',error=str(error)[:200])
        print('[kg] WARNING Gemini model configuration is invalid; chat requests may degrade to service_unavailable',flush=True)
        return
    _log_event('config',**_pick(state,('provider','configured','model','reason')))
    if not state.get('configured'):
        print(f'[kg] WARNING Gemini model is not configured ({state.get("reason")}); chat requests will return service_unavailable',flush=True)

def _log_chat_result(request_id,body,result):
    understanding=result.get('queryUnderstanding') or {}
    understanding_generation=understanding.get('generation') or {}
    generation=result.get('generation') or {}
    agent=result.get('agent') or {}
    decisions=agent.get('decisions') or []
    _log_event('chat',
        requestId=request_id,
        status=result.get('status'),
        failureStage=result.get('failureStage'),
        retryable=result.get('retryable'),
        houseId=body.get('houseId','HOUSE-A'),
        sceneId=body.get('sceneId'),
        mode=body.get('mode','showroom'),
        engine=body.get('engine','kg'),
        useLlm=body.get('useLlm',True),
        latencyMs=result.get('latencyMs'),
        candidateCount=len(result.get('candidates') or []),
        citationCount=len(result.get('citations') or []),
        routeCount=len(result.get('routes') or []),
        queryUnderstanding=_pick(understanding_generation,('used','reason','failureKind','retryable','model','httpStatus','attemptCount','elapsedMs','timeoutSeconds','validationErrors')),
        generation=_pick(generation,('used','reason','failureKind','retryable','model','httpStatus','attemptCount','elapsedMs','timeoutSeconds','validationErrors')),
        agent=_pick({**agent,'stopReason':result.get('agentStopReason')},('architecture','toolCalls','stopReason')),
        agentDecisions=[_pick(decision,('used','reason','failureKind','retryable','model','httpStatus','attemptCount','elapsedMs','validationErrors')) for decision in decisions])

class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if urlparse(self.path).path!='/api/rag/chat':self.send_error(404);return
        request_id=self.headers.get('X-Request-Id') or '-'
        origin=self.headers.get('Origin')
        if origin:
            value=urlparse(origin)
            if value.hostname not in {'127.0.0.1','localhost'} or value.port!=self.server.server_port:
                _log_event('chat_error',requestId=request_id,code='cross_origin',httpStatus=403)
                return self.send_json({'error':'Cross-origin requests are not enabled for the local prototype'},403)
        body={}
        try:
            length=int(self.headers.get('Content-Length','0'))
            if not 0<length<=16384:raise ValueError('Invalid request size')
            body=json.loads(self.rfile.read(length))
            if not isinstance(body,dict) or set(body)-{'question','houseId','sceneId','objectId','conversationId','mode','useLlm','engine'}:raise ValueError('Unknown request fields')
            if 'useLlm' in body and type(body['useLlm']) is not bool:raise ValueError('useLlm must be boolean')
            engine=body.get('engine','kg')
            if engine not in {'kg','vector'}:raise ValueError('engine must be kg or vector')
            if engine=='vector':
                from vector_rag import vector_chat
                result=vector_chat(body.get('question'),body.get('houseId','HOUSE-A'),body.get('mode','showroom'),body.get('useLlm',True))
            else:
                from rag import converse
                result=converse(body.get('question'),body.get('houseId','HOUSE-A'),body.get('sceneId'),body.get('objectId'),body.get('conversationId'),body.get('mode','showroom'),body.get('useLlm',True),use_react=True)
            _log_chat_result(request_id,body,result)
            self.send_json(result)
        except KgRequestError as e:
            _log_event('chat_error',requestId=request_id,code=e.code,httpStatus=400)
            self.send_json({'code':e.code,'error':str(e)},400)
        except (ValueError,TypeError) as e:
            _log_event('chat_error',requestId=request_id,code='invalid_request',httpStatus=400,error=str(e)[:200])
            self.send_json({'code':'invalid_request','error':str(e)},400)
        except (ImportError,OSError) as e:
            _log_event('chat_error',requestId=request_id,code='unavailable',httpStatus=503,errorType=type(e).__name__,error=str(e)[:300])
            self.send_json({'error':'RAG unavailable: '+str(e)},503)

    def do_GET(self):
        parsed=urlparse(self.path)
        if parsed.path=='/api/rag/status':
            from gemini_client import status
            try:
                from rag import PIPELINE_VERSION
                from react_agent import MAX_TOOLS
                return self.send_json({**status(),'pipelineVersion':PIPELINE_VERSION,'agentArchitecture':'bounded_react','maxToolCalls':MAX_TOOLS,'strategy':'structured question understanding + bounded ReAct tools; server renders cited evidence'})
            except ValueError as e:return self.send_json({'error':str(e)},503)
        if parsed.path in {'/api/health','/api/identity','/api/open-data/energy','/api/publication-policy','/api/acceptance'}:
            p=parse_qs(parsed.query);house=p.get('house',['HOUSE-A'])[0]
            try:
                if house not in {'HOUSE-A','HOUSE-B'}:raise ValueError('Unknown house')
                if parsed.path=='/api/health':
                    from kg_store import reader
                    return self.send_json({'status':'ready','engine':'Oxigraph','persistent':True,'quads':len(reader()),'manifest':json.loads((ROOT/'runtime/store-manifest.json').read_text('utf-8'))})
                if parsed.path=='/api/acceptance':
                    report=json.loads((ROOT/'acceptance-report.json').read_text('utf-8'))
                    return self.send_json({'houseId':house,'results':[r for r in report['results'] if r.get('houseId')==house],
                        'independentAcceptanceComplete':report['independentAcceptanceComplete']})
                if parsed.path=='/api/identity':
                    from identity_review import queue
                    rows=[r for r in queue() if r['houseId']==house]
                    return self.send_json({'houseId':house,'items':rows,'confirmed':sum(bool(r['physicalAssetId']) for r in rows),'pending':sum(not r['physicalAssetId'] for r in rows)})
                if parsed.path=='/api/open-data/energy':
                    from open_data import lookup
                    return self.send_json(lookup(house,p.get('model',[None])[0],p.get('manufacturer',[None])[0],p.get('object',[None])[0]))
                return self.send_json({'defaultAnswerMode':'showroom','formal':'active, effective, confirmed with evidence only','showroom':'formal plus project policy, defaults and provisional classification','alwaysWithheld':['pending','unknown','withdrawn','refuted','superseded','notYetEffective','expired']})
            except (ValueError,SyntaxError) as e:return self.send_json({'error':str(e)},400)
            except (ImportError,OSError) as e:return self.send_json({'error':str(e)},503)
        if parsed.path in {'/api/housing/candidates','/api/housing/listing'}:
            p=parse_qs(parsed.query);house=p.get('house',['HOUSE-A'])[0]
            try:
                from housing import ListingStale,ListingUnavailable,candidates,listing
            except ImportError as e:
                return self.send_json({'code':'listing_unavailable','error':'Listing service unavailable: '+str(e)},503)
            try:
                if parsed.path=='/api/housing/candidates':
                    intent=p.get('intent',[None])[0] or None
                    limit_text=p.get('limit',['200'])[0]
                    try:limit=int(limit_text)
                    except ValueError as e:raise ValueError('limit must be an integer') from e
                    return self.send_json(candidates(house,intent,limit))
                return self.send_json(listing(house,p.get('id',[''])[0]))
            except ListingStale as e:return self.send_json({'code':'stale','error':str(e)},409)
            except ListingUnavailable as e:return self.send_json({'code':'listing_unavailable','error':str(e)},503)
            except (ValueError,SyntaxError) as e:return self.send_json({'code':'invalid_request','error':str(e)},400)
            except (ImportError,OSError) as e:return self.send_json({'code':'listing_unavailable','error':'Listing service unavailable: '+str(e)},503)
        if parsed.path in {'/sparql','/api/kg/object','/api/retrieve'}:
            p=parse_qs(parsed.query);house=p.get('house',['HOUSE-A'])[0]
            try:
                if parsed.path=='/sparql':
                    from kg_store import sparql
                    return self.send_json(sparql(p.get('query',[''])[0],house,p.get('mode',['formal'])[0]))
                if parsed.path=='/api/kg/object':
                    from kg_store import object_facts
                    return self.send_json(object_facts(house,p.get('object',[''])[0],p.get('mode',['formal'])[0]))
                from retrieval import retrieve
                return self.send_json(retrieve(p.get('q',[''])[0],house,p.get('object',[None])[0],mode=p.get('mode',['showroom'])[0]))
            except (ValueError,SyntaxError) as e:return self.send_json({'error':str(e)},400)
            except (ImportError,OSError) as e:return self.send_json({'error':'KG service unavailable: '+str(e)},503)
        if parsed.path=='/api/data':
            house=parse_qs(parsed.query).get('house',['HOUSE-A'])[0]
            if house not in {'HOUSE-A','HOUSE-B'}:return self.send_json({'error':'Unknown house'},400)
            d=load(house)
            d['houses']=[{'id':h['id'],'label':h['label']} for filename in ['house-a.json','house-b.json'] for h in json.loads((ROOT/'data'/filename).read_text('utf-8'))['houses']]
            d['scenarioNotice']='依本展示屋目前設定；尺寸、容量與估價可依後續資料修訂，未知條件仍待確認。';d['ontologyLayers']={'upper':'foundation-1.0','middle':'1.0','domain':'2.0','release':'6.0'};d['savedIdentityDecisions']=decisions(house);d['canonicalIds']=resolve(d,decisions(house));d['purpose']='house-scoped review data';return self.send_json(d)
        if parsed.path=='/api/ask':
            p=parse_qs(parsed.query)
            try:
                from answer_service import ask
                answer=ask(p.get('q',[''])[0],p.get('house',['HOUSE-A'])[0],p.get('scene',[None])[0],p.get('object',[None])[0],p.get('mode',['showroom'])[0],p.get('model',[None])[0],p.get('manufacturer',[None])[0])
                return self.send_json(answer)
            except ValueError as e:return self.send_json({'error':str(e)},400)
            except (ImportError,OSError) as e:return self.send_json({'error':'KG service unavailable: '+str(e)},503)
        allowed={'/MIDDLE-ONTOLOGY.md':'MIDDLE-ONTOLOGY.md','/SEMANTIC-UPGRADE.md':'SEMANTIC-UPGRADE.md','/HOUSE-B-REPORT.md':'HOUSE-B-REPORT.md','/HOUSE-B-QUESTIONS-50.md':'HOUSE-B-QUESTIONS-50.md','/multi-house-review.html':'multi-house-review.html','/CROSS-SCENE.md':'CROSS-SCENE.md','/':'multi-house-review.html','/house-a-review.html':'multi-house-review.html','/README.zh-TW.md':'README.zh-TW.md','/STATUS.md':'STATUS.md','/CUSTOMER-QUESTIONS-50.md':'CUSTOMER-QUESTIONS-50.md','/SCENARIO-DESIGN.md':'SCENARIO-DESIGN.md'}
        allowed.update({'/release-controls.js':'release-controls.js','/RELEASE-V5.md':'RELEASE-V5.md',
                        '/identity-review-queue.csv':'data/identity-review-queue.csv','/human-review.csv':'data/acceptance/human-review.csv'})
        allowed.update({'/':'rag.html','/rag':'rag.html','/rag-ui.js':'rag-ui.js','/review':'multi-house-review.html','/RAG.md':'RAG.md','/REACT.md':'REACT.md'})
        if parsed.path not in allowed:self.send_error(404);return
        path=ROOT/allowed[parsed.path]
        if not path.exists():self.send_error(404);return
        content=path.read_bytes();self.send_response(200)
        self.send_header('Content-Type','text/html; charset=utf-8'if path.suffix=='.html'else'application/javascript; charset=utf-8'if path.suffix=='.js'else'text/plain; charset=utf-8')
        self.send_header('Content-Length',str(len(content)));self.end_headers();self.wfile.write(content)
    def send_json(self,value,status=200):
        content=json.dumps(value,ensure_ascii=False).encode('utf-8');self.send_response(status)
        self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(content)));self.end_headers();self.wfile.write(content)
    def log_message(self,*args):pass
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--host',default=os.environ.get('APP_HOST','127.0.0.1'));p.add_argument('--port',type=int,default=int(os.environ.get('APP_PORT','8765')));args=p.parse_args()
    print(f'House A/B review: http://{args.host}:{args.port}',flush=True)
    _log_model_config()
    ThreadingHTTPServer((args.host,args.port),Handler).serve_forever()
