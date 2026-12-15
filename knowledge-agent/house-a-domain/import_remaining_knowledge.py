"""Import the remaining 131 House A records following explicit user confirmation."""
import json,re
from pathlib import Path
from datetime import datetime,timezone
from claims import read,revise,validate_history,PATH
from domain import load
ROOT=Path(__file__).resolve().parent
INPUT=ROOT/'data/intake/house-a-remaining-user-confirmed-20261214.md'
SOURCE='SRC-A-USER-REMAINING-CONFIRMED-20261214'

def main():
    text=INPUT.read_text('utf-8');data=load();objects={o['id']:o for o in data['objects']}
    rows=[]
    for line in text.splitlines():
        if re.match(r'^\| A-S\d\d-',line):
            cells=[c.strip() for c in line.strip('|').split('|')]
            assert len(cells)==7
            rows.append((cells[0],cells[6]))
    expected={o['id'] for o in data['objects'] if o['firstSceneId']!='A-SC01'}
    assert len(rows)==131 and {r[0] for r in rows}==expected
    assert not any(t in text for t in ['模擬補充','待確認','推估'])
    history=read();stamp=datetime.now(timezone.utc).isoformat(timespec='seconds')
    source={'id':SOURCE,'houseId':'HOUSE-A','kind':'userAttestation','recordedAt':stamp,'locator':str(INPUT.relative_to(ROOT)),'libraryFileId':'libfile_16a6576161e881919493751a60975736','note':'使用者明確確認附件131筆資料，並要求移除模擬補充、待確認、推估標示。此為使用者佐證，非系統獨立量測或原廠驗證；價格保持參考估價，條件式描述與跨場景同一性未被自動改成確定同一實體。'}
    if not any(s['id']==SOURCE for s in history.get('additionalSources',[])):history.setdefault('additionalSources',[]).append(source)
    added=[]
    def add(marker,field,value,status='confirmed'):
        nonlocal history
        heads=validate_history(history);old=heads.get((marker,field))
        if old and old['sourceId']==SOURCE and old['value']==value and old['status']==status:return
        evidence='使用者明確確認附件全部資料；libfile_16a6576161e881919493751a60975736#'+marker
        note='依使用者確認發布；數值範圍與條件保留，不代表獨立驗證或正式報價。'
        reason='依使用者最新確認匯入房屋A其餘四個場景資料。'
        if old:history,entry=revise(history,marker,field,value,status,SOURCE,evidence if status=='confirmed' else None,reason,note=note)
        else:
            entry={'id':f'KP-{marker}-{field}','markerId':marker,'houseId':'HOUSE-A','field':field,'value':value,'status':status,'sourceId':SOURCE,'note':note,'revision':1,'recordedAt':stamp,'effectiveFrom':None,'effectiveUntil':None,'supersedes':None,'evidence':evidence,'recordedBy':'USER-ATTESTED-IMPORT','changeReason':reason}
            history['assertions'].append(entry)
        added.append(entry['id'])
    candidates=[]
    for marker,body in rows:
        dimension=re.search(r'尺寸：(.*?)(?=。估價：|估價：)',body)
        assert dimension,marker
        measurement=dimension[1].rstrip('。')
        dims={'measurementText':measurement,'basis':'userConfirmedDescribedDimensions','measurementUnit':'asDescribed'}
        normalized=re.sub(r'[寬深高厚\s]','',measurement)
        m=re.match(r'^(\d+(?:\.\d+)?)×(\d+(?:\.\d+)?)×(\d+(?:\.\d+)?)cm',normalized)
        if m:dims.update(dict(zip(['widthCm','depthCm','heightCm'],map(float,m.groups()))))
        add(marker,'dimensions',dims)
        valuation=re.search(r'估價：(.*?)(?=。|$)',body)[1]
        money=re.search(r'NT\$([\d,]+)(?:[––—~～-]([\d,]+))?',valuation)
        if money:
            low=int(money[1].replace(',',''));high=int((money[2] or money[1]).replace(',',''))
            value={'minTwd':low,'maxTwd':high,'currency':'TWD','basis':'userConfirmedEstimate','estimateText':valuation,'isAdditionalCharge':False,'pricingUnit':'perRoll' if '／捲' in valuation else 'perSet' if '／組' in valuation else 'perObject','includesInstallation':None,'includesTax':None}
        else:
            refs=re.findall(r'(?:REC-[A-Z]+\d+|A-S\d\d-[A-Z]+\d+)',valuation)
            assert refs and all(r in objects for r in refs),(marker,valuation)
            value={'minTwd':None,'maxTwd':None,'currency':'TWD','basis':'userConfirmedReferenceEstimate','referenceObjectIds':refs,'estimateText':valuation+'（以對應物件估價作參考，不據此確認物件同一性）','isAdditionalCharge':False}
        add(marker,'valuation',value)
        cap=re.search(r'(?:容量|規格|承重|保養)：(.*?)(?=補充：|跨場景線索：|$)',body)
        if cap:
            field='maintenance' if cap[0].startswith('保養') else 'storage' if cap[0].startswith('容量') else 'technicalSpecification'
            value=cap[1].rstrip('。') if field=='maintenance' else {'capacityText':cap[1].rstrip('。'),'capacityBasis':'userAttestedNotComputed','aggregation':'不與父子模組或不同場景可能重複的物件加總'}
            add(marker,field,value)
        if not cap or not cap[0].startswith('容量'):
            old_storage=validate_history(history).get((marker,'storage'))
            if old_storage and old_storage['status']=='generatedExample':add(marker,'storage',None,'unknown')
        add(marker,'backgroundKnowledge',body)
        if '跨場景線索：' in body:
            for ref in set(re.findall(r'(?:REC-[A-Z]+\d+|A-S\d\d-[A-Z]+\d+)',body.split('跨場景線索：',1)[1])):
                if ref!=marker and ref in objects:candidates.append({'leftId':marker,'rightId':ref,'relationship':'identityOrSameGroupCandidate','sourceId':SOURCE,'identityMergeAuthorized':False})
    validate_history(history)
    backup=ROOT/'data/intake/claim-history-before-remaining-20261214.json'
    if not backup.exists():backup.write_bytes(PATH.read_bytes())
    PATH.write_text(json.dumps(history,ensure_ascii=False,indent=2),'utf-8')
    (ROOT/'data/intake/remaining-identity-candidates.json').write_text(json.dumps(candidates,ensure_ascii=False,indent=2),'utf-8')
    current=[c for c in validate_history(history).values() if c['sourceId']==SOURCE]
    report={'houseId':'HOUSE-A','sourceId':SOURCE,'objects':131,'currentClaims':len(current),'confirmedClaims':sum(c['status']=='confirmed' for c in current),'clearedObsoleteDefaults':sum(c['status']=='unknown' for c in current),'newRevisions':len(added),'identityMerges':0,'identityCandidates':len(candidates),'sourceAttachmentId':'libfile_16a6576161e881919493751a60975736'}
    (ROOT/'data/intake/remaining-import-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf-8')
    print(json.dumps(report))
if __name__=='__main__':main()
