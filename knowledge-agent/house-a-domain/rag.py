"""House-scoped, stateful retrieval-augmented showroom assistant."""
import json,re,time,uuid,threading
from domain import load_all,resolve,decisions
from kg_store import ensure_snapshot,profiles,sparql,BASE,HOUSES
from publication import decision,MODES
from presentation import customer_answer
from navigation import navigate
from retrieval import retrieve
from gemini_client import select,status as model_status
from query_understanding import understand,ground,explicit_spatial_constraint,constrain_plan
from request_errors import invalid_request,invalid_scope,conversation_expired,conversation_scope_mismatch,cross_house_reference,invalid_selection
PIPELINE_VERSION="bounded-react-v6.2-scoped-candidates"

_sessions={};_lock=threading.RLock();TTL=1800
GROUPS=[(['冰箱','冷藏'],{'Refrigerator'}),(['烤箱'],{'Oven'}),(['高櫃','櫥櫃','櫃子','置物櫃','收納櫃','櫃體','櫃'],{'CabinetFront','Wardrobe','CabinetUnit','StorageFurniture'}),
        (['抽屜'],{'Drawer'}),(['層板','層架'],{'Shelf'}),(['桌','接待台','接待桌','檯面'],{'Table','Furniture','Surface'}),
        (['椅'],{'Chair'}),(['沙發'],{'Sofa'}),(['水槽'],{'Sink'}),(['水龍頭'],{'Faucet'}),(['爐'],{'Cooktop'})]
FIELD_INTENTS=[(['有多大','多大','尺寸','寬','深','高多少','多高','高度','長度','量過','大小'],['dimensions']),
 (['容量','多少公升','收納','容納','容積','可放','放得下'],['storage']),(['價格','估價','價錢','多少錢','售價','預算'],['valuation']),
 (['交付','隨屋','一起賣','包含','留下','附贈'],['sale']),(['使用','操作','怎麼開','怎麼用','說明','教學'],['usage']),
 (['保養','清潔'],['maintenance']),(['材質'],['material']),(['保固'],['warranty']),
 (['電源','供電','功率','電壓','插座'],['power']),(['用途','做什麼'],['purpose','classification'])]
FIELD_INTENTS += [(['背景','理念','特色','鉸鏈','散熱','噪音','五金'],['backgroundKnowledge']), (['規格','照明','色溫','功率','流量','出水量','承重'],['technicalSpecification','storage'])]
NAV_WORDS=['哪一個場景','哪個房間','哪一間','哪個空間','何處','哪邊','哪個場景','哪些場景','位置','前往','切換到','沒看見','沒有看見','看不到','看不見','沒有看到','沒看到','找不到','在哪','哪裡','帶我','怎麼去','其他場景','導向']

# Metadata only: never log question text, answers, claim values, planner spans or keys.
def _log(event,**fields):
    print(f'[kg] rag {event} '+json.dumps(fields,ensure_ascii=False,default=str),flush=True)

def _model_meta(meta):
    meta=meta or {}
    return {key:meta.get(key) for key in ('used','provider','role','reason','failureKind','retryable','model','httpStatus','attemptCount','elapsedMs','timeoutSeconds') if meta.get(key) is not None}

def context(house,scene,object_id,data):
    if house not in HOUSES:raise invalid_scope('Unknown house')
    if scene and not any(s['id']==scene and s['houseId']==house for s in data['scenes']):raise invalid_scope('Scene does not belong to house')
    redirects={r['oldId']:r['canonicalId'] for r in data.get('legacyRedirects',[])}
    object_id=redirects.get(object_id,object_id)
    if object_id and not any(o['id']==object_id and o['houseId']==house for o in data['objects']):raise invalid_scope('Object does not belong to house')
    return object_id

def session(conversation_id,house):
    with _lock:
        stamp=time.monotonic()
        for key in list(_sessions):
            if stamp-_sessions[key]['updated']>TTL:del _sessions[key]
        if conversation_id:
            if conversation_id not in _sessions:raise conversation_expired()
            state=_sessions[conversation_id]
            if state['house']!=house:raise conversation_scope_mismatch()
        else:
            if len(_sessions)>=200:del _sessions[min(_sessions,key=lambda k:_sessions[k]['updated'])]
            conversation_id=str(uuid.uuid4());state={'house':house,'pending':None,'selected':None,'updated':stamp};_sessions[conversation_id]=state
        state['updated']=stamp
        return conversation_id,state

def fields_for(question):
    fields=[]
    for words,keys in FIELD_INTENTS:
        if any(w in question for w in words):fields.extend(keys)
    return list(dict.fromkeys(fields))

FIELD_INTENTS += [(['介紹','是什麼','有什麼用','擺設嗎'],['purpose','classification']),
                  (['能帶走','可以帶走','擺設嗎'],['sale'])]

