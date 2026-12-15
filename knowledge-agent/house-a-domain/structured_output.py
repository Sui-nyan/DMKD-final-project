"""One initial response and at most one schema repair within one deadline."""
import json,time,urllib.request
from model_transport import request_json

def validated_request(body,config,transport,validate):
    started=time.monotonic();errors=[];attempts=0
    for turn in range(2):
        remaining=config['timeout'] if turn==0 else config['timeout']-(time.monotonic()-started)
        if remaining<=0:raise TimeoutError('Structured output deadline exceeded')
        req=urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/models/'+config['model']+':generateContent',data=json.dumps(body,ensure_ascii=False).encode(),headers={'Content-Type':'application/json','x-goog-api-key':config['key']},method='POST')
        raw,count=request_json(req,remaining,transport);attempts+=count
        try:
            first=raw.get('candidates',[{}])[0]
            if first.get('finishReason') not in {None,'STOP'}:raise ValueError('response.finishReason: incomplete output')
            text=''.join(p.get('text','') for p in first.get('content',{}).get('parts',[]) if not p.get('thought'))
            return validate(json.loads(text)),raw,attempts,errors
        except (ValueError,KeyError,TypeError,IndexError) as error:
            errors.append(str(error)[:300])
            if turn:raise ValueError('Schema validation failed after one repair: '+'; '.join(errors))
            body['contents'].append({'role':'user','parts':[{'text':'Previous output failed validation: '+errors[-1]+'. Return a corrected JSON object matching the supplied schema and original request.'}]})
