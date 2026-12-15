"""Reusable middle ontology. No A/B individuals, prices, dimensions or scene IDs."""
from rdflib import Graph,Namespace,RDF,RDFS,OWL,Literal
MID=Namespace('https://example.org/taya/middle/')
DOM=Namespace('https://example.org/taya/domain/')
UP=Namespace('https://example.org/taya/ontology/')

# domain class -> reusable middle concept -> upper class
MAPPINGS=[
 ('InformationRecord','DescriptionRecord','InformationContent','描述紀錄'),
 ('PhysicalObject','SituatedPhysicalEntity','PhysicalObject','具場所脈絡的物理實體'),
 ('SpatialRegion','SpatialExtent','SpatialRegion','實際空間範圍'),
 ('Event','Activity','Event','活動或過程'),
 ('Scene','ViewingScene','Scene','觀看場景資訊'),
 ('KnowledgeAssertion','VersionedAssertion','Claim','可修訂知識主張'),
 ('Observation','ObservationRecord','EvidenceRecord','觀察證據紀錄'),
 ('VideoContent','VideoDescription','VideoContent','影片資訊內容'),
 ('ImageContent','ImageDescription','ImageContent','圖片資訊內容'),
 ('UsageInstruction','InstructionDocument','Document','使用與維護說明文件'),
 ('SoftwareAgent','SoftwareActor','Agent','軟體行動者'),
 ('Equipment','PhysicalEquipment','Equipment','實體設備'),
 ('Appliance','PhysicalAppliance','Appliance','實體家電'),
 ('Oven','PhysicalOven','Oven','實體烤箱'),
 ('Refrigerator','PhysicalRefrigerator','Refrigerator','實體冰箱'),
 ('Furniture','PhysicalFurniture','Furniture','實體家具'),
 ('CabinetUnit','PhysicalCabinet','CabinetUnit','實體櫃體'),
 ('Drawer','PhysicalDrawer','Drawer','實體抽屜'),
 ('Fixture','PhysicalFixture','Fixture','實體固定配備'),
 ('Light','PhysicalLight','Light','實體照明設備'),
 ('Panel','PhysicalPanel','Panel','實體面板'),
 ('Surface','PhysicalSurface','PhysicalSurface','實體表面構件'),
 ('Sign','PhysicalSign','Sign','實體標示物'),
 ('DisplayObject','PhysicalDisplayItem','DisplayObject','實體展示物'),
 ('InstallationEvent','InstallationActivity','Installation','安裝活動'),
 ('MaintenanceEvent','MaintenanceActivity','Maintenance','維護活動')]
REUSABLE=[
 ('ObjectMarker','ReferentialMarker','DescriptionRecord','物件指認紀錄'),
 ('PhysicalObjectHypothesis','ReferentHypothesis','DescriptionRecord','物件指認假設'),
 ('SpaceRecord','AreaDescription','DescriptionRecord','區域描述紀錄'),
 ('SpatialRegionHypothesis','AreaHypothesis','DescriptionRecord','待確認區域假設'),
 ('CapturePointRecord','CapturePointDescription','DescriptionRecord','拍攝點描述紀錄'),
 ('TourCollection','TourDataset','DescriptionRecord','導覽資料集合'),
 ('ShowroomPlace','IdentifiedVenue','SpatialExtent','已辨識展示場所'),
 ('PhysicalSpace','ConfirmedArea','SpatialExtent','已確證空間區域'),
 ('CaptureLocation','CaptureLocation','SpatialExtent','實際拍攝位置'),
 ('Media','PresentationResource','DescriptionRecord','展示資訊資源或熱點'),
 ('DimensionSpecification','DimensionalSpecification','DescriptionRecord','尺寸規格描述'),
 ('StorageSpecification','CapacitySpecification','DescriptionRecord','容納空間規格描述'),
 ('ValuationSpecification','MonetaryEstimate','DescriptionRecord','金額估計描述'),
 ('QuantityValue','UnitBearingValue','DescriptionRecord','帶單位數值'),
 ('InstructionStep','OrderedInstructionStep','DescriptionRecord','有順序的說明步驟'),
 ('RoleAssignment','ContextualRoleAssignment','DescriptionRecord','情境用途指派'),
 ('PolicyApplication','ScopedPolicyApplication','DescriptionRecord','有範圍的政策套用'),
 ('KnowledgeProfile','ClaimCollection','DescriptionRecord','主張集合'),
 ('Source','EvidenceSourceDescription','DescriptionRecord','來源描述紀錄'),
 ('ProductModel','ProductTypeDescription','DescriptionRecord','產品型號描述'),
 ('ClaimRecordingEvent','RecordingActivity','Activity','知識記錄活動'),
 ('UsageEvent','UsageActivity','Activity','實際使用活動'),
 ('ObservationEvent','ObservationActivity','Activity','實際觀察活動')]

