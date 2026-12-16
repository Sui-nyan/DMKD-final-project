"""Import user-attested House B inventory without merging physical identities."""
import json,re
from datetime import datetime,timezone
from pathlib import Path
from claims import read,validate_history,PATH
from domain import load
from enrichment import load_knowledge
from claims import current_profiles
from semantic_checks import validate_profile_values
ROOT=Path(__file__).resolve().parent
SOURCE='SRC-B-USER-CONFIRMED-20261215'

def main():
    intake=ROOT/'data/intake'
    text=(intake/'house-b-user-background-20261215.md').read_text('utf-8')
    rows={}
    for line in text.splitlines():
        if re.match(r'^\| B-S\d\d-',line):
            cells=[c.strip() for c in line.strip('|').split('|')]
            assert len(cells)==7
            assert cells[0] not in rows
            rows[cells[0]]=cells[6].replace('\\$','$')
    rows.update(json.loads((intake/'house-b-dressing-supplement-20261215.json').read_text('utf-8')))
    objects={o['id']:o for o in load('HOUSE-B')['objects']}
    assert len(rows)==174 and set(rows)==set(objects)
    history=read();heads=validate_history(history);before_a=[c for c in history['assertions'] if c['houseId']=='HOUSE-A']
    stamp=datetime.now(timezone.utc).isoformat(timespec='seconds')
    source={'id':SOURCE,'houseId':'HOUSE-B','kind':'userAttestation','recordedAt':stamp,'locator':'data/intake/house-b-user-background-20261215.md + house-b-dressing-supplement-20261215.json','libraryFileId':'libfile_7a29bbfca40081919b8a45013a99e148','note':'使用者於對話補齊更衣間並明確確認全部資料。為使用者確認紀錄；非系統獨立量測。估價、條件與替代描述保留原意，不確認跨場景實體同一性。'}
    if not any(s['id']==SOURCE for s in history.get('additionalSources',[])):history.setdefault('additionalSources',[]).append(source)
    added=[]
    def put(marker,field,value,status='confirmed'):
        old=heads.get((marker,field))
        if old and (old['value'],old['status'],old['sourceId'])==(value,status,SOURCE):return
        rev=old['revision']+1 if old else 1
        entry={'id':f'KP-{marker}-{field}'+(f'-r{rev}' if rev>1 else ''),'markerId':marker,'houseId':'HOUSE-B','field':field,'value':value,'status':status,'sourceId':SOURCE,'note':'使用者確認；數值及條件依原文，不推定品牌型號或物件同一性。','revision':rev,'recordedAt':stamp,'effectiveFrom':None,'effectiveUntil':None,'supersedes':old['id'] if old else None,'evidence':f'{source["locator"]}#{marker}; user confirmation 2026-12-15' if status=='confirmed' else None,'recordedBy':'USER-ATTESTED-IMPORT','changeReason':'匯入房屋B完整174筆使用者已確認背景；取代舊示例。'}
        history['assertions'].append(entry);heads[(marker,field)]=entry;added.append(entry['id'])
    for marker,body in rows.items():
        parts={m[1]:m[2].rstrip('。') for m in re.finditer(r'(尺寸|價格|容納空間|承重|規格|特色)：(.*?)(?=(?:尺寸|價格|容納空間|承重|規格|特色)：|$)',body)}
        assert '尺寸' in parts,marker
        dimensions={'measurementText':parts['尺寸'],'basis':'userConfirmedInnerDimensions' if '內徑' in parts['尺寸'] else 'userConfirmedDescribedDimensions','measurementUnit':'asDescribed'}
        put(marker,'dimensions',dimensions)
        price=parts.get('價格','')
        money=re.search(r'NT\$([\d,]+)(?:[–—~～-]([\d,]+))?',price)
        if money:
            put(marker,'valuation',{'minTwd':int(money[1].replace(',','')),'maxTwd':int((money[2] or money[1]).replace(',','')),'currency':'TWD','basis':'userConfirmedEstimate','estimateText':price,'pricingUnit':price.split('／',1)[1] if '／' in price else 'asDescribed','includesTax':None,'includesInstallation':None})
        elif '包含於母櫃' in body:
            refs=re.findall(r'B-S\d\d-[A-Z]+\d+',body)
            assert refs and all(r in objects for r in refs)
            put(marker,'valuation',{'minTwd':None,'maxTwd':None,'currency':'TWD','basis':'userConfirmedReferenceEstimate','referenceObjectIds':refs,'estimateText':parts['尺寸'],'isAdditionalCharge':False})
        if '容納空間' in parts:put(marker,'storage',{'capacityText':parts['容納空間'],'capacityBasis':'userAttestedNotComputed','aggregation':'不得將母子模組或替代配置容量直接相加'})
        technical='；'.join(k+'：'+parts[k] for k in ['承重','規格'] if k in parts)
        if technical:put(marker,'technicalSpecification',technical)
        put(marker,'backgroundKnowledge',body)
        # Unprovided generated details must not survive as competing specifications.
        for (mid,field),old in list(heads.items()):
            if mid==marker and old['status']=='generatedExample' and field not in {'classification','sale'}:
                put(marker,field,None,'unknown')
    validate_history(history)
    validate_profile_values(current_profiles(load_knowledge('HOUSE-B')['profiles'],history))
    assert before_a==[c for c in history['assertions'] if c['houseId']=='HOUSE-A']
    backup=intake/'claim-history-before-house-b-confirmed-20261215.json'
    if not backup.exists():backup.write_bytes(PATH.read_bytes())
    PATH.write_text(json.dumps(history,ensure_ascii=False,indent=2),'utf-8')
    report={'houseId':'HOUSE-B','objects':174,'sceneCounts':{s:sum(objects[i]['firstSceneId']==s for i in rows) for s in ['B-SC01','B-SC02','B-SC03','B-SC04']},'confirmedClaims':sum(c['sourceId']==SOURCE and c['status']=='confirmed' for c in heads.values()),'clearedGeneratedClaims':sum(c['sourceId']==SOURCE and c['status']=='unknown' for c in heads.values()),'newRevisions':len(added),'houseAUnchanged':True,'identityMerges':0,'sourceId':SOURCE}
    (intake/'house-b-background-receipt.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf-8')
    print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
