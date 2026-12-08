from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

import sys

_DATACLASS_KWARGS = {"slots": True} if sys.version_info >= (3, 10) else {}


@dataclass(**_DATACLASS_KWARGS)
class User:
    user_id: str
    interests: list[str] = field(default_factory=list)
    recent_watched_ids: list[str] = field(default_factory=list)
    following_ids: set[str] = field(default_factory=set)
    follower_ids: set[str] = field(default_factory=set)


@dataclass(**_DATACLASS_KWARGS)
class BitrateVariant:
    resolution: str        # e.g., "1080p", "720p", "480p"
    bitrate_kbps: int      # e.g., 2500, 1200, 600
    stream_url: str


@dataclass(**_DATACLASS_KWARGS)
class Video:
    video_id: str
    creator_id: str
    title: str
    tags: list[str]
    duration_sec: int
    resolution: str
    bitrate_kbps: int
    video_url: str
    created_at: datetime
    base_popularity: float
    merged_from_ids: list[str] = field(default_factory=list)


@dataclass(**_DATACLASS_KWARGS)
class TranscodeVideo:
    transcode_id: str
    source_video_id: str
    profile: str           # e.g., "source_passthrough", "abr_ready"
    resolution: str
    bitrate_kbps: int
    playback_url: str
    created_at: datetime


@dataclass(**_DATACLASS_KWARGS)
class Playlist:
    playlist_id: str
    name: str
    video_ids: list[str]
    created_at: datetime


@dataclass(**_DATACLASS_KWARGS)
class MasterPlaylist:
    master_playlist_id: str
    user_id: str
    playlist_ids: list[str]
    updated_at: datetime


@dataclass(**_DATACLASS_KWARGS)
class AbrSelection:
    video_id: str
    requested_mode: str    # "auto" | "low" | "medium" | "high"
    selected_resolution: str
    selected_bitrate_kbps: int
    playback_url: str
    notes: str


@dataclass(**_DATACLASS_KWARGS)
class FeedItem:
    video: Video
    score: float
    reason: str
    playback: AbrSelection