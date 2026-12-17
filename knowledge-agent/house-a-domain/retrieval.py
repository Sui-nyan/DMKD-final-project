"""Local lexical + TF-IDF vector retrieval, combined with RDF object facts.

No external model, fake manual, or LLM completion is implied by this module.
"""
import collections, json, math, re
from pathlib import Path
from domain import ROOT,load_all

INDEX=ROOT/'runtime/document-index.json'

def tokens(text):
    text=text.lower()
    words=re.findall(r'[a-z0-9_-]+',text)
    chinese=''.join(re.findall(r'[\u3400-\u9fff]',text))
    return words+list(chinese)+[chinese[i:i+2] for i in range(len(chinese)-1)]

def build():
    from kg_store import profiles
    chunks=[]
    for house in ['HOUSE-A','HOUSE-B']:
        for item in profiles(house):
            if item['value'] is None:continue
            field=item['field']
            aliases={'dimensions':'尺寸 大小 寬 深 高','valuation':'估價 價格 多少錢','storage':'收納 容量 空間','usage':'使用 操作 說明','sale':'隨屋 交付 包含'}
            text=item['label']+' '+aliases.get(field,field)+' '+json.dumps(item['value'],ensure_ascii=False)
            chunks.append({'id':'KP-'+item['objectId']+'/'+field,'houseId':house,'objectId':item['objectId'],
                           'kind':'knowledgeRecord','sourceId':item.get('sourceId'),
                           'status':item.get('status'),'locator':field,'text':text,'claim':item})
    manifest=ROOT/'data/documents.json'
    if manifest.exists():
        for doc in json.loads(manifest.read_text(encoding='utf-8')):
            if doc['houseId'] not in {'HOUSE-A','HOUSE-B'}:raise ValueError('Unknown document house')
            path=(ROOT/doc['path']).resolve()
            if not path.is_relative_to(ROOT.resolve()): raise ValueError('Document outside project')
            text=path.read_text(encoding='utf-8')
            for i in range(0,len(text),700):
                chunks.append({'id':doc['id']+'/'+str(i),'houseId':doc['houseId'],'objectId':doc.get('objectId'),
                               'kind':'document','sourceId':doc['sourceId'],'version':doc['version'],
                               'documentId':doc['id'],'status':doc.get('status','pending'),
                               'documentSha256':__import__('hashlib').sha256(path.read_bytes()).hexdigest(),
                               'locator':{'startChar':i,'endChar':min(i+900,len(text))},'text':text[i:i+900]})
    INDEX.parent.mkdir(exist_ok=True)
    INDEX.write_text(json.dumps({'method':'character/word TF-IDF cosine + lexical overlap','chunks':chunks},ensure_ascii=False),encoding='utf-8')
    print(json.dumps({'indexedChunks':len(chunks),'externalDocuments':sum(c['kind']=='document' for c in chunks)}))

def visible(chunks,house,mode='showroom',object_id=None):
    """Release-filter against live claims so stale or withheld data never reaches a prompt."""
    from publication import decision
    from kg_store import profiles
    current={(r['objectId'],r['field']):r for r in profiles(house,object_id)}
    documents={d['id']:d for d in json.loads((ROOT/'data/documents.json').read_text('utf-8'))}
    out=[]
    for chunk in chunks:
        if chunk['kind']=='knowledgeRecord':
            live=current.get((chunk['objectId'],chunk['locator']))
            old=chunk.get('claim',{})
            if not live or live.get('assertionId')!=old.get('assertionId') or live['value']!=old.get('value'):continue
            if not decision(live,mode)[0]:continue
        else:
            doc=documents.get(chunk['documentId'])
            if not doc or doc.get('houseId')!=house or doc.get('version')!=chunk['version']:continue
            path=(ROOT/doc['path']).resolve()
            if not path.is_relative_to(ROOT.resolve()) or not path.exists():continue
            if __import__('hashlib').sha256(path.read_bytes()).hexdigest()!=chunk['documentSha256']:continue
            if not decision({**doc,'value':True},mode)[0]:continue
        out.append(chunk)
    return out

def retrieve(question,house,object_id=None,k=5,mode='showroom'):
    from publication import MODES
    if mode not in MODES:raise ValueError('Invalid publication mode')
    if house not in {'HOUSE-A','HOUSE-B'}:raise ValueError('Unknown house')
    if not question or len(question)>2000:raise ValueError('Question length out of range')
    if not INDEX.exists():raise ValueError('Document index not built; run retrieval.py')
    chunks=[x for x in json.loads(INDEX.read_text(encoding='utf-8'))['chunks'] if x['houseId']==house and (not object_id or x.get('objectId')==object_id)]
    chunks=visible(chunks,house,mode,object_id)
    counters=[collections.Counter(tokens(x['text'])) for x in chunks]
    df=collections.Counter(t for c in counters for t in c)
    idf={t:math.log((1+len(chunks))/(1+f))+1 for t,f in df.items()}
    def vector(c):
        v={t:(1+math.log(n))*idf.get(t,1) for t,n in c.items()}
        norm=math.sqrt(sum(x*x for x in v.values())) or 1
        return {t:x/norm for t,x in v.items()}
    q=vector(collections.Counter(tokens(question))); scored=[]
    for chunk,c in zip(chunks,counters):
        v=vector(c); cosine=sum(x*v.get(t,0) for t,x in q.items())
        lexical=len(set(q)&set(c))/max(1,len(q))
        score=.75*cosine+.25*lexical
        if score>0:scored.append({**chunk,'score':round(score,6),'vectorScore':round(cosine,6)})
    scored.sort(key=lambda x:(-x['score'],x['id']))
    from kg_store import object_facts
    top=scored[:min(10,max(1,k))]
    candidates=list(dict.fromkeys(c['objectId'] for c in top if c.get('objectId')))
    return {'houseId':house,'retrievalMethod':'local TF-IDF vectors + lexical overlap + SPARQL',
            'chunks':top,'candidateObjectIds':candidates,
            'needsClarification':not object_id and len(candidates)>1,
            'publicationMode':mode,
            'kg':object_facts(house,object_id,mode) if object_id else None,
            'kgContexts':{oid:object_facts(house,oid,mode) for oid in candidates[:5]} if not object_id else {},
            'answerGenerated':False,'note':'檢索上下文；尚未接入 LLM。TF-IDF 不等於語意 embedding。'}

if __name__=='__main__':build()
