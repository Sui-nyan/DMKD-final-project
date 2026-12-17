import json,unittest
from spatial_scope import scoped_objects,ordered_components
from structured_output import validated_request
class ArchitectureTests(unittest.TestCase):
 def test_equal_candidates_are_not_arbitrarily_selected(self):
  from candidate_policy import choose
  objects=[{'id':'C1','label':'左櫃','aliases':['收納櫃']},{'id':'C2','label':'右櫃','aliases':['收納櫃']}]
  found,meta=choose('收納櫃尺寸',objects)
  self.assertEqual(found,objects);self.assertEqual(meta['strategy'],'list_or_clarify')
 def test_explicit_best_match_has_reason_and_alternatives(self):
  from candidate_policy import choose
  objects=[{'id':'C1','label':'左側收納櫃','aliases':['收納櫃']},{'id':'C2','label':'右側收納櫃','aliases':['收納櫃']}]
  found,meta=choose('左側收納櫃尺寸',objects)
  self.assertEqual(found,[objects[0]]);self.assertEqual(meta['alternativeIds'],['C2'])
  self.assertEqual(meta['matchedText'],'左側收納櫃')
 def test_scene_is_membership(self):
  data={'scenes':[{'id':'S','label':'Kitchen','houseId':'H'}],'observations':[{'houseId':'H','sceneId':'S','objectId':'C'}]}
  self.assertEqual(scoped_objects({'scene_scope':'Kitchen'},data,'H',None),('S',{'C'}))
 def test_sibling_order_and_missing_evidence(self):
  objects=[{'id':str(i),'houseId':'H','partOf':'P','verticalOrder':i} for i in [3,1,2]]
  plan={'ordinal':{'axis':'vertical','index':2,'direction':'ascending'}}
  self.assertEqual([o['id'] for o in ordered_components(plan,objects,{'objects':objects},'H')],['2'])
  self.assertEqual(ordered_components(plan,[{'id':'X','partOf':'P'}],{},'H'),[])
 def test_repair_receives_concrete_error(self):
  requests=[]
  def transport(req,timeout):
   requests.append(json.loads(req.data));value={} if len(requests)==1 else {'ok':True}
   return {'candidates':[{'content':{'parts':[{'text':json.dumps(value)}]}}]}
  def validate(value):
   if 'ok' not in value:raise ValueError('ok: required boolean')
   return value
  value,raw,count,errors=validated_request({'contents':[]},{'timeout':10,'model':'test','key':'test'},transport,validate)
  self.assertEqual(value,{'ok':True});self.assertEqual(count,2)
  self.assertIn('ok: required boolean',requests[1]['contents'][-1]['parts'][0]['text'])
 def test_repair_is_bounded(self):
  calls=[]
  def transport(req,timeout):
   calls.append(1);return {'candidates':[{'content':{'parts':[{'text':'{}'}]}}]}
  def reject(value):raise ValueError('missing field')
  with self.assertRaises(ValueError):validated_request({'contents':[]},{'timeout':10,'model':'test','key':'test'},transport,reject)
  self.assertEqual(len(calls),2)
 def test_optional_plan_fields_are_not_required_in_schema(self):
  from query_understanding import plan_schema,OPTIONAL_KEYS
  schema=plan_schema(['cabinet','object'],['dimensions'])
  self.assertTrue(set(schema['required']).isdisjoint(OPTIONAL_KEYS))
if __name__=='__main__':unittest.main()
