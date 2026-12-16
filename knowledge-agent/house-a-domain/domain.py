"""Independent domain prototype. No upper-ontology imports or LLM required."""
from pathlib import Path
import argparse, json, re

ROOT=Path(__file__).resolve().parent
def load(house='HOUSE-A'):
    from enrichment import enrich_data
    from navigation import scene_links
    if house not in {'HOUSE-A','HOUSE-B'}:raise ValueError('Unknown house')
    data=enrich_data(json.loads((ROOT/('data/house-b.json' if house=='HOUSE-B' else 'data/house-a.json')).read_text(encoding='utf-8')))
    data['sceneLinks']=scene_links(data)
    from entity_registry import attach_views
    return attach_views(data)

def load_all():
    from navigation import scene_links
    left=load('HOUSE-A');right=load('HOUSE-B')
    combined={**left,'version':'multi-house-domain-2.0'}
    for key in ['houses','spaces','scenes','capturePoints','objects','observations','media','identityReviews','gaps','productModels','quotes','manuals','sources','legacyRedirects','scenarioQuestions']:
        combined[key]=left.get(key,[])+right.get(key,[])
    combined['sceneLinks']=scene_links(combined)
    from entity_registry import attach_views
    return attach_views(combined)
def decisions(house='HOUSE-A'):
    names=['identity-decisions.json'] if house=='HOUSE-A' else ['identity-decisions-b.json'] if house=='HOUSE-B' else ['identity-decisions.json','identity-decisions-b.json']
    return [action for name in names if (ROOT/'data'/name).exists() for action in json.loads((ROOT/'data'/name).read_text(encoding='utf-8'))]

def resolve(data,actions=()):
    """Reversible union of approved same decisions; reject conflicts before writing."""
    objects={o['id']:o for o in data['objects']}; parent={id:id for id in objects}
    def find(x):
        while parent[x]!=x:x=parent[x]
        return x
    for a in actions:
        if a.get('decision')not in ('same','different'):raise ValueError('Decision must be same or different')
        if not str(a.get('evidence','')).strip():raise ValueError('Evidence is required')
        if a['leftId']not in objects or a['rightId']not in objects:raise ValueError('Unknown marker')
        l,r=objects[a['leftId']],objects[a['rightId']]
        if a['decision']=='same':
            if l['houseId']!=r['houseId']:raise ValueError('Cannot merge physical assets across houses')
            if l.get('partOf')==r['id']or r.get('partOf')==l['id']:raise ValueError('Cannot merge a whole with its part')
            if l.get('actualSpaceId')and r.get('actualSpaceId')and l['actualSpaceId']!=r['actualSpaceId']:
                raise ValueError('Conflicting confirmed locations require manual correction first')
            parent[find(r['id'])]=find(l['id'])
    for a in actions:
        if a['decision']=='different'and find(a['leftId'])==find(a['rightId']):
            raise ValueError('Same/different decisions conflict, including transitive conflicts')
    return {id:find(id)for id in objects}

