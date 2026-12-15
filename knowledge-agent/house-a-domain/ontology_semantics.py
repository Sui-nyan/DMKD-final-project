"""Version-2 entity/record separation and structured, versioned claim projection."""
from pathlib import Path
import json,hashlib
from decimal import Decimal
from rdflib import Graph,Namespace,RDF,RDFS,OWL,XSD,Literal,BNode
from rdflib.collection import Collection
from claims import read as read_history,validate_history

ROOT=Path(__file__).resolve().parent
D=Namespace('https://example.org/taya/domain/')
UP=Namespace('https://example.org/taya/ontology/')
REGISTRY=ROOT/'data/entity-registry.json'
from entity_registry import PARENTS,RECORD_CLASSES,registry,validate_registry

def decimal_text(value):
    result=format(Decimal(str(value)),'f')
    return result if '.' in result else result+'.0'

def resource(A,home,local):
    prefix='B-' if home=='HOUSE-B' else 'A-'
    return A[prefix+local]

def schema_layer(schema,data):
    labels={'PhysicalObject':'物理物件','InformationRecord':'資訊紀錄','SpatialRegion':'實際空間區域','Event':'事件或過程','TourCollection':'導覽資料集合','Building':'實體建築','ShowroomPlace':'展示場所空間','PhysicalSpace':'確證空間區域','CaptureLocation':'實際拍攝位置','ObjectMarker':'物件指認標記','PhysicalObjectHypothesis':'待確認物件指認假設','SpaceRecord':'空間描述紀錄','SpatialRegionHypothesis':'待確認空間假設','KnowledgeAssertion':'有來源與版本的知識主張','UsageInstruction':'使用與維護說明文件','QuantityValue':'帶單位數值','Oven':'烤箱','Chair':'椅子','Table':'桌子','Sofa':'沙發','Furniture':'家具','CabinetUnit':'櫃體','CabinetFront':'櫃體門面或面板','Wardrobe':'衣櫃','StorageFurniture':'收納家具'}
    def cls(name,parent=None):
        schema.add((D[name],RDF.type,OWL.Class))
        if parent:schema.add((D[name],RDFS.subClassOf,D[parent]))
        if not list(schema.objects(D[name],RDFS.label)):schema.add((D[name],RDFS.label,Literal(labels.get(name,name))))
    cls('PhysicalObject');cls('InformationRecord');cls('SpatialRegion');cls('Event')
    for name in RECORD_CLASSES:cls(name,'InformationRecord')
    cls('CapturePointRecord','InformationRecord');cls('CapturePoint','CapturePointRecord')
    schema.set((D.CapturePoint,RDFS.label,Literal('拍攝點資料紀錄，不是實際空間點',lang='zh-Hant')))
    cls('House','TourCollection')
    schema.set((D.House,RDFS.label,Literal('導覽資料集合（相容舊 House 名稱，非建築個體）',lang='zh-Hant')))
    for name,parent in PARENTS.items():
        schema.remove((D[name],RDFS.subClassOf,D.ObjectMarker));cls(name,parent)
        schema.set((D[name],RDFS.label,Literal(labels.get(name,name)+'：物理物件類型',lang='zh-Hant')))
        marker=name+'Marker';cls(marker,'ObjectMarker')
        schema.set((D[marker],RDFS.label,Literal(labels.get(name,name)+'指認標記',lang='zh-Hant')))
        if parent in PARENTS:cls(marker,parent+'Marker')
    for name in ['ShowroomPlace','PhysicalSpace','CaptureLocation']:cls(name,'SpatialRegion')
    for name in ['UsageEvent','MaintenanceEvent','InstallationEvent','ObservationEvent','ClaimRecordingEvent']:cls(name,'Event')
    cls('SoftwareAgent')
    for old,parent in [('DimensionExample','DimensionSpecification'),('StorageExample','StorageSpecification'),('ValuationExample','ValuationSpecification')]:cls(old,parent)
    props={
     'denotesPhysicalObject':('ObjectMarker','PhysicalObject'),'proposesObject':('ObjectMarker','PhysicalObjectHypothesis'),
     'belongsToTour':(None,'TourCollection'),
     'describesPhysicalSpace':('SpaceRecord','PhysicalSpace'),'proposesRegion':('SpaceRecord','SpatialRegionHypothesis'),
     'depictsPlace':('TourCollection','ShowroomPlace'),'partOfBuilding':('ShowroomPlace','Building'),
     'physicalPartOf':('PhysicalObject','PhysicalObject'),'hasPhysicalInstructionVideo':('PhysicalObject','VideoContent'),
     'claimAboutMarker':('KnowledgeAssertion','ObjectMarker'),'hasStructuredValue':('KnowledgeAssertion','InformationRecord'),
     'derivedFromAssertion':('InformationRecord','KnowledgeAssertion'),'hasStep':('UsageInstruction','InstructionStep'),
     'hasWidth':(None,'QuantityValue'),'hasDepth':(None,'QuantityValue'),'hasHeight':(None,'QuantityValue'),
     'hasInnerWidth':(None,'QuantityValue'),'hasInnerDepth':(None,'QuantityValue'),'hasInnerHeight':(None,'QuantityValue'),
     'hasEnvelopeVolume':(None,'QuantityValue'),'hasPlanningVolume':(None,'QuantityValue'),
     'minimumEstimate':('ValuationSpecification','QuantityValue'),'maximumEstimate':('ValuationSpecification','QuantityValue'),
     'unit':('QuantityValue',None),'supersedes':('KnowledgeAssertion','KnowledgeAssertion'),
     'recordedBy':('KnowledgeAssertion','SoftwareAgent'),'recordedInEvent':('KnowledgeAssertion','ClaimRecordingEvent'),
     'hasCurrentAssertion':('KnowledgeProfile','KnowledgeAssertion'),'roleConcept':('RoleAssignment','UsageRoleConcept')}
    for name,(dom,ran) in props.items():
        schema.add((D[name],RDF.type,OWL.ObjectProperty))
        if dom:schema.add((D[name],RDFS.domain,D[dom]))
        if ran:schema.add((D[name],RDFS.range,D[ran]))
    for p in ['numericValue','stepOrder','instructionText','recordedAt','effectiveFrom','revision','lifecycleState','changeReason','confirmationEvidence','identityStatus','unitCode','hasKnownValue','hypothesizedKind']:
        schema.add((D[p],RDF.type,OWL.DatatypeProperty))
    for p in ['denotesPhysicalObject','describesPhysicalSpace']:schema.add((D[p],RDF.type,OWL.FunctionalProperty))
    schema.add((D.inHouse,RDFS.subPropertyOf,D.belongsToTour))
    cls('VideoContent','Media');cls('ImageContent','Media')
    # Existing marker properties stay documentary; they are deliberately NOT upper physical relations.
    schema.add((D.partOf,RDFS.comment,Literal('標記層的部件紀錄；不可直接對齊物理 partOf。',lang='zh-Hant')))
    schema.add((D.SpaceRecord,RDFS.comment,Literal('描述區域的資訊紀錄，不是空間區域本身。',lang='zh-Hant')))
    b=BNode();schema.add((b,RDF.type,OWL.AllDisjointClasses));head=BNode();schema.add((b,OWL.members,head));Collection(schema,head,[D.PhysicalObject,D.InformationRecord,D.SpatialRegion,D.Event])

