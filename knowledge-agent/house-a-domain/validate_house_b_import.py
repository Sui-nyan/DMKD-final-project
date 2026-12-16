"""Validate the complete House B import against RDF and retrieval, no model mocks."""
import json
from collections import Counter
from domain import ROOT,load
from claims import read,validate_history
from kg_store import profiles,ensure_snapshot,sparql
from retrieval import retrieve,INDEX
from publication import decision

def main():
    source='SRC-B-USER-CONFIRMED-20261215';checks={}
    def check(name,ok):
        checks[name]=bool(ok)
        assert ok,name
    ensure_snapshot()
    objects={o['id'] for o in load('HOUSE-B')['objects']}
    heads=validate_history(read())
    imported=[c for c in heads.values() if c['sourceId']==source and c['status']=='confirmed']
    check('174_objects_have_confirmed_background',set(c['markerId'] for c in imported if c['field']=='backgroundKnowledge')==objects and len(objects)==174)
    records=[r for r in profiles('HOUSE-B') if r['sourceId']==source and r['status']=='confirmed']
    check('all_668_confirmed_claims_in_rdf',len(records)==len(imported)==668)
    check('all_confirmed_claims_keep_evidence',all(r.get('evidence') for r in records))
    check('no_house_a_import_contamination',not any(r['sourceId']==source for r in profiles('HOUSE-A')))
    index=json.loads(INDEX.read_text('utf-8'))['chunks']
    indexed=[c for c in index if c.get('sourceId')==source and c.get('status')=='confirmed']
    check('all_668_confirmed_claims_indexed',len(indexed)==668 and all(c['houseId']=='HOUSE-B' for c in indexed))
    for obj,expected in [('B-S01-U01','60×35×78'),('B-S02-F01',None),('B-S03-F01','200×95×75'),('B-S04-O01','38×28×18')]:
        rows=profiles('HOUSE-B',obj)
        dim=next(r for r in rows if r['field']=='dimensions')
        check(obj+'_confirmed_dimensions',dim['status']=='confirmed' and (expected is None or expected in dim['value']['measurementText']))
        hits=retrieve('尺寸 價格 容納空間','HOUSE-B',obj,mode='formal')['chunks']
        check(obj+'_formal_retrieval',bool(hits) and all(c['houseId']=='HOUSE-B' and c['objectId']==obj for c in hits) and any(c.get('sourceId')==source for c in hits))
    check('house_a_cannot_retrieve_b',not retrieve('尺寸','HOUSE-A','B-S04-O01',mode='formal')['chunks'])
    check('house_a_cannot_query_b',not sparql('ASK { <https://example.org/taya/house-b/B-S04-O01> ?p ?o }','HOUSE-A')['boolean'])
    report={'passed':True,'checks':checks,'checkCount':len(checks),'confirmedClaims':len(records),'objects':len(objects),'modelCalled':False}
    (ROOT/'house-b-import-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf-8')
    print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
