# CONTAINS AI GENERATED CODE

import os
import time
import requests

from statistics import median

import json
import sys

# SEMANTIC SCHOLAR LOOKUP
URL = "https://api.semanticscholar.org/graph/v1/paper/search/match"
FIELDS = "title,year,citationCount,influentialCitationCount,abstract,tldr,externalIds"
KEY = os.environ.get("S2_API_KEY")
HEADERS = {"x-api-key": KEY} if KEY else {} # ...limited capacity

OPENALEX_KEY = os.environ.get("OPENALEX_KEY")
OA_PARAMS = {"api_key": OPENALEX_KEY} if OPENALEX_KEY else {} # ...limited capacity

def find(title):
    for i in range(10):
        r = requests.get(URL, headers=HEADERS, params= {"query":title, "fields": FIELDS})

        if r.status_code == 429 or r.status_code >=500: # rate limited - wait and retry
            print(f" Rate Limited, waiting 5 seconds before {title} - attempt {i + 1}/10")
            time.sleep(5)
            continue

        if r.status_code == 404:
            return None
        
        r.raise_for_status() # check if anything else went wrong 

        data = r.json().get("data",[])
        return data[0] if data else None

    return None
    
# COVERING ABSTRACT GAPS
def openalex_abstract_d(doi):
    r = requests.get(f"https://api.openalex.org/works/doi:{doi}", params=OA_PARAMS, timeout=30)
    if r.status_code != 200:
        return None
    inv = r.json().get("abstract_inverted_index")
    if not inv:
        return None
    words = sorted((pos, w) for w, positions in inv.items() for pos in positions) 
    return " ".join(w for _, w in words)


def openalex_abstract_t(title):
    r = requests.get(f"https://api.openalex.org/works", 
                     params={"filter": f'title.search:{title.replace(",", " ")}',
                             "per_page": 1, **OA_PARAMS}, timeout=30)
    if r.status_code != 200:
        return None
    results = r.json().get("results", [])
    if not results:
        return None
    
    inv = results[0].get("abstract_inverted_index")

    if not inv:
        return None
    words = sorted((pos, w) for w, positions in inv.items() for pos in positions)
    return " ".join(w for _, w in words)


# SAVING PAPER RESULTS
OUTFILE = "data/papers.json"

def save_info(p, count):
    papers = json.load(open(OUTFILE)) if os.path.exists(OUTFILE) else {}
    papers[f"doc {count}"] = p
    json.dump(papers, open(OUTFILE, "w"), indent=2)



def main():

    # set location to save paper info 
    os.makedirs("data", exist_ok=True)
    with open (OUTFILE, "w", encoding="utf-8") as f:
        json.dump({},f) # empty file/not building a lasting database

    # prompt for list of papers location
    papers = " ".join(sys.argv[1:]) or input("Please type the location of your list of titles: ").strip()

    citationslist = []
    missingCit = []
    count = 0

    # READ .TXT OF PAPERS
    with open (papers, "r", encoding="utf-8") as list:
        for line in list: 
            line = line.strip()
            if not line:
                continue
            p = find(line)
            if p is None:
                print(f"{line} - NOT FOUND") # Does not save an "unfound" paper
            else:
                count = count + 1
                abstract = p.get("abstract")
                if not abstract and p.get("tldr"):  # Semantic Scholar generated summary
                    abstract = p["tldr"].get("text", "")
                if not abstract:
                    print("openAlex attempt d")
                    doi = (p.get("externalIds") or {}).get("DOI") # openAlex DOI matched abstract
                    if doi:
                        abstract = openalex_abstract_d(doi)  
                if not abstract:
                    print("openAlex attempt t")
                    abstract = openalex_abstract_t(p.get("title")) # openAlex title matched abstract
                if not abstract: 
                    abstract = p.get("title")  # in the case no abstract can be found, use title instead

                citations = p.get("citationCount")
                if not citations: # to handle missing citation counts
                    missingCit.append(f"doc {count}")
                else:
                    citationslist.append(citations) # track citation counts to establish a median 

                save_info({"input_title": line, "matched_title": p.get("title"), "year": p.get("year"),
                                         "citations": p.get("citationCount", 0), "influential_citations": p.get("influentialCitationCount", 0), 
                                         "abstract": abstract, "match_score": round(p.get("matchScore", 0), 1)}, count)
                
            time.sleep(1.1)


    # inserts median citation for papers without citation count (if NULL)
    cit_med = median(citationslist)

    if citationslist:
        cit_med = median(citationslist)
        papers = json.load(open(OUTFILE)) if os.path.exists(OUTFILE) else {}

        for title in missingCit:
            papers[title]["citations"] = cit_med

        json.dump(papers, open(OUTFILE, "w"), indent=2)


if __name__ == "__main__":
    main()
