"""verify_citation's on_step callback — real per-source progress, no network."""
from __future__ import annotations

from aurelius.tools import scholarly


def test_on_step_reports_each_title_search_source_in_cascade_order(monkeypatch):
    monkeypatch.setattr(scholarly, "extract_doi", lambda c: None)
    monkeypatch.setattr(scholarly, "extract_arxiv_id", lambda c: None)
    monkeypatch.setattr(scholarly, "_openalex_search", lambda q, n: {"ok": True, "candidates": []})
    monkeypatch.setattr(scholarly, "_crossref_search", lambda q, n: {"ok": True, "candidates": []})
    monkeypatch.setattr(scholarly, "_arxiv_search", lambda q, n: {"ok": True, "candidates": []})
    monkeypatch.setattr(scholarly, "_semantic_scholar_search", lambda q, n: {"ok": True, "candidates": []})
    monkeypatch.setattr(scholarly, "web_search", lambda *a, **k: {"ok": False, "results": []})

    events: list[tuple[str, str]] = []
    scholarly.verify_citation("Some Paper (2020)", on_step=lambda src, status: events.append((src, status)))

    checking = [src for src, status in events if status == "checking"]
    assert checking == ["openalex", "crossref", "arxiv", "semantic_scholar", "web_fallback"]
    outcomes = [(src, status) for src, status in events if status != "checking"]
    assert all(status == "miss" for src, status in outcomes if src != "web_fallback")


def test_on_step_stops_reporting_once_a_source_hits(monkeypatch):
    monkeypatch.setattr(scholarly, "extract_doi", lambda c: None)
    monkeypatch.setattr(scholarly, "extract_arxiv_id", lambda c: None)
    monkeypatch.setattr(
        scholarly,
        "_openalex_search",
        lambda q, n: {
            "ok": True,
            "candidates": [{"title": q, "authors": [], "year": 2020, "source": "openalex"}],
        },
    )
    monkeypatch.setattr(scholarly, "_best_match", lambda candidates, title: candidates[0])
    monkeypatch.setattr(scholarly, "_crossref_search", lambda q, n: (_ for _ in ()).throw(AssertionError("must not run")))

    events: list[tuple[str, str]] = []
    scholarly.verify_citation("Some Paper (2020)", on_step=lambda src, status: events.append((src, status)))

    assert events == [("openalex", "checking"), ("openalex", "hit")]


def test_on_step_is_optional_and_defaults_to_silent(monkeypatch):
    monkeypatch.setattr(scholarly, "extract_doi", lambda c: None)
    monkeypatch.setattr(scholarly, "extract_arxiv_id", lambda c: None)
    monkeypatch.setattr(scholarly, "_openalex_search", lambda q, n: {"ok": True, "candidates": []})
    monkeypatch.setattr(scholarly, "_crossref_search", lambda q, n: {"ok": True, "candidates": []})
    monkeypatch.setattr(scholarly, "_arxiv_search", lambda q, n: {"ok": True, "candidates": []})
    monkeypatch.setattr(scholarly, "_semantic_scholar_search", lambda q, n: {"ok": True, "candidates": []})
    monkeypatch.setattr(scholarly, "web_search", lambda *a, **k: {"ok": False, "results": []})

    result = scholarly.verify_citation("Some Paper (2020)")
    assert result["verdict"] == "not_found"
