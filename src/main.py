"""
main.py
-------
FastAPI application entrypoint.

Routes:
  GET  /           → serves the SPA frontend
  GET  /health     → health check
  POST /api/analyze → full analysis pipeline

Run with:
  uvicorn src.main:app --reload
"""

import logging
import sys
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from src.analysis.llm_analyzer import run_llm_analysis
from src.analysis.nlp_analyzer import run_nlp_analysis
from src.models import AnalysisRequest, AnalysisResponse, ErrorResponse
from src.services.comment_fetcher import fetch_comments

# ── Logging setup ─────────────────────────────────────────────────────────────
logging.basicConfig(
    stream=sys.stdout,
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

# ── FastAPI app ───────────────────────────────────────────────────────────────
app = FastAPI(
    title="Social Media Engagement Analyzer",
    description="Analyse social media post engagement using NLP + LLM.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Allow all origins in development; restrict in production
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Static files ──────────────────────────────────────────────────────────────
STATIC_DIR = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


# ── Routes ────────────────────────────────────────────────────────────────────

@app.get("/", include_in_schema=False)
async def serve_spa() -> FileResponse:
    """Serve the single-page application."""
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health", tags=["Meta"])
async def health_check() -> dict:
    """Simple liveness probe."""
    return {"status": "ok", "version": "1.0.0"}


@app.post(
    "/api/analyze",
    response_model=AnalysisResponse,
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
    tags=["Analysis"],
    summary="Run full NLP + LLM analysis on a social media post URL",
)
async def analyze(request: AnalysisRequest) -> AnalysisResponse:
    """
    Accepts a social media post URL, fetches its comments, runs NLP and
    LLM analysis, and returns the combined result.

    Steps:
    1. Detect platform from URL
    2. Fetch comments via platform-specific fetcher
    3. Run NLP pipeline (word cloud, frequency, sentiment)
    4. Run LLM analysis via OpenAI
    5. Return unified response
    """
    logger.info("Received analysis request for URL: %s", request.url)

    # ── Step 1 & 2: Fetch comments ─────────────────────────────────────────
    try:
        fetch_result = fetch_comments(request.url)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except RuntimeError as exc:
        logger.error("Comment fetch failed: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc))

    logger.info(
        "Fetched %d comments from %s",
        len(fetch_result.comments),
        fetch_result.platform,
    )

    # ── Step 3: NLP analysis ───────────────────────────────────────────────
    try:
        nlp_result = run_nlp_analysis(fetch_result.comments)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        logger.error("NLP analysis failed: %s", exc)
        raise HTTPException(status_code=500, detail=f"NLP analysis error: {exc}")

    # ── Step 4: LLM analysis ───────────────────────────────────────────────
    try:
        llm_result = run_llm_analysis(
            comments=fetch_result.comments,
            platform=fetch_result.platform.value,
            title=fetch_result.title,
        )
    except RuntimeError as exc:
        logger.error("LLM analysis failed: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc))

    # ── Step 5: Return ─────────────────────────────────────────────────────
    return AnalysisResponse(
        platform=fetch_result.platform.value,
        post_title=fetch_result.title,
        comment_count=len(fetch_result.comments),
        nlp=nlp_result,
        llm=llm_result,
    )


# ── Global exception handler ──────────────────────────────────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled exception: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "detail": str(exc)},
    )