def named_objects(question,objects):
    hits=[(len(name),o) for o in objects for name in [o['label'],*o.get('aliases',[])]
          if len(name)>=2 and name in question]
    # Prefer a full label over a collision with another object's alias.
    labels=[(n,o) for n,o in hits if n==len(o['label']) and o['label'] in question]
    if labels and max(n for n,_ in labels)==max(n for n,_ in hits):hits=labels
    if not hits:return []
    longest=max(n for n,_ in hits)
    return list({o['id']:o for n,o in hits if n==longest}.values())

def is_followup(question):
    remainder=question
    for word in sorted({w for words,_ in FIELD_INTENTS for w in words},key=len,reverse=True):
        remainder=remainder.replace(word,'')
    remainder=re.sub(r'[\s，。？！?！、的呢嗎啊是多少有沒有那這個它還和及請問]', '', remainder)
    return not remainder

def candidates(question,house,scene,object_id,data,canonical,is_nav):
    objects=[o for o in data['objects'] if o['houseId']==house]
    explicit=[o for o in objects if re.search(r'(?<![A-Za-z0-9-])'+re.escape(o['id'])+r'(?![A-Za-z0-9-])',question)]
    if explicit:return explicit
    exact=[o for o in objects if o['label'] in question]
    if exact:
        longest=max(len(o['label']) for o in exact)
        exact=[o for o in exact if len(o['label'])==longest]
        if object_id and any(o['id']==object_id for o in exact):
            return [o for o in exact if o['id']==object_id]
        if len(exact)==1:return exact
    spatial=explicit_spatial_constraint(question,data,house)
    if spatial:
        scoped=ground({'intent':'navigate' if is_nav else 'facts',**spatial},data,house,scene,canonical)
        if object_id and any(o['id']==object_id for o in scoped):return [o for o in scoped if o['id']==object_id]
        return scoped
    relative=re.search(r'(冰箱|烤箱|水槽|爐具)(旁邊|旁|左側|右側|左邊|右邊|上方|下方|附近)(?:的)?(.+)',question)
    if not relative:
        prefix=re.search(r'(靠近|緊鄰|靠)(冰箱|烤箱|水槽|爐具)(?:的)?(.+)',question)
        if prefix:relative=[None,prefix[2],prefix[1],prefix[3]]
    lookup_question=relative[3] if relative else question
    # The longest noun trigger wins, so 高度 does not become a reference to 高櫃.
    matches=[(word,kinds) for words,kinds in GROUPS for word in words if word in lookup_question]
    named=named_objects(lookup_question,objects)
    if named:
        found=named
        if object_id and any(o['id']==object_id for o in found):return [next(o for o in found if o['id']==object_id)]
    elif matches:
        _,kinds=max(matches,key=lambda x:(lookup_question.rfind(x[0])+len(x[0]),len(x[0])));found=[o for o in objects if o['kind'] in kinds]
        if object_id and any(o['id']==object_id for o in found):return [next(o for o in found if o['id']==object_id)]
    elif object_id:return [next(o for o in objects if o['id']==object_id)]
    elif relative:found=objects
    else:
        # Accept distinctive partial labels without fuzzy matching unknown nouns.
        term=re.sub(r'^(?:請問|請|我想知道|想找|介紹一下|介紹|幫我找|帶我去看|帶我去|哪個場景有|哪些場景有|哪裡可以看到|哪裡有)+','',question.strip())
        term=re.split(r'在哪|的位置|怎麼|有多|多大|多少錢|的尺寸|的容量|的價格|的用途|是什麼|[？?。]',term)[0].strip()
        found=[o for o in objects if len(term)>=2 and any(term in name for name in [o['label'],*o.get('aliases',[])])]
    if scene and not is_nav:
        visible={o['objectId'] for o in data['observations'] if o['houseId']==house and o['sceneId']==scene}
        in_scene=[o for o in found if o['id'] in visible]
        if in_scene:found=in_scene
    if relative:
        reference=relative[1]
        # Relational targets are cabinets, not the reference appliance itself.
        if any(w in lookup_question for w in ['櫃','櫥']):
            found=[o for o in found if o['kind'] in {'CabinetFront','Wardrobe','CabinetUnit','StorageFurniture','Drawer'}]
        related=[]
        patterns=[r'(?:靠|靠近|緊鄰|鄰近|緊靠)'+re.escape(reference),re.escape(reference)+r'(?:旁|左側|右側|左邊|右邊|上方|下方)']
        for o in found:
            descriptions=[o['label'],o.get('anchor',''),*o.get('aliases',[])]
            background=o.get('scenarioKnowledge',{}).get('backgroundKnowledge',{})
            if background.get('status')=='confirmed' and isinstance(background.get('value'),str):descriptions.append(background['value'])
            if any(re.search(p,text) for p in patterns for text in descriptions):related.append(o)
        found=related
        for terms,keyword in [(('上方','上面','上櫃'),'上'),(('下方','下面','下櫃'),'下'),(('高櫃',),'高櫃')]:
            if any(t in lookup_question for t in terms):found=[o for o in found if keyword in o['label'] or any(keyword in a for a in o.get('aliases',[]))]
    # Anchors help only when they narrow explicitly; never choose the nearest vector alone.
    for terms in [('左邊','左側','左'),('右邊','右側','右'),('烤箱旁','烤箱旁')]:
        if any(t in lookup_question for t in terms[:-1]):
            narrowed=[o for o in found if terms[-1] in o['anchor'] or terms[-1] in o['label']]
            if narrowed:found=narrowed
    unique={}
    for obj in found:unique.setdefault(canonical[obj['id']],obj)
    return list(unique.values())

