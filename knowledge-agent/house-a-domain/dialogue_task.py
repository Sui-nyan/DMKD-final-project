"""Reusable dialogue-task transitions, independent of object names and user wording."""
from copy import deepcopy

def merge_task(previous,plan,*,same_target=False):
    if not previous:
        return deepcopy(plan),False,False
    operation=plan.get('operation','auto')
    has_constraint=bool(plan.get('reference_text') or plan.get('position') not in {None,'none'} or plan.get('candidate_ids'))
    previous_intent=previous.get('intent') or (previous.get('plan') or {}).get('intent')
    continuation_override=operation=='new_task' and same_target and not plan['fields'] and has_constraint and previous_intent in {None,plan.get('intent')}
    if continuation_override:operation='refine'
    if operation=='new_task' or operation=='auto' and not same_target:
        return deepcopy(plan),False,False
    if operation=='clarify':return deepcopy(plan),False,False
    if operation not in {'auto','refine','change_attribute'}:raise ValueError('Unsupported task transition')
    result=deepcopy(plan)
    if continuation_override:result['operation']='refine'
    prior_plan=previous.get('plan') or {}
    prior_fields=previous.get('fields') or prior_plan.get('fields') or []
    if operation=='refine' or not result['fields']:result['fields']=list(prior_fields)
    if not result['reference_text'] and result.get('position')!='none':
        for k in ['reference_type','reference_text','relation']:
            if k in prior_plan:result[k]=prior_plan[k]
    old_ref=prior_plan.get('reference_text')
    reset_scope=bool(old_ref and result['reference_text'] and old_ref!=result['reference_text'])
    return result,True,reset_scope
