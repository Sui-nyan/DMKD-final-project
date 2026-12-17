"""Flat vector RAG demo path: cosine top-k over baked chunks, no entity resolution.

Chunks come from runtime/document-index.json and still pass the shared release
filter, so the comparison is retrieval shape (flat semantic vs graph-resolved),
not a claim that vector RAG needs no knowledge base.
"""
import json, math, os, time, urllib.request
from pathlib import Path
from domain import ROOT

INDEX = ROOT / 'vector-index.json'
PARTIAL = ROOT / 'vector-index.partial.json'
CHUNK_INDEX = ROOT / 'runtime/document-index.json'
EMBED_MODEL = 'gemini-embedding-001'
DIM = 256
BATCH = 100

def _request(texts, task_type, dim, key, timeout):
    if len(texts) == 1 and task_type == 'RETRIEVAL_QUERY':
        url = f'https://generativelanguage.googleapis.com/v1beta/models/{EMBED_MODEL}:embedContent'
        body = {'model': 'models/' + EMBED_MODEL, 'content': {'parts': [{'text': texts[0]}]},
                'taskType': task_type, 'outputDimensionality': dim}
    else:
        url = f'https://generativelanguage.googleapis.com/v1beta/models/{EMBED_MODEL}:batchEmbedContents'
        body = {'requests': [{'model': 'models/' + EMBED_MODEL, 'content': {'parts': [{'text': t}]},
                              'taskType': task_type, 'outputDimensionality': dim} for t in texts]}
    return urllib.request.Request(url, data=json.dumps(body, ensure_ascii=False).encode('utf-8'),
                                  headers={'Content-Type': 'application/json', 'x-goog-api-key': key}, method='POST')

def _values(raw, expected):
    embeddings = raw.get('embeddings')
    if embeddings is None and 'embedding' in raw:
        embeddings = [raw['embedding']]
    if not isinstance(embeddings, list) or len(embeddings) != expected:
        raise ValueError('Invalid embedding response')
    values = []
    for item in embeddings:
        vector = item.get('values') if isinstance(item, dict) else None
        if not isinstance(vector, list) or len(vector) != DIM:
            raise ValueError('Invalid embedding dimension')
        values.append(vector)
    return values

def configure():
    from gemini_client import config
    c = config()
    if not c['key']:
        raise ValueError('missing_api_key')
    return {'key': c['key'], 'timeout': min(c['timeout'], 30)}

def _is_key_name(name):
    return name in {'GEMINI_API_KEY', 'GOOGLE_API_KEY', 'GOOGLE_GENERATIVE_AI_API_KEY'} or (
        name.startswith('GEMINI_API_KEY_') and name[len('GEMINI_API_KEY_'):].isdigit())

def _keys():
    keys = []
    def add(value):
        value = value.strip().strip('"').strip("'")
        if value and not value.startswith(('YOUR_', 'PASTE_')) and value not in keys:
            keys.append(value)
    for name in sorted(os.environ):
        if _is_key_name(name):
            add(os.environ[name])
    for path in (ROOT / '.env.local', ROOT / '.env'):
        if path.exists():
            for line in path.read_text('utf-8-sig').splitlines():
                line = line.strip()
                if '=' in line and not line.startswith('#'):
                    name, value = line.split('=', 1)
                    name = name.strip()
                    if _is_key_name(name):
                        add(value)
    if not keys:
        raise ValueError('missing_api_key')
    return keys

