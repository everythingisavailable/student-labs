"""Validated GEO metrics. Pending collection plans are NOT observations."""
import csv
import sys
from collections import defaultdict
from pathlib import Path

REQUIRED=('query_id','intent','system','run','status','brand_mentioned','brand_cited','claims_true','claims_false','claims_unknown')
def read_rows(path):
    with open(path,encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f)
        missing=set(REQUIRED)-set(reader.fieldnames or [])
        if missing:raise ValueError('Нет столбцов: '+', '.join(sorted(missing)))
        rows=list(reader)
    if not rows:raise ValueError('Таблица пуста: реальные наблюдения ещё не собраны')
    seen=set()
    for n,r in enumerate(rows,2):
        for k in ('query_id','intent','system','run'):
            if not r[k] or not r[k].strip():raise ValueError(f'Строка {n}: пустой {k}')
        if not r['run'].isdigit() or int(r['run'])<1:raise ValueError('run должен быть положительным целым')
        key=(r['query_id'],r['system'],int(r['run']))
        if key in seen:raise ValueError('Дубликат: '+str(key))
        seen.add(key)
        if r['status'] not in ('ok','error','unavailable'):raise ValueError('Неверный status')
        if r['status']=='ok':
            for k in ('brand_mentioned','brand_cited'):
                if r[k] not in ('0','1'):raise ValueError(k+' должен быть 0 или 1')
            for k in ('claims_true','claims_false','claims_unknown'):
                if not r[k].isdigit():raise ValueError(k+' должен быть неотрицательным целым')
        elif any(r[k] for k in REQUIRED[5:]):
            raise ValueError('У неуспешной попытки поля разметки должны быть пустыми')
    return rows

def pct(n,d):return round(100*n/d,1) if d else 'н/д'

def calculate(rows):
    groups=defaultdict(list)
    for r in rows:
        phase='основной' if int(r['run'])==1 else 'повтор'
        brand='брендовые' if r['query_id'].startswith('N') else 'небрендовые'
        for segment in (r['intent'],brand,'ИТОГО'):
            groups[(r['system'],phase,segment)].append(r)
    result=[]
    for (system,phase,segment),items in sorted(groups.items()):
        ok=[r for r in items if r['status']=='ok']
        counts={k:sum(int(r[k]) for r in ok) for k in REQUIRED[5:]}
        claims=sum(counts[k] for k in ('claims_true','claims_false','claims_unknown'))
        result.append({'system':system,'phase':phase,'segment':segment,'attempts':len(items),'successful':len(ok),
            'mentions':counts['brand_mentioned'],'owned_citations':counts['brand_cited'],
            'claims':claims,**{k:counts[k] for k in ('claims_true','claims_false','claims_unknown')},
            'mention_rate_pct':pct(counts['brand_mentioned'],len(ok)),
            'owned_citation_rate_pct':pct(counts['brand_cited'],len(ok)),
            'verified_claims_pct':pct(counts['claims_true'],claims),
            'false_claims_pct':pct(counts['claims_false'],claims),
            'completion_pct':pct(len(ok),len(items))})
    return result

def main():
    if len(sys.argv)<2:raise SystemExit('python scripts/geo_audit.py data/responses.csv [results/summary.csv]')
    rows=calculate(read_rows(sys.argv[1]));out=Path(sys.argv[2]) if len(sys.argv)>2 else Path('summary.csv')
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    for row in rows:
        if row['segment']=='ИТОГО':print(row)
if __name__=='__main__':main()
