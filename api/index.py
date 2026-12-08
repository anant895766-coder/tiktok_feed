from __future__ import annotations

import os
import sys
from typing import Any
from html import escape

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from mangum import Mangum

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from db import FeedDatabase
from feed_service import ShortVideoFeedService

db = FeedDatabase()
db.seed_if_empty(target_video_count=25)
service = ShortVideoFeedService(db)

app = FastAPI(title="Short Video Feed Service", version="0.1.0")


class MergeRequest(BaseModel):
    creator_id: str = "user_001"
    video_ids: list[str] = Field(..., min_length=2, max_length=3)
    title: str | None = None
    abr_mode: str = "auto"


HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Short Video Feed</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #0f0f0f; color: #fff; padding: 16px; }
  header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; padding-bottom: 16px; border-bottom: 1px solid #333; }
  h1 { font-size: 1.5rem; }
  .badge { background: #1db954; color: #fff; padding: 4px 10px; border-radius: 16px; font-size: 0.8rem; }
  .card { background: #1a1a1a; border: 1px solid #333; border-radius: 12px; padding: 16px; margin-bottom: 16px; }
  .card h2 { margin-bottom: 12px; font-size: 1.1rem; }
  video { width: 100%; max-width: 480px; border-radius: 8px; background: #000; margin-bottom: 12px; }
  .meta { font-size: 0.85rem; color: #aaa; margin-bottom: 4px; }
  .meta strong { color: #fff; }
  .abr { display: inline-block; background: #333; padding: 2px 8px; border-radius: 4px; font-size: 0.75rem; margin-right: 6px; }
  .merge-form { background: #1a1a1a; border: 1px solid #333; border-radius: 12px; padding: 16px; margin-bottom: 20px; }
  .merge-form h2 { margin-bottom: 12px; }
  .checkbox-group { display: block; margin: 6px 0; font-size: 0.9rem; }
  .checkbox-group input { margin-right: 6px; }
  button.merge-btn { background: #1db954; color: #fff; border: none; padding: 10px 20px; border-radius: 6px; font-weight: 600; cursor: pointer; margin-top: 10px; }
  button.merge-btn:hover { background: #1ed760; }
  button.merge-btn:disabled { background: #555; cursor: not-allowed; }
  .result { margin-top: 12px; padding: 10px; border-radius: 6px; font-size: 0.9rem; }
  .result.success { background: #1db95422; color: #1db954; border: 1px solid #1db954; }
  .result.error { background: #ff444422; color: #ff4444; border: 1px solid #ff4444; }
  .pagination { display: flex; gap: 8px; margin-top: 16px; }
  button { background: #333; color: #fff; border: 1px solid #555; padding: 8px 16px; border-radius: 6px; cursor: pointer; font-size: 0.9rem; }
  button:hover { background: #444; }
  button:disabled { opacity: 0.5; cursor: not-allowed; }
  .cursor-info { font-size: 0.75rem; color: #666; margin-top: 8px; }
</style>
</head>
<body>
<header>
  <h1>Short Video Feed</h1>
  <div class="badge">Vercel + PostgreSQL</div>
</header>

<div class="merge-form">
  <h2>Merge 2–3 Videos</h2>
  <form id="mergeForm" class="checkbox-group">
    <label class="checkbox-group"><input type="checkbox" name="video_ids" value="vid_001"> vid_001 — Big Buck Bunny #1</label>
    <label class="checkbox-group"><input type="checkbox" name="video_ids" value="vid_002"> vid_002 — Elephant Dream #2</label>
    <label class="checkbox-group"><input type="checkbox" name="video_ids" value="vid_003"> vid_003 — For Bigger Blazes #3</label>
    <label class="checkbox-group"><input type="checkbox" name="video_ids" value="vid_004"> vid_004 — For Bigger Escape #4</label>
    <label class="checkbox-group"><input type="checkbox" name="video_ids" value="vid_005"> vid_005 — For Bigger Fun #5</label>
    <label class="checkbox-group"><input type="checkbox" name="video_ids" value="vid_006"> vid_006 — For Bigger Joy #6</label>
    <label class="checkbox-group"><input type="checkbox" name="video_ids" value="vid_007"> vid_007 — For Bigger Meltdowns #7</label>
    <label class="checkbox-group"><input type="checkbox" name="video_ids" value="vid_008"> vid_008 — Sintel #8</label>
    <input type="text" name="title" placeholder="Optional merged title" style="margin-top:10px;padding:6px;border-radius:4px;border:none;width:100%;">
    <button type="submit" class="merge-btn" id="mergeBtn">Merge Selected Videos</button>
  </form>
  <div id="mergeResult"></div>
</div>

<h2>Ranked Feed</h2>
<div id="feedContainer"></div>
<div id="feedPagination"></div>

<script>
const FEED_URL = '/feed?user_id=user_001&limit=4';
let currentCursor = null;

async function loadFeed(cursor = null) {
  const url = cursor ? `/feed?user_id=user_001&limit=4&cursor=${encodeURIComponent(cursor)}` : FEED_URL;
  const res = await fetch(url);
  const data = await res.json();
  const container = document.getElementById('feedContainer');
  container.innerHTML = '';

  for (const item of data.items) {
    const v = item.video;
    const card = document.createElement('div');
    card.className = 'card';
    card.innerHTML = `
      <h2>${escape(v.title)} (${v.video_id})</h2>
      <video controls>
        <source src="${escape(item.playback.playback_url)}" type="video/mp4">
        Your browser does not support the video tag.
      </video>
      <div class="meta"><strong>Creator:</strong> ${escape(v.creator_id)}</div>
      <div class="meta"><strong>Score:</strong> ${item.score} | ${escape(item.reason)}</div>
      <div class="meta"><strong>Tags:</strong> ${v.tags.join(', ')} | <strong>Duration:</strong> ${v.duration_sec}s</div>
      <div class="meta"><strong>ABR:</strong> <span class="abr">${escape(item.playback.requested_mode)}</span>${escape(item.playback.selected_resolution)} @ ${item.playback.selected_bitrate_kbps} kbps</div>
      ${v.merged_from_ids && v.merged_from_ids.length ? `<div class="meta"><strong>Merged from:</strong> ${v.merged_from_ids.join(', ')}</div>` : ''}
    `;
    container.appendChild(card);
  }

  currentCursor = data.next_cursor;
  const pagination = document.getElementById('feedPagination');
  pagination.innerHTML = '';
  if (currentCursor) {
    const btn = document.createElement('button');
    btn.textContent = 'Next Page →';
    btn.onclick = () => loadFeed(currentCursor);
    pagination.appendChild(btn);
  }
  const resetBtn = document.createElement('button');
  resetBtn.textContent = 'Reset to Top';
  resetBtn.onclick = () => loadFeed(null);
  pagination.appendChild(resetBtn);
}

document.getElementById('mergeForm').onsubmit = async (e) => {
  e.preventDefault();
  const btn = document.getElementById('mergeBtn');
  const result = document.getElementById('mergeResult');
  const formData = new FormData(e.target);
  const videoIds = formData.getAll('video_ids');
  const title = formData.get('title') || undefined;

  if (videoIds.length < 2 || videoIds.length > 3) {
    result.innerHTML = '<div class="result error">Select 2–3 videos.</div>';
    return;
  }

  btn.disabled = true;
  result.innerHTML = '<div class="result">Merging...</div>';

  try {
    const res = await fetch('/feed/merge', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ video_ids: videoIds, creator_id: 'user_001', title }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || 'Merge failed');

    result.innerHTML = `<div class="result success">Created ${data.merged_video.video_id} — ${escape(data.merged_video.title)} (${data.merged_video.duration_sec}s)</div>`;
    e.target.reset();
    loadFeed(null);
  } catch (err) {
    result.innerHTML = `<div class="result error">${escape(err.message)}</div>`;
  } finally {
    btn.disabled = false;
  }
};

loadFeed(null);
</script>
</body>
</html>"""


@app.get("/", response_class=HTMLResponse)
def root() -> HTMLResponse:
    return HTMLResponse(content=HTML_PAGE)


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


handler = Mangum(app)
