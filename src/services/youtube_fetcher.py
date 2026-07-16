"""
services/youtube_fetcher.py
----------------------------
Fetches comments from a YouTube video using yt-dlp.
yt-dlp is a well-maintained, open-source tool that does not require
an API key for public comment extraction.
"""

import logging
from dataclasses import dataclass

import yt_dlp

from src.config import settings

logger = logging.getLogger(__name__)


@dataclass
class YouTubeFetchResult:
    title: str
    comments: list[str]


def fetch_youtube_comments(url: str) -> YouTubeFetchResult:
    """
    Downloads comment metadata (no video download) from a YouTube URL.
    Returns a YouTubeFetchResult with the video title and list of comment texts.

    Raises:
        ValueError: if no comments are found or the URL is invalid.
        RuntimeError: if yt-dlp encounters an extraction error.
    """
    ydl_opts = {
        # Do not download the actual video
        "skip_download": True,
        "extract_flat": False,
        # Request comments
        "getcomments": True,
        "extractor_args": {
            "youtube": {
                "max_comments": [str(settings.max_comments)],
                "comment_sort": ["top"],
            }
        },
        # Suppress yt-dlp's own console output
        "quiet": True,
        "no_warnings": True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
    except yt_dlp.utils.DownloadError as exc:
        raise RuntimeError(f"yt-dlp failed to extract video info: {exc}") from exc

    if info is None:
        raise ValueError("yt-dlp returned no data for the given URL.")

    title: str = info.get("title", "Unknown Title")
    raw_comments: list[dict] = info.get("comments") or []

    if not raw_comments:
        raise ValueError(
            "No comments found. The video may have comments disabled, "
            "be private, or yt-dlp could not fetch them."
        )

    # Extract plain text, skip empty strings
    comment_texts = [
        c["text"]
        for c in raw_comments
        if isinstance(c.get("text"), str) and c["text"].strip()
    ]

    logger.info("Fetched %d comments from YouTube video: %s", len(comment_texts), title)
    return YouTubeFetchResult(title=title, comments=comment_texts)