def build():
    middle=Graph();bridge=Graph()
    for g in [middle,bridge]:g.bind('mid',MID);g.bind('dom',DOM);g.bind('taya',UP)
    middle.add((MID.ontology,RDF.type,OWL.Ontology));middle.add((MID.ontology,OWL.versionInfo,Literal('1.0.0')))
    middle.add((MID.ontology,RDFS.comment,Literal('可重用的展示導覽與有來源知識描述概念；不含 A/B 個體或生成示例。',lang='zh-Hant')))
    bridge.add((DOM['domain-to-middle'],RDF.type,OWL.Ontology));bridge.add((DOM['domain-to-middle'],OWL.versionInfo,Literal('3.0')))
    for local,reusable,upper,label in MAPPINGS:
        middle.add((MID[reusable],RDF.type,OWL.Class));middle.add((MID[reusable],RDFS.label,Literal(label,lang='zh-Hant')))
        middle.add((MID[reusable],RDFS.subClassOf,UP[upper]));bridge.add((DOM[local],RDFS.subClassOf,MID[reusable]))
    for local,reusable,parent,label in REUSABLE:
        middle.add((MID[reusable],RDF.type,OWL.Class));middle.add((MID[reusable],RDFS.label,Literal(label,lang='zh-Hant')))
        middle.add((MID[reusable],RDFS.subClassOf,MID[parent]));bridge.add((DOM[local],RDFS.subClassOf,MID[reusable]))
    for cls in ['ViewingScene','VersionedAssertion','ObservationRecord','InstructionDocument','VideoDescription','ImageDescription']:
        middle.add((MID[cls],RDFS.subClassOf,MID.DescriptionRecord))
    middle.add((MID.MediaDescription,RDF.type,OWL.Class));middle.add((MID.MediaDescription,RDFS.subClassOf,MID.PresentationResource))
    middle.add((MID.MediaDescription,RDFS.subClassOf,UP.MediaContent))
    for cls in ['VideoDescription','ImageDescription']:middle.add((MID[cls],RDFS.subClassOf,MID.MediaDescription))
    middle.add((MID.ProvenanceRecord,RDF.type,OWL.Class));middle.add((MID.ProvenanceRecord,RDFS.subClassOf,UP.EvidenceRecord));middle.add((MID.ProvenanceRecord,RDFS.subClassOf,MID.DescriptionRecord))
    physical=['PhysicalEquipment','PhysicalAppliance','PhysicalOven','PhysicalRefrigerator','PhysicalFurniture','PhysicalCabinet','PhysicalDrawer','PhysicalFixture','PhysicalLight','PhysicalPanel','PhysicalSurface','PhysicalSign','PhysicalDisplayItem']
    for cls in physical:middle.add((MID[cls],RDFS.subClassOf,MID.SituatedPhysicalEntity))
    for child,parent in [('PhysicalAppliance','PhysicalEquipment'),('PhysicalOven','PhysicalAppliance'),('PhysicalRefrigerator','PhysicalAppliance'),('PhysicalLight','PhysicalEquipment'),('PhysicalCabinet','PhysicalFurniture')]:middle.add((MID[child],RDFS.subClassOf,MID[parent]))
    for cls in ['InstallationActivity','MaintenanceActivity']:middle.add((MID[cls],RDFS.subClassOf,MID.Activity))
    properties=[
      ('denotesPhysicalObject','denotesSituatedEntity','ReferentialMarker','SituatedPhysicalEntity',None),
      ('proposesObject','hasHypothesizedReferent','ReferentialMarker','ReferentHypothesis',None),
      ('describesPhysicalSpace','describesConfirmedArea','AreaDescription','ConfirmedArea',None),
      ('proposesRegion','hasAreaHypothesis','AreaDescription','AreaHypothesis',None),
      ('belongsToTour','belongsToDataset',None,'TourDataset',None),
      ('depictsPlace','presentsVenue','TourDataset','IdentifiedVenue',None),
      ('physicalPartOf','directPhysicalPartOf','SituatedPhysicalEntity','SituatedPhysicalEntity','directPartOf'),
      ('hasPhysicalInstructionVideo','hasOperationVideo','SituatedPhysicalEntity','VideoDescription','hasInstructionVideo'),
      ('claimAboutMarker','claimAboutMarker','VersionedAssertion','ReferentialMarker',None),
      ('hasStructuredValue','hasStructuredDescription','VersionedAssertion','DescriptionRecord',None),
      ('hasStep','hasOrderedStep','InstructionDocument','OrderedInstructionStep',None),
      ('supersedes','supersedesAssertion','VersionedAssertion','VersionedAssertion',None),
      ('hasCurrentAssertion','hasCurrentAssertion','ClaimCollection','VersionedAssertion',None)]
    properties += [('visibleInScene','markerVisibleInScene','ReferentialMarker','ViewingScene',None),('observedObject','observedMarker','ObservationRecord','ReferentialMarker',None),('observedInScene','observedInScene','ObservationRecord','ViewingScene',None)]
    for local,name,domain,range_,upper in properties:
        middle.add((MID[name],RDF.type,OWL.ObjectProperty))
        if domain:middle.add((MID[name],RDFS.domain,MID[domain]))
        middle.add((MID[name],RDFS.range,MID[range_]));bridge.add((DOM[local],RDFS.subPropertyOf,MID[name]))
        if upper:middle.add((MID[name],RDFS.subPropertyOf,UP[upper]))
    for name,domain,range_,upper in [('claimAboutEntity','VersionedAssertion',UP.Entity,'claimAbout'),('supportedByProvenance','VersionedAssertion',MID.ProvenanceRecord,'supportedBy'),('describesEntity','DescriptionRecord',UP.Entity,'about'),('displayedInScene','MediaDescription',MID.ViewingScene,'displayedIn')]:
        middle.add((MID[name],RDF.type,OWL.ObjectProperty));middle.add((MID[name],RDFS.domain,MID[domain]));middle.add((MID[name],RDFS.range,range_));middle.add((MID[name],RDFS.subPropertyOf,UP[upper]))
    middle.add((MID.claimAboutMarker,RDFS.subPropertyOf,MID.claimAboutEntity))
    middle.add((MID.assertionText,RDF.type,OWL.DatatypeProperty));middle.add((MID.assertionText,RDFS.subPropertyOf,UP.assertionText))
    for local in ['numericValue','stepOrder','instructionText','recordedAt','effectiveFrom','revision','lifecycleState','knowledgeStatus']:
        middle.add((MID[local],RDF.type,OWL.DatatypeProperty));bridge.add((DOM[local],RDFS.subPropertyOf,MID[local]))
    middle.add((MID.UnitConcept,RDF.type,OWL.Class));middle.add((MID.UnitConcept,RDFS.subClassOf,MID.DescriptionRecord))
    middle.add((MID.unit,RDF.type,OWL.ObjectProperty));middle.add((MID.unit,RDFS.domain,MID.UnitBearingValue));middle.add((MID.unit,RDFS.range,MID.UnitConcept));bridge.add((DOM.unit,RDFS.subPropertyOf,MID.unit))
    return middle,bridge

def projection_through_middle(old):
    result=Graph();result.bind('mid',MID)
    replacements={UP.claimAbout:MID.claimAboutEntity,UP.assertionText:MID.assertionText,UP.supportedBy:MID.supportedByProvenance,UP.about:MID.describesEntity,UP.displayedIn:MID.displayedInScene}
    for s,p,o in old:
        if p==RDF.type and o==UP.EvidenceRecord:o=MID.ProvenanceRecord
        result.add((s,replacements.get(p,p),o))
    return result
