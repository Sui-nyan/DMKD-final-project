"""Report contract checks separately from independently human-reviewed answers."""
import json,hashlib
from domain import ROOT
from answer_service import ask
DIR=ROOT/'data/acceptance'
def evaluate():
    path=DIR/'heldout.json'
    if hashlib.sha256(path.read_bytes()).hexdigest()!=(DIR/'heldout.sha256').read_text('ascii').strip():raise ValueError('Frozen holdout changed')
    cases=json.loads(path.read_text('utf-8'))['cases'];reviews={r['caseId']:r for r in json.loads((DIR/'reviews.json').read_text('utf-8'))}
    results=[]
    for c in cases:
        try:answer=ask(c['question'],c['houseId'],object_id=c['objectId'],mode=c['mode'])
        except Exception as error:answer={'status':'error','message':str(error)}
        expected=c.get('proposedExpectedStatus');review=reviews.get(c['id'])
        human=bool(review and review.get('reviewer') and review.get('evidenceLocator') and review.get('expectedAnswer') and review.get('expectedStatus'))
        results.append({'caseId':c['id'],'houseId':c['houseId'],'actualStatus':answer.get('status'),'message':answer.get('message'),
          'proposedContractPass':answer.get('status')==expected if expected else None,'humanReviewed':human,
          'humanExpectedStatusMatches':answer.get('status')==review['expectedStatus'] if human else None,
          'humanAnswerQualityVerdict':review.get('verdict') if human else None})
    checks=[r for r in results if r['proposedContractPass'] is not None]
    reviewed=[r for r in results if r['humanReviewed']]
    report={'cases':len(cases),'proposedContractChecks':len(checks),'proposedContractPassed':sum(r['proposedContractPass'] for r in checks),
      'independentHumanReviewed':len(reviewed),'independentAcceptanceComplete':len(reviewed)==len(cases),
      'independentAnswerAccuracy':None if not reviewed else sum(r['humanAnswerQualityVerdict']=='pass' for r in reviewed)/len(reviewed),
      'limitation':'Agent-proposed tests do not constitute independent customer acceptance. Human evidence review remains mandatory.', 'results':results}
    (ROOT/'acceptance-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf-8')
    print(json.dumps({k:v for k,v in report.items() if k!='results'},ensure_ascii=False))
    return report
if __name__=='__main__':evaluate()
