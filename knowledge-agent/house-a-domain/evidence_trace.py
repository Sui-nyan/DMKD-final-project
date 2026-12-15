"""Observable evidence provenance; never a model's hidden reasoning or a raw prompt."""
from uuid import uuid4

def build_trace(result,steps):
    from claims import read
    sources={s['id']:s for s in read().get('additionalSources',[])}
    steps=[dict(s) for s in steps]
    generation=dict(result.get('generation',{}))
    if not generation.get('used'):generation.setdefault('reason','not_invoked_for_this_result')
    planning=result.get('queryUnderstanding',{}).get('generation',{})
    visible=lambda state:{k:state[k] for k in ['used','provider','model','role','reason','usage'] if k in state}
    steps.append({'stage':'model','label':'問題理解與回答控制的模型參與情形','elapsedMs':result.get('latencyMs',0),'details':{'queryUnderstanding':visible(planning),'evidenceSelection':visible(generation)}})
    steps.append({'stage':'answer','label':'組成答案與來源編號','elapsedMs':result.get('latencyMs',0),'details':{'status':result.get('status'),'citationIds':[c['id'] for c in result.get('citations',[])],'rendering':'伺服器依已發布證據組成答案；不是模型自由生成規格'}})
    nodes={};edges=[]
    def node(key,kind,label,**extra):
        nodes[key]={'id':key,'kind':kind,'label':label,**extra};return key
    def edge(a,b,label):edges.append({'from':a,'to':b,'relation':label})
    query=node('question','question','本次提問')
    answer=node('answer','answer','本次回答',status=result.get('status'))
    obj=result.get('object')
    if obj:
        target=node('object:'+obj['id'],'object',obj['label'],objectId=obj['id'],houseId=result['houseId'])
        edge(query,target,'辨識目標')
    else:target=None
    for i,c in enumerate(result.get('citations',[]),1):
        evidence=node('evidence:'+c['id'],c.get('kind','evidence'),f'[{i}] '+c['id'],**{k:c[k] for k in ['field','text','status','category','sourceId','houseId','objectId','locator'] if k in c})
        if target:edge(evidence,target,'observedObject' if c.get('kind')=='observation' else 'claimAboutMarker' if c.get('kind')=='claim' else '文件關聯物件')
        if c.get('sourceId'):
            meta=sources.get(c['sourceId'],{})
            source=node('source:'+c['sourceId'],'source',c['sourceId'],
                        provenanceKind=meta.get('kind','recordedSource'),
                        locator=meta.get('locator'),
                        verification='使用者確認；不等同系統獨立驗證' if meta.get('kind')=='userAttestation' else '依此主張的來源與發布狀態')
            edge(evidence,source,'assertionSource' if c.get('kind')=='claim' else '引用來源')
        if c.get('sceneId'):
            scene=node('scene:'+c['sceneId'],'scene',c['sceneId'])
            edge(evidence,scene,'observedInScene')
        edge(evidence,answer,'支持答案 ['+str(i)+']')
    return {'version':'1.0','traceId':str(uuid4()),'kind':'observable_evidence_provenance','inferenceMode':'asserted_graph_lookup','liveProgress':False,'notice':'這是已實際執行的檢索、過濾、選證與引用紀錄；不是模型隱藏思考鏈。未執行線上 OWL 推論。','steps':steps,'nodes':list(nodes.values()),'edges':edges}
