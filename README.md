# Citation-Weighted Literature Search 

UIUC CS 410 Final Project: A literature recommendation system that ranks input papers on query relevance and reorders them so that the most influential papers appear first using citation counts.

Project Demonstration: https://mediaspace.illinois.edu/media/t/1_c3giyuk7

## Implementation

1. Takes a .txt file of paper titles (one per line) and matches each title on Semantic Scholar to collect its abstract and citation count. If Semantic Scholar has no abstract, the abstract is looked up on OpenAlex by DOI, then by title. Results are stored in data/papers.json.
    - Unidentified titles are dropped from the dataset
    - Identified titles without citation counts are given the median of collected information
    - Identified titles without abstracts use their matched title to allow for relevance scoring 

2. Indexes each paper's abstract with pyserini.index.lucene; papers without an abstract are indexed by their matched titles.

3. Ranks literature with three methods:
    - BM25 
    - BM25 * (1 + beta * citation_score) -- citation_mul_weight()
    - (alpha * rel_score) + (1-alpha) * citation_score -- citation_rel_weight()

            citation_score = log(doc_citation_count + 1) / log(max_citation_count + 1)
            rel_score = (doc_BM25_score - min_BM25_score) / (max_BM25_score - min_BM25_score)
       *min/max BM25 scores are computed over the papers retrieved for each query (up to the top 100 BM25 results).
      
       *Sets alpha = beta = 0.7

4.  Saves the document IDs and scores for all three methods to data/results.json.

5.  Prints out the top 10 ranked papers from citation_mul_weight(), with each paper's rank, title, citation count and score.
       - data/ files are rebuilt on every run, overwriting results from the previous run. Copy any outputs you want to keep before running again.

## Setup

### Requirements:
- Python 3.12 or 3.11
- Java 21 JDK (required by Pyserini)
- Linux, macOS, or WSL on Windows

### 1. Get the Project
Download or clone this repository, including `project_files/` and `requirements.txt`.
VS Code is recommended; on Windows, open the folder with the **WSL** extension.

### 2. Install Java 21
    sudo apt install openjdk-21-jdk     # Ubuntu/ WSL
    java --version                      # should report 21
    
### 3. Install the libraries
    python -m pip install -r requirements.txt

### 4. API keys (optional)
The project runs without keys, but Semantic Scholar requests then share a public rate limit (slower, more retries), and OpenAlex allows only a very small number of keyless requests per day. To use your own free API keys, set them in the terminal before running. 

    export S2_API_KEY="your-key"
    export OPENALEX_KEY="your-key" 

### 5. Check pyserini install
    python -c "from pyserini.search.lucene import LuceneSearcher; print('ok')"

At this point you should be all set! 

### 6. Run the code!
The program needs two inputs: a `.txt` file of paper titles (one title per line, like `sample_titles.txt`)
and a search query. To use your own papers, follow the steps in **Quick Start**, replacing
`sample_titles.txt` with the path to your own list.

## Quick Start
(see Project Demonstration)

#### 1. Get `sample_titles.txt` from this repository
Contains a list of (29) papers returned by arXiv when prompted for the topic of "Private Equity".

#### 2. Open the project folder
    cd project_files

#### 3. Run program
    python main.py

#### 4. Enter path to `sample_titles.txt` when prompted
    /path/sample_titles.txt

#### 5. Type query in terminal when prompted
    Example: AI analysis for private equity decisions

#### 6. Results 
   - The top 10 papers ranked by `citation_mul_weight()` are printed in the terminal.
   - Full results for all three methods are saved to `data/results.json`, and paper details to `data/papers.json`.


## Evaluation
Performance was evaluated on the `sample_titles` list by running the following script on the `evaluation_files` files.
`firm.qrels` scores the relevance of each paper based on human judgements of abstract content and citation counts to rank influential relevant papers higher. This is then compared to the results of each model (`firmb25.run`, `frimmultb25.run` and `firmaddb25.run`), to produce the Precision@10 and nDCG@10 scores reported below. 

    python -m pyserini.eval.trec_eval -c -m ndcg_cut.10 -m P.10 firm.qrels firmaddb25.run
Query: "AI analysis for private equity decisions"
    - alpha = beta = 0.7

| Method | P@10 | nDCG@10 |
| :-- | :--: | --: |
| BM25 | 0.6000 | 0.7821 | 
| citation_mul_weight | 0.6000 | 0.7879 |
| citation_rel_weight | 0.6000 | 0.7879 |

These scores suggest that citation weighting did not affect the precision of the results, and slightly improved the ordering of relevant papers (placing more influential papers higher) for both citation_mul_weight and citation_rel_weight, based on a single test query.

## Future Improvements
- Improve initial relevance (BM25) performance by tuning k1 and b parameters and by adding RM3 query expansion
- Test different alpha and beta weights to improve effects of citation weightings
- Evaluate performance on different (larger) lists of papers 
- Evaluate performance across more queries

## Sources & Acknowledgements 

### Semantic Scholar API: 
Source of matched titles, abstracts and citation counts.
> API Documentation: https://www.semanticscholar.org/product/api

> Citation: Kinney, Rodney Michael et al. “The Semantic Scholar Open Data Platform.” ArXiv abs/2301.10140 (2023): n. pag.

### OpenAlex API: 
Source of abstracts for papers where Semantic Scholar had none.
> API Documentation: https://help.openalex.org/api/

> Citation: Priem, J., Piwowar, H., & Orr, R. (2022). OpenAlex: A fully-open index of scholarly works, authors, venues, institutions, and concepts. ArXiv. https://arxiv.org/abs/2205.01833

### Pyserini: 
Used to build Lucene index and compute BM25 relevance, Precision@K and NDCG@K scores.
> Documentation: https://github.com/castorini/pyserini

> Citation: Lin, Jimmy, et al. "Pyserini: A Python Toolkit for Reproducible Information Retrieval Research with Sparse and Dense Representations." Proceedings of the 44th International ACM SIGIR Conference on Research and Development in Information Retrieval, Association for Computing Machinery, 2021, pp. 2356–62, https://doi.org/10.1145/3404835.3463238

### arXiv: 
Source of titles in `sample_titles.txt`.
> About arXiv: https://info.arxiv.org/about/index.html

Thank you to arXiv for use of its open access interoperability!

### AI Acknowledgement
This project used Claude (Anthropic, Claude Opus 5.5) as a coding and learning assistant. All design decisions, relevance judgments, and evaluation results are my own, and I reviewed and tested all AI-suggested code before using it.

Claude was used for:

> Code generation -- drafting starter scripts that I then modified including the Semantic Scholar title lookup and OpenAlex inverse_abstract formatting. Files containing AI-generated code are marked in their header comments.
  
> Debugging and code review -- explaining error messages and reviewing my versions of scholar_search.py and the indexing/ranking script for bugs.
  
> Documentation -- feedback on the structure of this README.

The ranking functions (additive and multiplicative citation weighting), the pipeline that links data collection and ranking, the choice of test queries, and all relevance labels were written or produced by me.

This acknowledgements was drafted by prompting Claude to outline how it was used over the course of this project's development, and then reviewed for accuracy. All requests for assistance were made within a single Claude conversation, so the summary reflects the full account of AI use for this project. 

## Developer
Molly Brennan
