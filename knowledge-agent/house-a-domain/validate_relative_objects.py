"""Relative cabinet references must narrow targets without inventing a unique object."""
from rag import converse,fields_for
import json
checks=0
def check(value):
 global checks
 assert value
 checks+=1
r=converse('冰箱旁的櫃子有多大',use_llm=False)
check(r['status']=='answered' and len(r['items'])==2)
check({c['id'] for c in r['candidates']}=={'REC-C01','REC-C04'})
check(r['selection']['status']=='ambiguous')
check('2 個' in r['message'])
check(fields_for('有多大')==['dimensions'])
for q,expected in [('冰箱旁上方的櫃子有多大','REC-C01'),('冰箱旁下方的櫃子有多大','REC-C04'),('烤箱旁的收納高櫃有多大','REC-C07')]:
 answer=converse(q,use_llm=False)
 check(answer['status']=='answered' and answer['object']['id']==expected)
 check(any(c['field']=='dimensions' for c in answer['citations']))
r=converse('靠冰箱的櫃子有多大',use_llm=False)
check({c['id'] for c in r['candidates']}=={'REC-C01','REC-C04'})
r=converse('1',conversation_id=r['conversationId'],use_llm=False)
check(r['status']=='answered' and r['object']['id']=='REC-C01')
r=converse('冰箱旁的櫃子有多大',house='HOUSE-B',use_llm=False)
check(all(c['houseId']=='HOUSE-B' for c in r.get('candidates',[])))
print(json.dumps({'passed':True,'checks':checks,'liveModelCalled':False}))
