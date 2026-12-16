"""Evidence-based review queue; no automatic physical identity confirmation."""
import argparse,csv,json
from copy import deepcopy
from domain import ROOT,load_all,decisions,resolve
from claims import now
from entity_registry import registry,validate_registry

def queue(data=None):
    data=data or load_all();canon=resolve(data,decisions(None));rows=[]
    for obj in data['objects']:
        refs=obj['entityReference'];scenes=sorted({o['sceneId'] for o in data['observations'] if o['objectId']==obj['id']})
        rows.append({'houseId':obj['houseId'],'markerId':obj['id'],'label':obj['label'],'canonicalMarkerId':canon[obj['id']],
          'physicalAssetId':refs.get('physicalAssetId'),'reviewStatus':'confirmedBinding' if refs.get('physicalAssetId') else 'needsPhysicalIdentification',
          'sceneIds':scenes,'anchor':obj['anchor'],'sourceIds':obj['sourceIds'],
          'candidateReviewIds':[p['id'] for p in data['identityReviews'] if obj['id'] in {p['leftId'],p['rightId']}],
          'requiredEvidence':'核對場景截圖／拍攝點及物件固定位置；同名或同型號本身不是同一性證據。'})
    return rows

def export():
    rows=queue();out=ROOT/'data/identity-review-queue.json'
    out.write_text(json.dumps({'createdAt':now(),'markers':len(rows),'confirmedBindings':sum(r['reviewStatus']=='confirmedBinding' for r in rows),
      'pending':sum(r['reviewStatus']!='confirmedBinding' for r in rows),'items':rows},ensure_ascii=False,indent=2),'utf-8')
    with (ROOT/'data/identity-review-queue.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0])+['reviewer','reviewedAt','evidenceLocator','reviewOutcome'])
        writer.writeheader();writer.writerows({**r,'sceneIds':' | '.join(r['sceneIds']),'sourceIds':' | '.join(r['sourceIds']),'candidateReviewIds':' | '.join(r['candidateReviewIds'])} for r in rows)
    return {'markers':len(rows),'confirmed':sum(bool(r['physicalAssetId']) for r in rows),'pending':sum(not r['physicalAssetId'] for r in rows)}

def propose(pair_id,decision,reviewer,source,evidence,actions=None,data=None):
    data=data or load_all();actions=decisions(None) if actions is None else actions
    pair=next((p for p in data['identityReviews'] if p['id']==pair_id),None)
    if pair is None:raise ValueError('Unknown review pair')
    if decision not in {'same','different','pending'}:raise ValueError('Invalid decision')
    if not reviewer.strip() or not evidence.strip():raise ValueError('Reviewer and evidence locator required')
    if source not in {s['id'] for s in data['sources']} or any(x in source for x in ['GENERATED','CLASSIFICATION']):raise ValueError('Observational/user source required')
    home=next(o['houseId'] for o in data['objects'] if o['id']==pair['leftId'])
    if source.startswith('SRC-B-' if home=='HOUSE-A' else 'SRC-A-'):raise ValueError('Review source belongs to another house')
    event={k:pair[k] for k in ['id','leftId','rightId']}
    event.update(decision=decision,reviewer=reviewer,sourceId=source,evidence=evidence,reviewedAt=now())
    proposed=deepcopy(actions)
    if decision!='pending':
        proposed=[a for a in proposed if a['id']!=pair_id]+[event]
        canonical=resolve(data,proposed)
        validate_registry(data,registry(),canonical)
    return proposed,event

if __name__=='__main__':
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='command',required=True);sub.add_parser('export')
    r=sub.add_parser('review');r.add_argument('pair');r.add_argument('decision',choices=['same','different','pending'])
    for key in ['reviewer','source','evidence']:r.add_argument('--'+key,required=True)
    r.add_argument('--apply',action='store_true');a=p.parse_args()
    if a.command=='export':print(json.dumps(export()));raise SystemExit
    proposed,event=propose(a.pair,a.decision,a.reviewer,a.source,a.evidence)
    if a.apply:
        data=load_all();home=next(o['houseId'] for o in data['objects'] if o['id']==event['leftId'])
        ids={o['id'] for o in data['objects'] if o['houseId']==home}
        path=ROOT/'data'/('identity-decisions.json' if home=='HOUSE-A' else 'identity-decisions-b.json')
        if a.decision!='pending':path.write_text(json.dumps([x for x in proposed if x['leftId'] in ids],ensure_ascii=False,indent=2),'utf-8')
        with (ROOT/'data/identity-review-events.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(event,ensure_ascii=False)+'\n')
        export()
    print(json.dumps({'applied':a.apply,'review':event,'physicalBindingCreated':False},ensure_ascii=False,indent=2))
