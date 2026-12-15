from rdflib import Graph,Namespace,RDF,XSD,Literal,BNode
from rdflib.collection import Collection
D=Namespace('https://example.org/taya/domain/');UP=Namespace('https://example.org/taya/ontology/');SH=Namespace('http://www.w3.org/ns/shacl#')

def build(include_sparql=False):
    g=Graph();g.bind('sh',SH);g.bind('dom',D)
    def shape(name,target):
        s=D[name];g.add((s,RDF.type,SH.NodeShape));g.add((s,SH.targetClass,target));return s
    def prop(s,path,min=None,max=None,klass=None,datatype=None,values=None):
        p=BNode();g.add((s,SH.property,p));g.add((p,SH.path,path))
        for pred,val in [(SH.minCount,min),(SH.maxCount,max)]:
            if val is not None:g.add((p,pred,Literal(val)))
        if klass:g.add((p,SH['class'],klass))
        if datatype:g.add((p,SH.datatype,datatype))
        if values is not None:
            head=BNode();g.add((p,SH['in'],head));Collection(g,head,values)
        return p
    def not_class(s,c):
        b=BNode();g.add((s,SH['not'],b));g.add((b,SH['class'],c))
    def xone_links(s,p1,c1,p2,c2):
        branches=[]
        for a,b,c in [(p1,p2,c1),(p2,p1,c2)]:
            branch=BNode();prop(branch,a,1,1,klass=c);prop(branch,b,max=0);branches.append(branch)
        head=BNode();g.add((s,SH.xone,head));Collection(g,head,branches)
    def query(s,text,message):
        if not include_sparql:return
        c=BNode();g.add((s,SH.sparql,c));g.add((c,SH.message,Literal(message)));g.add((c,SH.select,Literal('PREFIX dom: <'+str(D)+'>\n'+text)))
    marker=shape('MarkerSemanticShape',D.ObjectMarker);not_class(marker,D.PhysicalObject)
    xone_links(marker,D.denotesPhysicalObject,D.PhysicalObject,D.proposesObject,D.PhysicalObjectHypothesis)
    query(marker,'SELECT $this WHERE {$this dom:denotesPhysicalObject ?p;dom:inHouse ?h . ?p dom:inHouse ?other . FILTER(?h != ?other)}','Physical binding cannot cross tours')
    space=shape('SpaceRecordSemanticShape',D.SpaceRecord);not_class(space,D.SpatialRegion)
    xone_links(space,D.describesPhysicalSpace,D.PhysicalSpace,D.proposesRegion,D.SpatialRegionHypothesis)
    for cls in [D.PhysicalObject,D.InformationRecord,D.SpatialRegion,D.Event]:
        s=shape(str(cls).split('/')[-1]+'DisjointShape',cls)
        for other in [D.PhysicalObject,D.InformationRecord,D.SpatialRegion,D.Event]:
            if cls!=other:not_class(s,other)
    for cls in [UP.PhysicalObject,UP.InformationContent,UP.SpatialRegion,UP.Event]:
        s=shape('Upper'+str(cls).split('/')[-1]+'DisjointShape',cls)
        for other in [UP.PhysicalObject,UP.InformationContent,UP.SpatialRegion,UP.Event]:
            if cls!=other:not_class(s,other)
    tour=shape('TourCollectionSemanticShape',D.TourCollection);prop(tour,D.depictsPlace,1,1,klass=D.ShowroomPlace)
    s=shape('PhysicalScopeShape',D.PhysicalObject);prop(s,D.inHouse,1,1,klass=D.TourCollection)
    s=shape('QuantityValueShape',D.QuantityValue);p=prop(s,D.numericValue,1,1,datatype=XSD.decimal);g.add((p,SH.minExclusive,Literal('0',datatype=XSD.decimal)))
    prop(s,D.unit,1,1,values=[D.Centimetre,D.Litre,D.NewTaiwanDollar])
    s=shape('InstructionStepShape',D.InstructionStep);p=prop(s,D.stepOrder,1,1,datatype=XSD.integer);g.add((p,SH.minInclusive,Literal(1)))
    prop(s,D.instructionText,1,1,datatype=XSD.string)
    s=shape('UsageInstructionShape',D.UsageInstruction);prop(s,D.hasStep,1,klass=D.InstructionStep);prop(s,D.derivedFromAssertion,1,1,klass=D.KnowledgeAssertion)
    query(s,'SELECT $this WHERE {$this dom:hasStep ?a, ?b . ?a dom:stepOrder ?n . ?b dom:stepOrder ?n . FILTER(?a != ?b)}','Step order must be unique within an instruction')
    s=shape('VersionedAssertionShape',D.KnowledgeAssertion)
    prop(s,D.claimAboutMarker,1,1,klass=D.ObjectMarker);prop(s,D.recordedAt,1,1,datatype=XSD.dateTime)
    p=prop(s,D.revision,1,1,datatype=XSD.integer);g.add((p,SH.minInclusive,Literal(1)))
    prop(s,D.lifecycleState,1,1,values=[Literal('active'),Literal('superseded')])
    prop(s,D.knowledgeStatus,1,1,values=[Literal(x) for x in ['unknown','generatedExample','inferredRole','projectPolicy','confirmed','pending','withdrawn','refuted']])
    query(s,'SELECT $this WHERE {$this dom:supersedes+ $this}','Revision cycle')
    query(s,'SELECT $this WHERE {$this dom:supersedes ?old;dom:claimAboutMarker ?m;dom:fieldName ?f . ?old dom:claimAboutMarker ?oldm;dom:fieldName ?oldf . FILTER(?m != ?oldm || ?f != ?oldf)}','Revision cannot change subject or field')
    query(s,'SELECT $this WHERE {$this dom:knowledgeStatus "confirmed";dom:assertionSource ?source . FILTER(CONTAINS(STR(?source),"GENERATED") || CONTAINS(STR(?source),"CLASSIFICATION"))}','Generated/inferred source cannot confirm a fact')
    p=shape('CurrentClaimHeadShape',D.KnowledgeProfile)
    query(p,'SELECT $this WHERE {$this dom:hasCurrentAssertion ?a, ?b . ?a dom:fieldName ?f . ?b dom:fieldName ?f . FILTER(?a != ?b)}','At most one current version per field')
    query(p,'SELECT $this WHERE {$this dom:hasAssertion ?a . ?a dom:fieldName ?f . FILTER NOT EXISTS {$this dom:hasCurrentAssertion ?c . ?c dom:fieldName ?f}}','Every logical claim requires a current version')
    return g
