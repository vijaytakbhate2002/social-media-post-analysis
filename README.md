# Social Media Engagement Analyzer — EngageIQ

A FastAPI web application that analyzes social media post engagement using **NLP + LLM**.  
Paste a YouTube or Reddit URL → the app fetches all comments → generates a rich analysis report.

---

## Features

| Feature | Details |
|---|---|
| 🔍 Auto-detect platform | Regex-based URL detection (YouTube, Reddit) |
| 💬 Comment fetching | YouTube via `yt-dlp` (no API key), Reddit via PRAW |
| ☁️ Word Cloud | Stopword-filtered, plasma-colored word cloud |
| 📊 Keyword Frequency | Top 15 terms as horizontal bar chart |
| 💬 Sentiment Analysis | Positive / Neutral / Negative donut chart via TextBlob |
| 🤖 LLM Deep Analysis | 7-section engagement report via OpenAI GPT |
| 🌑 Premium Dark UI | Glassmorphism design with animated background |

---

## Supported Platforms

| Platform | Method | API Key Required |
|---|---|---|
| **YouTube** | `yt-dlp` | ❌ No |
| **Reddit** | PRAW | ✅ Free Reddit app |

> Twitter/X, Instagram, TikTok do not offer public comment APIs and are not supported.

---

## Quick Start

### 1. Clone / enter the project

```bash
cd social_medial_post_engagement_analysis_v2
```

### 2. Create a virtual environment

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment

```bash
cp .env.example .env
# Edit .env and fill in your keys
```

Minimum required for YouTube analysis:
```
OPENAI_API_KEY=sk-...
```

For Reddit support, also add:
```
REDDIT_CLIENT_ID=...
REDDIT_CLIENT_SECRET=...
```

### 5. Run the server

```bash
uvicorn src.main:app --reload
```

Open **http://localhost:8000** in your browser.

---

## Project Structure

```
src/
├── main.py                    # FastAPI app, routes
├── config.py                  # Settings via pydantic-settings
├── models.py                  # Request/Response Pydantic models
│
├── services/
│   ├── platform_detector.py   # URL → Platform enum
│   ├── comment_fetcher.py     # Dispatcher
│   ├── youtube_fetcher.py     # yt-dlp fetcher
│   └── reddit_fetcher.py      # PRAW fetcher
│
├── analysis/
│   ├── nlp_analyzer.py        # Word cloud, frequency, sentiment
│   └── llm_analyzer.py        # OpenAI GPT analysis
│
└── static/
    ├── index.html             # Single-page app
    ├── style.css              # Dark glassmorphism design
    └── app.js                 # Chart.js + API calls
```

---

## Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `OPENAI_API_KEY` | ✅ | — | OpenAI secret key |
| `OPENAI_MODEL` | ❌ | `gpt-4o-mini` | OpenAI model |
| `REDDIT_CLIENT_ID` | ❌* | — | Reddit app client ID |
| `REDDIT_CLIENT_SECRET` | ❌* | — | Reddit app secret |
| `REDDIT_USER_AGENT` | ❌ | `social-engagement-analyzer/1.0` | Reddit user agent |
| `MAX_COMMENTS` | ❌ | `500` | Max comments to fetch |

*Required for Reddit URLs

---

## API

| Method | Path | Description |
|---|---|---|
| `GET` | `/` | Serves the SPA |
| `GET` | `/health` | Health check |
| `POST` | `/api/analyze` | Full analysis pipeline |
| `GET` | `/docs` | Swagger UI |

### POST /api/analyze

**Request:**
```json
{ "url": "https://youtube.com/watch?v=..." }
```

**Response:**
```json
{
  "platform": "YouTube",
  "post_title": "...",
  "comment_count": 487,
  "nlp": {
    "wordcloud_image": "<base64 PNG>",
    "top_words": [{"word": "amazing", "count": 42}],
    "sentiment": { "positive": 310, "neutral": 120, "negative": 57, ... },
    "total_tokens_analyzed": 8423
  },
  "llm": {
    "analysis_markdown": "## Overall Sentiment...",
    "model_used": "gpt-4o-mini"
  }
}
```

---

## Getting a Reddit API Key

1. Go to https://www.reddit.com/prefs/apps
2. Click **"create another app"**
3. Select **"script"** type
4. Fill in name & redirect URI (`http://localhost`)
5. Copy the `client_id` (below app name) and `client_secret`

---

## License

MIT
