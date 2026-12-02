
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.crawler.crawler import WebsiteCrawler
from backend.analysis.intent_classifier import classify_intent
from backend.analysis.keyword_similarity import compute_keyword_similarity
from backend.analysis.semantic_similarity import compute_semantic_similarity
from backend.analysis.risk_engine import build_conflicts
from backend.analysis.storage import (
    get_intent_overrides,
    save_snapshot,
)


BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

app = FastAPI(
    title="SEONEX V2 API",
    description="Explainable SEO keyword cannibalization analysis",
    version="2.0.0",
)


class ScanRequest(BaseModel):
    url: str = Field(min_length=8, max_length=2048)
    max_pages: int = Field(default=12, ge=2, le=50)
    authorized: bool = False


@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "application": "SEONEX V2",
        "version": "2.0.0",
    }


@app.post("/api/scan")
def scan_website(request: ScanRequest):

    if not request.authorized:
        raise HTTPException(
            status_code=403,
            detail="Please confirm that you own this website or have permission to scan it.",
        )

    try:
        crawler = WebsiteCrawler(
            request.url,
            max_pages=request.max_pages,
            allow_local_demo=False,
        )

        crawl_result = crawler.crawl()

        if not crawl_result.pages:
            return {
                "status": "completed",
                "message": "No crawlable HTML pages were retrieved.",
                "pages_crawled": 0,
                "errors": crawl_result.errors,
                "conflicts": [],
            }

        overrides = get_intent_overrides()

        for page in crawl_result.pages:
            intent = classify_intent(
                page,
                overrides.get(page["url"]),
            )

            page["intent"] = intent.label
            page["intent_evidence"] = ", ".join(intent.evidence)

        _, keyword_pairs, _ = compute_keyword_similarity(
            crawl_result.pages
        )

        semantic_matrix, semantic_error = compute_semantic_similarity(
            crawl_result.pages
        )

        conflicts = build_conflicts(
            crawl_result.pages,
            keyword_pairs,
            semantic_matrix,
            semantic_error,
        )

        snapshot_id = save_snapshot(
            request.url,
            crawl_result.pages,
            conflicts,
        )

        public_pages = [
            {
                key: value
                for key, value in page.items()
                if key not in {"text", "internal_links"}
            }
            for page in crawl_result.pages
        ]

        return {
            "status": "completed",
            "snapshot_id": snapshot_id,
            "website": request.url,
            "pages_crawled": len(crawl_result.pages),
            "failed_pages": len(crawl_result.errors),
            "pages": public_pages,
            "conflicts": conflicts,
            "errors": crawl_result.errors,
            "crawl_log": crawl_result.log,
            "semantic_error": semantic_error,
        }

    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Scan failed: {str(exc)}",
        )


# Serve the original SEONEX website without redesigning it.
app.mount(
    "/",
    StaticFiles(directory=str(FRONTEND_DIR), html=True),
    name="frontend",
)
