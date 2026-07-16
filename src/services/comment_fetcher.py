"""
services/comment_fetcher.py
----------------------------
Central dispatcher: given any URL, detects the platform and delegates
to the correct platform-specific fetcher.
Adding a new platform = add a branch here + a new fetcher module.
"""

import logging
from dataclasses import dataclass

from src.services.platform_detector import Platform, detect_platform
from src.services.youtube_fetcher import fetch_youtube_comments
from src.services.reddit_fetcher import fetch_reddit_comments

logger = logging.getLogger(__name__)


@dataclass
class FetchResult:
    platform: Platform
    title: str
    comments: list[str]


def fetch_comments(url: str) -> FetchResult:
    """
    Detects the platform from *url* and returns a FetchResult containing
    the platform, post/video title, and list of comment strings.

    Raises:
        ValueError: for unsupported platforms or configuration issues.
        RuntimeError: for underlying fetcher errors.
    """
    platform = detect_platform(url)
    logger.info("Detected platform: %s for URL: %s", platform, url)

    if platform == Platform.YOUTUBE:
        result = fetch_youtube_comments(url)
        return FetchResult(
            platform=platform,
            title=result.title,
            comments=result.comments,
        )

    if platform == Platform.REDDIT:
        result = fetch_reddit_comments(url)
        return FetchResult(
            platform=platform,
            title=result.title,
            comments=result.comments,
        )

    raise ValueError(
        f"Platform not supported: '{url}'. "
        "Currently supported platforms: YouTube, Reddit."
    )
