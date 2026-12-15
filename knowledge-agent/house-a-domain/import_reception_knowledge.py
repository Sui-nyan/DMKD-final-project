"""Import user-attested reception specs without merging identities or changing sale policy."""
from pathlib import Path
import json,re
from datetime import datetime,timezone
from claims import read,revise,validate_history,PATH
from domain import load
ROOT=Path(__file__).resolve().parent
SOURCE='SRC-A-USER-RECEPTION-20261214'
INPUT=ROOT/'data/intake/reception-user-specs-20261214.txt'

def main():
    data=load();objects={o['id']:o for o in data['objects']}
    rows=[line.split('|') for line in INPUT.read_text('utf-8-sig').splitlines() if line.strip()]
    expected={o['id'] for o in data['objects'] if o['firstSceneId']=='A-SC01'}
    assert len(rows)==39 and {r[0] for r in rows}==expected
    history=read();stamp=datetime.now(timezone.utc).isoformat(timespec='seconds')
    source={'id':SOURCE,'houseId':'HOUSE-A','kind':'userAttestation','note':'使用者提供接待廳39筆規格，並確認除明確推測外已由現場量測或產品文件核對。未取得原始量測表、型號標籤或文件副本，屬使用者確認而非系統獨立驗證。估價保留區間與包含範圍。','locator':'data/intake/reception-user-specs-20261214.txt','recordedAt':stamp}
    if not any(s['id']==SOURCE for s in history.get('additionalSources',[])):history.setdefault('additionalSources',[]).append(source)
    added=[];held=[]
    def add(marker,field,value,status='confirmed',note=''):
        nonlocal history
        heads=validate_history(history);old=heads.get((marker,field))
        if old and old['sourceId']==SOURCE and old['value']==value and old['status']==status:return
        evidence='使用者確認現場量測／產品文件核對；原始文件尚未附上；'+str(INPUT.relative_to(ROOT))+'#'+marker if status=='confirmed' else None
        reason='匯入使用者確認的接待廳背景資料；保留推測及估價性質。'
        if old:history,entry=revise(history,marker,field,value,status,SOURCE,evidence,reason,note=note)
        else:
            entry={'id':f'KP-{marker}-{field}','markerId':marker,'houseId':'HOUSE-A','field':field,'value':value,'status':status,'sourceId':SOURCE,'note':note,'revision':1,'recordedAt':stamp,'effectiveFrom':None,'effectiveUntil':None,'supersedes':None,'evidence':evidence,'recordedBy':'USER-ATTESTED-IMPORT','changeReason':reason}
            history['assertions'].append(entry)
        added.append(entry['id'])
        if status=='pending':held.append({'markerId':marker,'field':field,'reason':note})
    for marker,dimension,lo,hi,capacity,background in rows:
        dims={'measurementText':dimension,'basis':'userConfirmedInnerDimensions' if '內徑' in dimension else 'userConfirmedDescribedDimensions','measurementUnit':'cm'}
        # Only explicit rectangular W x D x H values become numeric dimensions.
        m=re.match(r'^(?:內徑)?(\d+(?:\.\d+)?)×(\d+(?:\.\d+)?)×(\d+(?:\.\d+)?) cm',dimension)
        if m:
            keys=['innerWidthCm','innerDepthCm','innerHeightCm'] if '內徑' in dimension else ['widthCm','depthCm','heightCm']
            dims.update(dict(zip(keys,map(float,m.groups()))))
        add(marker,'dimensions',dims,note='量測基準、直徑、範圍與面積保留原意；不將內徑宣稱為外徑。')
        parent='REC-C04' if marker.startswith('REC-C04-') else 'REC-C05' if marker.startswith('REC-C05-') else None
        price={'minTwd':int(lo) if lo else None,'maxTwd':int(hi) if hi else None,'currency':'TWD','basis':'userConfirmedEstimate','isAdditionalCharge':False,'includedInParentId':parent,'includesInstallation':None,'includesTax':None,'pricingUnit':'perPing' if marker=='REC-B07' else 'perLight' if marker=='REC-B08' else 'perObject'}
        text=('含於 '+parent+'；' if parent else '')+(f'約 NT${int(lo):,}–{int(hi):,}' if lo else '未提供獨立售價')
        if marker=='REC-C04-D01':text+='（單獨五金參考價，非整個抽屜售價）'
        if marker=='REC-C04-P01':text+='（單片門板參考價）'
        if marker=='REC-FR01':text+='；不含外覆門板'
        if marker=='REC-B07':text+='／坪，連工帶料'
        if marker=='REC-B08':text+='／盞'
        if marker in {'REC-S01','REC-B01'}:text+='；含施工'
        price['estimateText']=text
        add(marker,'valuation',price,note='使用者確認的估價區間；不是供應商正式報價。父子模組估價不可重複加總。')
        # Capacity text is not always a volume (e.g. flow, lighting or area).
        volume_kind=objects[marker]['kind'] in {'Refrigerator','Oven','CabinetFront','Drawer','Panel','DisplayObject','Sink','Furniture','Table'}
        field='storage' if volume_kind else 'technicalSpecification'
        cap_status='pending' if marker=='REC-C04-P01' else 'confirmed'
        add(marker,field,{'capacityText':capacity,'capacityBasis':'userAttestedNotComputed','aggregation':'不得與父模組、子抽屜或待去重標記重複加總'},cap_status,'此面板後方用途及容量待確認；板件本身沒有收納容積。' if cap_status=='pending' else '保留原始近似值與適用條件；未由外尺寸反推淨容量。')
        uncertain=any(w in background for w in ['推測','可能','通常','疑似','若為','若加裝'])
        special=marker in {'REC-E01','REC-E02','REC-S01','REC-O06','REC-B05','REC-B07','REC-C01'}
        status='pending' if uncertain or special else 'confirmed'
        note='包含推測、替代材質／型號、條件式功能或需另核對的安全／授權／等級主張；不發布為確定事實。' if status=='pending' else '使用者確認的背景資料；仍非系統獨立驗證。'
        add(marker,'backgroundKnowledge',background,status,note)
    validate_history(history)
    before=PATH.read_bytes()
    backup=ROOT/'data/intake/claim-history-before-reception-20261214.json'
    if not backup.exists():backup.write_bytes(before)
    PATH.write_text(json.dumps(history,ensure_ascii=False,indent=2),'utf-8')
    held=[{'markerId':c['markerId'],'field':c['field'],'reason':c['note']} for c in validate_history(history).values() if c['sourceId']==SOURCE and c['status']=='pending']
    report={'houseId':'HOUSE-A','sourceId':SOURCE,'objects':39,'currentClaims':156,'confirmedClaims':156-len(held),'newRevisions':len(added),'pendingClaims':held,'identityMerges':0,'salePolicyChanged':False,'reviewIssues':[
      {'markerIds':['REC-C05','REC-C05-D01','REC-C05-D02','REC-C05-D03','REC-C05-D04'],'issue':'抽屜內高合計73cm，相對櫃體外高78cm僅餘5cm；板厚、滑軌與間隙需核對。保留使用者尺寸，但不保證整組相容。'},
      {'markerIds':['REC-C04-D01'],'issue':'54×50×12cm幾何包絡為32.4L，提供容量約30L；兩者分開保存，不強制相等。'},
      {'markerIds':['REC-FR01'],'issue':'冷藏190L＋冷凍75L=265L，位於總容量260–280L範圍；不當成精確280L。'},
      {'markerIds':['REC-B08','A-S02-L01'],'issue':'疑似同組吊燈，不代表同一個燈具實體；保留各自ID，不合併。'},
      {'markerIds':['REC-E02'],'issue':'耐熱性能不代表煮後可觸碰；餘熱與擦拭條件仍須原廠手冊確認。'},
      {'markerIds':['REC-B05','REC-O06'],'issue':'出口燈或品牌立牌不能單獨證明法規合規或正式授權。'}]}
    (ROOT/'data/intake/reception-import-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf-8')
    print(json.dumps({'objects':39,'newRevisions':len(added),'pending':len(held),'identityMerges':0}))
if __name__=='__main__':main()
