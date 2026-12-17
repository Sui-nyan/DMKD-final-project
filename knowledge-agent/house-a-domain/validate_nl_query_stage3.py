"""Stage 3 checks: query generation, execution, intentional repair and answer rendering."""
import json
import os
import shutil
import tempfile
from pathlib import Path

from nl_query.domains import GRAPH_SHARED, H
from nl_query.pipeline import answer_question
from nl_query.query_generation import render_answer
from validate_nl_query import build_store  # noqa: F401 (shared fixture helper)
from validate_nl_query_stages import (
    INTENT_LIST,
    SCHEMA_LIST,
    build_stage_store,
    parse_request,
    response,
)

checks = 0


def check(condition):
    global checks
    assert condition
    checks += 1


VALID_QUERY = (
    'PREFIX h: <' + H + '>\n'
    'SELECT ?listing ?location WHERE {\n'
    '  ?listing a h:Listing .\n'
    '  ?listing h:house "HOUSE-A" .\n'
    '  ?listing h:availability "available" .\n'
    '  ?listing h:priceAmount ?price .\n'
    '  OPTIONAL { ?listing h:location ?location . }\n'
    '  FILTER(?price < 30000000)\n'
    '} ORDER BY ?price LIMIT 10'
)


def query_response(sparql=VALID_QUERY, explanation='Find matching listings.'):
    return {'sparql': sparql, 'explanation': explanation, 'expectedColumns': ['listing', 'location']}


def listings_query(filter_expression):
    return (
        'PREFIX h: <' + H + '>\n'
        'SELECT ?listing ?location WHERE {\n'
        '  ?listing a h:Listing .\n'
        '  ?listing h:house "HOUSE-A" .\n'
        '  ?listing h:availability "available" .\n'
        '  ?listing h:priceAmount ?price .\n'
        '  OPTIONAL { ?listing h:location ?location . }\n'
        '  FILTER(' + filter_expression + ')\n'
        '} ORDER BY ?price LIMIT 10'
    )


def stage_of(system):
    if 'Relationship / Intent Identification' in system:
        return 'relationship'
    if 'Reasoning / Schema Discovery' in system:
        return 'reasoning'
    if 'Query Generation stage' in system:
        return 'query'
    raise AssertionError('Unknown model stage')


class ScriptedTransport:
    def __init__(self, query_responses):
        self.queues = {
            'relationship': [INTENT_LIST],
            'reasoning': [SCHEMA_LIST],
            'query': list(query_responses),
        }
        self.calls = []

    def __call__(self, req, timeout):
        body, system, payload = parse_request(req)
        stage = stage_of(system)
        self.calls.append((stage, body, payload))
        queue = self.queues[stage]
        if not queue:
            raise AssertionError('Unexpected extra transport call for stage ' + stage)
        item = queue.pop(0)
        if callable(item):
            item = item(body, payload)
        return response(item)


def query_calls(transport):
    return [call for call in transport.calls if call[0] == 'query']


