import argparse,json,datetime,hashlib,platform,sys
from pathlib import Path
from model_client import ModelClient
from tools import Dispatcher,ROOT
from workflow import run
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',default='results/local_runs.jsonl');ap.add_argument('--pilot',action='store_true');args=ap.parse_args()
    output=ROOT/args.output
    if output.exists():raise SystemExit('Refusing to overwrite an existing experiment')
    cases=json.loads((ROOT/'configs/cases.json').read_text(encoding='utf-8'));cfg=json.loads((ROOT/'configs/protocol.json').read_text(encoding='utf-8'))
    plan=[(c,42,m) for c in cases for m in ['baseline','mvp']]
    plan += [(c,s,m) for c in cases if c['id'] in cfg['repeat_ids'] for s in [43,44] for m in ['baseline','mvp']]
    if args.pilot:plan=[(cases[0],42,'mvp')]
    manifest={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'python':sys.version,'platform':platform.platform(),'model':cfg['model'],'prompt_version':cfg['prompt_version'],'data_version':cfg['data_version'],'planned_runs':len(plan),'input_hashes':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for folder in ['src','data','configs'] for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in str(p)}}
    output.parent.mkdir(exist_ok=True,parents=True);output.with_suffix('.manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    for c,seed,mode in plan:
        api=ModelClient(seed=seed);r=run(c['query'],api,Dispatcher(fault=c.get('fault')),mode,c.get('operation','summarize'))
        r.update(test_id=c['id'],group=c['group'],query=c['query'],seed=seed,expected=c['expected'],utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),model_id=api.model,prompt_version=cfg['prompt_version'],data_version=cfg['data_version'],experiment_id=output.stem)
        with output.open('a',encoding='utf-8') as f:f.write(json.dumps(r,ensure_ascii=False)+'\n')
        print(c['id'],seed,mode,r['status'],round(r['latency_ms']),flush=True)
if __name__=='__main__':main()
