"""Reject cross-house RDF edges before inference and publication."""
PREFIXES={'HOUSE-A':'https://example.org/taya/house-a/','HOUSE-B':'https://example.org/taya/house-b/'}
def owner(node):
    return next((h for h,p in PREFIXES.items() if str(node).startswith(p)),None)
def require_rdf_scope(graph):
    from rdflib import URIRef,OWL
    for s,p,o in graph:
        left,right=owner(s),owner(o) if isinstance(o,URIRef) else None
        if left and right and left!=right:
            # Dataset-level non-identity is an isolation constraint, not a shared object edge.
            if p==OWL.differentFrom and str(s)==PREFIXES[left]+left and str(o)==PREFIXES[right]+right:continue
            raise ValueError('Cross-house RDF edge rejected: '+str((s,p,o)))
    return True
