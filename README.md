# SEONEX V2

**SEONEX — SEO Neural Explainability and Conflict Explorer** is an explainable SEO analysis prototype that helps identify website pages that may deserve a keyword-cannibalization review. SEONEX V2 replaces the earlier Streamlit-based prototype with a **FastAPI backend and a browser-based frontend**.

> SEONEX scores are project-defined diagnostic signals. They are not Google's ranking algorithm, a probability of cannibalization, or a guarantee of ranking improvements. Review the evidence before acting on any recommendation.

## Features

- **Authorised website scanning:** crawl a website only after confirming that you have permission to scan it.
- **Controlled crawler:** same-origin crawling, robots.txt checks, URL validation, page and depth limits, request delays, and protection against local/private network targets.
- **SEO extraction:** collect page-level SEO information for analysis.
- **Keyword similarity:** TF-IDF-based similarity to identify pages with overlapping terms.
- **Semantic similarity:** Sentence Transformers-based semantic comparison when the model is available.
- **Intent analysis:** classify page intent to provide additional context when reviewing similar pages.
- **Conflict analysis:** combine analysis signals into an explainable diagnostic risk assessment.
- **Recommendations:** provide review-oriented actions such as keeping, differentiating, or consolidating pages where supported by the analysis.
- **Snapshot comparison:** retain scan snapshots locally and compare changes across scans.
- **Browser interface:** submit scans and review results, conflicts, explanations, and crawl information from the frontend.

## Architecture

```mermaid
flowchart TD
    A[Browser frontend] -->|POST /api/scan| B[FastAPI application]
    B --> C[Website crawler]
    C --> D[SEO extraction]
    D --> E[Keyword similarity]
    D --> F[Semantic similarity]
    D --> G[Search intent classification]
    E --> H[Risk and conflict analysis]
    F --> H
    G --> H
    H --> I[Explanations and recommendations]
    I --> J[Snapshot storage]
    J --> B
    B -->|JSON results| A
```

## Technology stack

- **Backend:** Python, FastAPI, Uvicorn
- **Crawling and extraction:** Requests, BeautifulSoup
- **Analysis:** pandas, NumPy, scikit-learn, Sentence Transformers
- **Frontend:** HTML, CSS, JavaScript
- **Testing:** pytest

See [requirements.txt](requirements.txt) for the Python dependencies.

## Project structure

```text
.
├── backend/
│   ├── app.py                  FastAPI application and API endpoints
│   ├── analysis/               SEO similarity, intent, risk, explanations,
│   │                           evaluation, snapshots, and storage
│   ├── api/routes/             API route package
│   ├── crawler/                Website crawling
│   ├── recommendations/        Recommendation logic
│   └── utils/                  Shared utilities
├── frontend/
│   ├── index.html              Frontend entry page
│   ├── ai-analyzer.html        Website scanning interface
│   └── assets/                 Frontend styles and assets
├── tests/                      Automated tests and sample website pages
├── requirements.txt            Python dependencies
└── pytest.ini                  pytest configuration
```

## Setup

Use Python 3.11 or a compatible Python version.

### 1. Clone the repository

```bash
git clone https://github.com/SEONEX2026/seonex.git
cd seonex
```

### 2. Create and activate a virtual environment

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows PowerShell**

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

The semantic analysis component may need to download its Sentence Transformers model the first time it runs. Model availability depends on network access and the runtime environment.

## Run SEONEX V2 locally

From the repository root, with the virtual environment activated:

```bash
python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
```

Open the frontend at:

- [http://127.0.0.1:8000](http://127.0.0.1:8000)

The API health endpoint is:

- [http://127.0.0.1:8000/api/health](http://127.0.0.1:8000/api/health)

The interactive API documentation is available at:

- [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

## Run tests

From the repository root:

```bash
python -m pytest -q
```

## Responsible scanning

- Scan only websites for which you have explicit authorisation.
- Respect the target website's robots.txt rules and applicable terms.
- Keep scans within the configured page limits.
- Treat similarity scores and recommendations as signals for human review, not as definitive proof of keyword cannibalization.
- Do not interpret a high similarity score as evidence that Google is penalising a website.

## Current scope and limitations

SEONEX V2 is a project prototype, not a replacement for a full professional SEO platform. Results depend on the pages the crawler can access and the quality of extracted content. Semantic analysis depends on the model and its runtime availability. Recommendations should be checked by a person with knowledge of the website's content and search goals.

The application stores scan snapshots using its local storage implementation. A hosted deployment should be configured with suitable persistent storage if scan history must survive application restarts or redeployments.

## Project history

SEONEX V2 is the current implementation in this repository. The earlier SEONEX v0.1 implementation is retained in the repository's Git history.
