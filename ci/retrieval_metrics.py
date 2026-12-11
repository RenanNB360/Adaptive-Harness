"""Deterministic top-three evaluation for the retrieval CI gate."""

import json
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from math import log2
from pathlib import Path
from statistics import mean

TOP_K = 3


@dataclass(frozen=True)
class RetrievalScores:
    recall_at_3: float
    reciprocal_rank: float
    precision_at_3: float
    ndcg_at_3: float


def score_ranking(relevant_ids: set[str], ranked_ids: Sequence[str]) -> RetrievalScores:
    """Score unique document IDs in rank order, treating duplicate slots as misses."""
    if not relevant_ids:
        raise ValueError("A golden query must have at least one relevant document.")

    hits = []
    seen = set()
    for rank, document_id in enumerate(ranked_ids[:TOP_K], start=1):
        if document_id in relevant_ids and document_id not in seen:
            hits.append(rank)
        seen.add(document_id)

    dcg = sum(1 / log2(rank + 1) for rank in hits)
    ideal_dcg = sum(1 / log2(rank + 1) for rank in range(1, min(TOP_K, len(relevant_ids)) + 1))
    return RetrievalScores(
        recall_at_3=len(hits) / len(relevant_ids),
        reciprocal_rank=1 / hits[0] if hits else 0.0,
        precision_at_3=len(hits) / TOP_K,
        ndcg_at_3=dcg / ideal_dcg,
    )


def run_golden_gate(fixture: Path, retrieve: Callable[[str, int], Sequence[str]]) -> None:
    """Log macro averages and require a relevant document in the top three for every query."""
    scores = []
    missed = []
    for line in fixture.read_text(encoding="utf-8").splitlines():
        case = json.loads(line)
        ranked_ids = retrieve(case["query"], TOP_K)
        score = score_ranking(set(case["relevant_document_ids"]), ranked_ids)
        scores.append(score)
        if score.recall_at_3 == 0:
            missed.append(case["id"])

    if not scores:
        raise ValueError("The golden dataset must contain at least one query.")

    print(f"Recall@3={mean(score.recall_at_3 for score in scores):.4f}")
    print(f"MRR@3={mean(score.reciprocal_rank for score in scores):.4f}")
    print(f"Precision@3={mean(score.precision_at_3 for score in scores):.4f}")
    print(f"nDCG@3={mean(score.ndcg_at_3 for score in scores):.4f}")
    if missed:
        raise AssertionError(f"No relevant document in the top {TOP_K}: {', '.join(missed)}")
