"""Stage 1/2 pipeline checks with mocked Gemini transport only (no live calls)."""
import json
import os
import shutil
import tempfile
import urllib.error
from pathlib import Path

from nl_query.capabilities import probe_domains
from nl_query.domains import D, GRAPH_SHARED, H, domain_graph_iris
from nl_query.intent import validate_intent_plan
from nl_query.pipeline import analyze_question
from nl_query.reasoning import validate_schema_plan
from nl_query.schema_catalog import build_catalog, select_schema_slice
from validate_nl_query import RDF, RDFS, OWL, XSD, add, build_store

checks = 0


def check(condition):
    global checks
    assert condition
    checks += 1


def build_stage_store(tmp):
    store = build_store(tmp)
    add(store, GRAPH_SHARED, H + 'priceAmount', RDF + 'type', OWL + 'DatatypeProperty')
    add(store, GRAPH_SHARED, H + 'priceAmount', RDFS + 'label', ('Price amount', 'en'))
    add(store, GRAPH_SHARED, H + 'availability', RDF + 'type', OWL + 'DatatypeProperty')
    add(store, GRAPH_SHARED, H + 'location', RDF + 'type', OWL + 'DatatypeProperty')
    add(store, GRAPH_SHARED, H + 'feature', RDF + 'type', OWL + 'ObjectProperty')
    listing = H.replace('#', '/listing/') + 'L-A01'
    add(store, GRAPH_SHARED, listing, H + 'priceAmount', ('29800000', XSD + 'integer'))
    add(store, GRAPH_SHARED, listing, H + 'availability', 'available')
    add(store, GRAPH_SHARED, listing, H + 'location', "Da'an District")
    return store


INTENT_LIST = {
    'intent': 'list',
    'domains': ['listings'],
    'entities': [
        {'text': 'available homes', 'kind': 'listing'},
        {'text': 'parking', 'kind': 'feature'},
    ],
    'relationships': [
        {'subject': 'listing', 'relation': 'has feature', 'object': 'parking'},
    ],
    'constraints': [
        {'attribute': 'price', 'operator': 'lt', 'value': '30000000', 'unit': 'TWD'},
        {'attribute': 'availability', 'operator': 'eq', 'value': 'available', 'unit': ''},
    ],
    'answerShape': 'rows',
    'ambiguities': [],
    'clarification': '',
}

SCHEMA_LIST = {
    'supported': True,
    'clarification': '',
    'domains': ['listings'],
    'graphs': [GRAPH_SHARED],
    'classes': [H + 'Listing'],
    'properties': [
        H + 'house', H + 'priceAmount', H + 'availability', H + 'feature', H + 'location',
    ],
    'relations': [
        {'subjectClass': H + 'Listing', 'property': H + 'house', 'objectClass': '', 'objectKind': 'literal'},
        {'subjectClass': H + 'Listing', 'property': H + 'priceAmount', 'objectClass': '', 'objectKind': 'literal'},
        {'subjectClass': H + 'Listing', 'property': H + 'feature', 'objectClass': '', 'objectKind': 'resource'},
    ],
    'filters': [
        {'property': H + 'priceAmount', 'operator': 'lt', 'value': '30000000', 'unit': 'TWD'},
        {'property': H + 'availability', 'operator': 'eq', 'value': 'available', 'unit': ''},
    ],
    'projection': [H + 'location', H + 'priceAmount'],
    'orderBy': [{'property': H + 'priceAmount', 'direction': 'asc'}],
    'limit': 10,
    'answerShape': 'rows',
    'missingConcepts': [],
    'notes': 'Listing fields plus the feature intermediary resource.',
}

INTENT_LEGAL = {
    'intent': 'explain',
    'domains': ['legal'],
    'entities': [{'text': 'deposit law', 'kind': 'legal_concept'}],
    'relationships': [],
    'constraints': [],
    'answerShape': 'explanation',
    'ambiguities': [],
    'clarification': '',
}

SCHEMA_LEGAL_UNSUPPORTED = {
    'supported': False,
    'clarification': 'Legal concepts exist in the ontology, but no legal dataset is loaded.',
    'domains': ['legal'],
    'graphs': [],
    'classes': [],
    'properties': [],
    'relations': [],
    'filters': [],
    'projection': [],
    'orderBy': [],
    'limit': 50,
    'answerShape': 'explanation',
    'missingConcepts': ['legal_dataset'],
    'notes': 'Capability probe reports ontology_only.',
}