def structured(g,assertion,claim,D,A):
    value=claim['value'];field=claim['field'];home=claim['houseId']
    if value is None:return
    v=resource(A,home,'VALUE-'+claim['id'])
    def node(kind):
        g.add((v,RDF.type,D[kind]));g.add((v,D.inHouse,A[home]));g.add((assertion,D.hasStructuredValue,v));g.add((v,D.derivedFromAssertion,assertion))
    def quantity(path,n,unit):
        if not isinstance(n,(int,float)) or isinstance(n,bool):return
        u=resource(A,home,'Q-'+claim['id']+'-'+path)
        g.add((v,D[path],u));g.add((u,RDF.type,D.QuantityValue));g.add((u,D.numericValue,Literal(decimal_text(n),datatype=XSD.decimal)));g.add((u,D.unit,D[unit]))
    if field in ['usage','maintenance','suitableContents','unsuitableContents']:
        node('UsageInstruction')
        for i,text in enumerate(value if isinstance(value,list) else [value],1):
            step=resource(A,home,'STEP-'+claim['id']+'-'+str(i));g.add((v,D.hasStep,step));g.add((step,RDF.type,D.InstructionStep))
            g.add((step,D.stepOrder,Literal(i,datatype=XSD.integer)));g.add((step,D.instructionText,Literal(text,datatype=XSD.string)))
    elif field=='dimensions' and isinstance(value,dict):
        node('DimensionSpecification')
        for key,path in [('widthCm','hasWidth'),('depthCm','hasDepth'),('heightCm','hasHeight')]:quantity(path,value.get(key),'Centimetre')
    elif field=='valuation' and isinstance(value,dict):
        node('ValuationSpecification');quantity('minimumEstimate',value.get('minTwd'),'NewTaiwanDollar');quantity('maximumEstimate',value.get('maxTwd'),'NewTaiwanDollar')
    elif field=='storage' and isinstance(value,dict):
        node('StorageSpecification')
        for key,path,unit in [('innerWidthCm','hasInnerWidth','Centimetre'),('innerDepthCm','hasInnerDepth','Centimetre'),('innerHeightCm','hasInnerHeight','Centimetre'),('envelopeLitres','hasEnvelopeVolume','Litre'),('planningUsableLitres','hasPlanningVolume','Litre')]:quantity(path,value.get(key),unit)
        if value.get('usableFactor') is not None:
            g.add((v,D.usableFactor,Literal(decimal_text(value['usableFactor']),datatype=XSD.decimal)))
    elif field=='sale' and isinstance(value,dict):
        node('PolicyApplication');g.add((v,D.valueJson,Literal(json.dumps(value,ensure_ascii=False),datatype=RDF.JSON)))
    elif field=='classification':
        node('RoleAssignment');g.add((v,D.roleConcept,D['role-'+value]));g.add((D['role-'+value],RDF.type,D.UsageRoleConcept))

