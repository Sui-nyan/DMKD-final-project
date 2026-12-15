"""Exercise real HTTP handlers on a temporary localhost port."""
import json,threading,urllib.request,urllib.parse
from http.server import ThreadingHTTPServer
from app import Handler
from domain import ROOT

def run():
    tests={}
    with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server:
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        base='http://127.0.0.1:'+str(server.server_port)
        def get(path,parameters):
            with urllib.request.urlopen(base+path+'?'+urllib.parse.urlencode(parameters),timeout=25) as r:return json.load(r)
        try:
            for house in ['HOUSE-A','HOUSE-B']:
                result=get('/api/data',{'house':house})
                assert all(o['houseId']==house for o in result['objects']) and all(s['houseId']==house for s in result['scenes'])
                tests['review_data_scoped_'+house]=True
                result=get('/api/identity',{'house':house});assert all(r['houseId']==house for r in result['items'])
                tests['identity_scoped_'+house]=True
                result=get('/api/acceptance',{'house':house});assert result['results'] and all(r['houseId']==house for r in result['results'])
                tests['acceptance_scoped_'+house]=True
            p={'q':'使用','house':'HOUSE-A','object':'REC-F01'}
            assert get('/api/ask',{**p,'mode':'formal'})['status']=='insufficient_evidence';tests['formal_answer_gate']=True
            assert get('/api/ask',{**p,'mode':'showroom'})['status']=='scenario_answer';tests['showroom_defaults']=True
            result=get('/api/open-data/energy',{'house':'HOUSE-A','model':'TR-B1142GD','manufacturer':'大同綜合訊電股份有限公司'})
            assert result['matches'][0]['energyGrade']==1 and not result['installedProductConfirmed'];tests['real_open_data_query']=True
            assert get('/api/health',{})['persistent'];tests['persistent_store_health']=True
        finally:server.shutdown();thread.join(timeout=5)
    report={'passed':True,'checks':tests}
    (ROOT/'http-validation.json').write_text(json.dumps(report,indent=2),'utf-8')
    print(json.dumps({'passed':True,'httpChecks':len(tests)}))
if __name__=='__main__':run()