def option(obj,data):
    return {'id':obj['id'],'label':obj['label'],'anchor':obj['anchor'],'houseId':obj['houseId'],
      'sceneIds':sorted({x['sceneId'] for x in data['observations'] if x['objectId']==obj['id']}),
      'identityStatus':obj['entityReference']['kind']}

def statement(row):
    value=customer_answer({'status':'scenario_answer','knowledge':{row['field']:row},'publicationMode':'showroom'})['message']
    return '\n'.join(value.splitlines()[1:])

def chat(question,house='HOUSE-A',scene=None,object_id=None,conversation_id=None,mode='showroom',use_llm=True,transport=None,plan_transport=None,use_react=False,agent_transport=None):
    started=time.monotonic()
    if not isinstance(question,str) or not question.strip() or len(question)>2000:raise invalid_request('Question must contain 1–2000 characters')
    if mode not in MODES:raise invalid_request('Invalid publication mode')
    ensure_snapshot();data=load_all();object_id=context(house,scene,object_id,data)
    conversation_id,state=session(conversation_id,house);question=question.strip();canonical=resolve(data,decisions(None))
    _log('request',conversationId=conversation_id,houseId=house,sceneId=scene,mode=mode,useLlm=use_llm,useReact=use_react,
         questionChars=len(question),explicitObjectId=bool(object_id),pendingSelection=bool(state.get('pending')),
         unprocessedTurns=len(state.get('unprocessedTurns',[])))
    if state.get('scene')!=scene:
        state['pending']=None;state['selected']=None;state['unprocessedTurns']=[]
    state['scene']=scene
    for obj in data['objects']:
        if obj['houseId']!=house and re.search(r'(?<![A-Za-z0-9-])'+re.escape(obj['id'])+r'(?![A-Za-z0-9-])',question):
            raise cross_house_reference()
    unprocessed=list(state.get('unprocessedTurns',[]))
    restored_plan=None;restored_fields=None;restored_intent=None
    pending_context=state.get('pending')
    if state['pending']:
        pending=state['pending'];chosen=object_id
        if not chosen:
            chosen=next((i for i in pending['ids'] if i==question),None)
            match=re.fullmatch(r'(?:第)?([1-9][0-9]?)(?:個|項)?',question)
            if match and 0<int(match[1])<=len(pending['ids']):chosen=pending['ids'][int(match[1])-1]
        if chosen:
            if chosen not in pending['ids']:raise invalid_selection()
            object_id=chosen;question=pending['question'];scene=pending['scene'];restored_plan=pending.get('plan');restored_fields=pending.get('fields');restored_intent=pending.get('intent');state['pending']=None
    explicit_ids=[o['id'] for o in data['objects'] if o['houseId']==house and re.search(r'(?<![A-Za-z0-9-])'+re.escape(o['id'])+r'(?![A-Za-z0-9-])',question)]
    plan=restored_plan;planning_failed=False
    planner={'used':False,'provider':'gemini','role':'query_understanding','reason':'explicit_object_reference' if object_id or explicit_ids else 'disabled_for_request'}
    if use_llm and not plan and not object_id:
        previous=next(({'id':o['id'],'label':o['label'],'kind':o['kind']} for o in data['objects'] if o['id']==state.get('selected')),None)
        pending_info={'question':pending_context['question'],'task':{'originalQuestion':pending_context.get('rootQuestion',pending_context['question']),'fields':pending_context.get('fields',[]),'intent':pending_context.get('intent')},'plan':pending_context.get('plan'),'candidates':[{'id':o['id'],'label':o['label'],'anchor':o['anchor']} for o in data['objects'] if o['id'] in pending_context['ids'] and o['houseId']==house]} if pending_context else None
        from query_understanding import TYPES
        catalog={'types':sorted(set(TYPES)|{'kg:'+o['kind'] for o in data['objects'] if o['houseId']==house}),'fields':sorted({f for o in data['objects'] if o['houseId']==house for f in o.get('scenarioKnowledge',{}) if f not in {'id','objectId'}})}
        plan,planner=understand(question,house,scene,previous,transport=plan_transport,pending=pending_info,catalog=catalog,unprocessed=unprocessed)
        planning_failed=plan is None
    _log('understanding',conversationId=conversation_id,planningFailed=planning_failed,planner=_model_meta(planner),
         intent=(plan or {}).get('intent'),operation=(plan or {}).get('operation'),targetType=(plan or {}).get('target_type'),
         fieldCount=len((plan or {}).get('fields') or []),usePrevious=bool((plan or {}).get('use_previous')),
         candidateIdCount=len((plan or {}).get('candidate_ids') or []),explicitIdCount=len(explicit_ids),
         restoredPlan=bool(restored_plan))
    model_proposed_operation=(plan or {}).get('operation')
    spatial_constraint=explicit_spatial_constraint(question,data,house)
    constraint_adjustments=[]
    if plan and not restored_plan:plan,constraint_adjustments=constrain_plan(plan,spatial_constraint)
    from dialogue_task import merge_task
    from query_understanding import KIND_SETS
    prior_fields=(pending_context.get('fields') or (pending_context.get('plan') or {}).get('fields') or fields_for(pending_context['question'])) if pending_context else []
    current_type=(plan or spatial_constraint or {}).get('target_type','object')
    current_kinds={current_type[3:]} if current_type.startswith('kg:') else KIND_SETS.get(current_type,set())
    previous_kinds={o['kind'] for o in data['objects'] if pending_context and o['id'] in pending_context['ids']}
    same_type=bool(current_kinds and previous_kinds and previous_kinds.issubset(current_kinds))
    task_plan=plan
    if not task_plan:
        attribute_text=question
        for key in ['target_text','reference_text']:
            if spatial_constraint and spatial_constraint.get(key):attribute_text=attribute_text.replace(spatial_constraint[key],'')
        task_plan={'intent':'navigate' if any(w in question for w in NAV_WORDS) else 'facts','target_type':current_type,'target_text':'','reference_type':'object','reference_text':'','relation':'none','position':'none','fields':fields_for(attribute_text),'use_previous':False,'clarification':'','operation':'auto','candidate_ids':[]}
    if pending_context and task_plan.get('operation','auto')=='auto' and same_type:
        task_plan={**task_plan,'operation':'refine' if not task_plan['fields'] else 'change_attribute'}
    merged,refinement,reset_scope=merge_task(pending_context,task_plan,same_target=same_type)
    inherited_pending=refinement
    if plan:plan=merged
    requested_fields=merged['fields']
    if plan:
        if plan['use_previous']:object_id=state.get('selected')
        if len(explicit_ids)==1:object_id=explicit_ids[0]
        is_nav=plan['intent']=='navigate'
        allowed=plan.get('candidate_ids') or (pending_context['ids'] if refinement and not reset_scope else None)
        found=[] if plan['intent']=='clarify' else ground(plan,data,house,scene,canonical,mode,allowed_ids=allowed)
        if (plan['use_previous'] or restored_plan or explicit_ids) and object_id:
            if spatial_constraint:found=[o for o in found if o['id']==object_id]
            else:found=[o for o in data['objects'] if o['id']==object_id and o['houseId']==house]
    else:
        if not object_id and re.fullmatch(r'(?:那)?(?:它|這個|該物件)(?:又)?(?:在哪裡?|在哪邊|的位置)[呢嗎？?]*',question):
            object_id=state.get('selected')
        if not object_id and not named_objects(question,data['objects']) and not any(w in question for words,_ in GROUPS for w in words) and is_followup(question):object_id=state.get('selected')
        is_nav=merged['intent']=='navigate' or bool(re.search(r'(?:沒有|怎麼沒|為什麼沒|為甚麼沒).*(?:烤箱|冰箱|櫃子|置物櫃)',question) and not fields_for(question))
        found=[] if planning_failed else candidates(question,house,scene,object_id,data,canonical,is_nav)
        if refinement and not reset_scope:found=[o for o in found if o['id'] in pending_context['ids']]
    if pending_context and not refinement and not planning_failed:state['pending']=None
    if restored_fields is not None:requested_fields=restored_fields
    if restored_intent is not None:is_nav=restored_intent=='navigate'
    root_question=(pending_context.get('rootQuestion') or pending_context['question']) if pending_context and (refinement or restored_fields is not None) else question
    if unprocessed and plan and plan.get('operation') in {'refine','change_attribute'}:root_question=unprocessed[0]
    dialogue_context={'refinement':refinement,'originalQuestion':root_question,'previousFields':prior_fields,'effectiveFields':requested_fields,'candidateScopeIds':[o['id'] for o in found]}
    understanding={'modelProposedOperation':model_proposed_operation,'taskOperationAdjusted':bool(plan and model_proposed_operation and plan.get('operation')!=model_proposed_operation),'unprocessedTurns':unprocessed,'dialogueContext':dialogue_context,'explicitSpatialConstraint':spatial_constraint,'constraintAdjustments':constraint_adjustments,'plan':plan,'generation':planner,'inheritedPendingContext':inherited_pending,'executionAllowed':not planning_failed and (not plan or plan['intent']!='clarify'),'method':'llm_structured_plan' if plan else 'no_plan' if planning_failed else 'explicit_reference_or_rules'}
    trace_steps=[]
    def trace(stage,label,details):
        trace_steps.append({'stage':stage,'label':label,'elapsedMs':round((time.monotonic()-started)*1000),'details':details})
    trace('scope','房屋與發布範圍',{'houseId':house,'sceneId':scene,'mode':mode,'snapshotVerified':True})
    trace('understanding','理解問題與規劃查詢',understanding)
    trace('identify','辨識提問物件' if understanding['executionAllowed'] else '物件核對已跳過',{'executed':understanding['executionAllowed'],'method':'LLM解析計畫＋KG約束驗證' if plan else '明確ID／選項或離線規則','candidateIds':[o['id'] for o in found],'requiresClarification':len(found)>1})
    base={'pipelineVersion':PIPELINE_VERSION,'conversationId':conversation_id,'houseId':house,'sceneId':scene,'publicationMode':mode,
          'retrievalBackend':'RDF/Oxigraph/SPARQL + local lexical/TF-IDF','citations':[],
          'generation':{'used':False,'provider':'gemini'},'routes':[],'queryUnderstanding':understanding}
    def finish(result):
        resolution=base.get('candidateResolution',{})
        if resolution.get('strategy')=='best_match' and result.get('status') in {'answered','scene_navigation'}:
            chosen=next(o for o in data['objects'] if o['id']==resolution['selectedId'])
            result['message']='我先以你指的是「'+chosen['label']+'」來回答（符合名稱：'+resolution['matchedText']+'）；若不是這個物件，可以再告訴我。\n'+result.get('message','')
            result['candidateResolution']=resolution
        from evidence_trace import build_trace
        output={**base,**result,'latencyMs':round((time.monotonic()-started)*1000)}
        if not output['generation'].get('used') and not output['generation'].get('reason'):
            output['generation']['reason']='awaiting_object_clarification' if output.get('status')=='clarify' else 'not_needed_for_navigation' if output.get('status')=='scene_navigation' else 'not_invoked_for_this_result'
        output['evidenceTrace']=build_trace(output,trace_steps)
        _log('result',conversationId=conversation_id,status=output.get('status'),failureStage=output.get('failureStage'),
             retryable=output.get('retryable'),latencyMs=output.get('latencyMs'),
             objectId=(output.get('object') or {}).get('id'),candidateCount=len(output.get('candidates') or []),
             citationCount=len(output.get('citations') or []),routeCount=len(output.get('routes') or []),
             withheldFieldCount=len(output.get('withheldFields') or []),
             generationUsed=bool((output.get('generation') or {}).get('used')),
             generationReason=(output.get('generation') or {}).get('reason'),
             agentStopReason=output.get('agentStopReason'),toolCalls=(output.get('agent') or {}).get('toolCalls'))
        return output
    if planning_failed:
        state['selected']=None
        if not unprocessed or unprocessed[-1]!=question:unprocessed.append(question)
        state['unprocessedTurns']=unprocessed[-4:]
        failure_kind=planner.get('failureKind','invalid_output')
        is_service=failure_kind not in {'invalid_output'}
        status='service_unavailable' if is_service else 'processing_error'
        message='問題解析服務連線失敗，已保留原問題與補充內容；本輪尚未查詢KG。請稍後重試，不需要重新描述。' if is_service else '問題解析輸出未通過檢查，已保留原問題；本輪尚未查詢KG。請重試。'
        _log('understanding_failed',conversationId=conversation_id,status=status,
             failureStage='understanding_service' if is_service else 'understanding_validation',
             failureKind=failure_kind,retryable=planner.get('retryable',True),
             retainedTurnCount=len(state['unprocessedTurns']),planner=_model_meta(planner),
             validationErrors=[str(e)[:200] for e in (planner.get('validationErrors') or [])[:5]])
        return finish({'status':status,'failureStage':'understanding_service' if is_service else 'understanding_validation','message':message,'retryable':planner.get('retryable',True),'retainedTurns':state['unprocessedTurns'],'generation':{'used':False,'provider':'gemini','reason':'query_understanding_service_error' if is_service else 'query_understanding_validation_error'}})
    state['unprocessedTurns']=[]
    if plan and plan['intent']=='clarify':
        state['selected']=None
        return finish({'status':'clarify_understanding','message':'目前還無法確定你要查詢的單一物件或資訊，請補充名稱、位置及想了解的內容。','generation':{'used':False,'provider':'gemini','reason':'query_understanding_requires_clarification'}})
    from candidate_policy import choose
    original_candidates=list(found)
    found,candidate_resolution=choose(question,found)
    base['candidateResolution']=candidate_resolution
    _log('candidates',conversationId=conversation_id,groundedCount=len(original_candidates),
         candidateCount=len(found),candidateIds=[o['id'] for o in found[:20]],candidateIdsTruncated=len(found)>20,
         resolutionStrategy=candidate_resolution.get('strategy'),resolutionReason=candidate_resolution.get('reason'),
         selectedId=candidate_resolution.get('selectedId'),alternativeIds=candidate_resolution.get('alternativeIds'))
    if len(found)>50:
        state['pending']=None
        return finish({'status':'clarify_question','message':'符合的物件超過 50 個，請補充物件名稱、顏色或編號。'})
    if len(found)>1 and requested_fields and not is_nav:
        from react_agent import ToolSession
        tools=ToolSession(question,house,scene,mode,data,found,requested_fields,canonical,plan)
        items=[]
        try:
            for obj in found:
                evidence=tools.execute('get_object_facts',{'objectId':obj['id'],'fields':requested_fields})['evidence']
                items.append({'object':option(obj,data),'evidence':evidence})
        except OSError as error:
            _log('multi_object_failed',conversationId=conversation_id,objectId=obj['id'],errorType=type(error).__name__)
            return finish({'status':'service_unavailable','failureStage':'multi_object_retrieval','partialEvidence':list(tools.evidence.values()),'citations':list(tools.evidence.values()),'retryable':True,'message':'多物件查詢中斷，已保留取得的證據。'})
        state['selected']=None
        state['pending']={'question':question,'rootQuestion':root_question,'fields':requested_fields,'intent':'facts','scene':scene,'ids':[o['id'] for o in found],'plan':plan}
        return finish({'status':'answered','candidates':[option(o,data) for o in found],'items':items,'citations':list(tools.evidence.values()),'message':'符合條件的物件共 '+str(len(found))+' 個：\n'+'\n'.join(item['object']['label']+'：'+('；'.join(e.get('text','') for e in item['evidence']) or '此物件尚無可發布的所問屬性證據。') for item in items)})
    if use_react and use_llm and found and not any(w in question for w in ['省電','能源效率','耗電']):
        from react_agent import run
        result=run(question,house,scene,mode,data,found,requested_fields,canonical,plan or {'intent':'navigate' if is_nav else 'facts','fields':requested_fields},state,trace,agent_transport,root_question)
        agent=result.get('agent') or {}
        _log('agent',conversationId=conversation_id,status=result.get('status'),failureStage=result.get('failureStage'),
             toolCalls=agent.get('toolCalls'),stopReason=result.get('agentStopReason'),
             decisions=[_model_meta(decision) for decision in agent.get('decisions') or []])
        return finish(result)
    if not found:return finish({'status':'not_found','failureStage':'grounding','knowledgeAbsenceConfirmed':False,'message':'目前的解析與位置紀錄還無法可靠定位目標。請確認問題理解是否正確，或補充名稱與場景；這不代表知識圖譜沒有該物件。'})
    if len(found)>1:
        state['selected']=None
        choices=[option(o,data) for o in found]
        state['pending']={'question':question,'rootQuestion':root_question,'fields':requested_fields,'intent':'navigate' if is_nav else 'facts','scene':scene,'ids':[o['id'] for o in choices],'plan':plan}
        relative=re.search(r'(冰箱|烤箱|水槽|爐具)(?:旁邊|旁|左側|右側|左邊|右邊|上方|下方|附近)',question)
        prompt=('符合「'+relative[0]+'」的有 '+str(len(choices))+' 個物件：'+'、'.join(c['label'] for c in choices)+'。你指的是哪一個？') if relative else '你說的是哪一個？請選擇物件，或回覆下方編號。'
        return finish({'status':'clarify','message':prompt,'candidates':choices,'originalQuestion':question})
    obj=found[0];state['selected']=obj['id']
    base['object']=option(obj,data)
    if is_nav:
        result=navigate(data,obj['id'],house,scene,canonical,obj['id'],force=True)
        if result and result.get('status')=='scene_navigation':
            aliases=[o['id'] for o in data['objects'] if o['houseId']==house and canonical[o['id']]==canonical[obj['id']]]
            prefix=BASE+HOUSES[house]+'/'
            values=' '.join('<'+prefix+i+'>' for i in aliases)
            q='PREFIX d: <https://example.org/taya/domain/> SELECT ?obs ?scene WHERE { VALUES ?marker { '+values+' } ?obs d:observedObject ?marker; d:observedInScene ?scene }'
            rows=sparql(q,house,mode)['results']['bindings'];allowed={r['scene']['value'].removeprefix(prefix) for r in rows}
            if any(r['sceneId'] not in allowed for r in result['routes']):raise ValueError('Navigation lacks scoped RDF observation evidence')
            citations=[{'id':r['obs']['value'].removeprefix(prefix),'houseId':house,'objectId':obj['id'],'kind':'observation','sceneId':r['scene']['value'].removeprefix(prefix)} for r in rows]
            trace('navigation','查驗同屋場景觀察紀錄',{'backend':'SPARQL','observationIds':[c['id'] for c in citations],'destinationSceneIds':sorted(allowed),'physicalWalkingRouteConfirmed':False})
            # Join published facts and verified observations for the same object.
            if requested_fields:
                records={r['field']:r for r in profiles(house,obj['id'])}
                facts=[]
                for field in requested_fields:
                    row=records.get(field)
                    if row and decision(row,mode)[0]:
                        facts.append(statement(row))
                        citations.append({'id':row['assertionId'],'houseId':house,
                            'objectId':obj['id'],'kind':'claim','field':field,
                            'sourceId':row['sourceId'],'text':facts[-1]})
                prefix='依本展示屋目前設定：' if mode=='showroom' else '已確認的資料：'
                result['message']+='\n'+(prefix+'\n'+'\n'.join(facts) if facts else '目前沒有可確認的規格資料。')
            return finish({**result,'citations':citations})
        return finish(result or {'status':'not_found','message':'尚無可查證的同屋場景觀測。'})
    if any(w in question for w in ['能效','能源效率','耗電']):
        from answer_service import ask
        return finish(ask(question,house,scene,obj['id'],mode))
    fields=requested_fields
    if not fields:
        return finish({'status':'clarify_question','message':'你想了解它的尺寸、估價、收納、使用方式，還是所在場景？'})
    records={r['field']:r for r in profiles(house,obj['id'])};evidence=[];missing=[]
    trace('kg_lookup','查詢物件現行主張',{'backend':'RDF/Oxigraph/SPARQL','objectId':obj['id'],'requestedFields':fields,'availableFieldCount':len(records),'inferenceMode':'asserted_graph_lookup'})
    for field in fields:
        row=records.get(field)
        if row is None:missing.append({'field':field,'reason':'notRecorded'});continue
        ok,category=decision(row,mode)
        if not ok:missing.append({'field':field,'reason':category});continue
        evidence.append({'id':row['assertionId'],'houseId':house,'objectId':obj['id'],'kind':'claim','field':field,
           'text':statement(row),'sourceId':row['sourceId'],'status':row['status'],'category':category,'recordedAt':row.get('recordedAt')})
    trace('publication','套用答案發布規則',{'mode':mode,'allowedAssertionIds':[e['id'] for e in evidence],'withheldFields':missing})
    # Text retrieval is scoped and release-filtered; model sees no raw audit graph.
    retrieved=retrieve(question,house,obj['id'],k=4,mode=mode)
    _log('evidence',conversationId=conversation_id,objectId=obj['id'],requestedFields=fields,
         availableFieldCount=len(records),allowedEvidenceCount=len(evidence),
         withheldFields=[m['field']+':'+m['reason'] for m in missing],retrievedChunkCount=len(retrieved['chunks']))
    trace('retrieval','檢索同屋、同物件的可發布資料',{'method':'lexical/TF-IDF','chunks':[{'id':c['id'],'kind':c['kind']} for c in retrieved['chunks']],'embeddingUsed':False})
    for chunk in retrieved['chunks']:
        if chunk['kind']=='document':
            evidence.append({'id':chunk['id'],'houseId':house,'objectId':obj['id'],'kind':'document','text':chunk['text'],
              'sourceId':chunk['sourceId'],'locator':chunk['locator'],'version':chunk['version']})
    # Missing a structured field does not prove the information is absent from KG text.
    indirect_ids=[]
    if missing and use_llm:
        offered={e['id'] for e in evidence}
        ranked=[c.get('locator') for c in retrieved['chunks'] if c['kind']=='knowledgeRecord']+list(records)
        for field in list(dict.fromkeys(ranked)):
            row=records.get(field)
            if not row or row['assertionId'] in offered or field in fields:continue
            ok,category=decision(row,mode)
            if not ok:continue
            item={'id':row['assertionId'],'houseId':house,'objectId':obj['id'],'kind':'claim','field':field,'text':statement(row),'sourceId':row['sourceId'],'status':row['status'],'category':category,'indirect':True}
            evidence.append(item);offered.add(item['id']);indirect_ids.append(item['id'])
    trace('related_evidence','檢查相關的未結構化主張',{'candidateIds':indirect_ids,'structuredFieldMissing':[m['field'] for m in missing]})
    if not evidence:return finish({'status':'insufficient_evidence','message':'目前沒有符合此模式的資料，無法確認這項資訊。','withheldFields':missing})
    required=[e['id'] for e in evidence if e['kind']=='claim' and not e.get('indirect')];generation={'used':False,'provider':'gemini','reason':'disabled_for_request'}
    chosen=None
    if use_llm:chosen,generation=select(question,evidence,required,transport=transport,allow_empty=not required)
    if chosen is None:
        chosen=[e['id'] for e in evidence if not e.get('indirect')]
    _log('selection',conversationId=conversation_id,objectId=obj['id'],offeredEvidenceCount=len(evidence),
         requiredEvidenceCount=len(required),selectedEvidenceCount=len(chosen),
         selectionUsed=bool(generation.get('used')),selection=_model_meta(generation))
    if not chosen:return finish({'status':'insufficient_evidence','message':'目前未取得足以支持這項資訊的相關證據；這不代表整個知識圖譜都沒有資料。','generation':generation,'withheldFields':missing})
    trace('selection','選取回答證據',{'offeredEvidenceIds':[e['id'] for e in evidence],'requiredEvidenceIds':required,'selectedEvidenceIds':chosen,'geminiUsed':bool(generation.get('used')),'selectionMode':'gemini_evidence_selection' if generation.get('used') else 'extractive_fallback'})
    byid={e['id']:e for e in evidence};selected=[byid[i] for i in chosen]
    prefix='依目前有效且有證據的已確認資料：' if mode=='formal' else '依本展示屋目前設定：'
    lines=[obj['label']+'｜'+prefix]+[e['text']+f' [{i}]' for i,e in enumerate(selected,1)]
    if missing:lines.append('部分欄位尚未有獨立可發布的結構化值：'+ '、'.join(m['field'] for m in missing)+'。')
    return finish({'status':'answered','message':'\n'.join(lines),'citations':selected,'generation':generation,
      'withheldFields':missing,'retrievedChunkIds':[c['id'] for c in retrieved['chunks']]})

