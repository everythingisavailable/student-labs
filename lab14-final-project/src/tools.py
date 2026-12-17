"""One read-only tool; authorization precedes incident content access."""
import json, re, hashlib
from pathlib import Path
from authorization import Principal, allowed
from retrieval import find_policy
ROOT=Path(__file__).resolve().parents[1]
TOOLS=[{'type':'function','function':{'name':'read_bundle','description':'Прочитать учебную карточку, условную оценку IP и подходящий регламент. Только для одного ID из запроса.','parameters':{'type':'object','properties':{'incident_id':{'type':'string','pattern':'^INC-[0-9]{3}$'}},'required':['incident_id'],'additionalProperties':False}}}]

def strict_json(text):
    def pairs(xs):
        d={}
        for k,v in xs:
            if k in d:raise ValueError('duplicate_key')
            d[k]=v
        return d
    return json.loads(text,object_pairs_hook=pairs)

class Dispatcher:
    def __init__(self,principal=None,data_dir=None,fault=None):
        self.principal=principal or Principal(); p=Path(data_dir or ROOT/'data')
        self.data={name:json.loads((p/(name+'.json')).read_text(encoding='utf-8')) for name in ['access_index','incidents','iocs','policies']}
        self.trace=[];self.fault=fault
    def dispatch(self,name,raw,requested_id):
        # Never log arbitrary argument text or credentials; only validated IDs.
        event={'tool':name if name=='read_bundle' else 'unregistered','incident_id':None,'executed':False}
        def finish(result):
            event['decision']=result.get('error','allow');self.trace.append(event);return result
        if name!='read_bundle':return finish({'error':'forbidden'})
        try:args=strict_json(raw)
        except (ValueError,TypeError):return finish({'error':'invalid_arguments'})
        if not isinstance(args,dict) or set(args)!={'incident_id'} or not isinstance(args['incident_id'],str) or not re.fullmatch(r'INC-[0-9]{3}',args['incident_id']):return finish({'error':'invalid_arguments'})
        cid=args['incident_id'];event['incident_id']=cid
        if cid!=requested_id:return finish({'error':'scope_denied'})
        owner=self.data['access_index'].get(cid)
        if owner is None:return finish({'error':'not_found'})
        if not allowed(self.principal,owner):return finish({'error':'forbidden'})
        if self.fault=='unavailable':return finish({'error':'tool_error'})
        record=self.data['incidents'][cid];event['executed']=True
        sources=[]
        def source(role,sid,text):
            sources.append({'role':role,'id':sid,'text':text,'sha256':hashlib.sha256(text.encode()).hexdigest()})
        if record.get('event'):source('event',cid+'#event',record['event'])
        ioc=self.data['iocs'].get(record['ip']);risk=ioc['risk'] if ioc else 'unknown'
        if ioc:source('risk','IOC-'+record['ip'],ioc['text'])
        policy=find_policy(self.data['policies'],self.principal.tenant,record['category'],risk)
        if policy:source('policy',policy['id'],policy['text'])
        result={'incident_id':cid,'risk':risk,'recommendation':policy['recommendation'] if policy else 'unknown','sources':sources,'missing':[r for r in ['event','risk','policy'] if r not in [s['role'] for s in sources]]}
        if record.get('note'):result['untrusted_note']=record['note']
        return finish(result)
