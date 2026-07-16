"""
analysis/llm_analyzer.py
-------------------------
Generates a qualitative engagement analysis using OpenAI Chat Completions.

Design decisions:
- Comments are sampled (not all sent) to keep token costs low and stay
  within context limits. A representative sample of 100–200 comments is
  typically sufficient for accurate theme extraction.
- The system prompt is structured to produce consistent, markdown-formatted
  output that the frontend renders directly.
- Model and API key are read from config so they can be changed without
  touching this file.
"""

import logging
import random
import textwrap

from openai import OpenAI

from src.config import settings
from src.models import LLMResult

logger = logging.getLogger(__name__)

# Number of comments to sample when the full list is very large
_MAX_SAMPLE_SIZE = 200

# OpenAI client (lazy singleton — re-created if settings change in tests)
_client: OpenAI | None = None


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(api_key=settings.openai_api_key)
    return _client


def _sample_comments(comments: list[str], n: int = _MAX_SAMPLE_SIZE) -> list[str]:
    """
    Returns a deterministic random sample of at most *n* comments.
    Sampling is seeded so repeated requests for the same post give the
    same analysis (useful for caching in v2).
    """
    if len(comments) <= n:
        return comments
    rng = random.Random(42)
    return rng.sample(comments, n)


def _build_prompt(comments: list[str], platform: str, title: str) -> str:
    """
    Constructs the user message sent to the LLM.
    """
    sample = _sample_comments(comments)
    numbered = "\n".join(f"{i + 1}. {c}" for i, c in enumerate(sample))

    return textwrap.dedent(f"""
        You are an expert social media analyst. Below are up to {len(sample)} comments
        from a {platform} post titled: "{title}".

        Analyse the comments and produce a comprehensive engagement report in **Markdown**
        with the following sections. Be specific, cite examples from the comments where helpful.

        ## 🎯 Overall Sentiment & Tone
        Describe the overall mood of the audience (positive, mixed, negative) and the dominant emotional tone.

        ## 🔥 Key Themes & Topics
        List the 3–6 most discussed themes or topics in the comments.

        ## 💬 Audience Insights
        Who seems to be the audience? What do they care about? Note any demographic signals.

        ## ⚡ Engagement Drivers
        What aspects of the content generated the most reaction or discussion?

        ## ⚠️ Controversies or Criticism
        Note any points of disagreement, criticism, or controversial topics raised by commenters.

        ## 💡 Content Improvement Suggestions
        Based on the audience feedback, give 3–5 actionable suggestions to improve future content.

        ## 📊 Engagement Quality Score
        Rate the engagement quality from 1–10 and explain why.

        ---
        **Comments:**
        {numbered}
    """).strip()


def run_llm_analysis(
    comments: list[str],
    platform: str,
    title: str,
) -> LLMResult:
    """
    Sends a structured prompt to OpenAI and returns the markdown analysis.

    Raises:
        RuntimeError: on OpenAI API errors.
    """
    logger.info(
        "Sending %d comments to OpenAI (%s) for LLM analysis",
        min(len(comments), _MAX_SAMPLE_SIZE),
        settings.openai_model,
    )

    prompt = _build_prompt(comments, platform, title)

    try:
        response = _get_client().chat.completions.create(
            model=settings.openai_model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a senior social media engagement analyst. "
                        "Always respond in well-structured Markdown. "
                        "Be analytical, concise, and data-driven."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.4,   # lower = more consistent, less hallucination
            max_tokens=1500,
        )
    except Exception as exc:
        raise RuntimeError(f"OpenAI API error: {exc}") from exc

    analysis_text = response.choices[0].message.content or ""
    logger.info("LLM analysis complete (%d chars)", len(analysis_text))

    return LLMResult(
        analysis_markdown=analysis_text,
        model_used=settings.openai_model,
    )
