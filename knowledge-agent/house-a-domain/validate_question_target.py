"""Question-first targeting: no object preselection; no live LLM calls."""
import json,threading,urllib.request
from http.server import ThreadingHTTPServer
from rag import converse
from app import Handler
checks=0
def check(value):
    global checks
    assert value
    checks+=1
r=converse('烤箱的尺寸是多少？',use_llm=False)
check(r['selection']['object']['id']=='REC-E01')
check(r['selection']['scenes']==[{'id':'A-SC01','label':'接待廳'}])
check(r['selection']['viewingSceneId'] is None)
f=converse('它的價格呢？',conversation_id=r['conversationId'],use_llm=False)
check(f['object']['id']=='REC-E01')
f=converse('冰箱怎麼使用？',conversation_id=f['conversationId'],use_llm=False)
check(f['object']['id']=='REC-FR01')
r=converse('接待廳的櫃子尺寸多少？',conversation_id=f['conversationId'],use_llm=False)
check(r['status']=='answered' and len(r['candidates'])==6 and r['selection']['status']=='ambiguous' and r['selection']['object'] is None)
f=converse('1',conversation_id=r['conversationId'],use_llm=False)
check(f['object']['id']==r['candidates'][0]['id'])
f2=converse('價格呢？',conversation_id=f['conversationId'],use_llm=False)
check(f2['object']['id']==f['object']['id'])
r=converse('房屋B廚房的櫃子尺寸多少？',conversation_id=f['conversationId'],use_llm=False)
check(r['houseId']=='HOUSE-B' and all(c['houseId']=='HOUSE-B' for c in r.get('candidates',[])))
r=converse('房屋A和房屋B的烤箱尺寸？',use_llm=False)
check(r['status']=='clarify_scope' and r['selection']['object'] is None)
r=converse('這裡看不到烤箱，要去哪個場景？',scene='A-SC05',use_llm=False)
check(r['selection']['viewingSceneId']=='A-SC05' and r['selection']['scenes'][0]['id']=='A-SC01')
check(r['status']=='scene_navigation')
r=converse('烤箱旁收納高櫃的尺寸？',use_llm=False)
check(r['object']['id']=='REC-C07')
r=converse('未知的機器人尺寸？',conversation_id=r['conversationId'],use_llm=False)
check(r.get('object',{}).get('id')!='REC-C07')
server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
try:
    request=urllib.request.Request(f'http://127.0.0.1:{server.server_port}/api/rag/chat',data=json.dumps({'question':'冰箱的尺寸多少？','useLlm':False}).encode(),headers={'Content-Type':'application/json'})
    result=json.load(urllib.request.urlopen(request))
    check(result['selection']['object']['id']=='REC-FR01')
finally:server.shutdown();server.server_close()
print(json.dumps({'passed':True,'checks':checks,'liveLlmUsed':False}))
