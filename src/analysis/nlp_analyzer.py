"""
analysis/nlp_analyzer.py
-------------------------
Performs NLP-based analysis on a list of comment strings:
  - Text preprocessing: lowercasing, URL/punctuation removal, stopword filtering
  - Word frequency counting
  - Word cloud generation (base64-encoded PNG)
  - Sentiment analysis via TextBlob

Design principle: each step is a pure function so it can be tested and
swapped independently.
"""

import base64
import io
import logging
import re
import string
from collections import Counter

import nltk
from nltk.corpus import stopwords
from textblob import TextBlob
from wordcloud import WordCloud

from src.models import NLPResult, SentimentDistribution, WordFrequency

logger = logging.getLogger(__name__)

# ── One-time NLTK data download ───────────────────────────────────────────────
# Download required corpora at module load time; silently skip if present.
_NLTK_REQUIRED = {
    "stopwords": "corpora/stopwords",
    "punkt": "tokenizers/punkt",
    "punkt_tab": "tokenizers/punkt_tab",
    "averaged_perceptron_tagger": "taggers/averaged_perceptron_tagger",
}
for _pkg, _path in _NLTK_REQUIRED.items():
    try:
        nltk.data.find(_path)
    except LookupError:
        nltk.download(_pkg, quiet=True)

# ── Stopword set ──────────────────────────────────────────────────────────────
_NLTK_STOPWORDS: set[str] = set(stopwords.words("english"))

# Additional filler words common in social media comments that carry no signal
_EXTRA_STOPWORDS: set[str] = {
    "like", "just", "get", "one", "got", "know", "would", "could", "should",
    "really", "even", "also", "much", "many", "still", "well", "make",
    "way", "good", "great", "video", "watch", "watching", "comment",
    "subscribe", "channel", "people", "thing", "things", "time", "going",
    "come", "think", "want", "need", "use", "look", "see", "said",
    "actually", "literally", "basically", "something", "everything",
    "everyone", "someone", "never", "always", "every", "us", "im", "ive",
    "id", "ur", "u", "r", "lol", "omg", "wtf", "yeah", "yep", "yes", "ok",
    "okay", "oh", "ah", "um", "uh", "dont", "doesnt", "wasnt", "isnt",
    "cant", "wont", "didnt", "couldnt", "wouldnt", "shouldnt",
    # numbers / single chars are filtered by length anyway
}

ALL_STOPWORDS: set[str] = _NLTK_STOPWORDS | _EXTRA_STOPWORDS

# ── Helpers ───────────────────────────────────────────────────────────────────
_URL_RE = re.compile(r"https?://\S+|www\.\S+")
_NON_ALPHA_RE = re.compile(r"[^a-z\s]")


def _preprocess(text: str) -> list[str]:
    """
    Lowercases, strips URLs, removes non-alpha characters, tokenises,
    and filters stopwords and very short tokens.
    Returns a list of clean word tokens.
    """
    text = text.lower()
    text = _URL_RE.sub(" ", text)
    text = _NON_ALPHA_RE.sub(" ", text)
    tokens = text.split()
    return [
        t for t in tokens
        if len(t) > 2 and t not in ALL_STOPWORDS
    ]


def _build_frequency(tokens: list[str], top_n: int = 30) -> list[WordFrequency]:
    counter = Counter(tokens)
    return [
        WordFrequency(word=word, count=count)
        for word, count in counter.most_common(top_n)
    ]


def _generate_wordcloud(tokens: list[str]) -> str:
    """
    Generates a word cloud from token list and returns a base64-encoded PNG string.
    """
    if not tokens:
        raise ValueError("No tokens available to generate a word cloud.")

    text = " ".join(tokens)
    wc = WordCloud(
        width=900,
        height=450,
        background_color="#0f0f1a",   # matches dark UI theme
        colormap="plasma",
        max_words=150,
        collocations=False,
        prefer_horizontal=0.85,
        margin=10,
    ).generate(text)

    buffer = io.BytesIO()
    wc.to_image().save(buffer, format="PNG")
    buffer.seek(0)
    return base64.b64encode(buffer.read()).decode("utf-8")


def _analyze_sentiment(comments: list[str]) -> SentimentDistribution:
    """
    Uses TextBlob polarity to classify each comment as positive/neutral/negative.
    Polarity ranges from -1.0 (very negative) to +1.0 (very positive).
    Neutral threshold: -0.05 < polarity < 0.05.
    """
    positive = neutral = negative = 0

    for comment in comments:
        polarity = TextBlob(comment).sentiment.polarity
        if polarity > 0.05:
            positive += 1
        elif polarity < -0.05:
            negative += 1
        else:
            neutral += 1

    total = len(comments) or 1
    return SentimentDistribution(
        positive=positive,
        neutral=neutral,
        negative=negative,
        positive_pct=round(positive / total * 100, 1),
        neutral_pct=round(neutral / total * 100, 1),
        negative_pct=round(negative / total * 100, 1),
    )


# ── Public API ────────────────────────────────────────────────────────────────

def run_nlp_analysis(comments: list[str]) -> NLPResult:
    """
    Main entry point: runs the full NLP pipeline on a list of comment strings.
    Returns an NLPResult suitable for API serialisation.
    """
    logger.info("Starting NLP analysis on %d comments", len(comments))

    # 1. Preprocess all comments and collect all tokens
    all_tokens: list[str] = []
    for comment in comments:
        all_tokens.extend(_preprocess(comment))

    logger.info("Total tokens after preprocessing: %d", len(all_tokens))

    if not all_tokens:
        raise ValueError(
            "No meaningful words found after preprocessing. "
            "The comments may be in a non-English language or contain only stopwords."
        )

    # 2. Word frequency
    top_words = _build_frequency(all_tokens, top_n=30)

    # 3. Word cloud
    wordcloud_image = _generate_wordcloud(all_tokens)

    # 4. Sentiment (run on original comments, not tokens)
    sentiment = _analyze_sentiment(comments)

    return NLPResult(
        wordcloud_image=wordcloud_image,
        top_words=top_words,
        sentiment=sentiment,
        total_tokens_analyzed=len(all_tokens),
    )