def _post_batch(batch, keys, timeout, embedded, cursor, state, attempts=40):
    import urllib.error
    used_up = state['usedUp']
    huge = state['huge']
    tried = set()
    def live_from(start):
        for offset in range(len(keys)):
            idx = (start + offset) % len(keys)
            if idx not in used_up:
                return idx
        return None
    for attempt in range(attempts):
        idx = live_from(cursor['i'])
        if idx is None:
            print(json.dumps({'all_keys_used_up': True, 'embedded': embedded}), flush=True)
            raise SystemExit(1)
        try:
            with urllib.request.urlopen(_request([x['text'] for x in batch], 'RETRIEVAL_DOCUMENT', DIM, keys[idx], timeout), timeout=timeout) as response:
                cursor['i'] = idx + 1
                return json.load(response)
        except urllib.error.HTTPError as error:
            if error.code not in {429, 500, 502, 503, 504} or attempt == attempts - 1:
                raise
            if error.code == 429:
                tried.add(idx)
                if any(i not in used_up and i not in tried for i in range(len(keys))):
                    cursor['i'] = idx + 1
                    error.close()
                    continue
                tried.clear()
            retry = error.headers.get('Retry-After') if error.headers else None
            wait = int(retry) if retry and retry.isdigit() else None
            source = 'retry-after' if wait is not None else None
            if wait is None:
                try:
                    payload = json.loads(error.read().decode('utf-8', 'replace'))
                    for detail in payload.get('error', {}).get('details', []):
                        delay = detail.get('retryDelay') if isinstance(detail, dict) else None
                        if isinstance(delay, str) and delay.endswith('s') and delay[:-1].replace('.', '', 1).isdigit():
                            wait = math.ceil(float(delay[:-1]))
                            source = 'retryDelay'
                            break
                except (ValueError, OSError):
                    pass
            if wait is None:
                wait = min(30, 10 * ((attempt // max(1, len(keys))) + 1))
            raw_wait = wait
            if raw_wait > 10000:
                huge[idx] = huge.get(idx, 0) + 1
                if huge[idx] >= 2:
                    used_up.add(idx)
                    print(json.dumps({'key_used_up': idx, 'retryDelaySeconds': raw_wait, 'embedded': embedded}), flush=True)
                    if live_from(0) is None:
                        print(json.dumps({'all_keys_used_up': True, 'embedded': embedded}), flush=True)
                        raise SystemExit(1)
                    cursor['i'] = idx + 1
                    error.close()
                    continue
            wait = min(wait, 60)  # huge retryDelay values were stale on probe; retry after a minute instead of sleeping hours
            cursor['i'] = idx + 1
            print(json.dumps({'rate_limited': error.code, 'keyIndex': idx, 'delaySource': source, 'retryDelaySeconds': raw_wait, 'waitSeconds': wait, 'embedded': embedded}), flush=True)
            time.sleep(wait)
            error.close()

def build():
    chunks = json.loads(CHUNK_INDEX.read_text(encoding='utf-8'))['chunks']
    ids = {x['id'] for x in chunks}
    keys = _keys()
    c = configure()
    timeout = c['timeout']
    records = []
    if PARTIAL.exists():
        saved = json.loads(PARTIAL.read_text(encoding='utf-8'))
        if saved.get('model') == EMBED_MODEL and saved.get('dim') == DIM:
            records = [r for r in saved.get('chunks', []) if r.get('id') in ids and len(r.get('vector', [])) == DIM]
    done = {r['id'] for r in records}
    pending = [x for x in chunks if x['id'] not in done]
    cursor = {'i': 0}
    state = {'usedUp': set(), 'huge': {}}
    print(json.dumps({'resumed': len(done), 'remaining': len(pending), 'keys': len(keys), 'timeoutSeconds': timeout}), flush=True)
    for start in range(0, len(pending), BATCH):
        batch = pending[start:start + BATCH]
        raw = _post_batch(batch, keys, timeout, len(records), cursor, state)
        for chunk, vector in zip(batch, _values(raw, len(batch))):
            records.append({'id': chunk['id'], 'houseId': chunk['houseId'], 'vector': [round(v, 6) for v in vector]})
        PARTIAL.write_text(json.dumps({'model': EMBED_MODEL, 'dim': DIM, 'chunks': records}, ensure_ascii=False), encoding='utf-8')
        print(json.dumps({'embedded': len(records), 'total': len(chunks)}), flush=True)
    if any(r['id'] not in ids or len(r['vector']) != DIM or not any(r['vector']) for r in records) or len(records) != len(chunks):
        raise ValueError('Vector index self-check failed')
    INDEX.write_text(json.dumps({'model': EMBED_MODEL, 'dim': DIM, 'chunks': records}, ensure_ascii=False), encoding='utf-8')
    PARTIAL.unlink(missing_ok=True)
    print(json.dumps({'indexedChunks': len(records), 'dim': DIM, 'path': str(INDEX)}), flush=True)

def _cosine(a, b):
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    return sum(x * y for x, y in zip(a, b)) / (na * nb) if na and nb else 0.0

def retrieve_vector(question, house, k=5, mode='showroom', transport=None, index=None):
    from model_transport import request_json
    from retrieval import visible
    if index is None:
        if not INDEX.exists():
            raise FileNotFoundError('Vector index not built; run vector_rag.py build')
        index = json.loads(INDEX.read_text(encoding='utf-8'))
    if index.get('model') != EMBED_MODEL or index.get('dim') != DIM:
        raise ValueError('Vector index model or dimension mismatch; rebuild it')
    c = configure()
    raw, _ = request_json(_request([question], 'RETRIEVAL_QUERY', index['dim'], c['key'], c['timeout']), c['timeout'], transport)
    query = _values(raw, 1)[0]
    chunks = [x for x in json.loads(CHUNK_INDEX.read_text(encoding='utf-8'))['chunks'] if x['houseId'] == house]
    allowed = {x['id']: x for x in visible(chunks, house, mode)}
    scored = []
    for row in index['chunks']:
        chunk = allowed.get(row['id'])
        if chunk and row['houseId'] == house:
            scored.append((_cosine(query, row['vector']), chunk))
    scored.sort(key=lambda pair: (-pair[0], pair[1]['id']))
    top = [{**chunk, 'score': round(score, 6)} for score, chunk in scored[:max(1, min(20, k))]]
    return {'houseId': house, 'retrievalMethod': 'gemini-embedding-001 cosine top-k (flat)', 'chunks': top}

def vector_chat(question, house='HOUSE-A', mode='showroom', use_llm=True, transport=None, index=None):
    from publication import MODES
    from kg_store import ensure_snapshot
    from gemini_client import select
    from evidence_trace import build_trace
    started = time.monotonic()
    if not isinstance(question, str) or not question.strip() or len(question) > 2000:
        raise ValueError('Question must contain 1–2000 characters')
    if mode not in MODES: raise ValueError('Invalid publication mode')
    if house not in {'HOUSE-A', 'HOUSE-B'}: raise ValueError('Unknown house')
    question = question.strip()
    ensure_snapshot()
    base = {'pipelineVersion': 'vector-demo-v1', 'conversationId': None, 'houseId': house, 'sceneId': None,
            'publicationMode': mode, 'retrievalBackend': 'gemini-embedding-001 cosine top-k',
            'retrievalMethod': 'gemini-embedding-001 cosine top-k (flat)', 'embeddingUsed': True,
            'citations': [], 'generation': {'used': False, 'provider': 'gemini'}, 'routes': [],
            'queryUnderstanding': {}, 'candidates': [], 'object': None, 'withheldFields': []}
    steps = []

    def finish(result):
        result.setdefault('generation', {'used': False, 'provider': 'gemini', 'reason': 'not_invoked_for_this_result'})
        result['evidenceTrace'] = build_trace(result, steps)
        result['latencyMs'] = round((time.monotonic() - started) * 1000)
        return {**base, **result}

    try:
        retrieved = retrieve_vector(question, house, mode=mode, transport=transport, index=index)
    except FileNotFoundError as error:
        steps.append({'stage': 'retrieval', 'label': '向量檢索未執行', 'elapsedMs': 0, 'details': {'reason': str(error)}})
        return finish({'status': 'service_unavailable', 'failureStage': 'vector_index_missing',
                       'message': '向量索引尚未建立，請先執行 python vector_rag.py build。',
                       'generation': {'used': False, 'provider': 'gemini', 'reason': 'vector_index_missing'}})
    except ValueError as error:
        reason = str(error)
        service = reason in {'missing_api_key'}
        steps.append({'stage': 'retrieval', 'label': '向量檢索未執行', 'elapsedMs': 0, 'details': {'reason': reason}})
        return finish({'status': 'service_unavailable' if service else 'processing_error',
                       'failureStage': 'query_embedding', 'message': '向量檢索無法執行：' + reason,
                       'generation': {'used': False, 'provider': 'gemini', 'reason': reason}})
    except OSError as error:
        from service_errors import classify
        generation = classify(error, 'query_embedding', round((time.monotonic() - started) * 1000), 30)
        steps.append({'stage': 'retrieval', 'label': '向量檢索失敗', 'elapsedMs': generation.get('elapsedMs', 0),
                      'details': {'reason': generation.get('reason')}})
        return finish({'status': 'service_unavailable', 'failureStage': 'query_embedding', 'retryable': generation.get('retryable', True),
                       'message': '向量檢索服務連線失敗，請稍後重試。', 'generation': generation})
    chunks = retrieved['chunks']
    steps.append({'stage': 'retrieval', 'label': '平鋪向量檢索同屋可發布片段', 'elapsedMs': round((time.monotonic() - started) * 1000),
                  'details': {'method': retrieved['retrievalMethod'], 'chunkIds': [c['id'] for c in chunks]}})
    if not chunks:
        return finish({'status': 'insufficient_evidence', 'message': '目前沒有符合此模式的資料，無法確認這項資訊。'})
    evidence = [{'id': c['id'], 'houseId': house, 'objectId': c.get('objectId'), 'kind': 'chunk',
                 'text': c['text'], 'sourceId': c.get('sourceId'), 'locator': c.get('locator')} for c in chunks]
    chosen = None
    generation = {'used': False, 'provider': 'gemini', 'reason': 'disabled_for_request'}
    if use_llm:
        chosen, generation = select(question, evidence, transport=transport, allow_empty=True)
    if chosen is None:
        chosen = [e['id'] for e in evidence]
    if not chosen:
        return finish({'status': 'insufficient_evidence', 'message': '目前未取得足以支持這項資訊的相關證據；這不代表整個知識圖譜都沒有資料。',
                       'generation': generation, 'retrievedChunkIds': [c['id'] for c in chunks]})
    steps.append({'stage': 'selection', 'label': '選取回答證據', 'elapsedMs': round((time.monotonic() - started) * 1000),
                  'details': {'offeredEvidenceIds': [e['id'] for e in evidence], 'selectedEvidenceIds': chosen,
                              'geminiUsed': bool(generation.get('used'))}})
    byid = {e['id']: e for e in evidence}
    selected = [byid[i] for i in chosen]
    lines = ['依向量檢索最相近的已發布片段：'] + [e['text'] + f' [{i}]' for i, e in enumerate(selected, 1)]
    return finish({'status': 'answered', 'message': '\n'.join(lines), 'citations': selected,
                   'generation': generation, 'retrievedChunkIds': [c['id'] for c in chunks]})

if __name__ == '__main__':
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == 'build':
        build()
    else:
        print('usage: python vector_rag.py build')
