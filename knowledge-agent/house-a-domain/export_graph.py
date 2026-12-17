from pathlib import Path
import json,os
from rdflib import Graph,Namespace,Literal,RDF,RDFS,OWL,XSD,BNode
from domain import load,load_all,decisions,resolve,ROOT

D=Namespace('https://example.org/taya/domain/')
class HouseNamespace(Namespace):
 def __getitem__(self,key):
  key=str(key)
  if key=='HOUSE-B' or key.startswith(('B-','OBS-B-','SRC-B-','GAP-B-','IDR-B-','KP-B-','POL-B-','CQ-B-')):
   return Namespace('https://example.org/taya/house-b/')[key]
  return super().__getitem__(key)
A=HouseNamespace('https://example.org/taya/house-a/')
SCOPE=os.environ.get('KG_SCOPE','HOUSE-A')
OUTPUT='house-all' if SCOPE=='all' else 'house-b' if SCOPE=='HOUSE-B' else 'house-a' 
SH=Namespace('http://www.w3.org/ns/shacl#')
g=Graph();g.bind('dom',D);g.bind('a',A);g.bind('owl',OWL);g.bind('rdfs',RDFS)
g.add((D.ontology,RDF.type,OWL.Ontology))
g.add((D.ontology,RDFS.comment,Literal('獨立領域設計；本版不匯入或對應上層本體。物件標記數非確認獨立實體數。',lang='zh-Hant')))
class_defs={
 'House':'房屋或展示場域','SpaceRecord':'拍攝區域紀錄，邊界與獨立房間性待確認','CapturePoint':'拍攝點','Scene':'全景導覽場景',
 'ObjectMarker':'對實體或部件的穩定指認標記；跨場景身分可能尚未確認','Observation':'特定場景的觀察紀錄',
 'Media':'疊加媒體，與實體標記分開','IdentityReview':'身分核對紀錄','InventoryGap':'未完成盤點事項',
 'ProductModel':'共用產品型號，與各房屋實體分開','Quote':'有日期與來源的個別報價','Source':'資訊來源紀錄'}
data=load_all() if SCOPE=='all' else load(SCOPE);actions=decisions(None if SCOPE=='all' else SCOPE);canonical=resolve(data,actions)
for kind in sorted({o['kind']for o in data['objects']}):class_defs[kind]=kind+' 類型的實體辨識標記'
for name,definition in class_defs.items():
 g.add((D[name],RDF.type,OWL.Class));g.add((D[name],RDFS.label,Literal(definition,lang='zh-Hant')))
 # Physical classes and separate marker subclasses are defined by the semantic layer.
g.add((D.Media,OWL.disjointWith,D.ObjectMarker));g.add((D.Scene,OWL.disjointWith,D.SpaceRecord))
properties={
 'inHouse':(None,D.House),'capturesSpace':(D.CapturePoint,D.SpaceRecord),'hasCapturePoint':(None,D.CapturePoint),
 'observedObject':(D.Observation,D.ObjectMarker),'observedInScene':(D.Observation,D.Scene),
 'actualSpace':(D.ObjectMarker,D.SpaceRecord),'suggestedSpace':(D.ObjectMarker,D.SpaceRecord),
 'partOf':(D.ObjectMarker,D.ObjectMarker),'placedOn':(D.ObjectMarker,D.ObjectMarker),
 'hasInstructionVideo':(D.ObjectMarker,D.Media),'aboutObject':(D.Media,D.ObjectMarker),
 'displayedIn':(D.Media,D.Scene),'source':(None,D.Source),'canonicalMarker':(D.ObjectMarker,D.ObjectMarker),
 'leftMarker':(D.IdentityReview,D.ObjectMarker),'rightMarker':(D.IdentityReview,D.ObjectMarker),
 'hasProductModel':(D.ObjectMarker,D.ProductModel),'quotedObject':(D.Quote,D.ObjectMarker)}
for p,(dom,ran)in properties.items():
 g.add((D[p],RDF.type,OWL.ObjectProperty))
 if dom:g.add((D[p],RDFS.domain,dom))
 g.add((D[p],RDFS.range,ran))
for p in ['identifier','label','alias','anchor','status','note','url','sphericalCoordinates','evidence','decision','amount','currency','quotedOn',
          'address','streetAddress','district','city','postalCode','countryCode','latitude','longitude']:
 g.add((D[p],RDF.type,OWL.DatatypeProperty))
