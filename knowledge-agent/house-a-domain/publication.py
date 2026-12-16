"""One publication gate shared by answers, RDF views and document retrieval."""
from datetime import datetime,timezone

MODES={'formal','showroom'}
def decision(claim,mode='formal',at=None):
    if mode not in MODES:raise ValueError('Mode must be formal or showroom')
    at=at or datetime.now(timezone.utc)
    status=claim.get('status','unknown')
    if claim.get('lifecycleState','active')!='active':return False,'superseded'
    if status in {'withdrawn','refuted'}:return False,status
    for field,reason,compare in [('effectiveFrom','notYetEffective',lambda t:at<t),('effectiveUntil','expired',lambda t:at>=t)]:
        if claim.get(field):
            t=datetime.fromisoformat(claim[field])
            if t.tzinfo is None:return False,'invalidValidityTime'
            if compare(t):return False,reason
    if claim.get('value') is None or status in {'unknown','pending'}:return False,'pending'
    if status=='confirmed':
        if not claim.get('evidence'):return False,'missingEvidence'
        if any(s in claim.get('sourceId','') for s in ['GENERATED','CLASSIFICATION']):return False,'invalidConfirmationSource'
        return True,'verified'
    if mode=='showroom' and status in {'generatedExample','projectPolicy','inferredRole'}:
        return True,{'generatedExample':'showroomDefault','projectPolicy':'projectPolicy','inferredRole':'provisionalClassification'}[status]
    return False,'notVerified'

def gate_answer(result,mode='showroom'):
    if mode not in MODES:raise ValueError('Mode must be formal or showroom')
    if result.get('status')!='scenario_answer':return {**result,'publicationMode':mode}
    allowed={};held=[]
    for field,item in result.get('knowledge',{}).items():
        ok,reason=decision(item,mode)
        if ok:allowed[field]={**item,'publicationCategory':reason}
        else:held.append({'field':field,'reason':reason,'status':item.get('status')})
    result={**result,'knowledge':allowed,'withheldFields':held,'publicationMode':mode,
            'sourceIds':sorted({v['sourceId'] for v in allowed.values()})}
    # Do not keep an earlier pre-policy message containing withheld values.
    if not allowed:return {**result,'status':'insufficient_evidence','message':'目前沒有符合此模式的有效資料；待確認、撤回或遭反駁的內容不作為答案。'}
    result['message']='已取得符合發布規則的資料。'
    return result
