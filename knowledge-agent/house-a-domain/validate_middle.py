import json
from rdflib import Graph,Namespace,RDF,RDFS,OWL
from domain import ROOT
from middle_ontology import MID,DOM,UP

middle=Graph().parse(ROOT/'middle/middle.ttl');bridge=Graph().parse(ROOT/'middle/domain-to-middle.ttl')
schema=Graph().parse(ROOT/'alignment/joint-schema.ttl');g=Graph().parse(ROOT/'alignment/joint-inferred.ttl')
A=Namespace('https://example.org/taya/house-a/');B=Namespace('https://example.org/taya/house-b/')
checks={}
def check(name,value):
    assert value,name
    checks[name]=True
check('middle_has_no_domain_dependency',not any(str(t).startswith(str(DOM)) for triple in middle for t in triple))
check('middle_contains_no_house_individuals',not any('/house-a/' in str(t) or '/house-b/' in str(t) for triple in middle for t in triple))
check('domain_bridge_points_to_middle',all(str(o).startswith(str(MID)) for s,p,o in bridge if p in [RDFS.subClassOf,RDFS.subPropertyOf]))
check('no_active_direct_domain_upper_class_link',not any(str(s).startswith(str(DOM)) and str(o).startswith(str(UP)) for s,p,o in schema if p in [RDFS.subClassOf,RDFS.subPropertyOf]))
check('three_level_oven_chain',(DOM.Oven,RDFS.subClassOf,MID.PhysicalOven) in bridge and (MID.PhysicalOven,RDFS.subClassOf,UP.Oven) in middle)
asset=A['A-ASSET-A-OVEN-01']
check('actual_asset_reaches_middle_and_upper',all((asset,RDF.type,c) in g for c in [MID.PhysicalOven,MID.SituatedPhysicalEntity,UP.Oven,UP.PhysicalObject]))
check('marker_reaches_middle_record_not_physical',(A['REC-E01'],RDF.type,MID.ReferentialMarker) in g and (A['REC-E01'],RDF.type,UP.PhysicalObject) not in g)
check('b_hypothesis_remains_information',(B['B-HYP-B-S03-E05'],RDF.type,MID.ReferentHypothesis) in g and (B['B-S03-E05'],RDF.type,UP.PhysicalObject) not in g)
check('area_record_and_real_extent_separate',(B['B-SP04'],RDF.type,MID.AreaDescription) in g and (B['B-SP04'],RDF.type,UP.SpatialRegion) not in g)
check('tour_reaches_middle_dataset',(A['HOUSE-A'],RDF.type,MID.TourDataset) in g)
check('sources_and_claims_reach_middle',(A['KP-REC-F01-dimensions'],RDF.type,MID.VersionedAssertion) in g)
check('middle_property_can_query_marker_visibility',(A['REC-E01'],MID.markerVisibleInScene,A['A-SC01']) in g)
check('middle_visibility_not_physical_visibility',(A['REC-E01'],UP.visibleIn,A['A-SC01']) not in g)
check('middle_scoped_tours_preserved',(A['REC-E01'],MID.belongsToDataset,A['HOUSE-A']) in g and (B['B-S03-E05'],MID.belongsToDataset,B['HOUSE-B']) in g)
check('middle_claim_support_reaches_upper',bool(list(g.triples((A['KP-REC-F01-dimensions'],UP.supportedBy,None)))))
q='''PREFIX mid: <https://example.org/taya/middle/> PREFIX a: <https://example.org/taya/house-a/>
SELECT ?marker ?scene WHERE { ?marker mid:belongsToDataset a:HOUSE-A ; mid:markerVisibleInScene ?scene . ?scene mid:belongsToDataset a:HOUSE-A . }'''
check('same_house_retrieval_via_middle',len(list(g.query(q)))==170)
report={'passed':True,'checks':checks,'middleClasses':len(set(middle.subjects(RDF.type,OWL.Class))),'middleProperties':len(set(middle.subjects(RDF.type,OWL.ObjectProperty)))+len(set(middle.subjects(RDF.type,OWL.DatatypeProperty))),
 'domainClassMappings':len(list(bridge.triples((None,RDFS.subClassOf,None)))),'domainPropertyMappings':len(list(bridge.triples((None,RDFS.subPropertyOf,None)))),'middleNamespace':str(MID),
 'scope':'Reusable schema only. No new physical identities, room boundaries, measurements, sale facts or LLM integration.'}
(ROOT/'middle/validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k!='checks'}|{'checks':len(checks)}))
