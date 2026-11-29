import json

from evaluation.compare_retrievers import QUERY_FILE, evaluate
from tests.conftest import SAMPLE_DOCS


def test_query_file_is_well_formed():
    queries = json.loads(QUERY_FILE.read_text(encoding="utf-8"))
    assert len(queries) >= 10
    assert sum(1 for q in queries if not q["answerable"]) >= 2
    for q in queries:
        assert {"id", "question", "expected_source", "expected_page", "answerable"} <= q.keys()


def test_bm25_evaluation_runs_and_metrics_are_consistent(tmp_path, monkeypatch):
    import evaluation.compare_retrievers as mod
    monkeypatch.setattr(mod, "OUTPUT_FILE", tmp_path / "bm25.json")
    report = evaluate(SAMPLE_DOCS)
    ranks = [r["relevant_rank"] for r in report["results"] if r["answerable"]]
    hits = [r for r in ranks if r is not None]
    assert report["hit_at_5"] == round(len(hits) / len(ranks), 4)
    assert report["mrr_at_5"] == round(sum(1 / r for r in hits) / len(ranks), 4)
