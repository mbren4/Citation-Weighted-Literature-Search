import sys

import scholar_search #SEMATIC SCHOLAR/OPENALEX PAPER SEARCH & STORE
import ranking_alg #BUILD INDEX & RANKING ALGORITHM

def main():

    print("*** Step 1: looking up papers ***")
    scholar_search.main()

    print("\n*** Step 2: indexing and ranking ***")
    ranking_alg.main()


if __name__ == "__main__":
    main()
