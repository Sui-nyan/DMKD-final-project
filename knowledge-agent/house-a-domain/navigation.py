"""Same-house visual scene navigation, never an inferred physical walking route."""
import re

TARGETS=[('烤箱',{'Oven'}),('冰箱',{'Refrigerator'}),('衣櫃',{'Wardrobe'}),('沙發',{'Sofa'}),('鏡子',{'Mirror'}),('抽油煙機',{'RangeHood'}),('排油煙機',{'RangeHood'}),
         ('水龍頭',{'Faucet'}),('水槽',{'Sink'}),('爐具',{'Cooktop'}),('爐面',{'Cooktop'}),
         ('置物櫃',{'CabinetFront'}),('櫃子',{'CabinetFront'}),('椅子',{'Chair'}),('桌子',{'Table','Furniture'})]

def validate_scope(data):
    homes={h['id'] for h in data['houses']}
    if len(homes)!=len(data['houses']):raise ValueError('Duplicate house ID')
    maps={key:{x['id']:x for x in data[key]} for key in ['objects','scenes','spaces','capturePoints','media']}
    for key,m in maps.items():
        if len(m)!=len(data[key]):raise ValueError('Duplicate scoped ID: '+key)
        if any(x['houseId'] not in homes for x in m.values()):raise ValueError('Unknown house owner: '+key)
    def same(left,right):
        if left['houseId']!=right['houseId']:raise ValueError('Cross-house relationship rejected')
    for obs in data['observations']:
        same(obs,maps['objects'][obs['objectId']]);same(obs,maps['scenes'][obs['sceneId']])
    for o in maps['objects'].values():
        same(o,maps['scenes'][o['firstSceneId']])
        for key in ['partOf','placedOn']:
            if o.get(key):same(o,maps['objects'][o[key]])
        for key in ['actualSpaceId','suggestedSpaceId']:
            if o.get(key):same(o,maps['spaces'][o[key]])
        for mid in o.get('instructionMediaIds',[]):same(o,maps['media'][mid])
    for s in maps['scenes'].values():same(s,maps['capturePoints'][s['capturePointId']])
    for p in maps['capturePoints'].values():same(p,maps['spaces'][p['spaceId']])
    for m in maps['media'].values():
        same(m,maps['scenes'][m['sceneId']])
        if m.get('aboutObjectId'):same(m,maps['objects'][m['aboutObjectId']])
    for review in data['identityReviews']:same(maps['objects'][review['leftId']],maps['objects'][review['rightId']])

def scene_links(data):
    validate_scope(data)
    return [{'id':'NAV-'+a['id']+'-'+b['id'],'houseId':a['houseId'],'fromSceneId':a['id'],'toSceneId':b['id'],
             'kind':'virtualSceneSwitch','evidence':'sceneMembership','physicalAdjacencyConfirmed':False}
            for a in data['scenes'] for b in data['scenes'] if a['id']!=b['id'] and a['houseId']==b['houseId']]