def query(data,question,house='HOUSE-A',scene=None,object_id=None,actions=()):
    q=question.strip();canon=resolve(data,actions)
    homes={h['id']for h in data['houses']};scene_map={s['id']:s for s in data['scenes']}
    if house not in homes:return {'status':'invalid_house','message':'找不到此房屋。'}
    if scene and(scene not in scene_map or scene_map[scene]['houseId']!=house):
        return {'status':'invalid_scene','message':'場景不屬於指定房屋。'}
    from navigation import validate_scope,navigate
    validate_scope(data)
    guided=navigate(data,q,house,scene,canon,object_id)
    if guided:return guided
    from enrichment import answer as scenario_answer
    if not object_id:
        aggregate=scenario_answer(data,q,scene=scene,house=house)
        if aggregate:return aggregate
    obs={o['objectId']for o in data['observations']if not scene or o['sceneId']==scene}
    objects=[o for o in data['objects']if o['houseId']==house and o['id']in obs]
    byid={o['id']:o for o in data['objects']}
    redirects={x['oldId']:x['canonicalId']for x in data.get('legacyRedirects',[])}
    if object_id:
        object_id=redirects.get(object_id,object_id)
        if object_id not in byid or byid[object_id]['houseId']!=house:
            return {'status':'invalid_object','message':'物件不屬於指定房屋或不存在。'}
        if scene and canon[object_id]not in {canon[x]for x in obs}:
            return {'status':'object_not_visible','message':'這個物件尚未記錄為目前場景可見，請切換場景或確認 ID。'}
        found=[byid[object_id]]
    else:
        explicit=[o for o in objects if re.search(r'(?<![A-Za-z0-9-])'+re.escape(o['id'])+r'(?![A-Za-z0-9-])',q)]
        if explicit:found=explicit
        else:
            keywords=[('衣櫃',['衣櫃']),('沙發',['沙發']),('鏡子',['鏡子']),('置物櫃',['櫃子','置物櫃']),('櫃子',['櫃子','置物櫃']),('上櫃',['上櫃']),
              ('高櫃',['高櫃']),('下櫃',['下櫃']),('抽屜',['抽屜']),('水龍頭',['水龍頭','龍頭']),
              ('冰箱',['冰箱']),('烤箱',['烤箱']),('水槽',['水槽']),('爐面',['爐面','爐子']),
              ('爐子',['爐面','爐子']),('抽油煙機',['抽油煙機','排油煙機']),
              ('椅子',['椅子','座椅']),('桌子',['桌子','洽談桌','邊桌']),('檯面',['檯面']),
              ('花瓶',['花瓶','花器']),('杯子',['杯子']),('罐子',['罐子']),('書',['書籍','書'])]
            # Prefer longer/specific trigger phrases over contained generic ones.
            triggers=[(k,v)for k,v in keywords if k in q]
            wanted=max(triggers,key=lambda x:len(x[0]))[1]if triggers else []
            found=[o for o in objects if wanted and any(t in(o['label']+' '+' '.join(o['aliases']))for t in wanted)]
    groups={}
    for o in found:groups.setdefault(canon[o['id']],o)
    found=list(groups.values())
    def candidate(o):return {'id':o['id'],'canonicalId':canon[o['id']],'label':o['label'],
      'anchor':o['anchor'],'sceneId':o['firstSceneId'],'status':o['status']}
    if not found:
        guided=navigate(data,q,house,scene,canon,object_id,force=True)
        if guided:return guided
    if not found:return {'status':'not_found','message':'目前範圍沒有可辨識的候選，請提供場景、位置或物件 ID；不代表現場不存在。','candidates':[]}
    if len(found)>1:return {'status':'clarify','message':'你指的是哪一個？請選擇 ID 或補充固定地標。',
      'candidates':[candidate(o)for o in found],'note':'待核對標記各自保留，不根據同名或相似外觀自動合併。'}
    o=found[0];result={'object':candidate(o),'sourceIds':o['sourceIds']}
    enriched=scenario_answer(data,q,obj=o,scene=scene)
    if enriched:return {**result,**enriched}
    if any(k in q for k in ['價格','多少錢','售價','報價']):
        quotes=[x for x in data['quotes']if x['objectId']in byid and canon[x['objectId']]==canon[o['id']]]
        return {**result,'status':'quotes'if quotes else'unknown','message':'查到報價紀錄。'if quotes else'尚未提供這個物件的已確認報價，不能由外觀或同類產品推估。','quotes':quotes}
    if any(k in q for k in ['使用','操作','怎麼開','怎麼打開','影片','播放']):
        media=[m for m in data['media']if m.get('aboutObjectId')in byid and canon[m['aboutObjectId']]==canon[o['id']]and m['bindingStatus']=='userConfirmed']
        if media:return {**result,'status':'media_reference','message':'有已確認的使用影片關聯；可在導覽中依位置觀看。尚無原始網址與字幕，因此無法直接播放或生成操作步驟。','media':media}
        return {**result,'status':'unknown','message':'尚未提供此物件已確認的操作手冊、影片或步驟；不根據外觀編造操作方式。'}
    if any(k in q for k in ['在哪','位置','哪裡']):
        return {**result,'status':'location_known'if o['actualSpaceId']else'location_pending',
          'message':'已確認實際位置。'if o['actualSpaceId']else'已記錄可見場景與辨識位置，但實際所屬空間仍待確認；看得到不等於位於該空間。',
          'actualSpaceId':o['actualSpaceId'],'observedSceneIds':sorted({x['sceneId']for x in data['observations']if canon[x['objectId']]==canon[o['id']]})}
    if any(k in q for k in ['型號','品牌','材質','尺寸','保固']):
        return {**result,'status':'unknown','message':'尚未提供此物件對應的已確認型號、品牌、材質、尺寸或保固資料。'}
    return {**result,'status':'identified','message':'已定位這筆物件標記；可查詢使用資料、規格或位置。','record':o}

def main():
    parser=argparse.ArgumentParser();sub=parser.add_subparsers(dest='command',required=True)
    p=sub.add_parser('ask');p.add_argument('question');p.add_argument('--house',default='HOUSE-A');p.add_argument('--scene');p.add_argument('--object')
    p=sub.add_parser('review');p.add_argument('pair');p.add_argument('decision',choices=['same','different']);p.add_argument('--evidence',required=True);p.add_argument('--apply',action='store_true')
    args=parser.parse_args();data=load_all();actions=decisions(None)
    if args.command=='ask':result=query(data,args.question,args.house,args.scene,args.object,actions)
    else:
        p=next((p for p in data['identityReviews']if p['id']==args.pair),None)
        if not p:raise ValueError('Unknown review ID')
        entry={k:p[k]for k in ['id','leftId','rightId']};entry.update(decision=args.decision,evidence=args.evidence)
        proposed=[a for a in actions if a['id']!=entry['id']]+[entry]
        canon=resolve(data,proposed)
        if args.apply:
            owner=next(o['houseId'] for o in data['objects'] if o['id']==entry['leftId'])
            ids={o['id'] for o in data['objects'] if o['houseId']==owner}
            destination='identity-decisions-b.json' if owner=='HOUSE-B' else 'identity-decisions.json'
            (ROOT/'data'/destination).write_text(json.dumps([a for a in proposed if a['leftId'] in ids],ensure_ascii=False,indent=2),encoding='utf-8')
        result={'applied':args.apply,'decision':entry,'canonicalMarkerCount':len(set(canon.values())),
          'note':'原始標記與觀察均保留；same 僅新增可逆的正式 ID 解析。different 不合併。執行 export_graph.py 後更新匯出結果。'}
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
