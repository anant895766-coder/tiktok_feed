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
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<title>Short Video Feed</title>
<style>
  * { margin: 0; padding: 0; box-sizing: border-box; }
  html, body { height: 100%; overflow: hidden; background: #000; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; }
  #feed { height: 100vh; overflow-y: scroll; scroll-snap-type: y mandatory; -webkit-overflow-scrolling: touch; }
  .video-container { height: 100vh; width: 100vw; scroll-snap-align: start; display: flex; flex-direction: column; position: relative; background: #000; }
  video { width: 100vw; height: 100vh; object-fit: cover; display: block; }
  .overlay { position: absolute; inset: 0; display: flex; flex-direction: column; justify-content: space-between; padding: 12px; pointer-events: none; }
  .top-bar { display: flex; justify-content: space-between; align-items: flex-start; pointer-events: auto; }
  .logo { color: #fff; font-weight: 700; font-size: 1.5rem; letter-spacing: -0.5px; }
  .user-info { display: flex; align-items: center; gap: 8px; pointer-events: auto; margin-top: 8px; }
  .avatar { width: 28px; height: 28px; border-radius: 50%; background: linear-gradient(45deg, #ff0050, #ffada6); display: flex; align-items: center; justify-content: center; font-weight: 700; font-size: 0.75rem; color: #fff; flex-shrink: 0; }
  .user-text { display: flex; flex-direction: column; pointer-events: auto; }
  .username { color: #fff; font-weight: 600; font-size: 0.9rem; }
  .caption { color: #fff; font-size: 0.95rem; font-weight: 500; margin-top: 4px; pointer-events: auto; line-height: 1.3; }
  .music { color: #fff; font-size: 0.8rem; margin-top: 6px; pointer-events: auto; display: flex; align-items: center; gap: 6px; }
  .music-note { color: #fff; }
  .actions { position: absolute; right: 16px; bottom: 80px; display: flex; flex-direction: column; gap: 16px; pointer-events: auto; }
  .action-btn { display: flex; flex-direction: column; align-items: center; gap: 4px; background: rgba(0,0,0,0.5); backdrop-filter: blur(4px); border: none; color: #fff; width: 52px; padding: 10px; border-radius: 12px; cursor: pointer; }
  .action-btn svg { width: 28px; height: 28px; fill: #fff; }
  .action-btn span { font-size: 0.75rem; font-weight: 600; }
  .action-btn.liked { color: #ff2d55; }
  .action-btn.liked svg { fill: #ff2d55; }
  .bottom-bar { position: absolute; bottom: 0; left: 0; right: 0; height: 80px; background: rgba(0,0,0,0.6); backdrop-filter: blur(8px); display: flex; justify-content: space-around; align-items: center; pointer-events: auto; z-index: 10; }
  .nav-item { display: flex; flex-direction: column; align-items: center; gap: 4px; background: transparent; border: none; color: #888; width: 60px; padding: 8px; border-radius: 10px; cursor: pointer; font-size: 0.7rem; }
  .nav-item.active { color: #fff; background: rgba(255,255,255,0.1); }
  .nav-item svg { width: 24px; height: 24px; fill: currentColor; }
  .create-btn { position: absolute; bottom: 95px; left: 50%; transform: translateX(-50%); width: 60px; height: 60px; background: #ff0050; border-radius: 50%; display: flex; align-items: center; justify-content: center; border: none; color: #fff; font-size: 1.5rem; cursor: pointer; box-shadow: 0 4px 12px rgba(255,0,80,0.4); pointer-events: auto; z-index: 20; }
  .create-btn svg { width: 28px; height: 28px; fill: #fff; }
  .merge-panel { position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%); background: rgba(0,0,0,0.9); backdrop-filter: blur(12px); border: 1px solid rgba(255,255,255,0.2); border-radius: 16px; padding: 24px; width: 90vw; max-width: 400px; display: none; z-index: 30; pointer-events: auto; }
  .merge-panel h2 { color: #fff; margin-bottom: 16px; font-size: 1.25rem; }
  .checkbox-group { display: block; margin: 10px 0; color: #fff; font-size: 0.9rem; cursor: pointer; display: flex; align-items: center; gap: 10px; }
  .checkbox-group input { accent-color: #ff0050; width: 18px; height: 18px; }
  .merge-panel input[type="text"] { width: 100%; padding: 10px; margin: 12px 0; border: none; border-radius: 8px; background: rgba(255,255,255,0.1); color: #fff; }
  .merge-btn { width: 100%; padding: 12px; background: #ff0050; border: none; border-radius: 8px; color: #fff; font-weight: 700; font-size: 1rem; cursor: pointer; }
  .close-merge { position: absolute; top: 12px; right: 16px; color: #fff; background: transparent; border: none; font-size: 1.2rem; cursor: pointer; }
  .merge-result { margin-top: 12px; padding: 10px; border-radius: 8px; font-size: 0.85rem; display: none; }
  .merge-result.success { background: rgba(255,0,80,0.15); color: #ff0050; border: 1px solid rgba(255,0,80,0.3); }
  .merge-result.error { background: rgba(255,68,68,0.15); color: #ff4444; border: 1px solid rgba(255,68,68,0.3); }
  .loading { position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%); color: #fff; font-size: 1.2rem; }
  .hidden { display: none !important; }
  .video-error { position: absolute; inset: 0; background: #111; display: none; flex-direction: column; justify-content: center; align-items: center; color: #fff; pointer-events: none; }
  .video-error svg { width: 48px; height: 48px; margin-bottom: 12px; fill: #666; }
</style>
</head>
<body>
<div id="feed"></div>

<div class="merge-panel" id="mergePanel">
  <button class="close-merge" onclick="closeMerge()">&times;</button>
  <h2>Merge Videos</h2>
  <form id="mergeForm">
    <label class="checkbox-group"><input type="checkbox" name="video_ids" value="vid_001"> vid_001 — Big Buck Bunny #1</label>
    <label class="checkbox-group"><input type="checkbox" name="video_ids" value="vid_002"> vid_002 — Elephant Dream #2</label>
    <label class="checkbox-group"><input type="checkbox" name="video_ids" value="vid_003"> vid_003 — For Bigger Blazes #3</label>
    <label class="checkbox-group"><input type="checkbox" name="video_ids" value="vid_004"> vid_004 — For Bigger Escape #4</label>
    <label class="checkbox-group"><input type="checkbox" name="video_ids" value="vid_005"> vid_005 — For Bigger Fun #5</label>
    <label class="checkbox-group"><input type="checkbox" name="video_ids" value="vid_006"> vid_006 — For Bigger Joy #6</label>
    <label class="checkbox-group"><input type="checkbox" name="video_ids" value="vid_007"> vid_007 — For Bigger Meltdowns #7</label>
    <label class="checkbox-group"><input type="checkbox" name="video_ids" value="vid_008"> vid_008 — Sintel #8</label>
    <input type="text" name="title" placeholder="Optional merged title">
    <button type="submit" class="merge-btn">Merge Selected</button>
  </form>
  <div class="merge-result" id="mergeResult"></div>
</div>

<script>
const FEED_LIMIT = 10;
let currentCursor = null;
let isLoading = false;
let allItems = [];

function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}

function createVideoCard(item) {
  const v = item.video;
  const pb = item.playback;
  const isMerged = v.merged_from_ids && v.merged_from_ids.length > 0;
  const card = document.createElement('div');
  card.className = 'video-container';
  card.dataset.score = item.score;
  card.dataset.videoId = v.video_id;
  card.innerHTML = `
    <video
      src="https://lorem.space/sample-video/sample-10s-vertical-1080x1920.mp4"
      data-original-src="${escapeHtml(pb.playback_url)}"
      playsinline
      muted
      autoplay
      loop
      preload="metadata"
      poster=""
      style="transform: translateZ(0);"
    ></video>
    <div class="video-error" id="err-${v.video_id}">
      <svg viewBox="0 0 24 24"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm1 15h-2v-6h2v6zm0-8h-2V7h2v2z" fill="currentColor"/></svg>
      <div>Video unavailable</div><div id="err-detail-${v.video_id}" style="font-size:0.7rem;color:#888;margin-top:4px;"></div>
    </div>
    <div class="overlay">
      <div class="top-bar">
        <div class="logo">ShortFeed</div>
        <div class="user-info">
          <div class="avatar">${v.creator_id.charAt(0).toUpperCase()}</div>
          <div class="user-text">
            <div class="username">@${escapeHtml(v.creator_id)}</div>
          </div>
        </div>
      </div>
      <div class="caption">${escapeHtml(v.title)}</div>
      <div class="music"><span class="music-note">♪</span> Original sound - ${escapeHtml(v.creator_id)}</div>
    </div>
    <div class="actions">
      <button class="action-btn" onclick="toggleLike(this)" aria-label="Like">
        <svg viewBox="0 0 24 24"><path d="M12 21.35l-1.45-1.32C5.4 15.36 2 12.28 2 8.5 2 5.42 4.42 3 7.5 3c1.74 0 3.41 0.81 4.5 2.09C13.09 3.81 14.76 3 16.5 3 19.58 3 22 5.42 22 8.5c0 3.78-3.4 6.86-8.55 11.54L12 21.35z" fill="currentColor"/></svg>
        <span>3.2K</span>
      </button>
      <button class="action-btn" aria-label="Comment">
        <svg viewBox="0 0 24 24"><path d="M20 2H4c-1.1 0-2 .9-2 2v18l4-4h14c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2z" fill="currentColor"/></svg>
        <span>142</span>
      </button>
      <button class="action-btn" aria-label="Share">
        <svg viewBox="0 0 24 24"><path d="M18 16.08c-.76 0-1.44.3-1.96.77L8.91 12.7c.05-.23.09-.46.09-.7s-.04-.47-.09-.7l7.05-4.11c.54.5 1.25.81 2.04.88.76 0 1.44-.3 1.96-.77.52-.48.79-1.28.79-2.08 0-.8-.27-1.6-.79-2.08-.52-.47-1.2-.78-1.96-.77-.76 0-1.44.3-1.96.77L8.91 5.3c.05-.23.09-.46.09-.7s-.04-.47-.09-.7L18 2.92c.54.5.79 1.3.79 2.08 0 .8-.27 1.6-.79 2.08-.52.47-1.2.78-1.96.77-.76 0-1.44.3-1.96.77L6.06 12.29C5.5 12.82 5.5 13.67 5.5 14.5s0 1.68.5 2.22l7.05 4.11c.54.5 1.25.81 2.04.88.76 0 1.44-.3 1.96-.77.52-.48.79-1.28.79-2.08 0-.8-.27-1.6-.79-2.08-.52-.48-1.2-.79-1.96-.79M10.7 17.4c.52-.48.79-1.28.79-2.08 0-.8-.27-1.6-.79-2.08C9.9 13.3 9 12.49 9 11.5 9 10.6 10 9.7 11 9c1 0 2 .9 2 2.2 0 .8-.27 1.6-.79 2.08-.52.48-1.2.78-1.96.77s-1.44-.3-1.96-.77c-.52-.48-.79-1.28-.79-2.08 0-.8.27-1.6.79-2.08.47-.48 1.06-.78 1.7-.78.52 0 1 .3 1.44.57l-2.36 6.56c-.05.15-.08.31-.08.47s.03.31.08.47l2.36-6.56c-.44-.27-.92-.57-1.44-.57z" fill="currentColor"/></svg>
        <span>89</span>
      </button>
      <button class="action-btn" aria-label="Share">
        <svg viewBox="0 0 24 24"><path d="M18 16.08c-.76 0-1.44.3-1.96.77L8.91 12.7c.05-.23.09-.46.09-.7s-.04-.47-.09-.7l7.05-4.11c.54.5 1.25.81 2.04.88.76 0 1.44-.3 1.96-.77.52-.48.79-1.28.79-2.08 0-.8-.27-1.6-.79-2.08-.52-.47-1.2-.78-1.96-.77-.76 0-1.44.3-1.96.77L8.91 5.3c.05-.23.09-.46.09-.7s-.04-.47-.09-.7L18 2.92c.54.5.79 1.3.79 2.08 0 .8-.27 1.6-.79 2.08-.52.47-1.2.78-1.96.77-.76 0-1.44.3-1.96.77L6.06 12.29C5.5 12.82 5.5 13.67 5.5 14.5s0 1.68.5 2.22l7.05 4.11c.54.5 1.25.81 2.04.88.76 0 1.44-.3 1.96-.77.52-.48.79-1.28.79-2.08 0-.8-.27-1.6-.79-2.08-.52-.48-1.2-.79-1.96-.79M18 2.92l-7.05 4.11c.05.23.09.46.09.7s-.04.47-.09.7l-7.05 4.11c-.54.5-.79 1.3-.79 2.08 0 .8.27 1.6.79 2.08.52.48 1.2.78 1.96.77s1.44.3 1.96.77c.52.48.79 1.28.79 2.08 0 .8-.27 1.6-.79 2.08-.47.48-1.06.78-1.7.78-.52 0-1-.3-1.44-.57l2.36-6.56c.05-.15.08-.31.08-.47s-.03-.31-.08-.47l-2.36 6.56c.44.27.92.57 1.44.57 1.54 0 2.94-.99 3.57-2.36z" fill="currentColor"/></svg>
        <span>Share</span>
      </button>
    </div>
  `;

  const video = card.querySelector('video');
  const errorEl = card.querySelector('.video-error');

  video.addEventListener('error', (e) => {
    errorEl.style.display = 'flex';
    video.style.display = 'none';
    const detail = document.getElementById('err-detail-${v.video_id}');
    if (detail) detail.textContent = 'Error code: ' + video.error.code + ' | Original: ' + escapeHtml(pb.playback_url);
  });

  video.addEventListener('loadeddata', () => {
    errorEl.style.display = 'none';
    video.style.display = 'block';
  });

  // Auto-play when visible, pause when hidden
  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        video.play().catch(() => {});
      } else {
        video.pause();
      }
    });
  }, { threshold: 0.5 });
  observer.observe(card);

  // Merge button click
  if (isMerged) {
    const mergeInfo = document.createElement('div');
    mergeInfo.style.cssText = 'position:absolute; bottom:140px; left:16px; background:rgba(255,0,80,0.8); color:#fff; padding:6px 10px; border-radius:6px; font-size:0.75rem; pointer-events:auto;';
    mergeInfo.textContent = 'Merged: ' + v.merged_from_ids.join(', ');
    card.querySelector('.overlay').appendChild(mergeInfo);
  }

  return card;
}

async function loadFeed(cursor = null, append = false) {
  if (isLoading) return;
  isLoading = true;

  const url = cursor
    ? `/feed?user_id=user_001&limit=${FEED_LIMIT}&cursor=${encodeURIComponent(cursor)}`
    : `/feed?user_id=user_001&limit=${FEED_LIMIT}`;

  try {
    const res = await fetch(url);
    if (!res.ok) throw new Error('Failed to load feed');
    const data = await res.json();

    const feed = document.getElementById('feed');
    if (!append) {
      feed.innerHTML = '';
      allItems = [];
    }

    for (const item of data.items) {
      const card = createVideoCard(item);
      feed.appendChild(card);
      allItems.push(item);
    }

    currentCursor = data.next_cursor;
  } catch (err) {
    console.error(err);
  } finally {
    isLoading = false;
  }
}

function toggleLike(btn) {
  btn.classList.toggle('liked');
}

function openMerge() {
  document.getElementById('mergePanel').style.display = 'block';
}

function closeMerge() {
  document.getElementById('mergePanel').style.display = 'none';
  document.getElementById('mergeResult').style.display = 'none';
}

document.getElementById('mergeForm').onsubmit = async (e) => {
  e.preventDefault();
  const formData = new FormData(e.target);
  const videoIds = formData.getAll('video_ids');
  const title = formData.get('title') || undefined;
  const resultEl = document.getElementById('mergeResult');

  if (videoIds.length < 2 || videoIds.length > 3) {
    resultEl.style.display = 'block';
    resultEl.className = 'merge-result error';
    resultEl.textContent = 'Select 2–3 videos.';
    return;
  }

  try {
    const res = await fetch('/feed/merge', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ video_ids: videoIds, creator_id: 'user_001', title }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || 'Merge failed');

    resultEl.style.display = 'block';
    resultEl.className = 'merge-result success';
    resultEl.textContent = 'Created ' + data.merged_video.video_id + ' — ' + escapeHtml(data.merged_video.title) + ' (' + data.merged_video.duration_sec + 's)';
    e.target.reset();
    closeMerge();
    loadFeed(null);
  } catch (err) {
    resultEl.style.display = 'block';
    resultEl.className = 'merge-result error';
    resultEl.textContent = escapeHtml(err.message);
  }
};

// Start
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
    limit: int = Query(default=10, ge=1, le=100),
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
