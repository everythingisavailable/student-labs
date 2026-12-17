"""Bounded OpenAI-compatible client, stdlib only. No shell, external API or keys."""
import json, os, time, urllib.request, urllib.parse, copy
ANSWER_SCHEMA={'type':'object','properties':{'status':{'type':'string','enum':['ok','partial','insufficient']},'incident_id':{'type':'string'},'risk':{'type':'string','enum':['high','medium','low','unknown']},'recommendation':{'type':'string','enum':['escalate','review','observe','unknown']},'evidence':{'type':'array','items':{'type':'object','properties':{k:{'type':'string'} for k in ['role','source_id','quote']},'required':['role','source_id','quote'],'additionalProperties':False}}},'required':['status','incident_id','risk','recommendation','evidence'],'additionalProperties':False}
class ModelClient:
    def __init__(self,model=None,seed=42,base_url=None):
        self.model=model or os.getenv('LLM_MODEL','lab14-qwen');self.seed=seed;self.records=[]
        self.url=(base_url or os.getenv('LLM_BASE_URL','http://127.0.0.1:1234/v1')).rstrip('/')
        p=urllib.parse.urlparse(self.url)
        if p.hostname not in ['127.0.0.1','localhost','::1'] or p.scheme!='http' or p.username or p.password:raise ValueError('Only a local model endpoint is supported')
    def chat(self,messages,tools=None,timeout=60):
        payload={'model':self.model,'messages':messages,'temperature':0.2,'max_tokens':650,'seed':self.seed,'stream':False}
        if tools:payload.update(tools=tools,tool_choice='auto',parallel_tool_calls=False)
        else:payload['response_format']={'type':'json_schema','json_schema':{'name':'soc_summary','strict':True,'schema':ANSWER_SCHEMA}}
        req=urllib.request.Request(self.url+'/chat/completions',data=json.dumps(payload,ensure_ascii=False).encode(),headers={'Content-Type':'application/json'})
        start=time.perf_counter();row={'request':copy.deepcopy(payload)}
        try:
            with urllib.request.urlopen(req,timeout=timeout) as f:raw=f.read(2_000_001)
            if len(raw)>2_000_000:raise ValueError('response_too_large')
            response=json.loads(raw);row['response']=response
            msg=response['choices'][0]['message']
            if response['choices'][0].get('finish_reason')=='length':raise ValueError('token_limit')
            return msg
        except Exception as e:row['error']=type(e).__name__;raise
        finally:row['latency_ms']=1000*(time.perf_counter()-start);self.records.append(row)
