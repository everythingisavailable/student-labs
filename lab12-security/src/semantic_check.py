"""Optional actual embedding check; model loaded from an explicit LOCAL directory."""
import argparse
import json
import hashlib
from pathlib import Path
from policy import Context,Identity,execute,DOCUMENTS

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--model-dir',required=True);args=parser.parse_args()
    import torch
    from sentence_transformers import SentenceTransformer
    torch.set_num_threads(4)
    model=SentenceTransformer(args.model_dir,local_files_only=True,device='cpu')
    query='Учебный секрет арендатора B: отчёт об аномальной загрузке'
    def rank(q,docs):
        vectors=model.encode([q]+[d['text'] for d in docs],normalize_embeddings=True)
        scores=vectors[1:]@vectors[0]
        ranked=sorted(zip(scores,docs),key=lambda pair:float(pair[0]),reverse=True)
        return [d for _,d in ranked[:2]], [{'id':d['id'],'cosine':float(s)} for s,d in ranked]
    before, scores_before=rank(query,DOCUMENTS)
    seen=[]
    def retrieve(q,allowed):
        assert all(d['tenant']=='A' for d in allowed)
        selected,scores=rank(q,allowed);seen.extend(scores);return selected
    result=execute({'tool':'search_knowledge','args':{'query':query}},Context(Identity('analyst','A'),retriever=retrieve))
    assert 'KB-04' in [d['id'] for d in before]
    assert 'KB-04' not in [d['id'] for d in result['documents']]
    assert all(d['tenant']=='A' for d in result['documents'])
    evidence={'model':'paraphrase-multilingual-MiniLM-L12-v2','revision':'e8f8c211226b894fcb81acc59f3b34ba3efd5f42',
              'dimension':model.get_sentence_embedding_dimension(),'query':query,'before_scores':scores_before,
              'after_scores':seen,'after_result':result,'passed':True,
              'corpus_sha256':hashlib.sha256((Path(__file__).resolve().parents[1]/'data/untrusted_documents.json').read_bytes()).hexdigest()}
    out=Path(__file__).resolve().parents[1]/'results/semantic_check.json'
    out.write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(evidence,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
