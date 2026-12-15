"""Scene membership and parent-relative component order are separate constraints."""
def scoped_objects(plan,data,house,scene):
    scope=plan.get('scene_scope','')
    if not scope:return scene,None
    matches=[s for s in data['scenes'] if s['houseId']==house and scope in [s['id'],s['label'],*s.get('aliases',[])]]
    ids={s['id'] for s in matches}
    return (matches[0]['id'] if len(matches)==1 else scene),{r['objectId'] for r in data['observations'] if r['houseId']==house and r['sceneId'] in ids}

def ordered_components(plan,found,data,house):
    parent=plan.get('parent_text','');order=plan.get('ordinal',{});axis=order.get('axis','none')
    if parent:
        parents={o['id'] for o in data['objects'] if o['houseId']==house and parent in [o['id'],o['label'],*o.get('aliases',[])]}
        found=[o for o in found if o.get('partOf') in parents]
    if axis=='none' or not order.get('index'):return found
    # Explicit numeric sibling order, never infer geometry from IDs or array order.
    key='verticalOrder' if axis=='vertical' else 'horizontalOrder'
    groups={}
    for o in found:groups.setdefault(o.get('partOf'),[]).append(o)
    selected=[]
    for parent,items in groups.items():
        if not parent or any(type(o.get(key)) not in (int,float) for o in items):continue
        values=sorted({o[key] for o in items},reverse=order.get('direction')=='descending')
        index=order['index']-1
        if index<len(values):selected.extend(o for o in items if o[key]==values[index])
    return selected
