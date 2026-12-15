"""Validate asserted data before domain/range or OWL inference can repair it."""
from pathlib import Path
from rdflib import Graph, Namespace, RDF, RDFS
from pyshacl import validate

ROOT = Path(__file__).resolve().parent
D = Namespace('https://example.org/taya/domain/')

def validate_raw(data, schema):
    # Only the declared class hierarchy is available to SHACL class tests.
    # Deliberately exclude domain/range, equivalentClass and inferred rdf:type.
    asserted = Graph()
    for triple in data: asserted.add(triple)
    for triple in schema.triples((None, RDFS.subClassOf, None)): asserted.add(triple)
    shapes = Graph().parse(ROOT / 'raw-shapes.ttl')
    ok, _, report = validate(asserted, shacl_graph=shapes, inference='none', advanced=False)
    return bool(ok), report

def require_raw(data, schema):
    from scope_validation import require_rdf_scope
    require_rdf_scope(data)
    ok, report = validate_raw(data, schema)
    (ROOT / 'alignment/raw-shacl-report.txt').write_text(report, encoding='utf-8')
    if not ok: raise ValueError('Raw asserted data failed SHACL; see alignment/raw-shacl-report.txt')

if __name__ == '__main__':
    schema = Graph().parse(ROOT / 'alignment/joint-schema.ttl')
    data = Graph().parse(ROOT / 'alignment/joint-data.ttl')
    require_raw(data, schema)
    print('Raw asserted-data SHACL: passed')
