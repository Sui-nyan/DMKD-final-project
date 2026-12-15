"""Record actual human checks; never auto-approve generated expectations."""
import argparse,json
from domain import ROOT
from claims import now
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--review-file',required=True);p.add_argument('--apply',action='store_true');a=p.parse_args()
    incoming=json.loads(__import__('pathlib').Path(a.review_file).read_text('utf-8'))
    if not isinstance(incoming,list):incoming=[incoming]
    directory=ROOT/'data/acceptance';known={c['id'] for c in json.loads((directory/'heldout.json').read_text('utf-8'))['cases']}
    old=json.loads((directory/'reviews.json').read_text('utf-8'))
    for r in incoming:
        if r.get('caseId') not in known:raise ValueError('Unknown case')
        if not all(str(r.get(k) or '').strip() for k in ['reviewer','evidenceLocator','expectedStatus','expectedAnswer']):raise ValueError('Actual reviewer, evidence and answer required')
        if r.get('verdict') not in {'pass','fail','needsCorrection'}:raise ValueError('Review verdict required')
        r['reviewedAt']=now()
    if a.apply:
        (directory/'reviews.json').write_text(json.dumps(old+incoming,ensure_ascii=False,indent=2),'utf-8')
    print(json.dumps({'applied':a.apply,'reviews':len(incoming)}))
