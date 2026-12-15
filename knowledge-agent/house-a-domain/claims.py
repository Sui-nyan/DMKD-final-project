"""Append-only claim versions. recordedAt is migration/edit time, not observation time."""
from pathlib import Path
from datetime import datetime,timezone
from copy import deepcopy
import json,argparse
ROOT=Path(__file__).resolve().parent
PATH=ROOT/'data/claim-history.json'
STATUSES={'generatedExample','projectPolicy','inferredRole','unknown','confirmed','pending','withdrawn','refuted'}

def now():return datetime.now(timezone.utc).isoformat(timespec='seconds')
def read(path=PATH):
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else {'version':'2.0','assertions':[],'additionalSources':[]}

def validate_history(history):
    claims=history['assertions'];byid={c['id']:c for c in claims}
    if len(byid)!=len(claims):raise ValueError('Duplicate assertion ID')
    heads={};successors={}
    for c in claims:
        if c.get('houseId') not in {'HOUSE-A','HOUSE-B'}:raise ValueError('Unknown claim house')
        if c['status'] not in STATUSES:raise ValueError('Unknown claim status')
        if not c.get('sourceId') or not c.get('recordedAt'):raise ValueError('Claim source and recordedAt required')
        other='SRC-B-' if c['houseId']=='HOUSE-A' else 'SRC-A-'
        if c['sourceId'].startswith(other):raise ValueError('Claim source belongs to another house')
        t=datetime.fromisoformat(c['recordedAt'])
        if t.tzinfo is None:raise ValueError('Timezone required')
        if c['status']=='unknown' and c['value'] is not None:raise ValueError('Unknown value must be null')
        if c['status'] in {'withdrawn','refuted'} and c['value'] is not None:raise ValueError('Withdrawn/refuted revisions must clear current value; history retains prior value')
        if c['status']=='refuted' and not c.get('evidence'):raise ValueError('Refutation requires evidence')
        for field in ['effectiveFrom','effectiveUntil']:
            if c.get(field) and datetime.fromisoformat(c[field]).tzinfo is None:raise ValueError('Validity time requires timezone')
        if c.get('effectiveFrom') and c.get('effectiveUntil') and datetime.fromisoformat(c['effectiveUntil'])<=datetime.fromisoformat(c['effectiveFrom']):raise ValueError('Invalid validity interval')
        if c['status']=='confirmed':
            if not c.get('evidence') or c['value'] is None:raise ValueError('Confirmed value requires evidence')
            if any(x in c['sourceId'] for x in ['GENERATED','CLASSIFICATION']):raise ValueError('Generated/inferred source cannot confirm a fact')
        prev=c.get('supersedes')
        if prev:
            if prev not in byid:raise ValueError('Missing prior version')
            old=byid[prev]
            if (old['markerId'],old['field'],old['houseId'])!=(c['markerId'],c['field'],c['houseId']):raise ValueError('Revision must keep marker/field/house')
            if c['revision']!=old['revision']+1:raise ValueError('Invalid revision sequence')
            if datetime.fromisoformat(c['recordedAt'])<datetime.fromisoformat(old['recordedAt']):raise ValueError('Backdated revision')
            if prev in successors:raise ValueError('Branching revision requires manual resolution')
            successors[prev]=c['id']
        elif c['revision']!=1:raise ValueError('First revision must be 1')
        key=(c['markerId'],c['field'])
        if key not in heads or c['revision']>heads[key]['revision']:heads[key]=c
    roots={}
    for c in claims:
        if c.get('supersedes') is None:
            key=(c['markerId'],c['field'])
            if key in roots:raise ValueError('Duplicate logical claim root')
            roots[key]=c['id']
    for c in claims:
        seen=set();cur=c
        while cur.get('supersedes'):
            if cur['id'] in seen:raise ValueError('Revision cycle')
            seen.add(cur['id']);cur=byid[cur['supersedes']]
    return heads

def current_profiles(profiles,history=None):
    history=read() if history is None else history
    heads=validate_history(history);result=deepcopy(profiles)
    for p in result:
        for (marker,field),c in heads.items():
            if marker==p['objectId']:
                p[field]={'value':c['value'],'status':c['status'],'sourceId':c['sourceId'],'note':c['note'],
                  'assertionId':c['id'],'revision':c['revision'],'recordedAt':c['recordedAt'],
                  'effectiveFrom':c.get('effectiveFrom'),'supersedes':c.get('supersedes'),
                  'effectiveUntil':c.get('effectiveUntil'),'evidence':c.get('evidence'),'lifecycleState':'active'}
    return result