def export_semantics(schema,g,data,D,A,canonical):
    r=registry();bindings=validate_registry(data,r,canonical);schema_layer(schema,data)
    homes={h['id'] for h in data['houses']};objects={o['id']:o for o in data['objects']}
    for unit,code in [('Centimetre','cm'),('Litre','L'),('NewTaiwanDollar','TWD')]:g.add((D[unit],D.unitCode,Literal(code)))
    for o in data['objects']:
        marker=A[o['id']];cid=canonical[o['id']]
        if cid in bindings:
            a=next(a for a in r['physicalAssets'] if a['id']==bindings[cid]);physical=resource(A,a['houseId'],a['id'])
            g.add((marker,D.denotesPhysicalObject,physical))
        else:
            hyp=resource(A,o['houseId'],'HYP-'+cid);g.add((hyp,RDF.type,D.PhysicalObjectHypothesis))
            g.add((hyp,D.inHouse,A[o['houseId']]));g.add((hyp,D.hypothesizedKind,Literal(o['kind'])));g.add((hyp,D.identityStatus,Literal('unconfirmed')))
            g.add((marker,D.proposesObject,hyp))
    for a in r['physicalAssets']:
        if a['houseId'] not in homes:continue
        physical=resource(A,a['houseId'],a['id']);g.add((physical,RDF.type,D[a['kind']]))
        g.add((physical,RDFS.label,Literal(a['label'],lang='zh-Hant')));g.add((physical,D.inHouse,A[a['houseId']]))
        registration=resource(A,a['houseId'],'REG-'+a['id']);g.add((registration,RDF.type,D.AssetRegistration))
        g.add((registration,D.confirmationEvidence,Literal(a['evidence'])));g.add((registration,D.recordedAt,Literal(a['registeredAt'],datatype=XSD.dateTime)))
        g.add((physical,D.registrationRecord,registration))
        for sid in a['sourceIds']:g.add((registration,D.source,A[sid]))
    for p in r['places']:
        if p['houseId'] not in homes:continue
        place=resource(A,p['houseId'],p['id']);g.add((place,RDF.type,D.ShowroomPlace));g.add((place,RDFS.label,Literal(p['label'],lang='zh-Hant')))
        g.add((place,D.status,Literal(p['boundaryStatus'])));g.add((place,D.source,A[p['sourceId']]))
        g.add((A[p['houseId']],D.depictsPlace,place))
    actual={rid:s for s in r['physicalSpaces'] if s['houseId'] in homes for rid in s['recordIds']}
    for s in data['spaces']:
        if s['id'] in actual:
            region=actual[s['id']];u=resource(A,s['houseId'],region['id']);g.add((u,RDF.type,D.PhysicalSpace));g.add((u,RDFS.label,Literal(region['label'],lang='zh-Hant')))
            g.add((A[s['id']],D.describesPhysicalSpace,u))
        else:
            hyp=resource(A,s['houseId'],'REGION-HYP-'+s['id']);g.add((hyp,RDF.type,D.SpatialRegionHypothesis));g.add((hyp,D.identityStatus,Literal('boundaryUnconfirmed')));g.add((A[s['id']],D.proposesRegion,hyp))
    for m in data['media']:
        if m['kind'] in ['Video','Image','Photo']:
            g.add((A[m['id']],RDF.type,D.VideoContent if m['kind']=='Video' else D.ImageContent))
    history=read_history();heads=validate_history(history);current_ids={c['id'] for c in heads.values()}
    for source in history.get('additionalSources',[]):
        g.add((A[source['id']],RDF.type,D.Source));g.add((A[source['id']],RDFS.comment,Literal(source['note'])))
    for c in history['assertions']:
        if c['houseId'] not in homes:continue
        if c['markerId'] not in objects:raise ValueError('Claim targets missing marker')
        assertion=A[c['id']];profile=A['KP-'+c['markerId']]
        g.add((assertion,RDF.type,D.KnowledgeAssertion));g.add((assertion,D.inHouse,A[c['houseId']]));g.add((profile,D.hasAssertion,assertion))
        g.add((assertion,D.claimAboutMarker,A[c['markerId']]));g.add((assertion,D.fieldName,Literal(c['field'])))
        g.add((assertion,D.valueJson,Literal(json.dumps(c['value'],ensure_ascii=False),datatype=RDF.JSON)))
        g.add((assertion,D.knowledgeStatus,Literal(c['status'])));g.add((assertion,D.assertionSource,A[c['sourceId']]))
        g.add((assertion,D.hasKnownValue,Literal(c['value'] is not None,datatype=XSD.boolean)))
        g.add((assertion,D.recordedAt,Literal(c['recordedAt'],datatype=XSD.dateTime)));g.add((assertion,D.revision,Literal(c['revision'],datatype=XSD.integer)))
        g.add((assertion,D.lifecycleState,Literal('active' if c['id'] in current_ids else 'superseded')))
        g.add((assertion,D.changeReason,Literal(c['changeReason'])));g.add((assertion,D.recordedBy,D.DataMigrationAgent))
        event=D['recording-'+hashlib.sha256(c['recordedAt'].encode()).hexdigest()[:16]];g.add((event,RDF.type,D.ClaimRecordingEvent));g.add((event,D.recordedAt,Literal(c['recordedAt'],datatype=XSD.dateTime)))
        g.add((assertion,D.recordedInEvent,event))
        if c['id'] in current_ids:g.add((profile,D.hasCurrentAssertion,assertion))
        if c.get('effectiveFrom'):g.add((assertion,D.effectiveFrom,Literal(c['effectiveFrom'],datatype=XSD.dateTime)))
        if c.get('effectiveUntil'):g.add((assertion,D.effectiveUntil,Literal(c['effectiveUntil'],datatype=XSD.dateTime)))
        if c.get('evidence'):g.add((assertion,D.confirmationEvidence,Literal(c['evidence'])))
        if c.get('supersedes'):g.add((assertion,D.supersedes,A[c['supersedes']]))
        structured(g,assertion,c,D,A)
    g.add((D.DataMigrationAgent,RDF.type,D.SoftwareAgent));g.add((D.DataMigrationAgent,RDFS.label,Literal('專案資料遷移與修訂程式',lang='zh-Hant')))

