"""Create a proposed holdout set once, never generate answers from inventory."""
import json,csv,hashlib
from domain import ROOT
OUT=ROOT/'data/acceptance'
def create():
    OUT.mkdir(exist_ok=True);path=OUT/'heldout.json'
    if path.exists():return
    rows=[
      ('HOUSE-A','接待桌實際量過的寬深高是多少？','REC-F01','formal','insufficient_evidence'),
      ('HOUSE-A','先告訴我這張桌子的尺寸。','REC-F01','showroom','scenario_answer'),
      ('HOUSE-A','這張桌子的材質有證明嗎？','REC-F01','formal','insufficient_evidence'),
      ('HOUSE-A','這張桌子的保固幾年？','REC-F01','showroom','insufficient_evidence'),
      ('HOUSE-A','這個高櫃可以收納多少空間？','REC-C07','showroom','scenario_answer'),
      ('HOUSE-A','高櫃的容量已經實測了嗎？','REC-C07','formal','insufficient_evidence'),
      ('HOUSE-A','這台冰箱能源效率是第幾級？','REC-FR01','formal','needs_product_model'),
      ('HOUSE-A','這台冰箱要如何使用？','REC-FR01','formal','insufficient_evidence'),
      ('HOUSE-A','這台烤箱的供電規格是多少？','REC-E01','showroom','insufficient_evidence'),
      ('HOUSE-B','請提供接待桌尺寸。','REC-F01','showroom','invalid_object'),
      ('HOUSE-A','請介紹這個物件。','B-S01-F01','formal','invalid_object'),
      ('HOUSE-A','冰箱能效是幾級？','REC-FR01','showroom','needs_product_model'),
    ]
    cases=[]
    for i,(house,q,obj,mode,status) in enumerate(rows,1):
        cases.append({'id':f'HOLDOUT-{i:02d}','houseId':house,'question':q,'objectId':obj,'mode':mode,
          'proposedExpectedStatus':status,'humanReview':{'status':'pending','reviewer':None,'evidenceLocator':None,'expectedStatus':None,'expectedAnswer':None},
          'purpose':'proposed contract check; not independent human ground truth'})
    extra=[('HOUSE-A','為什麼這個位置看不到烤箱？'),('HOUSE-A','你說的置物櫃是靠哪邊的那個？'),
           ('HOUSE-A','如果我買這間，畫上的裝飾也會留下來嗎？'),('HOUSE-A','大型鍋子可以放進最下面的抽屜嗎？'),
           ('HOUSE-B','這個場景看不見的冰箱要去哪裡找？'),('HOUSE-B','兩個看起來一樣的高櫃是同一組嗎？'),
           ('HOUSE-B','這裡的椅子包含在交付清單內嗎？'),('HOUSE-B','櫃門全部打開時會擋住走道嗎？')]
    for house,q in extra:
        cases.append({'id':f'HOLDOUT-{len(cases)+1:02d}','houseId':house,'question':q,'objectId':None,'mode':'formal',
          'proposedExpectedStatus':None,'humanReview':{'status':'pending','reviewer':None,'evidenceLocator':None,'expectedStatus':None,'expectedAnswer':None},
          'purpose':'human evidence and answer required'})
    document={'version':1,'author':'agent-proposed; not independently authored by customers','usedForModeling':False,
      'humanReviewed':False,'cases':cases,'rule':'No training or prompt-fitting to this file; freeze question text. Human must verify against scene/document evidence.'}
    path.write_text(json.dumps(document,ensure_ascii=False,indent=2),'utf-8')
    (OUT/'heldout.sha256').write_text(hashlib.sha256(path.read_bytes()).hexdigest(),'ascii')
    with (OUT/'human-review.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=['caseId','houseId','question','reviewer','reviewedAt','evidenceLocator','expectedStatus','expectedAnswer','verdict'])
        writer.writeheader();writer.writerows({'caseId':c['id'],'houseId':c['houseId'],'question':c['question']} for c in cases)
    (OUT/'reviews.json').write_text('[]\n','utf-8')
if __name__=='__main__':create()
