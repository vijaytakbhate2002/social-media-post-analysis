"""
services/platform_detector.py
-------------------------------
Detects which social media platform a URL belongs to using regex patterns.
Adding support for a new platform only requires adding a pattern here.
"""

import re
from enum import Enum


class Platform(str, Enum):
    YOUTUBE = "YouTube"
    REDDIT = "Reddit"
    UNSUPPORTED = "Unsupported"


# Each entry: (Platform, compiled_regex)
_PLATFORM_PATTERNS: list[tuple[Platform, re.Pattern]] = [
    (
        Platform.YOUTUBE,
        re.compile(
            r"(?:https?://)?(?:www\.|m\.)?(?:youtube\.com/watch\?.*v=|youtu\.be/)[\w\-]+",
            re.IGNORECASE,
        ),
    ),
    (
        Platform.REDDIT,
        re.compile(
            r"(?:https?://)?(?:www\.|old\.)?reddit\.com/r/\w+/comments/\w+",
            re.IGNORECASE,
        ),
    ),
]


def detect_platform(url: str) -> Platform:
    """
    Returns the Platform enum matching the given URL,
    or Platform.UNSUPPORTED if no pattern matches.
    """
    for platform, pattern in _PLATFORM_PATTERNS:
        if pattern.search(url):
            return platform
    return Platform.UNSUPPORTED