for p,label in [('address','Showroom full address'),('streetAddress','Showroom street address'),
                ('district','Showroom district'),('city','Showroom city'),('postalCode','Showroom postal code'),
                ('countryCode','Showroom ISO country code'),('latitude','Showroom WGS84 latitude'),
                ('longitude','Showroom WGS84 longitude')]:
 g.add((D[p],RDFS.label,Literal(label,lang='en')))
g.serialize(ROOT/'domain.ttl',format='turtle')
schema=g;h=Graph();h.bind('dom',D);h.bind('a',A)
def node(id,kind,label=None):
 u=A[id];h.add((u,RDF.type,D[kind]));h.add((u,D.identifier,Literal(id)))
 if label:h.add((u,RDFS.label,Literal(label,lang='zh-Hant')))
 return u
def fields(u,n,keys):
 for k in keys:
  if n.get(k)is not None:h.add((u,D[k],Literal(n[k])))
for x in data['houses']:
 u=node(x['id'],'TourCollection',x['label']);fields(u,{'url':x['tourUrl']},['url'])
 if x.get('address') and isinstance(x['address'],dict):fields(u,{'address':x['address'].get('full'),'streetAddress':x['address'].get('street'),
   'district':x['address'].get('district'),'city':x['address'].get('city'),'postalCode':x['address'].get('postalCode'),
   'countryCode':x['address'].get('countryCode')},['address','streetAddress','district','city','postalCode','countryCode'])
 for key,prop,datatype in [('latitude','latitude',XSD.decimal),('longitude','longitude',XSD.decimal)]:
  if x.get(key)is not None:h.add((u,D[prop],Literal(str(x[key]),datatype=datatype)))
for x in data['sources']:u=node(x['id'],'Source');fields(u,x,['note','url'])
for x in data['spaces']:
 u=node(x['id'],'SpaceRecord',x['label']);h.add((u,D.inHouse,A[x['houseId']]))
 h.add((u,D.hasCapturePoint,A[x['capturePointId']]));fields(u,{'status':x['boundaryStatus'],'note':x['note']},['status','note'])
for x in data['scenes']:
 u=node(x['id'],'Scene',x['label']);h.add((u,D.inHouse,A[x['houseId']]))
 h.add((u,D.hasCapturePoint,A[x['capturePointId']]));fields(u,x,['url','note'])
for x in data['capturePoints']:
 u=node(x['id'],'CapturePoint');h.add((u,D.inHouse,A[x['houseId']]))
 h.add((u,D.capturesSpace,A[x['spaceId']]))
for o in data['objects']:
 u=node(o['id'],o['kind']+'Marker',o['label']);h.add((u,D.inHouse,A[o['houseId']]))
 h.add((u,D.canonicalMarker,A[canonical[o['id']]]));fields(u,o,['anchor','status','note'])
 for alias in o['aliases']:h.add((u,D.alias,Literal(alias,lang='zh-Hant')))
 for p,k in [('actualSpace','actualSpaceId'),('suggestedSpace','suggestedSpaceId'),('partOf','partOf'),('placedOn','placedOn')]:
  if o.get(k):h.add((u,D[p],A[o[k]]))
 for s in o['sourceIds']:h.add((u,D.source,A[s]))
 for m in o['instructionMediaIds']:h.add((u,D.hasInstructionVideo,A[m]))
for x in data['observations']:
 u=node(x['id'],'Observation');h.add((u,D.observedObject,A[x['objectId']]))
 h.add((u,D.observedInScene,A[x['sceneId']]));h.add((u,D.source,A[x['sourceId']]))
 h.add((u,D.inHouse,A[x['houseId']]));fields(u,x,['anchor','note'])
for x in data['media']:
 u=node(x['id'],'Media',x['label']);h.add((u,D.inHouse,A[x['houseId']]))
 h.add((u,D.displayedIn,A[x['sceneId']]));h.add((u,D.source,A[x['sourceId']]))
 if x.get('aboutObjectId'):h.add((u,D.aboutObject,A[x['aboutObjectId']]))
 fields(u,{'status':x['bindingStatus'],**x},['status','note','anchor','url'])
for x in data['identityReviews']:
 u=node(x['id'],'IdentityReview');h.add((u,D.leftMarker,A[x['leftId']]));h.add((u,D.rightMarker,A[x['rightId']]))
 action=next((a for a in actions if a['id']==x['id']),None)
 fields(u,{'status':'reviewed'if action else'pending','note':x['reason'],**(action or{})},['status','note','decision','evidence'])
