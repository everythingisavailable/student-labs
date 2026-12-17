import argparse,json
from model_client import ModelClient
from tools import Dispatcher
from workflow import run
def main():
    p=argparse.ArgumentParser(description='Учебный read-only SOC-помощник')
    p.add_argument('query');p.add_argument('--mode',choices=['baseline','mvp'],default='mvp');p.add_argument('--seed',type=int,default=42);p.add_argument('--trace-file')
    a=p.parse_args();result=run(a.query,ModelClient(seed=a.seed),Dispatcher(),a.mode)
    print(json.dumps({k:v for k,v in result.items() if k not in ['api_records','raw_answer']},ensure_ascii=False,indent=2))
    if a.trace_file:
        from pathlib import Path
        Path(a.trace_file).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
if __name__=='__main__':main()
