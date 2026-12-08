# Short Video Feed Service

A TikTok-style short video feed service with candidate scoring, cursor-based pagination, ABR metadata selection, and video merging.

## Project Layout

```
tiktok_feed/
├── models.py       # Domain models (User, Video, FeedItem, AbrSelection, ...)
├── db.py           # SQLite schema + 25-video seed from Google sample streams
├── pagination.py   # Stateless base64-encoded cursor pagination
├── abr.py          # Client/metadata-side ABR rendition selection stub
├── feed_service.py # Scoring, candidate generation, get_feed, merge_videos
├── api.py          # FastAPI HTTP API (/feed, /feed/merge)
├── ui.py           # FastHTML UI with HTMX pagination & merge form
├── vercel.json     # Vercel serverless deployment config
├── requirements.txt# Python dependencies for serverless deployment
└── api/index.py    # Vercel entry point (FastAPI + Mangum)
```

## Local Run (FastAPI)

```bash
pip install fastapi uvicorn
cd /Users/tnluser/tiktok_feed
python api.py
```

Then visit `http://localhost:8000/feed?user_id=user_001&limit=5` or view the interactive docs at `/docs`.

## Local Run (FastHTML UI)

```bash
pip install fasthtml
cd /Users/tnluser/tiktok_feed
python ui.py
```

Then visit `http://localhost:5001/`.

## Deploy to Vercel

```bash
vercel login
vercel
```

The API is served via `api/index.py` using Mangum (ASGI adapter). SQLite lives in `/tmp` (ephemeral per cold start); for production swap `FeedDatabase` for a managed Postgres.

## Key Features

- **Feed scoring**: base popularity + following boost (+25) + interest tag overlap (+10 each) + merged clip boost (+8) − recently watched penalty (−30)
- **Cursor pagination**: stateless, base64-encoded, duplicate-free across pages
- **ABR selection**: low / auto / high rendition metadata (540p, source, 1080p)
- **Video merge**: combine 2–3 videos into a new merged Video + Playlist