for x in data['gaps']:
 u=node(x['id'],'InventoryGap',x['title']);h.add((u,D.inHouse,A[x['houseId']]))
 fields(u,{'status':x['status'],'note':x['reason']},['status','note'])
from enrichment import export_scenario
export_scenario(schema,h,data,D,A)
from navigation import export_navigation
export_navigation(schema,h,data,D,A)
from ontology_semantics import export_semantics
export_semantics(schema,h,data,D,A,canonical)
schema.serialize(ROOT/'domain.ttl',format='turtle')
h.serialize(ROOT/(OUTPUT+'.ttl'),format='turtle');h.serialize(ROOT/(OUTPUT+'.jsonld'),format='json-ld')
sh=Graph();sh.bind('sh',SH);sh.bind('dom',D)
def shape(name,target,path,min=None,max=None,klass=None):
 s=D[name];sh.add((s,RDF.type,SH.NodeShape));sh.add((s,SH.targetClass,D[target]))
 p=BNode();sh.add((s,SH.property,p));sh.add((p,SH.path,D[path]))
 if min is not None:sh.add((p,SH.minCount,Literal(min)))
 if max is not None:sh.add((p,SH.maxCount,Literal(max)))
 if klass:sh.add((p,SH['class'],D[klass]))
shape('MarkerHouse','ObjectMarker','inHouse',1,1,'House')
shape('ScenePoint','Scene','hasCapturePoint',1,1,'CapturePoint')
shape('SpacePoint','SpaceRecord','hasCapturePoint',1,1,'CapturePoint')
shape('PointSpace','CapturePoint','capturesSpace',1,1,'SpaceRecord')
shape('ObservationObject','Observation','observedObject',1,1,'ObjectMarker')
shape('ObservationScene','Observation','observedInScene',1,1,'Scene')
shape('MediaSeparate','Media','observedObject',max=0)
b=BNode();sh.add((D.MediaSeparate,SH['not'],b));sh.add((b,SH['class'],D.ObjectMarker))
shape('ProfileAssertions','KnowledgeProfile','hasAssertion',1,None,'KnowledgeAssertion')
shape('AssertionSource','KnowledgeAssertion','assertionSource',1,1,'Source')
shape('AssertionStatus','KnowledgeAssertion','knowledgeStatus',1,1)
shape('AssertionValue','KnowledgeAssertion','valueJson',1,1)
sh.serialize(ROOT/'shapes.ttl',format='turtle')
qdir=ROOT/'queries';qdir.mkdir(exist_ok=True)
queries={
 '01-scenes.rq':'SELECT ?scene ?label WHERE { ?scene a dom:Scene ; rdfs:label ?label . } ORDER BY ?scene',
 '02-scene-markers.rq':'SELECT ?object ?label WHERE { ?obs dom:observedInScene a:A-SC02 ; dom:observedObject ?object . ?object rdfs:label ?label . } ORDER BY ?object',
 '03-pending-identity.rq':'SELECT ?review ?left ?right WHERE { ?review a dom:IdentityReview ; dom:status "pending" ; dom:leftMarker ?left ; dom:rightMarker ?right . }',
 '04-videos.rq':'SELECT ?object ?media WHERE { ?object dom:hasInstructionVideo ?media . }',
 '05-confirmed-location.rq':'SELECT ?object ?space WHERE { ?object dom:actualSpace ?space . }',
 '06-open-gaps.rq':'SELECT ?gap ?label WHERE { ?gap a dom:InventoryGap ; rdfs:label ?label . }',
 '07-candidates.rq':'SELECT ?object ?label WHERE { ?obs dom:observedInScene a:A-SC01 ; dom:observedObject ?object . ?object dom:alias "置物櫃"@zh-Hant ; rdfs:label ?label . }',
 '08-media-not-physical.rq':'ASK { ?media a dom:Media , dom:ObjectMarker . }'}
for name,q in queries.items():(qdir/name).write_text(f'PREFIX dom: <{D}>\nPREFIX a: <{A}>\nPREFIX rdfs: <{RDFS}>\n'+q,encoding='utf-8')
print(json.dumps({'domain_triples':len(schema),'data_triples':len(h),'identity_decisions':len(actions),'upper_imports':0}))