def main():
    global checks
    old = {key: os.environ.get(key) for key in [
        'GEMINI_API_KEY', 'GEMINI_MODEL', 'RAG_USE_LLM',
        'NLQ_INTENT_TIMEOUT_SECONDS', 'NLQ_REASONING_TIMEOUT_SECONDS',
        'NLQ_QUERY_TIMEOUT_SECONDS',
    ]}
    root = Path(tempfile.mkdtemp())
    try:
        os.environ.update(
            GEMINI_API_KEY='NLQ3-TEST-NOT-REAL',
            GEMINI_MODEL='nlq-test',
            RAG_USE_LLM='true',
        )
        for key in ['NLQ_INTENT_TIMEOUT_SECONDS', 'NLQ_REASONING_TIMEOUT_SECONDS',
                    'NLQ_QUERY_TIMEOUT_SECONDS']:
            os.environ.pop(key, None)
        store = build_stage_store(root / 'store')

        # Success: no retry, deterministic structured answer.
        transport = ScriptedTransport([query_response()])
        result = answer_question(
            'List available homes under 30,000,000 TWD with parking',
            locale='en', house='HOUSE-A', mode='formal',
            store=store, transport=transport)
        check(result['status'] == 'answered' and result['message'] == 'Found 1 result(s).')
        check(result['retryable'] is False)
        check(result['answer']['kind'] == 'rows' and result['answer']['rowCount'] == 1)
        check(result['answer']['rows'][0]['listing'].endswith('L-A01'))
        check(result['answer']['rows'][0]['location'] == "Da'an District")
        check(result['queryResult']['kind'] == 'SELECT' and result['queryResult']['graphs'] == [GRAPH_SHARED])
        check(result['stages']['query']['attemptCount'] == 1 and
              result['stages']['query']['retryCount'] == 0)
        check(result['stages']['query']['finalQuery'] == VALID_QUERY)
        check(len(transport.calls) == 3 and transport.calls[2][0] == 'query')
        query_payload = query_calls(transport)[0][2]
        check(query_payload['allowedGraphs'] == [GRAPH_SHARED])
        check(query_payload['houseFilter']['value'] == 'HOUSE-A')
        check(query_payload['repair'] is None)
        check(len(query_payload['selectedSchema']['classes']) == 1)
        check('NLQ3-TEST-NOT-REAL' not in json.dumps(result))
        check(result['stages']['query']['elapsedMs'] >= 0)

        # Deterministic bilingual answer renderer.
        fake_exec = {
            'kind': 'SELECT', 'truncated': False,
            'result': {'head': {'vars': ['listing']},
                       'results': {'bindings': [{'listing': {'value': 'L-A01'}}]}},
        }
        check(render_answer(fake_exec, SCHEMA_LIST, 'zh-TW')['message'] == '找到 1 筆結果。')
        ask_exec = {'kind': 'ASK', 'truncated': False,
                    'result': {'head': {}, 'boolean': True}}
        check(render_answer(ask_exec, SCHEMA_LIST, 'en')['boolean'] is True)

        # Validation failure (missing listings house filter) triggers a targeted repair.
        bad_listing_query = (
            'PREFIX h: <' + H + '>\n'
            'SELECT ?listing WHERE { ?listing a h:Listing . }'
        )
        transport = ScriptedTransport([
            query_response(bad_listing_query, 'All listings.'),
            query_response(),
        ])
        result = answer_question(
            'List available homes under 30,000,000 TWD',
            locale='en', house='HOUSE-A', mode='formal',
            store=store, transport=transport)
        check(result['status'] == 'answered' and result['stages']['query']['attemptCount'] == 2)
        first = result['stages']['query']['attempts'][0]
        check(first['validation']['failureClass'] == 'validation')
        check('h:house' in first['validation']['error'])
        check(first['execution']['status'] == 'skipped')
        check(first['repair']['strategy'] == 'fix_validation')
        repair_payload = query_calls(transport)[1][2]['repair']
        check(repair_payload['failureClass'] == 'validation'
              and repair_payload['repairStrategy'] == 'fix_validation')
        check(repair_payload['previousQuery'] == bad_listing_query)

        # Execution failure (syntax error) triggers simplification/fix repair.
        transport = ScriptedTransport([
            query_response(
                'PREFIX h: <' + H + '> SELECT ?listing WHERE { ?listing h:house "HOUSE-A" .',
                'Broken query.'),
            query_response(),
        ])
        result = answer_question(
            'List available homes under 30,000,000 TWD',
            locale='en', house='HOUSE-A', mode='formal',
            store=store, transport=transport)
        check(result['status'] == 'answered' and result['stages']['query']['attemptCount'] == 2)
        first = result['stages']['query']['attempts'][0]
        check(first['execution']['failureClass'] == 'execution')
        check('SPARQL execution failed' in first['execution']['error'])
        check(first['repair']['strategy'] == 'simplify_or_fix_query')
        repair_payload = query_calls(transport)[1][2]['repair']
        check(repair_payload['failureClass'] == 'execution')

        # Empty result runs a concrete diagnostic probe, then repairs semantics.
        empty_query = listings_query('?price < 1')
        transport = ScriptedTransport([
            query_response(empty_query, 'Too tight filter.'),
            query_response(),
        ])
        result = answer_question(
            'List available homes under 30,000,000 TWD',
            locale='en', house='HOUSE-A', mode='formal',
            store=store, transport=transport)
        check(result['status'] == 'answered' and result['stages']['query']['attemptCount'] == 2)
        first = result['stages']['query']['attempts'][0]
        check(first['execution']['status'] == 'empty' and first['execution']['rowCount'] == 0)
        counts = first['diagnostics']['classInstanceCounts']
        check(counts and counts[0]['class'] == H + 'Listing' and counts[0]['instanceCount'] == 3)
        repair_payload = query_calls(transport)[1][2]['repair']
        check(repair_payload['failureClass'] == 'empty_result'
              and repair_payload['repairStrategy'] == 'recheck_semantics')
        check(repair_payload['diagnostics']['classInstanceCounts'][0]['instanceCount'] == 3)
        check(len(repair_payload['diagnostics']['checks']) >= 3)

        # Duplicate query (even with whitespace differences) is rejected without execution.
        duplicate = empty_query.replace('\n', '\n  ')
        transport = ScriptedTransport([
            query_response(empty_query, 'First empty query.'),
            query_response(duplicate, 'Repeated empty query.'),
            query_response(),
        ])
        result = answer_question(
            'List available homes under 30,000,000 TWD',
            locale='en', house='HOUSE-A', mode='formal',
            store=store, transport=transport)
        check(result['status'] == 'answered' and result['stages']['query']['attemptCount'] == 3)
        second = result['stages']['query']['attempts'][1]
        check(second['validation']['failureClass'] == 'duplicate_query')
        check(second['execution']['status'] == 'skipped')
        check(second['repair']['strategy'] == 'change_approach')
        check(query_calls(transport)[2][2]['repair']['failureClass'] == 'duplicate_query')

        # Query generation output failure is retried as a generation failure.
        invalid_response = {'sparql': 123, 'explanation': '', 'expectedColumns': []}
        transport = ScriptedTransport([
            invalid_response, invalid_response,  # one call_structured repair cycle
            query_response(),
        ])
        result = answer_question(
            'List available homes under 30,000,000 TWD',
            locale='en', house='HOUSE-A', mode='formal',
            store=store, transport=transport)
        check(result['status'] == 'answered' and result['stages']['query']['attemptCount'] == 2)
        first = result['stages']['query']['attempts'][0]
        check(first['validation']['failureClass'] == 'generation_output')
        check(first['sparql'] is None and first['repair']['strategy'] == 'fix_output_schema')
        check(query_calls(transport)[2][2]['repair']['failureClass'] == 'generation_output')

        # Exhausting validation failures returns retryable query_failed, never a fake answer.
        transport = ScriptedTransport([
            query_response(bad_listing_query.replace('SELECT', 'SELECT *', 1)
                           .replace('. }', '. FILTER(true) }', 1), 'bad 1'),
            query_response(bad_listing_query.replace('. }', '. FILTER(1 = 1) }', 1), 'bad 2'),
            query_response(bad_listing_query.replace('. }', '. FILTER(2 = 2) }', 1), 'bad 3'),
        ])
        result = answer_question(
            'List available homes under 30,000,000 TWD',
            locale='en', house='HOUSE-A', mode='formal',
            store=store, transport=transport)
        check(result['status'] == 'query_failed' and result['retryable'] is True)
        check(result['failureStage'] == 'query' and 'answer' not in result)
        check(len(result['stages']['query']['attempts']) == 3)
        check(all(item['validation']['failureClass'] == 'validation'
                  for item in result['stages']['query']['attempts']))
        check(len(query_calls(transport)) == 3)

        # Exhausting empty results returns no_data with checked diagnostics.
        transport = ScriptedTransport([
            query_response(listings_query('?price < 1'), 'empty 1'),
            query_response(listings_query('?price < 2'), 'empty 2'),
            query_response(listings_query('?price < 3'), 'empty 3'),
        ])
        result = answer_question(
            'List available homes under 30,000,000 TWD',
            locale='zh-TW', house='HOUSE-A', mode='formal',
            store=store, transport=transport)
        check(result['status'] == 'no_data' and result['retryable'] is False)
        check(result['answer']['kind'] == 'empty' and result['answer']['rowCount'] == 0)
        check('查無符合條件' in result['message'])
        check(len(result['stages']['query']['attempts']) == 3)
        check(result['diagnostics']['classInstanceCounts'][0]['instanceCount'] == 3)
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
