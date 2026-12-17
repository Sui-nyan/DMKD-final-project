"""End-to-end RAG regression, with explicitly mocked Gemini transport."""
import json,os,threading,urllib.request,urllib.error
from contextlib import contextmanager
from http.server import ThreadingHTTPServer
from domain import ROOT
from rag import chat
from gemini_client import select,status
from app import Handler

checks={}
def check(name,value):
    assert value,name
    checks[name]=True
def rejects(name,fn):
    try:fn()
    except (ValueError,TypeError):checks[name]=True
    else:raise AssertionError(name)
@contextmanager
def configured():
    keys=['GEMINI_API_KEY','GEMINI_MODEL','RAG_USE_LLM'];old={k:os.environ.get(k) for k in keys}
    os.environ.update(GEMINI_API_KEY='TEST-ONLY-NOT-A-REAL-KEY',GEMINI_MODEL='test-model',RAG_USE_LLM='true')
    try:yield
    finally:
        for k,v in old.items():
            if v is None:os.environ.pop(k,None)
            else:os.environ[k]=v

r=chat('櫃子的尺寸是多少？','HOUSE-A','A-SC01',use_llm=False)
check('multiple_cabinets_listed_with_items',r['status']=='answered' and len(r['candidates'])>1 and len(r['items'])==len(r['candidates']) and not r.get('object'))
check('candidate_ids_are_distinct',len({x['id'] for x in r['candidates']})==len(r['candidates']))
check('candidates_stay_in_house',all(x['houseId']=='HOUSE-A' for x in r['candidates']))
selected=r['candidates'][0]['id'];follow=chat('1','HOUSE-A','A-SC01',conversation_id=r['conversationId'],use_llm=False)
check('choice_resumes_original_question',follow['object']['id']==selected and follow['status']=='answered')
known=chat('尺寸是多少？','HOUSE-A','A-SC01','REC-F01',use_llm=False)
check('known_data_is_returned_from_rdf',known['status']=='answered' and known['citations'][0]['field']=='dimensions')
check('answer_has_source_ids',all(c.get('sourceId') for c in known['citations']))
check('fallback_not_reported_as_llm',known['generation']['used'] is False)
sub=chat('那它的價格呢？','HOUSE-A','A-SC01',conversation_id=known['conversationId'],use_llm=False)
check('same_context_pronoun_keeps_object',sub['object']['id']=='REC-F01' and any(c['field']=='valuation' for c in sub['citations']))
formal=chat('怎麼使用？','HOUSE-A','A-SC01','REC-F01',mode='formal',use_llm=False)
check('formal_mode_abstains_on_defaults',formal['status']=='insufficient_evidence')
unknown=chat('保固幾年？','HOUSE-A','A-SC01','REC-F01',use_llm=False)
check('missing_fact_not_generated',unknown['status']=='insufficient_evidence' and not unknown['citations'])
nav=chat('這裡看不到烤箱，要去哪個場景？','HOUSE-A','A-SC05',use_llm=False)
check('navigation_uses_existing_scenes',nav['status']=='scene_navigation' and bool(nav['routes']))
check('navigation_stays_in_house',all(r['houseId']=='HOUSE-A' for r in nav['routes']))
check('navigation_has_rdf_observations',bool(nav['citations']) and all(c['kind']=='observation' for c in nav['citations']))
short_nav=chat('這個房間怎麼沒有烤箱','HOUSE-A','A-SC05',use_llm=False)
check('absence_question_routes_to_oven',short_nav['status']=='scene_navigation' and bool(short_nav['routes']))
other=chat('櫃子的尺寸是多少？','HOUSE-B','B-SC01',use_llm=False)
check('house_b_has_own_candidate_flow',other['status']=='answered' and len(other['candidates'])>1 and all(c['houseId']=='HOUSE-B' for c in other['candidates']))
other_answer=chat('1','HOUSE-B','B-SC01',conversation_id=other['conversationId'],use_llm=False)
check('house_b_answer_cites_only_house_b',other_answer['status']=='answered' and all(c['houseId']=='HOUSE-B' for c in other_answer['citations']))
rejects('cross_house_object_rejected',lambda:chat('尺寸','HOUSE-B',object_id='REC-F01',use_llm=False))
rejects('cross_house_scene_rejected',lambda:chat('尺寸','HOUSE-B','A-SC01',use_llm=False))
rejects('cross_house_conversation_rejected',lambda:chat('價格','HOUSE-B',conversation_id=known['conversationId'],use_llm=False))
rejects('cross_house_id_in_text_rejected',lambda:chat('REC-F01 的尺寸','HOUSE-B',use_llm=False))
rejects('expired_or_unknown_conversation_rejected',lambda:chat('價格','HOUSE-A',conversation_id='not-a-session',use_llm=False))
rejects('oversized_question_rejected',lambda:chat('x'*2001,use_llm=False))
evidence=[{'id':'E1','text':'寬度 180 cm','houseId':'HOUSE-A'}]
captured={}
def fake(request,timeout):
    payload=json.loads(request.data);captured.update(url=request.full_url,payload=payload,headers=dict(request.header_items()))
    return {'candidates':[{'finishReason':'STOP','content':{'parts':[{'text':'{"selected_ids":["E1"]}'}]}}]}
