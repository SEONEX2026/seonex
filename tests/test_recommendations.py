from backend.recommendations.recommendation_engine import recommend


def test_exact_duplicate_pages_recommend_consolidate():
    conflict = {
        "combined_score": 0.95,
        "intent_relationship": "Same intent",
        "title_similarity": 0.90,
        "heading_similarity": 0.90,
    }

    result = recommend(conflict)
    assert result["action"] == "CONSOLIDATE"


def test_related_pages_recommend_differentiate():
    conflict = {
        "combined_score": 0.60,
        "intent_relationship": "Related intent",
        "title_similarity": 0.30,
        "heading_similarity": 0.30,
    }

    result = recommend(conflict)
    assert result["action"] == "DIFFERENTIATE"


def test_low_similarity_pages_recommend_keep():
    conflict = {
        "combined_score": 0.20,
        "intent_relationship": "Different intent",
        "title_similarity": 0.10,
        "heading_similarity": 0.10,
    }

    result = recommend(conflict)
    assert result["action"] == "KEEP"


def test_unknown_intent_does_not_recommend_consolidation():
    conflict = {
        "combined_score": 0.95,
        "intent_relationship": "Unknown intent relationship",
        "title_similarity": 0.95,
        "heading_similarity": 0.95,
    }

    result = recommend(conflict)
    assert result["action"] == "KEEP"