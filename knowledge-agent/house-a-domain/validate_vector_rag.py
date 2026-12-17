"""Vector demo path checks with mocked transport; no live API call."""
import json, os
import kg_store
import vector_rag

os.environ['GEMINI_API_KEY'] = 'TEST-ONLY-NOT-A-REAL-KEY'
os.environ['GEMINI_MODEL'] = 'test-model'
os.environ['RAG_USE_LLM'] = 'true'
kg_store.ensure_snapshot = lambda: None  # test reads the existing snapshot as-is

DIM = vector_rag.DIM
A_CONFIRMED = 'KP-A-S05-U02/valuation'
A_SHOWROOM = 'KP-A-S05-U02/maintenance'
B_CONFIRMED = 'KP-B-S02-K03/dimensions'

def unit(*head):
    return list(head) + [0.0] * (DIM - len(head))

INDEX = {'model': vector_rag.EMBED_MODEL, 'dim': DIM, 'chunks': [
    {'id': A_CONFIRMED, 'houseId': 'HOUSE-A', 'vector': unit(1.0)},
    {'id': A_SHOWROOM, 'houseId': 'HOUSE-A', 'vector': unit(0.0, 1.0)},
    {'id': B_CONFIRMED, 'houseId': 'HOUSE-B', 'vector': unit(1.0)},
]}

current = {'vector': unit(1.0)}

def fake(request, timeout):
    if ':embedContent' in request.full_url:
        return {'embedding': {'values': current['vector']}}
    body = json.loads(request.data)
    prompt = json.loads(body['contents'][0]['parts'][0]['text'])
    return {'candidates': [{'finishReason': 'STOP', 'content': {'parts': [
        {'text': json.dumps({'selected_ids': [prompt['evidence'][0]['id']]})}]}}]}

def failing(request, timeout):
    raise OSError('offline')

checks = {}

def check(name, value):
    assert value, name
    checks[name] = True

top = vector_rag.retrieve_vector('價格', 'HOUSE-A', mode='showroom', transport=fake, index=INDEX)['chunks']
check('top_chunk_by_cosine', top[0]['id'] == A_CONFIRMED and top[0]['score'] == 1.0)
check('house_isolation', all(c['id'] != B_CONFIRMED for c in top))

current['vector'] = unit(0.0, 1.0)
show = vector_rag.retrieve_vector('保養', 'HOUSE-A', mode='showroom', transport=fake, index=INDEX)['chunks']
formal = vector_rag.retrieve_vector('保養', 'HOUSE-A', mode='formal', transport=fake, index=INDEX)['chunks']
check('showroom_only_claim_visible_in_showroom', show[0]['id'] == A_SHOWROOM)
check('showroom_only_claim_withheld_in_formal', all(c['id'] != A_SHOWROOM for c in formal))

original_profiles = kg_store.profiles

def refuted(house, object_id=None):
    rows = original_profiles(house, object_id)
    return [{**row, 'status': 'refuted'} if row['assertionId'].endswith('valuation') or row['field'] == 'valuation' else row for row in rows]

kg_store.profiles = refuted
try:
    current['vector'] = unit(1.0)
    after = vector_rag.retrieve_vector('價格', 'HOUSE-A', mode='showroom', transport=fake, index=INDEX)['chunks']
    check('claim_refuted_after_bake_is_excluded', all(c['id'] != A_CONFIRMED for c in after))
finally:
    kg_store.profiles = original_profiles

current['vector'] = unit(1.0)
result = vector_rag.vector_chat('這個櫃子的估價是多少？', 'HOUSE-A', transport=fake, index=INDEX)
check('vector_chat_answers_with_citation', result['status'] == 'answered' and result['citations'][0]['id'] == A_CONFIRMED)
check('vector_chat_marks_engine', result['embeddingUsed'] is True and 'cosine top-k' in result['retrievalMethod'])
check('vector_chat_uses_selection', result['generation']['used'] is True)

failed = vector_rag.vector_chat('價格', 'HOUSE-A', transport=failing, index=INDEX)
check('embed_failure_is_service_unavailable', failed['status'] == 'service_unavailable' and failed['failureStage'] == 'query_embedding')

print(json.dumps({'checks': list(checks), 'passed': len(checks)}))
