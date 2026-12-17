"""Ask the running KG service the same question on both engines."""
import json, sys, urllib.request

if len(sys.argv) < 2:
    print('usage: python ask.py "question" [HOUSE-A|HOUSE-B]')
    raise SystemExit(1)
question, house = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'HOUSE-A'
for engine in ('kg', 'vector'):
    body = json.dumps({'question': question, 'houseId': house, 'engine': engine}).encode('utf-8')
    request = urllib.request.Request('http://127.0.0.1:8765/api/rag/chat', body, {'Content-Type': 'application/json'})
    try:
        result = json.load(urllib.request.urlopen(request, timeout=120))
    except Exception as error:
        print(f'\n=== {engine} ERROR: {error}')
        continue
    print(f"\n=== {engine} [{result.get('status')}] {result.get('latencyMs')}ms")
    if result.get('candidates'):
        print('candidates:', ', '.join(c['id'] for c in result['candidates'][:5]))
    print(result.get('message', ''))
    for i, citation in enumerate(result.get('citations') or [], 1):
        print(f"[{i}] {citation.get('id')}")
