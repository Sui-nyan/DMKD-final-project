"""Versioned MOEA refrigerator registrations: catalog facts, never guessed assets."""
import argparse,csv,hashlib,io,json,re,urllib.request,urllib.parse
from datetime import datetime,timezone
from pathlib import Path
from rdflib import Graph,Namespace,RDF,RDFS,Literal,XSD
ROOT=Path(__file__).resolve().parent
DIR=ROOT/'data/open-data'
URL='https://ea03.moeaea.gov.tw/e0410/03/gen/opendata/'+urllib.parse.quote('經濟部能源署_電冰箱107年新分級基準能源效率分級標示登錄資訊.csv')
OD=Namespace('https://example.org/taya/open-data/')
D=Namespace('https://example.org/taya/domain/')

def import_catalog(refresh=False):
    DIR.mkdir(exist_ok=True)
    raw=DIR/'refrigerator-energy.csv';meta=DIR/'energy-source.json'
    if refresh or not raw.exists():
        with urllib.request.urlopen(URL,timeout=45) as response:
            content=response.read();headers=dict(response.headers)
        raw.write_bytes(content)
        record={'retrievedAt':datetime.now(timezone.utc).isoformat(),'httpLastModified':headers.get('Last-Modified'),'etag':headers.get('ETag')}
    else:record=json.loads(meta.read_text('utf-8')) if meta.exists() else {'retrievedAt':datetime.now(timezone.utc).isoformat(),'httpLastModified':None,'etag':None}
    digest=hashlib.sha256(raw.read_bytes()).hexdigest()
    record.update({'datasetId':'16452','title':'電冰箱107年新分級基準能源效率分級標示登錄資訊',
       'datasetPage':'https://data.gov.tw/dataset/16452','sourceUrl':URL,'provider':'經濟部能源署',
       'license':'政府資料開放授權條款－第1版','licenseUrl':'https://data.gov.tw/license',
       'metadataUpdatedAt':'2026-09-14T15:53:00+08:00','catalogPageUpdatedAt':'2026-12-13T00:00:00+08:00',
       'catalogPage':'https://ea03.moeaea.gov.tw/e0410/03/gen/opendata/list.aspx',
       'sha256':digest,'snapshotId':'MOEA-FRIDGE-'+digest[:16],
       'attribution':'經濟部能源署 電冰箱能源效率分級標示登錄資訊；依政府資料開放授權條款第1版釋出。',
       'matchingPolicy':'Exact normalized manufacturer + model; never infer actual installed model from appearance. Dates describe registration, not current unit condition.'})
    rows=[];rejected=[];seen=set();g=Graph();g.bind('od',OD);g.bind('d',D)
    dataset=OD[record['snapshotId']]
    g.add((dataset,RDF.type,D.OpenDataset));g.add((dataset,RDFS.label,Literal(record['title'],lang='zh-Hant')))
    for key in ['sourceUrl','datasetPage','provider','licenseUrl','sha256','retrievedAt','catalogPageUpdatedAt']:
        g.add((dataset,OD[key],Literal(record[key])))
    expected={'公司中文全名','型號','能源效率等級','有效內容積(公升)','能源因數值 EF (公升/(度/月))','核准日期'}
    reader=csv.DictReader(io.StringIO(raw.read_text('utf-8-sig')))
    if not expected.issubset(set(reader.fieldnames or [])):raise ValueError('Unexpected source columns')
    for line,row in enumerate(reader,2):
        try:
            manufacturer=row['公司中文全名'].strip();model=row['型號'].strip()
            grade=int(row['能源效率等級']);volume=float(row['有效內容積(公升)']);ef=float(row['能源因數值 EF (公升/(度/月))'])
            if not manufacturer or not model or grade not in range(1,6) or volume<=0 or ef<=0:raise ValueError('Invalid registration')
            item={'id':record['snapshotId']+'-row-'+str(line),'manufacturer':manufacturer,'model':model,
                  'energyGrade':grade,'effectiveVolumeLitres':volume,'energyFactorLitresPerKwhMonth':ef,
                  'approvedDate':row['核准日期'],'sourceLine':line,'sourceRow':row,'snapshotId':record['snapshotId']}
            key=(normalize(manufacturer),normalize(model),row['核准日期'])
            if key in seen:raise ValueError('Duplicate registration key')
            seen.add(key);rows.append(item);node=OD[item['id']]
            g.add((node,RDF.type,D.EnergyRegistration));g.add((node,D.fromDataset,dataset))
            for field in ['manufacturer','model','approvedDate']:g.add((node,OD[field],Literal(item[field])))
            for field in ['energyGrade','sourceLine']:g.add((node,OD[field],Literal(item[field],datatype=XSD.integer)))
            for field in ['effectiveVolumeLitres','energyFactorLitresPerKwhMonth']:g.add((node,OD[field],Literal(item[field],datatype=XSD.decimal)))
        except (ValueError,KeyError) as error:rejected.append({'sourceLine':line,'reason':str(error),'row':row})
    if not rows:raise ValueError('No valid open-data rows')
    record.update(rowCount=len(rows),rejectedCount=len(rejected))
    snapshots=DIR/'snapshots';snapshots.mkdir(exist_ok=True)
    if not (snapshots/(record['snapshotId']+'.csv')).exists():(snapshots/(record['snapshotId']+'.csv')).write_bytes(raw.read_bytes())
    if not (snapshots/(record['snapshotId']+'.json')).exists():(snapshots/(record['snapshotId']+'.json')).write_text(json.dumps(record,ensure_ascii=False,indent=2),'utf-8')
    meta.write_text(json.dumps(record,ensure_ascii=False,indent=2),'utf-8')
    (DIR/'energy-records.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),'utf-8')
    (DIR/'energy-import-report.json').write_text(json.dumps({'accepted':len(rows),'rejected':rejected},ensure_ascii=False,indent=2),'utf-8')
    g.serialize(DIR/'energy-catalog.ttl',format='turtle')
    return record

def normalize(value):return re.sub(r'\s+','',value).casefold()

def lookup(house,model=None,manufacturer=None,object_id=None):
    from kg_store import query_json,BASE,NamedNode
    from domain import load_all
    if house not in {'HOUSE-A','HOUSE-B'}:raise ValueError('Unknown house')
    data=load_all();obj=next((o for o in data['objects'] if o['id']==object_id and o['houseId']==house),None) if object_id else None
    if object_id and not obj:raise ValueError('Object does not belong to house')
    meta=json.loads((DIR/'energy-source.json').read_text('utf-8'))
    if not model:
        return {'status':'needs_product_model','houseId':house,'objectId':object_id,'source':meta,
                'message':'請提供冰箱銘牌的製造商與完整型號；目前尚未確認現場型號，不能把登錄型號當成這台冰箱。','matches':[]}
    if len(model)>120 or (manufacturer and len(manufacturer)>120):raise ValueError('Model/manufacturer too long')
    # Literal serialization, not string interpolation of unescaped user text.
    from rdflib import Literal as RLiteral
    value=RLiteral(normalize(model)).n3()
    query='''PREFIX od: <https://example.org/taya/open-data/>
    SELECT ?record ?model ?maker ?grade ?volume ?ef ?date ?line WHERE {
      ?record od:model ?model;od:manufacturer ?maker;od:energyGrade ?grade;
        od:effectiveVolumeLitres ?volume;od:energyFactorLitresPerKwhMonth ?ef;od:approvedDate ?date;od:sourceLine ?line .
      FILTER(LCASE(REPLACE(STR(?model),"\\\\s+","")) = '''+value+''') }'''
    graph=NamedNode(BASE+'graph/open-data');matches=[]
    for row in query_json(query,graph)['results']['bindings']:
        if manufacturer and normalize(row['maker']['value'])!=normalize(manufacturer):continue
        matches.append({'registrationIri':row['record']['value'],'manufacturer':row['maker']['value'],'model':row['model']['value'],
           'energyGrade':int(row['grade']['value']),'effectiveVolumeLitres':float(row['volume']['value']),
           'energyFactorLitresPerKwhMonth':float(row['ef']['value']),'approvedDate':row['date']['value'],'sourceLine':int(row['line']['value'])})
    return {'status':'catalog_match' if len(matches)==1 and manufacturer else 'clarify_manufacturer' if matches and not manufacturer else 'catalog_ambiguous' if len(matches)>1 else 'catalog_not_found',
            'houseId':house,'objectId':object_id,'matches':matches,'source':meta,'installedProductConfirmed':False,
            'matchBasis':'exact normalized model'+(' and manufacturer' if manufacturer else ''),
            'message':'以下是公開登錄紀錄，尚不代表展示屋實際安裝型號；無匹配也不代表沒有取得標示。'}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--refresh',action='store_true');a=p.parse_args()
    print(json.dumps(import_catalog(a.refresh),ensure_ascii=False,indent=2))
