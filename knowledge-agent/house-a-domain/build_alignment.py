"""Local, reproducible joint module. Does not load the legacy reception bridge."""
from pathlib import Path
import json,hashlib
from rdflib import Graph,Namespace
from domain import ROOT,load_all
from ontology_semantics import alignment
from semantic_shapes import build
from middle_ontology import build as build_middle,projection_through_middle

class ResourceNamespace(Namespace):
    def __getitem__(self,key):
        key=str(key)
        if key=='HOUSE-B' or key.startswith(('B-','OBS-B-','SRC-B-','GAP-B-','IDR-B-','KP-B-','POL-B-','CQ-B-')):return Namespace('https://example.org/taya/house-b/')[key]
        return super().__getitem__(key)

out=ROOT/'alignment';out.mkdir(exist_ok=True)
schema=Graph().parse(ROOT/'domain.ttl');data=Graph().parse(ROOT/'house-all.ttl')
bridge,projection=alignment(schema,data,load_all(),ResourceNamespace('https://example.org/taya/house-a/'))
middle,bridge=build_middle()
projection=projection_through_middle(projection)
middle_dir=ROOT/'middle';middle_dir.mkdir(exist_ok=True)
middle.serialize(middle_dir/'middle.ttl',format='turtle')
bridge.serialize(middle_dir/'domain-to-middle.ttl',format='turtle')
bridge=middle+bridge
bridge.serialize(out/'domain-to-foundation.ttl',format='turtle');projection.serialize(out/'alignment-projection.ttl',format='turtle')
upper=Graph();manifest={};modules=['01-core.ttl','02-building-equipment.ttl','03-terminology.ttl','04-legal.ttl','05-alignments.ttl']
if all((ROOT.parent/name).exists() for name in modules):
    for name in modules:
        path=ROOT.parent/name;upper.parse(path);manifest[name]=hashlib.sha256(path.read_bytes()).hexdigest()
    upper.serialize(out/'upper-modules-snapshot.ttl',format='turtle')
    Graph().parse(ROOT.parent/'07-shapes.ttl').serialize(out/'upper-shapes-snapshot.ttl',format='turtle')
    (out/'upper-source-hashes.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
else:upper.parse(out/'upper-modules-snapshot.ttl')
build().serialize(out/'semantic-shapes.ttl',format='turtle')
build(include_sparql=True).serialize(out/'semantic-shapes-with-sparql.ttl',format='turtle')
catalog_meta=ROOT/'data/open-data/energy-source.json'
if catalog_meta.exists():
    from rdflib import RDF,RDFS,Literal
    schema.parse(ROOT/'data/open-data/schema.ttl')
    info=json.loads(catalog_meta.read_text('utf-8'));D=Namespace('https://example.org/taya/domain/')
    dataset=Namespace('https://example.org/taya/open-data/')[info['snapshotId']]
    projection.add((dataset,RDF.type,D.OpenDataset));projection.add((dataset,RDFS.label,Literal(info['title'],lang='zh-Hant')))
    ns={'HOUSE-A':'https://example.org/taya/house-a/','HOUSE-B':'https://example.org/taya/house-b/'}
    for obj in load_all()['objects']:
        if obj['kind']=='Refrigerator':projection.add((Namespace(ns[obj['houseId']])[obj['id']],D.hasReferenceDataset,dataset))
(schema+upper+bridge).serialize(out/'joint-schema.ttl',format='turtle')
(data+projection).serialize(out/'joint-data.ttl',format='turtle')
print(json.dumps({'domainDataTriples':len(data),'alignmentProjectionTriples':len(projection),'jointSchemaTriples':len(schema+upper+bridge),'upperModules':len(modules),'externalOntologiesImported':False,'legacyReceptionBridgeIncluded':False}))