with configured():
    ids,generation=select('尺寸',evidence,['E1'],transport=fake)
    check('gemini_wire_response_parsed',ids==['E1'] and generation['used'])
    check('gemini_official_rest_endpoint',captured['url']=='https://generativelanguage.googleapis.com/v1beta/models/test-model:generateContent')
    check('key_is_header_not_url','TEST-ONLY' not in captured['url'] and 'TEST-ONLY' not in json.dumps(captured['payload']))
    check('provider_status_omits_credentials','TEST-ONLY' not in json.dumps(status()))
    def unsupported(request,timeout):return {'candidates':[{'content':{'parts':[{'text':'{"selected_ids":["MADE-UP"]}'}]}}]}
    check('fabricated_evidence_id_rejected',select('尺寸',evidence,['E1'],transport=unsupported)[0] is None)
    def injected(request,timeout):return {'candidates':[{'content':{'parts':[{'text':'{"selected_ids":["E1"],"answer":"尺寸999公分"}'}]}}]}
    check('unvalidated_model_text_not_displayed',select('尺寸',evidence,['E1'],transport=injected)[0] is None)
    def unavailable(request,timeout):raise OSError('TEST secret error')
    failure=select('尺寸',evidence,['E1'],transport=unavailable)
    check('provider_failure_safely_falls_back',failure[0] is None and 'secret' not in json.dumps(failure[1]))
    def real_evidence_selection(request,timeout):
        payload=json.loads(request.data);prompt=json.loads(payload['contents'][0]['parts'][0]['text'])
        return {'candidates':[{'finishReason':'STOP','content':{'parts':[{'text':json.dumps({'selected_ids':prompt['required_ids']})}]}}]}
    grounded=chat('價格與尺寸','HOUSE-A','A-SC01','REC-F01',transport=real_evidence_selection)
    check('rag_with_mocked_gemini_end_to_end',grounded['generation']['used'] and {c['field'] for c in grounded['citations']}=={'valuation','dimensions'})

with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server:
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    base='http://127.0.0.1:'+str(server.server_port)
    try:
        body=json.dumps({'question':'尺寸','houseId':'HOUSE-A','sceneId':'A-SC01','objectId':'REC-F01','useLlm':False}).encode()
        request=urllib.request.Request(base+'/api/rag/chat',data=body,headers={'Content-Type':'application/json'})
        with urllib.request.urlopen(request) as response:answer=json.load(response)
        check('http_post_chat_operates',answer['status']=='answered' and bool(answer['conversationId']))
        with urllib.request.urlopen(base+'/api/rag/status') as response:public=json.load(response)
        check('http_status_contains_no_key',not any(k in public for k in ['key','apiKey','GEMINI_API_KEY']))
        with urllib.request.urlopen(base+'/') as response:html=response.read().decode()
        check('root_serves_rag_ui','/rag-ui.js' in html and 'Gemini' in html)
        with urllib.request.urlopen(base+'/review') as response:review=response.read().decode()
        check('previous_review_ui_preserved','publicationMode' in review)
        request=urllib.request.Request(base+'/api/rag/chat',data=body,headers={'Content-Type':'application/json','Origin':'https://unrelated.example'})
        try:urllib.request.urlopen(request)
        except urllib.error.HTTPError as error:check('foreign_origin_rejected',error.code==403)
        else:raise AssertionError('foreign_origin_rejected')
    finally:server.shutdown();thread.join(timeout=5)
report={'passed':True,'checks':checks,'geminiLiveTested':False,'note':'Gemini tests use a mock transport; no real API key or model connection is claimed.'}
(ROOT/'rag-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf-8')
print(json.dumps({'passed':True,'checks':len(checks),'geminiLiveTested':False}))
