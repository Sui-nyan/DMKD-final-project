"""Read-only diagnosis of planner output and existing confirmed facts."""
import json,urllib.request
from domain import load,ROOT
from query_understanding import understand,validate_plan,TYPES
from kg_store import profiles

def main():
    data=load('HOUSE-A')
    catalog={'types':sorted(set(TYPES)|{'kg:'+o['kind'] for o in data['objects']}),'fields':sorted({f for o in data['objects'] for f in o.get('scenarioKnowledge',{}) if f not in {'id','objectId'}})}
    cases=[]
    for q in ['接待廳的「整合式冰箱」尺寸和容量各是多少？','接待廳「四層抽屜模組」最下面那一層抽屜可以放得下鑄鐵鍋嗎？承重多少？']:
        captured={}
        def transport(request,timeout):
            with urllib.request.urlopen(request,timeout=timeout) as response:r=json.load(response)
            try:captured['rawPlan']=json.loads(''.join(p.get('text','') for p in r['candidates'][0]['content']['parts'] if not p.get('thought')))
            except (ValueError,KeyError,IndexError):captured['rawPlan']=None
            return r
        plan,meta=understand(q,'HOUSE-A','A-SC01',catalog=catalog,transport=transport)
        if captured.get('rawPlan'):
            try:validate_plan(captured['rawPlan'],q,None,allowed_types=catalog['types'],allowed_fields=catalog['fields'])
            except ValueError as e:captured['validationError']=str(e)
        case={'question':q,'validatedPlan':plan,'metadata':meta,**captured};cases.append(case);print(json.dumps(case,ensure_ascii=False),flush=True)
    facts={oid:[{'field':r['field'],'value':r['value'],'status':r['status'],'sourceId':r['sourceId']} for r in profiles('HOUSE-A',oid) if r['field'] in {'dimensions','storage','backgroundKnowledge','loadLimit'}] for oid in ['REC-FR01','REC-C07','REC-C05-D04']}
    report={'cases':cases,'facts':facts,'note':'Fresh requests do not recover original failed model response; errors may vary between calls.'}
    (ROOT/'agent-issues-audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf-8')
    print(json.dumps({'confirmedFacts':facts},ensure_ascii=False))
if __name__=='__main__':main()
