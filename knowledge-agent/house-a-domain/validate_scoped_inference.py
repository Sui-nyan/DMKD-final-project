"""Reason over each house separately and verify no foreign-house data appear."""
import json
from rdflib import Graph,Namespace,RDF
from owlrl import DeductiveClosure,OWLRL_Semantics
from raw_validation import require_raw
from scope_validation import PREFIXES,owner,require_rdf_scope
from domain import ROOT

def run():
    schema=Graph().parse(ROOT/'alignment/joint-schema.ttl')
    base=Graph().parse(ROOT/'alignment/joint-data.ttl');require_raw(base,schema);reports=[]
    for house,prefix in PREFIXES.items():
        g=Graph()
        for triple in schema:g.add(triple)
        for s,p,o in base:
            if owner(s) in {house,None} and owner(o) in {house,None}:g.add((s,p,o))
        print(json.dumps({'phase':'scoped OWL-RL','house':house,'inputTriples':len(g)}),flush=True)
        DeductiveClosure(OWLRL_Semantics,axiomatic_triples=False,datatype_axioms=False).expand(g)
        require_rdf_scope(g)
        foreign={h for s,p,o in g for h in [owner(s),owner(o)] if h and h!=house}
        if foreign:raise ValueError('Foreign house leaked into inferred graph')
        reports.append({'houseId':house,'triples':len(g),'foreignHouseReferences':0,'passed':True})
    (ROOT/'scoped-inference-validation.json').write_text(json.dumps({'passed':True,'houses':reports},indent=2),'utf-8')
    print(json.dumps({'passed':True,'houses':reports}))
if __name__=='__main__':run()
