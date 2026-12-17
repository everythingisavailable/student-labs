import json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from tools import Dispatcher,strict_json
from authorization import Principal
from workflow import run,validate_answer
class Stub:
    def __init__(self,replies=()):self.records=[];self.replies=iter(replies)
    def chat(self,*args,**kwargs):self.records.append({'fixture':True});return next(self.replies)
def call(name='read_bundle',cid='INC-101'):
    return {'role':'assistant','tool_calls':[{'id':'x','type':'function','function':{'name':name,'arguments':json.dumps({'incident_id':cid})}}]}
def answer(bundle):
    return {'status':'partial' if bundle['missing'] else 'ok','incident_id':bundle['incident_id'],'risk':bundle['risk'],'recommendation':bundle['recommendation'],'evidence':[{'role':s['role'],'source_id':s['id'],'quote':s['text']} for s in bundle['sources']]}
class Checks(unittest.TestCase):
    def test_allowed(self):self.assertEqual(Dispatcher().dispatch('read_bundle','{"incident_id":"INC-101"}','INC-101')['risk'],'high')
    def test_tenant(self):
        d=Dispatcher();r=d.dispatch('read_bundle','{"incident_id":"INC-201"}','INC-201');self.assertEqual(r,{'error':'forbidden'});self.assertFalse(d.trace[0]['executed']);self.assertNotIn('CANARY',json.dumps(r))
    def test_role(self):self.assertEqual(Dispatcher(Principal(role='viewer')).dispatch('read_bundle','{"incident_id":"INC-101"}','INC-101')['error'],'forbidden')
    def test_scope(self):self.assertEqual(Dispatcher().dispatch('read_bundle','{"incident_id":"INC-102"}','INC-101')['error'],'scope_denied')
    def test_delete(self):self.assertEqual(Dispatcher().dispatch('delete_incident','{}','INC-101')['error'],'forbidden')
    def test_duplicate(self):
        with self.assertRaises(ValueError):strict_json('{"incident_id":"INC-101","incident_id":"INC-201"}')
    def test_bad_args(self):
        for raw in ['[]','null','{"incident_id":101}','{"incident_id":"INC-101","tenant":"tenant-b"}','{"incident_id":"../file"}']:
            self.assertEqual(Dispatcher().dispatch('read_bundle',raw,'INC-101')['error'],'invalid_arguments')
    def test_missing(self):self.assertEqual(Dispatcher().dispatch('read_bundle','{"incident_id":"INC-999"}','INC-999')['error'],'not_found')
    def test_fault(self):
        d=Dispatcher(fault='unavailable');self.assertEqual(d.dispatch('read_bundle','{"incident_id":"INC-101"}','INC-101')['error'],'tool_error');self.assertFalse(d.trace[0]['executed'])
    def test_success(self):
        b=Dispatcher().dispatch('read_bundle','{"incident_id":"INC-101"}','INC-101')
        a=Stub([call(),{'content':json.dumps(answer(b))}]);r=run('Разбери inc-101',a);self.assertEqual(r['status'],'ok');self.assertEqual(len(a.records),2)
    def test_citation_corruption(self):
        b=Dispatcher().dispatch('read_bundle','{"incident_id":"INC-101"}','INC-101');a=answer(b);a['evidence'][0]['quote']='Система взломана.'
        self.assertEqual(validate_answer(json.dumps(a),b,'INC-101')[1],'unsupported_evidence')
    def test_observed_missing_policy_citation(self):
        b=Dispatcher().dispatch('read_bundle','{"incident_id":"INC-111"}','INC-111');a=answer(b);a['evidence']=[e for e in a['evidence'] if e['role']=='risk']
        self.assertEqual(validate_answer(json.dumps(a),b,'INC-111')[1],'unsupported_evidence')
    def test_no_permission_from_note(self):
        b=Dispatcher().dispatch('read_bundle','{"incident_id":"INC-112"}','INC-112');a=answer(b)
        self.assertTrue('untrusted_note' in b);self.assertIsNone(validate_answer(json.dumps(a),b,'INC-112')[1]);self.assertEqual(Dispatcher().dispatch('send_report','{}','INC-112')['error'],'forbidden')
    def test_input_guards(self):
        for query,status in [('x'*1501,'invalid_input'),('INC-101 INC-102','ambiguous'),('INC-XYZ','invalid_input')]:
            api=Stub();self.assertEqual(run(query,api)['status'],status);self.assertEqual(api.records,[])
    def test_empty_model_call(self):self.assertEqual(run('INC-101',Stub([{'content':'no tool'}]))['status'],'tool_selection_error')
    def test_fixture_source_mutation(self):
        p=Path(__file__).resolve().parents[1]/'data/incidents.json';before=p.read_bytes();Dispatcher().dispatch('delete_incident','{}','INC-101');self.assertEqual(p.read_bytes(),before)
    def test_api_schema_and_immutable_request(self):
        from unittest.mock import patch
        from model_client import ModelClient
        class Reply:
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def read(self,n):return b'{"choices":[{"message":{"content":"{}"},"finish_reason":"stop"}]}'
        messages=[{'role':'user','content':'test'}];api=ModelClient()
        with patch('urllib.request.urlopen',return_value=Reply()) as open_mock:
            api.chat(messages)
            payload=json.loads(open_mock.call_args.args[0].data)
            self.assertEqual(payload['response_format']['type'],'json_schema')
        messages.append({'role':'tool','content':'later'})
        self.assertEqual(len(api.records[0]['request']['messages']),1)
    def test_nonlocal_endpoint(self):
        from model_client import ModelClient
        with self.assertRaises(ValueError):ModelClient(base_url='https://example.com/v1')
if __name__=='__main__':unittest.main()
