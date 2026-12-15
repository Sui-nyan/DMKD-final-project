"""Integration: broad model plans must not widen explicit spatial conditions."""
import json,os,unittest
from unittest.mock import patch
from rag import converse
class CandidateScopeTests(unittest.TestCase):
 def test_counter_variants_exclude_unrelated_cabinets(self):
  expected={'REC-C01','REC-C02','REC-C03'}
  for question in ['檯面上方收納櫃尺寸','台上櫃子尺寸','台面上方的收納櫃尺寸']:
   with self.subTest(question=question):
    result=converse(question,scene='A-SC01',use_llm=False)
    self.assertEqual({o['id'] for o in result.get('candidates',[])},expected)
    self.assertEqual({e['objectId'] for e in result['citations']},expected)
 def test_wrong_scene_does_not_expand_scope(self):
  result=converse('檯面上方收納櫃尺寸',scene='A-SC05',use_llm=False)
  self.assertFalse(result.get('candidates'));self.assertFalse(result['citations'])
 def test_broad_model_plan_is_constrained(self):
  plan={'intent':'facts','target_type':'cabinet','target_text':'櫃子','reference_type':'object','reference_text':'','relation':'none','position':'none','fields':['dimensions'],'use_previous':False,'clarification':''}
  def transport(req,timeout):return {'candidates':[{'content':{'parts':[{'text':json.dumps(plan)}]},'finishReason':'STOP'}]}
  with patch.dict(os.environ,{'GEMINI_API_KEY':'test','GEMINI_MODEL':'test','RAG_USE_LLM':'true'}):
   result=converse('台上櫃子尺寸',scene='A-SC01',plan_transport=transport)
  self.assertEqual({o['id'] for o in result['candidates']},{'REC-C01','REC-C02','REC-C03'})
  self.assertEqual(result['queryUnderstanding']['plan']['relation'],'above')
if __name__=='__main__':unittest.main()
