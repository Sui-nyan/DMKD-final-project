"""Orchestration for the Relationship -> Reasoning stages of NL->Query."""
import time

from kg_store import HOUSES
from publication import MODES
from .capabilities import probe_domains
from .intent import understand_question
from .query_generation import run_query_stage
from .reasoning import discover_schema
from .schema_catalog import build_catalog, select_schema_slice


def _finish(result, started):
    result['elapsedMs'] = round((time.monotonic() - started) * 1000)
    return result


def _failure(result, meta, stage, started):
    failure_kind = meta.get('failureKind')
    if failure_kind == 'invalid_output':
        result['status'] = 'processing_error'
        result['message'] = 'The ' + stage + ' stage returned output that failed validation.'
    else:
        result['status'] = 'service_unavailable'
        result['message'] = 'The ' + stage + ' stage could not complete.'
    result['failureStage'] = stage
    result['retryable'] = bool(meta.get('retryable', False))
    return _finish(result, started)


def analyze_question(question, locale='zh-TW', house='HOUSE-A', mode='showroom',
                     store=None, transport=None, allowed_domains=None):
    if not isinstance(question, str) or not question.strip() or len(question) > 2000:
        raise ValueError('Question must contain 1-2000 characters')
    if house not in HOUSES:
        raise ValueError('Unknown house')
    if mode not in MODES:
        raise ValueError('Invalid publication mode')
    question = question.strip()
    started = time.monotonic()
    probe = probe_domains(house, mode, store=store)
    result = {
        'status': 'pending',
        'message': '',
        'question': question,
        'locale': locale,
        'scope': {'houseId': house, 'mode': mode},
        'intentPlan': None,
        'schemaPlan': None,
        'limitations': [],
        'capabilities': probe['domains'],
        'stages': {'relationship': None, 'reasoning': None},
    }

    # Stage 1 — Relationship / Intent Identification.
    intent_plan, intent_meta = understand_question(
        question, locale, probe, allowed_domains=allowed_domains,
        transport=transport)
    result['stages']['relationship'] = {
        'plan': intent_plan,
        'generation': intent_meta,
    }
    if intent_plan is None:
        return _failure(result, intent_meta, 'relationship', started)
    result['intentPlan'] = intent_plan
    if intent_plan['intent'] == 'clarify' or intent_plan['clarification']:
        result['status'] = 'clarify'
        result['message'] = intent_plan['clarification']
        return _finish(result, started)

    # Stage 2 — Reasoning / Schema Discovery.
    catalog = build_catalog(store=store, house=house, mode=mode)
    schema_slice = select_schema_slice(catalog, intent_plan, question)
    schema_plan, schema_meta = discover_schema(
        question, intent_plan, schema_slice, catalog, probe,
        house, mode, locale, transport=transport)
    result['stages']['reasoning'] = {
        'schemaSlice': {
            'classCount': len(schema_slice['classes']),
            'propertyCount': len(schema_slice['properties']),
            'totals': schema_slice['totals'],
        },
        'plan': schema_plan,
        'generation': schema_meta,
    }
    if schema_plan is None:
        return _failure(result, schema_meta, 'reasoning', started)
    result['schemaPlan'] = schema_plan
    if not schema_plan['supported']:
        selected_domains = schema_plan['domains'] or intent_plan['domains']
        limitations = []
        for domain in selected_domains:
            info = probe['domains'].get(domain)
            if info and not info.get('queryable'):
                limitations.append(domain + ': ' + str(info.get('reason')))
        for concept in schema_plan['missingConcepts']:
            limitations.append('missing concept: ' + concept)
        if not limitations:
            limitations.append(schema_plan['clarification'])
        non_queryable = any(
            not probe['domains'].get(domain, {}).get('queryable')
            for domain in selected_domains)
        result['limitations'] = limitations
        result['status'] = ('unsupported_domain' if
                            (non_queryable or schema_plan['missingConcepts']) else 'clarify')
        result['message'] = schema_plan['clarification']
        return _finish(result, started)

    result['status'] = 'ready_for_query'
    result['message'] = 'Intent and schema plans are ready for query generation.'
    return _finish(result, started)


def answer_question(question, locale='zh-TW', house='HOUSE-A', mode='showroom',
                    store=None, transport=None, allowed_domains=None):
    """Run Relationship -> Reasoning -> Query generation/execution end to end."""
    started = time.monotonic()
    result = analyze_question(
        question, locale=locale, house=house, mode=mode, store=store,
        transport=transport, allowed_domains=allowed_domains)
    result['planElapsedMs'] = result.get('elapsedMs')
    if result['status'] != 'ready_for_query':
        result['elapsedMs'] = round((time.monotonic() - started) * 1000)
        return result
    catalog = build_catalog(store=store, house=house, mode=mode)
    schema_slice = select_schema_slice(catalog, result['intentPlan'], result['question'])
    query_stage = run_query_stage(
        result['question'], locale, result['intentPlan'], result['schemaPlan'],
        schema_slice, catalog, house, mode, store=store, transport=transport)
    result['stages']['query'] = {
        'attempts': query_stage.pop('attempts', []),
        'attemptCount': query_stage.get('attemptCount'),
        'retryCount': query_stage.get('retryCount'),
        'elapsedMs': query_stage.get('elapsedMs'),
        'finalQuery': query_stage.get('finalQuery'),
        'finalExplanation': query_stage.get('finalExplanation'),
    }
    for key in ('diagnostics',):
        if key in query_stage:
            result['stages']['query'][key] = query_stage[key]
    if query_stage.get('status') == 'answered':
        result['status'] = 'answered'
        result['message'] = query_stage['message']
        result['retryable'] = False
        result['answer'] = query_stage['answer']
        result['queryResult'] = query_stage['queryResult']
    elif query_stage.get('status') == 'no_data':
        result['status'] = 'no_data'
        result['message'] = query_stage['message']
        result['retryable'] = False
        result['failureStage'] = 'query'
        result['answer'] = query_stage['answer']
        if 'diagnostics' in query_stage:
            result['diagnostics'] = query_stage['diagnostics']
    else:
        result['status'] = query_stage['status']
        result['message'] = query_stage['message']
        result['retryable'] = query_stage.get('retryable', False)
        result['failureStage'] = query_stage.get('failureStage', 'query')
    result['elapsedMs'] = round((time.monotonic() - started) * 1000)
    return result
