import json
from pathlib import Path

import pytest

from ci.retrieval_metrics import RetrievalScores, run_golden_gate, score_ranking

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def test_ranking_scores_discount_and_limit_hits() -> None:
    scores = score_ranking({"a", "b", "c"}, ["irrelevant", "a", "b", "c"])
    assert scores.recall_at_3 == pytest.approx(2 / 3)
    assert scores.reciprocal_rank == 0.5
    assert scores.precision_at_3 == pytest.approx(2 / 3)
    assert scores.ndcg_at_3 == pytest.approx(0.53072, abs=0.00001)


def test_duplicates_do_not_inflate_scores() -> None:
    assert score_ranking({"a"}, ["a", "a"]) == RetrievalScores(1, 1, 1 / 3, 1)


def test_fixture_has_eight_unique_queries_and_known_document_ids() -> None:
    cases = [
        json.loads(line)
        for line in (FIXTURES / "rag_golden.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    documents = [
        json.loads(line)
        for line in (FIXTURES / "rag_documents.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    document_ids = {document["id"] for document in documents}

    assert (
        len(cases) == len({case["id"] for case in cases}) == len({c["query"] for c in cases}) == 8
    )
    assert len(document_ids) == len(documents)
    for case in cases:
        relevant_ids = case["relevant_document_ids"]
        assert relevant_ids and set(relevant_ids) <= document_ids
        assert len(relevant_ids) == len(set(relevant_ids))


def test_gate_reports_averages_and_fails_on_a_missed_query(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    fixture = tmp_path / "golden.jsonl"
    fixture.write_text(
        '{"id":"hit","query":"hit","relevant_document_ids":["a"]}\n'
        '{"id":"miss","query":"miss","relevant_document_ids":["a"]}\n',
        encoding="utf-8",
    )

    def retrieve(query: str, limit: int) -> list[str]:
        assert limit == 3
        return ["a"] if query == "hit" else []

    with pytest.raises(AssertionError, match="top 3: miss"):
        run_golden_gate(fixture, retrieve)

    assert capsys.readouterr().out.splitlines() == [
        "Recall@3=0.5000",
        "MRR@3=0.5000",
        "Precision@3=0.1667",
        "nDCG@3=0.5000",
    ]
