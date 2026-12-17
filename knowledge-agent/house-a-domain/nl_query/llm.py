"""Bounded structured Gemini call shared by NL->Query reasoning stages."""
import json
import os
import time
import urllib.request

from gemini_client import config
from service_errors import classify
from structured_output import validated_request

STAGE_TIMEOUT_ENV = {
    'relationship': 'NLQ_INTENT_TIMEOUT_SECONDS',
    'reasoning': 'NLQ_REASONING_TIMEOUT_SECONDS',
    'query': 'NLQ_QUERY_TIMEOUT_SECONDS',
}
DEFAULT_TIMEOUT = {'relationship': 30, 'reasoning': 45, 'query': 30}


def stage_timeout(stage):
    name = STAGE_TIMEOUT_ENV.get(stage)
    raw = os.environ.get(name) if name else None
    default = DEFAULT_TIMEOUT.get(stage, 30)
    try:
        seconds = int(raw) if raw else default
    except ValueError:
        seconds = default
    return max(5, min(120, seconds))


def call_structured(stage, system_instruction, payload, response_schema, validate, transport=None):
    started = time.monotonic()
    state = {'used': False, 'provider': 'gemini', 'role': stage}
    timeout = stage_timeout(stage)
    try:
        base = config()
    except ValueError as error:
        return None, {
            **state,
            'reason': 'invalid_model_configuration',
            'failureKind': 'configuration',
            'retryable': False,
            'error': str(error)[:200],
        }
    if not base['enabled'] or not base['key'] or not base['model']:
        reason = ('disabled' if not base['enabled'] else
                  'missing_api_key' if not base['key'] else 'missing_model')
        return None, {
            **state,
            'reason': reason,
            'failureKind': 'configuration',
            'retryable': False,
            'elapsedMs': round((time.monotonic() - started) * 1000),
            'timeoutSeconds': timeout,
        }
    cfg = {**base, 'timeout': timeout}
    body = {
        'systemInstruction': {'parts': [{'text': system_instruction}]},
        'contents': [{'role': 'user', 'parts': [{'text': json.dumps(payload, ensure_ascii=False)}]}],
        'generationConfig': {
            'responseMimeType': 'application/json',
            'temperature': 0,
            'maxOutputTokens': 3072,
            'responseSchema': response_schema,
        },
    }
    url = ('https://generativelanguage.googleapis.com/v1beta/models/' +
           cfg['model'] + ':generateContent')
    request = urllib.request.Request(
        url,
        data=json.dumps(body, ensure_ascii=False).encode('utf-8'),
        headers={'Content-Type': 'application/json', 'x-goog-api-key': cfg['key']},
        method='POST',
    )
    try:
        plan, raw, attempts, errors = validated_request(body, cfg, transport, validate)
        return plan, {
            **state,
            'used': True,
            'model': cfg['model'],
            'attemptCount': attempts,
            'validationErrors': errors,
            'elapsedMs': round((time.monotonic() - started) * 1000),
            'timeoutSeconds': timeout,
            'usage': {
                key: value for key, value in raw.get('usageMetadata', {}).items()
                if key in {'promptTokenCount', 'candidatesTokenCount', 'totalTokenCount'}
            },
        }
    except OSError as error:
        meta = classify(error, stage, round((time.monotonic() - started) * 1000), timeout)
        return None, {**state, **meta, 'role': stage}
    except (ValueError, KeyError, TypeError, IndexError) as error:
        return None, {
            **state,
            'reason': 'nlq_invalid_output',
            'failureKind': 'invalid_output',
            'retryable': True,
            'failureStage': stage,
            'validationErrors': [str(error)[:300]],
            'elapsedMs': round((time.monotonic() - started) * 1000),
            'timeoutSeconds': timeout,
        }
