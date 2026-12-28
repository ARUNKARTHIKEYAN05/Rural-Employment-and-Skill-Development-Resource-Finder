"""Unit tests for manual Inverted Index implementation."""

from data_structures.inverted_index import InvertedIndex


def test_tokenization_removes_stopwords():
    idx = InvertedIndex()
    tokens = idx.tokenize("Python programming for the rural youth in India!")
    assert "python" in tokens
    assert "programming" in tokens
    assert "rural" in tokens
    assert "for" not in tokens
    assert "the" not in tokens
    assert "in" not in tokens


def test_single_and_multiple_keyword_search():
    idx = InvertedIndex()
    idx.index_document("job:1", {"title": ("Software Developer", 3.0), "description": ("Python programming and Flask", 1.0)})
    idx.index_document("job:2", {"title": ("Solar Panel Technician", 3.0), "description": ("Renewable energy maintenance", 1.0)})
    idx.index_document("training:1", {"title": ("Python Programming Fundamentals", 3.0), "description": ("Coding basics", 1.0)})

    python_hits = idx.search_keyword("python")
    assert "job:1" in python_hits
    assert "training:1" in python_hits
    assert "job:2" not in python_hits

    multi_and = idx.search_multiple_keywords("Python programming", mode="AND")
    assert set(multi_and) == {"job:1", "training:1"}

    ranked = idx.search_multiple_keywords("Python programming", mode="OR", return_scores=True)
    assert len(ranked) == 2
    assert ranked[0]["score"] > 0
    assert "python" in ranked[0]["matched_terms"]


def test_prefix_fallback_and_remove_document():
    idx = InvertedIndex()
    idx.index_document("job:1", "Software Testing and Quality Assurance")
    assert "job:1" in idx.search_multiple_keywords("soft")
    assert idx.remove_document("job:1") is True
    assert idx.search_keyword("software") == []
    assert idx.get_stats()["total_documents"] == 0
