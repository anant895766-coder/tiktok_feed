from __future__ import annotations

import os
import sys
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field
from mangum import Mangum

# Allow imports from the project root (where models.py, db.py, etc. live)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from db import FeedDatabase
from feed_service import ShortVideoFeedService

# Vercel: only /tmp is writable, so SQLite lives there (ephemeral per cold start)
DB_PATH = "/tmp/feed_service.db"

db = FeedDatabase(DB_PATH)
db.seed_if_empty(target_video_count=25)
service = ShortVideoFeedService(db)

app = FastAPI(title="Short Video Feed Service", version="0.1.0")


class MergeRequest(BaseModel):
    creator_id: str = "user_001"
    video_ids: list[str] = Field(..., min_length=2, max_length=3)
    title: str | None = None
    abr_mode: str = "auto"


@app.get("/")
def root() -> dict[str, Any]:
    return {
        "service": "Short Video Feed Service",
        "version": "0.1.0",
        "endpoints": {
            "GET /feed": "Get paginated video feed",
            "POST /feed/merge": "Merge 2–3 videos into a new playlist",
        },
        "docs": "Add ?user_id=user_001&limit=5 to /feed",
    }


@app.get("/feed")
def get_feed(
    user_id: str = "user_001",
    limit: int = Query(default=5, ge=1, le=25),
    cursor: str | None = None,
    abr_mode: str = "auto",
    bandwidth_kbps: int | None = None,
) -> dict[str, Any]:
    try:
        result = service.get_feed(
            user_id=user_id,
            limit=limit,
            cursor_token=cursor,
            abr_mode=abr_mode,
            bandwidth_kbps=bandwidth_kbps,
        )
        from dataclasses import asdict
        return {
            "user_id": result["user_id"],
            "count": result["count"],
            "next_cursor": result["next_cursor"],
            "items": [
                {
                    "video": {**asdict(item.video), "created_at": item.video.created_at.isoformat()},
                    "score": item.score,
                    "reason": item.reason,
                    "playback": asdict(item.playback),
                }
                for item in result["items"]
            ],
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/feed/merge")
def merge_videos_endpoint(req: MergeRequest) -> dict[str, Any]:
    try:
        merged_video, merged_playlist = service.merge_videos(
            video_ids=req.video_ids,
            creator_id=req.creator_id,
            title=req.title,
            abr_mode=req.abr_mode,
        )
        from dataclasses import asdict
        return {
            "merged_video": {**asdict(merged_video), "created_at": merged_video.created_at.isoformat()},
            "playlist": {**asdict(merged_playlist), "created_at": merged_playlist.created_at.isoformat()},
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


# Vercel serverless handler
handler = Mangum(app)