"""Checks for explicit user confirmation of House A's remaining 131 markers."""
import json
from pathlib import Path
from claims import read,validate_history
from publication import decision
from domain import load_all
from semantic_checks import validate_profile_values
from enrichment import load_knowledge
from claims import current_profiles
from rag import converse
from kg_store import profiles,ensure_snapshot
ROOT=Path(__file__).resolve().parent
source='SRC-A-USER-REMAINING-CONFIRMED-20261214'
checks=0
def check(value):
 global checks
 assert value
 checks+=1
text=(ROOT/'data/intake/house-a-remaining-user-confirmed-20261214.md').read_text('utf-8')
check(not any(w in text for w in ['模擬補充','待確認','推估']))
heads=validate_history(read());all_source=[c for c in heads.values() if c['sourceId']==source]
current=[c for c in all_source if c['status']=='confirmed']
check(sum(c['status']=='unknown' and c['value'] is None for c in all_source)==2)
check(len(current)==491 and len({c['markerId'] for c in current})==131)
check(all(c['status']=='confirmed' and c['evidence'] and c['houseId']=='HOUSE-A' for c in current))
check(all(decision(c,'formal')[0] for c in current))
check(all(not any(w in json.dumps(c['value'],ensure_ascii=False) for w in ['模擬補充','待確認','推估']) for c in current))
for house in ['HOUSE-A','HOUSE-B']:validate_profile_values(current_profiles(load_knowledge(house)['profiles']))
check(True)
check(len(load_all()['objects'])==344 and len(load_all()['physicalAssets'])==3)
ensure_snapshot()
for marker,question,expected in [('A-S02-C01','尺寸','60×60×218'),('A-S03-F01','估價','35,000'),('A-S04-O05','容量','300–350'),('A-S05-U01','尺寸','50×35×78')]:
 r=converse(marker+'的'+question+'？',mode='formal',use_llm=False)
 check(r['status']=='answered' and expected in r['message'])
 check(all(c.get('sourceId')==source for c in r['citations']))
check(all(r['sourceId']!=source for r in profiles('HOUSE-B')))
check(heads[('A-S02-L01','valuation')]['value']['minTwd'] is None)
check(heads[('A-S02-L01','valuation')]['value']['referenceObjectIds']==['REC-B08'])
print(json.dumps({'passed':True,'checks':checks,'liveModelCalled':False}))
