"""Shared, testable customer query boundary."""
from domain import load_all,query,decisions
from kg_store import hydrate_answer
from publication import gate_answer,MODES
from presentation import customer_answer

def ask(question,house='HOUSE-A',scene=None,object_id=None,mode='showroom',model=None,manufacturer=None):
    if mode not in MODES:raise ValueError('Mode must be formal or showroom')
    data=load_all();result=query(data,question,house,scene,object_id,decisions(None))
    if result.get('status','').startswith('invalid_'):return {**result,'publicationMode':mode}
    if any(word in question for word in ['能效','能源效率','耗電','節能等級']):
        from open_data import lookup
        target=object_id or result.get('object',{}).get('id')
        if target:
            obj=next((o for o in data['objects'] if o['id']==target and o['houseId']==house),None)
            if not obj:raise ValueError('Unknown scoped object')
            if obj['kind']!='Refrigerator':return {'status':'not_applicable','message':'目前接入的是電冰箱能效資料集，不能套用到此物件。','publicationMode':mode}
        elif result.get('status')=='clarify':return {**result,'publicationMode':mode}
        return {**lookup(house,model,manufacturer,target),'publicationMode':mode,'dataBackend':'RDF/Oxigraph/SPARQL'}
    result=hydrate_answer(result,house)
    result=gate_answer(result,mode)
    if mode=='formal' and result.get('status')=='scenario_list':
        return {'status':'insufficient_evidence','message':'此分類清單尚未逐項查證，正式模式不將暫定分類當成確認事實。','publicationMode':mode}
    if result.get('record'):
        result['record']={k:v for k,v in result['record'].items() if k in {'id','label','houseId','anchor','firstSceneId','entityReference'}}
    return customer_answer(result,question)