def alignment(schema,g,data,A):
    """Separate bridge ontology and explicit projection; never mutate upper modules."""
    bridge=Graph();bridge.bind('dom',D);bridge.bind('taya',UP)
    bridge.add((D['alignment-v2'],RDF.type,OWL.Ontology));bridge.add((D['alignment-v2'],OWL.versionInfo,Literal('2.0')))
    for child,parent in [('InformationRecord','InformationContent'),('PhysicalObject','PhysicalObject'),('SpatialRegion','SpatialRegion'),('Event','Event'),('Scene','Scene'),('KnowledgeAssertion','Claim'),('Observation','EvidenceRecord'),('VideoContent','VideoContent'),('ImageContent','ImageContent'),('UsageInstruction','Document'),('SoftwareAgent','Agent')]:
        bridge.add((D[child],RDFS.subClassOf,UP[parent]))
    for child,parent in [('Equipment','Equipment'),('Appliance','Appliance'),('Oven','Oven'),('Refrigerator','Refrigerator'),('Furniture','Furniture'),('CabinetUnit','CabinetUnit'),('Drawer','Drawer'),('Fixture','Fixture'),('Light','Light'),('Panel','Panel'),('Surface','PhysicalSurface'),('Sign','Sign'),('DisplayObject','DisplayObject'),('InstallationEvent','Installation'),('MaintenanceEvent','Maintenance')]:
        bridge.add((D[child],RDFS.subClassOf,UP[parent]))
    for child,parent in [('physicalPartOf','directPartOf'),('hasPhysicalInstructionVideo','hasInstructionVideo')]:bridge.add((D[child],RDFS.subPropertyOf,UP[parent]))
    projection=Graph();projection.bind('dom',D);projection.bind('taya',UP)
    for assertion in g.subjects(RDF.type,D.KnowledgeAssertion):
        marker=g.value(assertion,D.claimAboutMarker);source=g.value(assertion,D.assertionSource);text=g.value(assertion,D.valueJson)
        projection.add((assertion,UP.claimAbout,marker));projection.add((assertion,UP.assertionText,Literal(str(text),datatype=XSD.string)))
        evidence=Namespace('https://example.org/taya/provenance/')['source-record-'+hashlib.sha256(str(source).encode()).hexdigest()[:20]]
        projection.add((evidence,RDF.type,UP.EvidenceRecord));projection.add((evidence,RDFS.label,Literal('來源／生成過程紀錄；不等於現場事實已驗證',lang='zh-Hant')))
        projection.add((evidence,UP.about,source));projection.add((assertion,UP.supportedBy,evidence))
    for m in data['media']:
        medium=A[m['id']]
        if (medium,RDF.type,D.VideoContent) in g or (medium,RDF.type,D.ImageContent) in g:
            projection.add((medium,UP.displayedIn,A[m['sceneId']]))
            if m.get('aboutObjectId'):
                marker=A[m['aboutObjectId']];physical=g.value(marker,D.denotesPhysicalObject)
                projection.add((medium,UP.about,physical or marker))
                if physical and (medium,RDF.type,D.VideoContent) in g and m['bindingStatus']=='userConfirmed':
                    projection.add((physical,D.hasPhysicalInstructionVideo,medium))
    return bridge,projection

