from __future__ import annotations

from dataclasses import asdict
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from db import FeedDatabase
from feed_service import ShortVideoFeedService

db = FeedDatabase("feed_service.db")
db.seed_if_empty(target_video_count=50)
service = ShortVideoFeedService(db)

app = FastAPI(title="Short Video Feed Service", version="0.1.0")


class MergeRequest(BaseModel):
    creator_id: str = "user_001"
    video_ids: list[str] = Field(..., min_length=2, max_length=3)
    title: str | None = None
    abr_mode: str = "auto"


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
                for item in result["items"]  # type: ignore[attr-defined]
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
        return {
            "merged_video": {**asdict(merged_video), "created_at": merged_video.created_at.isoformat()},
            "playlist": {**asdict(merged_playlist), "created_at": merged_playlist.created_at.isoformat()},
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


if __name__ == "__main__":
    page_1 = service.get_feed(user_id="user_001", limit=3, abr_mode="high")
    print("Page 1 count:", page_1["count"], "Next cursor:", page_1["next_cursor"])
    for it in page_1["items"]:  # type: ignore[attr-defined]
        print(" -", it.video.video_id, it.video.title, "| score:", it.score, "|", it.reason)

    page_2 = service.get_feed(user_id="user_001", limit=3, cursor_token=page_1["next_cursor"])  # type: ignore[arg-type]
    print("Page 2 first video:", page_2["items"][0].video.video_id)  # type: ignore[index]

    merged_vid, pl = service.merge_videos(["vid_002", "vid_004", "vid_008"], creator_id="user_001", title="Action + Adventure Cut")
    print("Merged video created:", merged_vid.video_id, "Duration:", merged_vid.duration_sec, "Playlist:", pl.video_ids)