def bootstrap():
    from enrichment import load_knowledge
    history=read();validate_history(history)
    present={(c['markerId'],c['field']) for c in history['assertions']};stamp=now();added=0
    for home in ['HOUSE-A','HOUSE-B']:
        for p in load_knowledge(home)['profiles']:
            for field,v in p.items():
                if field in {'id','objectId'} or (p['objectId'],field) in present:continue
                history['assertions'].append({'id':p['id']+'-'+field,'markerId':p['objectId'],'houseId':home,'field':field,
                  'value':v['value'],'status':v['status'],'sourceId':v['sourceId'],'note':v['note'],
                  'revision':1,'recordedAt':stamp,'effectiveFrom':None,'supersedes':None,'evidence':None,
                  'recordedBy':'AGENT-DATA-MIGRATION','changeReason':'Version-2 migration of existing scenario claim; not new real-world evidence.'})
                added+=1
    validate_history(history);PATH.write_text(json.dumps(history,ensure_ascii=False,indent=2),encoding='utf-8')
    return added

def revise(history,marker,field,value,status,source,evidence,reason,effective=None,note=None,effective_until=None):
    heads=validate_history(history)
    if (marker,field) not in heads:raise ValueError('Unknown marker/field')
    old=heads[(marker,field)]
    if not str(reason).strip():raise ValueError('Change reason required')
    if effective:
        t=datetime.fromisoformat(effective)
        if t.tzinfo is None:raise ValueError('effectiveFrom requires timezone')
    version=old['revision']+1
    entry={**old,'id':f"KP-{marker}-{field}-r{version}",'value':value,'status':status,'sourceId':source,
      'revision':version,'recordedAt':now(),'effectiveFrom':effective,'supersedes':old['id'],
      'evidence':evidence,'changeReason':reason,'note':note if note is not None else '修訂主張：'+reason,'recordedBy':'AGENT-DATA-MIGRATION','effectiveUntil':effective_until}
    proposed=deepcopy(history);proposed['assertions'].append(entry);validate_history(proposed)
    return proposed,entry

def main():
    parser=argparse.ArgumentParser();sub=parser.add_subparsers(dest='command',required=True)
    sub.add_parser('bootstrap')
    p=sub.add_parser('revise');p.add_argument('--marker',required=True);p.add_argument('--field',required=True);p.add_argument('--value-file',type=Path,required=True)
    p.add_argument('--status',choices=sorted(STATUSES),required=True);p.add_argument('--source',required=True);p.add_argument('--source-file',type=Path)
    p.add_argument('--evidence');p.add_argument('--reason',required=True);p.add_argument('--note');p.add_argument('--effective-from');p.add_argument('--effective-until');p.add_argument('--apply',action='store_true')
    args=parser.parse_args()
    if args.command=='bootstrap':print(json.dumps({'added':bootstrap()}));return
    from domain import load_all
    from enrichment import load_knowledge
    history=read();data=load_all();known={s['id'] for s in data['sources']}
    for home in ['HOUSE-A','HOUSE-B']:known.update(s['id'] for s in load_knowledge(home)['sources'])
    known.update(s['id'] for s in history.get('additionalSources',[]))
    if args.source_file:
        extra=json.loads(args.source_file.read_text(encoding='utf-8'))
        if extra.get('id')!=args.source or not extra.get('note'):raise ValueError('Source file needs matching id and note')
        if args.source in known:raise ValueError('Existing source cannot be overwritten')
        history['additionalSources'].append(extra);known.add(args.source)
    if args.source not in known:raise ValueError('Unknown source; supply source metadata with --source-file')
    proposed,entry=revise(history,args.marker,args.field,json.loads(args.value_file.read_text(encoding='utf-8')),args.status,args.source,args.evidence,args.reason,args.effective_from,args.note,args.effective_until)
    # Validate projected profiles and numerical values before committing any revision.
    from semantic_checks import validate_profile_values
    for home in ['HOUSE-A','HOUSE-B']:validate_profile_values(current_profiles(load_knowledge(home)['profiles'],proposed))
    if args.apply:PATH.write_text(json.dumps(proposed,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'applied':args.apply,'newVersion':entry,'note':'Old version retained. Re-export graphs after applying.'},ensure_ascii=False,indent=2))

if __name__=='__main__':main()
