"""Rebuild public RDF views from allowed heads, without hidden claim payloads."""
import json
from rdflib import Graph,Namespace,RDF,RDFS,Literal
from publication import decision
from scope_validation import PREFIXES
D=Namespace('https://example.org/taya/domain/')

def build_view(data,house,mode):
    result=Graph();prefix=PREFIXES[house]
    structural={RDF.type,RDFS.label,D.identifier,D.inHouse,D.anchor,D.observedObject,
                D.observedInScene,D.hasCapturePoint,D.capturesSpace,D.denotesPhysicalObject,
                D.proposesObject,D.proposesRegion,D.displayedIn,D.source,D.aboutObject,
                D.depictsPlace,D.hasInstructionVideo,D.hasReferenceDataset,
                D.address,D.streetAddress,D.district,D.city,D.postalCode,D.countryCode,D.latitude,D.longitude}
    # Only marker/scene/observation/asset/source metadata is copied initially.
    excluded_types={D.KnowledgeAssertion,D.KnowledgeProfile,D.QuantityValue,D.UsageInstruction,D.InstructionStep}
    for s,p,o in data:
        if str(s).startswith(prefix) and p in structural and not any((s,RDF.type,t) in data for t in excluded_types):
            # Drop metadata from value/claim derivative nodes even when typed as a different specification.
            if any(tag in str(s) for tag in ['/KP-','/A-VALUE-','/B-VALUE-','/A-INSTRUCTION-','/B-INSTRUCTION-']):continue
            result.add((s,p,o))
    for marker,profile in data.subject_objects(D.hasKnowledgeProfile):
        if not str(marker).startswith(prefix):continue
        for claim in data.objects(profile,D.hasCurrentAssertion):
            def text(prop):
                value=data.value(claim,prop)
                return str(value) if value is not None else None
            record={'value':json.loads(text(D.valueJson) or 'null'),'status':text(D.knowledgeStatus),
                    'sourceId':text(D.assertionSource) or '', 'evidence':text(D.confirmationEvidence),
                    'lifecycleState':text(D.lifecycleState),'effectiveFrom':text(D.effectiveFrom),'effectiveUntil':text(D.effectiveUntil)}
            ok,category=decision(record,mode)
            if not ok:continue
            result.add((marker,D.hasKnowledgeProfile,profile));result.add((profile,RDF.type,D.KnowledgeProfile))
            result.add((profile,D.hasCurrentAssertion,claim));result.add((profile,D.hasAssertion,claim))
            pending=[claim];seen=set()
            while pending:
                node=pending.pop()
                if node in seen:continue
                seen.add(node)
                for p,o in data.predicate_objects(node):
                    if p==D.supersedes:continue
                    result.add((node,p,o))
                    if p in {D.hasStructuredValue,D.hasStep,D.hasQuantity,D.hasDimension,D.hasWidth,D.hasDepth,D.hasHeight}:pending.append(o)
            result.add((claim,D.publicationCategory,Literal(category)))
    return result
