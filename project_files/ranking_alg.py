
import os
import json
import sys
import math

from pyserini.search.lucene import LuceneSearcher
from pyserini.index.lucene import LuceneIndexReader
import numpy as np

import subprocess


PAPERS = "data/papers.json" # location of paper objects
PAPER_DIR = "data/collection" # holds title and abstract for index construction
INDEX_DIR = "data/index" # location of constructed index
RANK_RESULTS = "data/results.json"

def load_papers():
    with open(PAPERS, encoding="utf-8") as f:
        return json.load(f)


def process_papers():
    papers = load_papers()
    os.makedirs(PAPER_DIR, exist_ok=True)

    with open(os.path.join(PAPER_DIR, "docs.jsonl"), "w", encoding="utf-8") as f:
        for key, p in papers.items():
            abstract = p.get("abstract") 
            doc = {"id": key, "contents": abstract}
            f.write(json.dumps(doc, ensure_ascii=False) + "\n")


def build_index():
    os.makedirs(INDEX_DIR, exist_ok=True)

    cmd = [
        "python", "-m", "pyserini.index.lucene",
        "--collection", "JsonCollection",
        "--input", PAPER_DIR,
        "--index", INDEX_DIR,
        "--generator", "DefaultLuceneDocumentGenerator",
        "--threads", "1",
        "--storePositions", "--storeDocvectors", "--storeRaw"
    ]
    subprocess.run(cmd, check=True)


def search(searcher, query, k=10):
    hits = searcher.search(query, k=k)
    return {h.docid: h.score for h in hits}

def citation_mul_weight(results, papers, beta=0.7):
    if not results:
        return {}

    cit = {}
    for d in results:
        cit[d] = papers.get(d, {}).get("citations") or 0

    top = max(cit.values())

    cit_score = {}
    for d in cit:
        if top > 0:
            cit_score[d] = math.log(cit[d] + 1) / math.log(top + 1)
        else:
            cit_score[d] = 0.0

    final = {}

    for d in results:
        final[d] = results[d] * (1 + beta*cit_score[d])
    
    return dict(sorted(final.items(), key=lambda x: x[1], reverse=True))
    

    


def citation_rel_weight(results, papers, alpha = 0.70):
    if not results:
        return {}
    
    cit = {}
    for d in results:
        cit[d] = papers.get(d, {}).get("citations") or 0
    
    top = max(cit.values())
    
    cit_score = {}
    for d in cit:
        if top > 0:
            cit_score[d] = math.log(cit[d] + 1) / math.log(top + 1)
        else:
            cit_score[d] = 0.0

    
    lo, hi = min(results.values()), max(results.values())

    rel_score = {}
    for d in results:
        if hi > lo:
            rel_score[d] = (results[d] - lo) / (hi - lo)
        else:
            rel_score[d] = 0

    final = {}
    for d in results:
        final[d] = alpha * rel_score[d] + (1-alpha)*cit_score[d]

    return dict(sorted(final.items(), key=lambda x: x[1], reverse=True))


    


def main():

    query = " ".join(sys.argv[1:]) or input("Please type your query: ").strip()

    # BUILD INDEX
    process_papers()
    build_index()

    # SEARCH
    searcher = LuceneSearcher(INDEX_DIR)
    searcher.set_bm25(k1=0.6, b=0.4) # baseline BM25 model

    papers = load_papers()
    results = search(searcher, query, k=100)
    ranked_mul = citation_mul_weight(results, papers, beta=0.7)
    ranked_add = citation_rel_weight(results, papers, alpha=0.7)

    top_ranking = []
    for i, (d, score) in enumerate(list(ranked_mul.items())[:10],1):
        p = papers.get(d, {})
        top_ranking.append({
            "rank": i,
            "title": p.get("matched_title"),
            "citations": p.get("citations"),
            "score": round(score, 3),
        })

    print(f"Number of results: {len(results)}\n")
    print(f"'#' title 'citations' 'score' ")
    for r in top_ranking:
        print(f"{r['rank']} {r['title']} {r['citations']} {r['score']}")

    os.makedirs("data", exist_ok=True)
    with open(RANK_RESULTS, "w", encoding="utf-8") as f:
        json.dump({"query": query,
                   "bm25": results,
                   "mul_beta0.7": ranked_mul,
                   "add_alpha0.7": ranked_add},
                  f, indent=2, ensure_ascii=False)



if __name__ == "__main__":
    main()