INTENT_CLARIFY = {
    'intent': 'clarify',
    'domains': [],
    'entities': [],
    'relationships': [],
    'constraints': [],
    'answerShape': 'clarification',
    'ambiguities': ['city not specified'],
    'clarification': 'Which city are you asking about?',
}


def response(plan):
    return {'candidates': [{'finishReason': 'STOP', 'content': {'parts': [
        {'text': json.dumps(plan)}]}}]}


def parse_request(req):
    body = json.loads(req.data)
    system = body['systemInstruction']['parts'][0]['text']
    payload = json.loads(body['contents'][0]['parts'][0]['text'])
    return body, system, payload


def stage_name(system):
    return 'relationship' if 'Relationship / Intent Identification' in system else 'reasoning'


def main():
    global checks
    old = {key: os.environ.get(key) for key in [
        'GEMINI_API_KEY', 'GEMINI_MODEL', 'RAG_USE_LLM',
        'NLQ_INTENT_TIMEOUT_SECONDS', 'NLQ_REASONING_TIMEOUT_SECONDS',
    ]}
    root = Path(tempfile.mkdtemp())
    try:
        os.environ.update(
            GEMINI_API_KEY='NLQ-TEST-NOT-REAL',
            GEMINI_MODEL='nlq-test',
            RAG_USE_LLM='true',
        )
        os.environ.pop('NLQ_INTENT_TIMEOUT_SECONDS', None)
        os.environ.pop('NLQ_REASONING_TIMEOUT_SECONDS', None)
        store = build_stage_store(root / 'store')
        probe = probe_domains('HOUSE-A', 'formal', store=store)
        catalog = build_catalog(store=store, house='HOUSE-A', mode='formal')

        # Listing path: two distinct model calls with the required separation.
        calls = []

        def listing_transport(req, timeout):
            body, system, payload = parse_request(req)
            stage = stage_name(system)
            calls.append((stage, body, payload))
            return response(INTENT_LIST if stage == 'relationship' else SCHEMA_LIST)

        result = analyze_question(
            'List available homes under 30,000,000 TWD with parking',
            locale='en', house='HOUSE-A', mode='formal',
            store=store, transport=listing_transport)
        check(result['status'] == 'ready_for_query' and result['elapsedMs'] >= 0)
        check(len(calls) == 2 and calls[0][0] == 'relationship' and calls[1][0] == 'reasoning')
        check('allowedDomains' in calls[0][2] and 'catalogSlice' not in calls[0][2])
        check('catalogSlice' in calls[1][2] and calls[1][2]['intentPlan'] == result['intentPlan'])
        check(result['intentPlan']['domains'] == ['listings'])
        check(result['schemaPlan']['supported'] is True and
              result['schemaPlan']['relations'][0]['property'] == H + 'house')
        check(result['stages']['relationship']['generation']['used'] is True)
        check(result['stages']['reasoning']['generation']['used'] is True)
        check(result['stages']['reasoning']['generation']['timeoutSeconds'] == 45)
        check(result['stages']['reasoning']['schemaSlice']['classCount'] > 0)
        check(result['capabilities']['listings']['queryable'] is True)

        # Schema slice keeps domain-relevant terms and drops unrelated ones.
        schema_slice = select_schema_slice(catalog, result['intentPlan'], 'homes with parking')
        class_iris = {entry['iri'] for entry in schema_slice['classes']}
        property_iris = {entry['iri'] for entry in schema_slice['properties']}
        check(H + 'Listing' in class_iris)
        check(H + 'priceAmount' in property_iris and H + 'house' in property_iris)
        check(D + 'Thing' in {entry['iri'] for entry in catalog['classes']})

        # Unsupported domain: capability probe drives an explicit limitation.
        calls.clear()

        def legal_transport(req, timeout):
            body, system, payload = parse_request(req)
            stage = stage_name(system)
            calls.append((stage, body, payload))
            return response(INTENT_LEGAL if stage == 'relationship' else SCHEMA_LEGAL_UNSUPPORTED)

        result = analyze_question(
            'What does the law say about rental deposits?',
            locale='en', house='HOUSE-A', mode='formal',
            store=store, transport=legal_transport)
        check(result['status'] == 'unsupported_domain')
        check(len(calls) == 2 and 'legal' in result['limitations'][0])
        check(any('missing concept: legal_dataset' in item for item in result['limitations']))
        check(result['schemaPlan']['supported'] is False)
        check('Legal concepts' in result['message'])

        # Validation rejects pretending an unqueryable domain is supported,
        # then repairs with the concrete validation error.
        calls.clear()
        wrong_supported = {
            **SCHEMA_LEGAL_UNSUPPORTED,
            'supported': True,
            'clarification': '',
        }

        def repair_transport(req, timeout):
            body, system, payload = parse_request(req)
            stage = stage_name(system)
            calls.append((stage, body, payload))
            if stage == 'relationship':
                return response(INTENT_LEGAL)
            reasoning_calls = [call for call in calls if call[0] == 'reasoning']
            if len(reasoning_calls) == 1:
                return response(wrong_supported)
            return response(SCHEMA_LEGAL_UNSUPPORTED)

        result = analyze_question(
            'What does the law say about rental deposits?',
            locale='en', house='HOUSE-A', mode='formal',
            store=store, transport=repair_transport)
        check(result['status'] == 'unsupported_domain')
        check(len(calls) == 3)
        check('Previous output failed validation' in calls[2][1]['contents'][-1]['parts'][0]['text'])
        check('not queryable' in calls[2][1]['contents'][-1]['parts'][0]['text'])
        meta = result['stages']['reasoning']['generation']
        check(meta['attemptCount'] == 2 and len(meta['validationErrors']) == 1)

        # Ambiguous intent short-circuits before schema discovery.
        calls.clear()

        def clarify_transport(req, timeout):
            body, system, payload = parse_request(req)
            stage = stage_name(system)
            calls.append((stage, body, payload))
            return response(INTENT_CLARIFY)

        result = analyze_question(
            'Where should I buy?', locale='en', house='HOUSE-A', mode='formal',
            store=store, transport=clarify_transport)
        check(result['status'] == 'clarify' and result['message'] == 'Which city are you asking about?')
        check(len(calls) == 1 and result['stages']['reasoning'] is None)

        # Invalid stage-1 output twice is a controlled processing error.
        calls.clear()

        def invalid_transport(req, timeout):
            body, system, payload = parse_request(req)
            calls.append((stage_name(system), body, payload))
            return response({'intent': 'list'})

        result = analyze_question(
            'List homes', locale='en', house='HOUSE-A', mode='formal',
            store=store, transport=invalid_transport)
        check(result['status'] == 'processing_error' and result['failureStage'] == 'relationship')
        check(len(calls) == 2 and result['stages']['reasoning'] is None)
        check('NLQ-TEST-NOT-REAL' not in json.dumps(result))

        # Direct contract checks for schema validation.
        try:
            validate_schema_plan(
                {**SCHEMA_LIST, 'classes': ['https://example.org/invented']},
                catalog, probe, 'HOUSE-A', 'formal')
        except ValueError:
            checks += 1
        else:
            raise AssertionError('invented class IRI was accepted')
        try:
            validate_schema_plan(
                {**SCHEMA_LIST, 'relations': [
                    {'subjectClass': H + 'Listing', 'property': H + 'priceAmount',
                     'objectClass': H + 'Listing', 'objectKind': 'class'}]},
                catalog, probe, 'HOUSE-A', 'formal')
        except ValueError:
            checks += 1
        else:
            raise AssertionError('datatype property used as class join was accepted')
        try:
            validate_intent_plan({**INTENT_LIST, 'domains': ['unknown']})
        except ValueError:
            checks += 1
        else:
            raise AssertionError('unknown domain was accepted')

        # Missing configuration fails safely without calling the model.
        os.environ['RAG_USE_LLM'] = 'false'
        called = []

        def disabled_transport(req, timeout):
            called.append(1)
            return response(INTENT_LIST)

        result = analyze_question(
            'List homes', locale='en', house='HOUSE-A', mode='formal',
            store=store, transport=disabled_transport)
        check(result['status'] == 'service_unavailable' and not called)
        check(result['stages']['relationship']['generation']['reason'] == 'disabled')
    finally:
        for key, value in old.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        shutil.rmtree(root, ignore_errors=True)
    print(json.dumps({'passed': True, 'checks': checks, 'liveModelCalled': False}))


if __name__ == '__main__':
    main()
