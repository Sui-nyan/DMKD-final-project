"""Choose only from grounded candidates; equal evidence remains a group."""
def choose(question,candidates):
    scored=[]
    for obj in candidates:
        names=[obj['id'],obj['label'],*obj.get('aliases',[])]
        matches=[name for name in names if len(name)>=2 and name in question]
        score=max((len(name) for name in matches),default=0)
        scored.append((score,obj,matches))
    scored.sort(key=lambda row:row[0],reverse=True)
    if len(scored)==1:return candidates,{'strategy':'single','reason':'only_grounded_candidate'}
    if scored and scored[0][0]>=2 and scored[0][0]>scored[1][0]:
        score,obj,matches=scored[0]
        return [obj],{'strategy':'best_match','reason':'unique_longest_explicit_name','matchedText':max(matches,key=len),'selectedId':obj['id'],'alternativeIds':[o['id'] for o in candidates if o['id']!=obj['id']]}
    return candidates,{'strategy':'list_or_clarify','reason':'equally_supported_candidates'}
