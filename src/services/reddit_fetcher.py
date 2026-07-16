"""
services/reddit_fetcher.py
---------------------------
Fetches comments from a Reddit post using the PRAW library.
Requires REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET in the environment.
"""

import logging
from dataclasses import dataclass

import praw
from praw.models import MoreComments

from src.config import settings

logger = logging.getLogger(__name__)


@dataclass
class RedditFetchResult:
    title: str
    comments: list[str]


def _get_reddit_client() -> praw.Reddit:
    """Initialise a read-only Reddit client from application settings."""
    if not settings.reddit_client_id or not settings.reddit_client_secret:
        raise ValueError(
            "Reddit API credentials are not configured. "
            "Set REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET in your .env file."
        )
    return praw.Reddit(
        client_id=settings.reddit_client_id,
        client_secret=settings.reddit_client_secret,
        user_agent=settings.reddit_user_agent,
        # Read-only mode — no account login needed (praw 8.x)
        ratelimit_seconds=300,
        read_only=True,
    )


def fetch_reddit_comments(url: str) -> RedditFetchResult:
    """
    Fetches comments from a Reddit post URL.
    Flattens the comment forest (top-level + nested replies).

    Raises:
        ValueError: if credentials are missing or no comments are found.
        RuntimeError: on unexpected PRAW errors.
    """
    reddit = _get_reddit_client()

    try:
        submission = reddit.submission(url=url)
        # Replace "load more" stubs up to our comment limit
        submission.comments.replace_more(limit=0)
        all_comments = submission.comments.list()
    except Exception as exc:
        raise RuntimeError(f"Reddit API error: {exc}") from exc

    title: str = submission.title

    comment_texts: list[str] = []
    for comment in all_comments:
        if isinstance(comment, MoreComments):
            continue
        body = getattr(comment, "body", "")
        # Skip deleted/removed comments
        if body and body not in ("[deleted]", "[removed]"):
            comment_texts.append(body.strip())
        if len(comment_texts) >= settings.max_comments:
            break

    if not comment_texts:
        raise ValueError("No comments found on this Reddit post.")

    logger.info("Fetched %d comments from Reddit post: %s", len(comment_texts), title)
    return RedditFetchResult(title=title, comments=comment_texts)
