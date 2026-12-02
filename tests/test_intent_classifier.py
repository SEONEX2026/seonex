from backend.analysis.intent_classifier import classify_intent


def test_service_page_is_transactional():
    page = {
        "url": "https://example.com/services",
        "title": "Digital Marketing Services",
        "h1": "Our Services",
        "h2": "",
        "text": "",
    }

    result = classify_intent(page)
    assert result.label == "Action/Transactional"


def test_guide_page_is_informational():
    page = {
        "url": "https://example.com/guide",
        "title": "Digital Marketing Guide",
        "h1": "Complete Guide",
        "h2": "",
        "text": "",
    }

    result = classify_intent(page)
    assert result.label == "Informational"


def test_unknown_page_is_flagged_for_review():
    page = {
        "url": "https://example.com/page",
        "title": "Welcome",
        "h1": "Welcome",
        "h2": "",
        "text": "",
    }

    result = classify_intent(page)
    assert result.label == "Unknown/Needs Review"


def test_manual_intent_override():
    page = {"url": "https://example.com/page"}

    result = classify_intent(page, override="Comparison")
    assert result.label == "Comparison"