def navigate(data,q,house,scene,canonical,object_id=None,force=False):
    if any(t in q for t in ['影片','教學']) and not any(t in q for t in ['前往','帶我','場景','導覽']):return None
    nav=any(t in q for t in ['沒看到','沒有看到','看不到','找不到','在哪','哪裡','前往','帶我','其他場景','有沒有','導覽'])
    if not(nav or force):return None
    objects={o['id']:o for o in data['objects'] if o['houseId']==house}
    scenes={s['id']:s for s in data['scenes'] if s['houseId']==house}
    redirects={r['oldId']:r['canonicalId'] for r in data.get('legacyRedirects',[])}
    explicit=[o for o in objects.values() if re.search(r'(?<![A-Za-z0-9-])'+re.escape(o['id'])+r'(?![A-Za-z0-9-])',q)]
    # Named object takes precedence over a stale selected object in the UI.
    target=next(((term,kinds) for term,kinds in TARGETS if term in q),None)
    if explicit:found=explicit
    elif target:
        term,kinds=target
        found=[o for o in objects.values() if o['kind'] in kinds]
        # Legacy fixture types may be broader; allow exact aliases except for unverified appliance types.
        if term not in {'烤箱','冰箱'}:
            found += [o for o in objects.values() if o not in found and term in o.get('aliases',[])]
        chosen=redirects.get(object_id,object_id)
        if chosen and any(o['id']==chosen for o in found):found=[objects[chosen]]
    elif object_id:
        oid=redirects.get(object_id,object_id)
        if oid not in objects:return {'status':'invalid_object','message':'物件不屬於目前房屋，無法跨屋導覽。'}
        found=[objects[oid]]
    else:return None
    # Do not silently accept a cross-house selected ID even when the question names a valid target.
    if object_id and redirects.get(object_id,object_id) not in objects:
        return {'status':'invalid_object','message':'物件不屬於目前房屋，無法跨屋導覽。'}
    groups={}
    for o in found:groups.setdefault(canonical[o['id']],o)
    options=[]
    for cid,o in groups.items():
        observations=[obs for obs in data['observations'] if obs['houseId']==house and obs['sceneId'] in scenes and canonical[obs['objectId']]==cid]
        if not observations:continue
        destinations=[]
        for sid in sorted({obs['sceneId'] for obs in observations}):
            s=scenes[sid]
            destinations.append({'sceneId':sid,'label':s['label'],'url':s['url'],'houseId':house,
              'isCurrentScene':sid==scene,'navigationKind':'virtualSceneSwitch','physicalRoute':None,
              'evidenceObservationIds':[obs['id'] for obs in observations if obs['sceneId']==sid],
              'sourceIds':sorted({obs['sourceId'] for obs in observations if obs['sceneId']==sid})})
        options.append({'id':o['id'],'canonicalId':cid,'label':o['label'],'anchor':o['anchor'],
                        'houseId':house,'objectStatus':o['status'],'destinations':destinations})
    if not options:
        return {'status':'house_target_unknown','houseId':house,'message':'目前房屋尚無符合此物件類型的可見觀察紀錄；不代表房屋沒有，也不會借用另一房屋的資料。','routes':[]}
    if len(options)>1:
        return {'status':'navigation_clarify','houseId':house,'message':'同一房屋有多個候選物件，請先選擇哪一個；待確認同一性的標記仍分開。','candidates':options,'routes':[]}
    option=options[0];routes=option['destinations'];elsewhere=[r for r in routes if not r['isCurrentScene']]
    visible=any(r['isCurrentScene'] for r in routes)
    if scene and not visible:
        message=f"目前場景沒有這個物件的可見紀錄，不能據此認定不存在。你可以切換到「{'、'.join(r['label'] for r in elsewhere)}」觀看{option['label']}；辨識位置：{option['anchor']}。"
    else:message=f"已在「{'、'.join(r['label'] for r in routes)}」記錄到{option['label']}；辨識位置：{option['anchor']}。"
    return {'status':'scene_navigation','houseId':house,'fromSceneId':scene,'object':option,'routes':routes,
            'visibleInCurrentScene':visible,'actualSpaceId':objects[option['id']].get('actualSpaceId'),
            'message':message+' 這是同屋場景切換連結，不是已確認的實體行走路線；可見場景也不等於物件實際所屬空間。'}

def export_navigation(schema,g,data,D,A):
    from rdflib import RDF,RDFS,OWL,Literal
    validate_scope(data)
    for name in ['hasScene','hasObjectMarker','visibleInScene','virtuallyLinksToScene']:
        schema.add((D[name],RDF.type,OWL.ObjectProperty))
    schema.add((D.inHouse,RDF.type,OWL.FunctionalProperty))
    schema.add((D.virtuallyLinksToScene,RDFS.comment,Literal('同房屋內數位場景切換；不表示相鄰或可直接步行。',lang='zh-Hant')))
    homes=[A[h['id']] for h in data['houses']]
    for i,h in enumerate(homes):
        for other in homes[i+1:]:g.add((h,OWL.differentFrom,other))
    for s in data['scenes']:g.add((A[s['houseId']],D.hasScene,A[s['id']]))
    for o in data['objects']:g.add((A[o['houseId']],D.hasObjectMarker,A[o['id']]))
    for obs in data['observations']:g.add((A[obs['objectId']],D.visibleInScene,A[obs['sceneId']]))
    for link in scene_links(data):g.add((A[link['fromSceneId']],D.virtuallyLinksToScene,A[link['toSceneId']]))
