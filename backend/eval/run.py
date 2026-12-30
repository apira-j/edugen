"""Compare four ways to match a sentence with courses. Run: python -m eval.run

A course is right if it teaches one of the skills written next to the sentence.
queries.json      33 sentences, used to choose the settings
queries_new.json  44 sentences, written before the embeddings were tried and never used to choose anything
"""

import json
from pathlib import Path

from app.graph import SkillGraph
from app.recommender import MODES, Recommender

ROOT = Path(__file__).parent.parent
NAMES = {
    "words": "TF-IDF",
    "svd": "TF-IDF + SVD (first version)",
    "meaning": "Embeddings",
    "both": "Embeddings + TF-IDF",
}


def measure(recommender, queries, mode):
    top1 = hits = ranks = 0
    failed = []
    for item in queries:
        found = recommender.search(item["query"], limit=5, mode=mode, lowest=1e-9)  # no cut-off: fair to every mode
        good = [position for position, course in enumerate(found, 1) if set(course["teaches"]) & set(item["skills"])]
        top1 += good[:1] == [1]
        hits += bool(good)
        ranks += 1 / good[0] if good else 0
        if not good:
            failed.append(item["query"])
    count = len(queries)
    return {"top 1": top1 / count, "hit@5": hits / count, "MRR@5": ranks / count, "failed": failed}


def main():
    graph = SkillGraph(**json.loads((ROOT / "data" / "skills.json").read_text(encoding="utf-8")))
    courses = json.loads((ROOT / "data" / "courses.json").read_text(encoding="utf-8"))
    recommender = Recommender(courses, graph)
    for name in ("queries.json", "queries_new.json"):
        queries = json.loads((ROOT / "eval" / name).read_text(encoding="utf-8"))
        print(f"\n{name}: {len(queries)} sentences, {len(courses)} courses\n")
        print("| Search | Top 1 | hit@5 | MRR@5 |\n|---|---|---|---|")
        for mode in MODES:
            result = measure(recommender, queries, mode)
            print(f"| {NAMES[mode]} | {result['top 1']:.2f} | {result['hit@5']:.2f} | {result['MRR@5']:.2f} |")
        print("\nStill failing:", result["failed"])


if __name__ == "__main__":
    main()