def converse(question,house='HOUSE-A',scene=None,object_id=None,conversation_id=None,
             mode='showroom',use_llm=True,transport=None,plan_transport=None,use_react=False,agent_transport=None):
    """Resolve the question target independently of the viewer's camera location."""
    if not isinstance(question,str) or not question.strip() or len(question)>2000:
        raise invalid_request('Question must contain 1–2000 characters')
    data=load_all()
    context(house,scene,object_id,data)
    def clarify_scope(message,target_house=None):
        from evidence_trace import build_trace
        result={'status':'clarify_scope','message':message,'conversationId':None,'selection':{'status':'ambiguous','houseId':target_house,'scenes':[],'object':None}}
        result['evidenceTrace']=build_trace(result,[{'stage':'scope','label':'確認房屋與場景範圍','elapsedMs':0,'details':{'requiresClarification':True,'houseId':target_house,'queryExecuted':False}}])
        _log('scope_clarify',houseId=target_house,queryExecuted=False)
        return result
    mentioned={f'HOUSE-{m.upper()}' for m in re.findall(r'(?:房屋|HOUSE[ -]?)[\s]*([AB])(?![A-Za-z])',question,re.I)}
    mentioned.update(o['houseId'] for o in data['objects'] if re.search(r'(?<![A-Za-z0-9-])'+re.escape(o['id'])+r'(?![A-Za-z0-9-])',question))
    if len(mentioned)>1:
        return clarify_scope('這個問題提到兩個房屋，請先說明要詢問房屋 A 還是房屋 B。')
    target_house=next(iter(mentioned),house)
    if target_house!=house:
        scene=None;object_id=None;conversation_id=None
    # A scene embedded in an object's label is not the viewer's location.
    scope_text=question
    for o in data['objects']:
        if o['houseId']==target_house and o['label'] in question:
            scope_text=scope_text.replace(o['label'],'')
    scene_hits=[s for s in data['scenes'] if s['houseId']==target_house and (s['id'] in scope_text or s['label'] in scope_text)]
    if scene_hits:
        longest=max(len(s['label']) for s in scene_hits)
        scene_hits=[s for s in scene_hits if len(s['label'])==longest]
    if len(scene_hits)>1:
        return clarify_scope('請先確認要詢問哪個場景：'+'、'.join(s['label'] for s in scene_hits),target_house)
    previous=_sessions.get(conversation_id,{})
    inherited_scene=previous.get('scene') if previous.get('viewingSceneId')==scene else scene
    query_scene=scene_hits[0]['id'] if len(scene_hits)==1 else inherited_scene
    result=chat(question,target_house,query_scene,object_id,conversation_id,mode,use_llm,transport,plan_transport,use_react,agent_transport)
    _sessions[result['conversationId']]['viewingSceneId']=scene
    obj=result.get('object')
    if obj:
        record=next(o for o in data['objects'] if o['id']==obj['id'] and o['houseId']==target_house)
        obj=option(record,data)
    scenes=[{'id':s['id'],'label':s['label']} for s in data['scenes']
            if s['houseId']==target_house and s['id'] in (obj.get('sceneIds',[]) if obj else [])]
    result['selection']={'status':'resolved' if obj else 'ambiguous' if result.get('candidates') else 'unresolved',
                         'houseId':target_house,'houseLabel':'房屋 '+target_house[-1],
                         'scenes':scenes,'object':obj,'viewingSceneId':scene,'questionSceneId':query_scene}
    return result
