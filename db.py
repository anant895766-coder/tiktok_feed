from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from models import MasterPlaylist, Playlist, TranscodeVideo, User, Video

SAMPLE_STREAMS: list[tuple[str, str, int, list[str]]] = [
    ("Big Buck Bunny", "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/BigBuckBunny.mp4", 60, ["animation", "comedy", "nature"]),
    ("Elephant Dream", "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/ElephantsDream.mp4", 65, ["scifi", "animation", "art"]),
    ("For Bigger Blazes", "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/ForBiggerBlazes.mp4", 15, ["action", "fire", "promo"]),
    ("For Bigger Escape", "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/ForBiggerEscape.mp4", 15, ["adventure", "travel", "outdoor"]),
    ("For Bigger Fun", "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/ForBiggerFun.mp4", 60, ["comedy", "family", "fun"]),
    ("For Bigger Joy", "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/ForBiggerJoy.mp4", 15, ["lifestyle", "joy", "vibes"]),
    ("For Bigger Meltdowns", "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/ForBiggerMeltdowns.mp4", 15, ["drama", "comedy", "short"]),
    ("Sintel", "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/Sintel.mp4", 88, ["fantasy", "animation", "dragon"]),
    ("Subaru Outback On Street", "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/SubaruOutbackOnStreetAndDirt.mp4", 30, ["cars", "offroad", "driving"]),
    ("Tears of Steel", "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/TearsOfSteel.mp4", 73, ["scifi", "vfx", "film"]),
    ("Volkswagen GTI Review", "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/VolkswagenGTIReview.mp4", 45, ["cars", "review", "tech"]),
    ("We Are Going On Bullrun", "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/WeAreGoingOnBullrun.mp4", 45, ["cars", "roadtrip", "adventure"]),
    ("What Car Can You Get", "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/WhatCarCanYouGetForAGrand.mp4", 40, ["cars", "budget", "guide"]),
]


class FeedDatabase:
    def __init__(self, db_path: str | Path = "feed_service.db") -> None:
        self.db_path = str(db_path)
        self.database_url = (
            os.getenv("DATABASE_URL")
            or os.getenv("POSTGRES_URL")
            or os.getenv("PRISMA_DATABASE_URL")
            or os.getenv("DATABASE_URL_POOLED")
        )
        self._init_schema()

    def _connect_sqlite(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _pg_conn(self):
        import psycopg2
        from psycopg2.extras import RealDictCursor
        conn = psycopg2.connect(self.database_url, cursor_factory=RealDictCursor)
        conn.autocommit = True
        return conn

    def _init_schema(self) -> None:
        if self.database_url:
            self._init_schema_postgres()
        else:
            self._init_schema_sqlite()

    def _init_schema_sqlite(self) -> None:
        conn = self._connect_sqlite()
        try:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS videos (
                    video_id TEXT PRIMARY KEY,
                    creator_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    tags_json TEXT NOT NULL,
                    duration_sec INTEGER NOT NULL,
                    resolution TEXT NOT NULL,
                    bitrate_kbps INTEGER NOT NULL,
                    video_url TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    base_popularity REAL NOT NULL,
                    merged_from_json TEXT NOT NULL DEFAULT '[]'
                );
                CREATE TABLE IF NOT EXISTS transcode_videos (
                    transcode_id TEXT PRIMARY KEY,
                    source_video_id TEXT NOT NULL,
                    profile TEXT NOT NULL,
                    resolution TEXT NOT NULL,
                    bitrate_kbps INTEGER NOT NULL,
                    playback_url TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS playlist (
                    playlist_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    video_ids_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS master_playlist (
                    master_playlist_id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    playlist_ids_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS users (
                    user_id TEXT PRIMARY KEY,
                    interests_json TEXT NOT NULL,
                    recent_watched_json TEXT NOT NULL,
                    following_json TEXT NOT NULL,
                    follower_json TEXT NOT NULL
                );
                """
            )
        finally:
            conn.close()

    def _init_schema_postgres(self) -> None:
        conn = self._pg_conn()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS videos (
                        video_id TEXT PRIMARY KEY,
                        creator_id TEXT NOT NULL,
                        title TEXT NOT NULL,
                        tags_json TEXT NOT NULL,
                        duration_sec INTEGER NOT NULL,
                        resolution TEXT NOT NULL,
                        bitrate_kbps INTEGER NOT NULL,
                        video_url TEXT NOT NULL,
                        created_at TEXT NOT NULL,
                        base_popularity REAL NOT NULL,
                        merged_from_json TEXT NOT NULL DEFAULT '[]'
                    );
                    CREATE TABLE IF NOT EXISTS transcode_videos (
                        transcode_id TEXT PRIMARY KEY,
                        source_video_id TEXT NOT NULL,
                        profile TEXT NOT NULL,
                        resolution TEXT NOT NULL,
                        bitrate_kbps INTEGER NOT NULL,
                        playback_url TEXT NOT NULL,
                        created_at TEXT NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS playlist (
                        playlist_id TEXT PRIMARY KEY,
                        name TEXT NOT NULL,
                        video_ids_json TEXT NOT NULL,
                        created_at TEXT NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS master_playlist (
                        master_playlist_id TEXT PRIMARY KEY,
                        user_id TEXT NOT NULL,
                        playlist_ids_json TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS users (
                        user_id TEXT PRIMARY KEY,
                        interests_json TEXT NOT NULL,
                        recent_watched_json TEXT NOT NULL,
                        following_json TEXT NOT NULL,
                        follower_json TEXT NOT NULL
                    );
                    """
                )
        finally:
            conn.close()

    @staticmethod
    def _row_to_video(row) -> Video:
        return Video(
            video_id=row["video_id"],
            creator_id=row["creator_id"],
            title=row["title"],
            tags=json.loads(row["tags_json"]),
            duration_sec=row["duration_sec"],
            resolution=row["resolution"],
            bitrate_kbps=row["bitrate_kbps"],
            video_url=row["video_url"],
            created_at=datetime.fromisoformat(row["created_at"]),
            base_popularity=row["base_popularity"],
            merged_from_ids=json.loads(row["merged_from_json"]),
        )

    def seed_if_empty(self, target_video_count: int = 25) -> None:
        if self.database_url:
            self._seed_postgres(target_video_count)
        else:
            self._seed_sqlite(target_video_count)

    def _seed_sqlite(self, target_video_count: int) -> None:
        conn = self._connect_sqlite()
        try:
            count = conn.execute("SELECT COUNT(*) AS c FROM videos").fetchone()["c"]
            if count >= target_video_count:
                return
        finally:
            conn.close()

        now = datetime.now(timezone.utc)
        creators = ["creator_alpha", "creator_beta", "creator_gamma", "creator_delta", "creator_omega"]
        resolutions = [("1080x1920", 2500), ("720x1280", 1400), ("540x960", 800)]

        seeded_ids: list[str] = []
        for idx in range(target_video_count):
            title, url, base_dur, base_tags = SAMPLE_STREAMS[idx % len(SAMPLE_STREAMS)]
            res, bitrate = resolutions[idx % len(resolutions)]
            vid = f"vid_{idx + 1:03d}"
            creator = creators[idx % len(creators)]
            created = now - timedelta(hours=idx * 2)
            pop = round(max(10.0, 95.0 - idx * 2.8 + (idx % 4) * 5.0), 2)
            clip_tags = base_tags if idx < len(SAMPLE_STREAMS) else [*base_tags, f"remix_{idx}"]

            video = Video(
                video_id=vid,
                creator_id=creator,
                title=f"{title} #{idx + 1}",
                tags=clip_tags,
                duration_sec=max(10, base_dur - (idx % 3) * 5),
                resolution=res,
                bitrate_kbps=bitrate,
                video_url=url,
                created_at=created,
                base_popularity=pop,
            )
            self.insert_video_and_transcode(video)
            seeded_ids.append(vid)

        default_pl = Playlist(
            playlist_id="pl_default_trending",
            name="Default Trending Pool",
            video_ids=seeded_ids,
            created_at=now,
        )
        self.upsert_playlist(default_pl)

        demo_user = User(
            user_id="user_001",
            interests=["cars", "animation", "adventure", "scifi"],
            recent_watched_ids=["vid_001", "vid_004"],
            following_ids={"creator_alpha", "creator_gamma"},
            follower_ids={"creator_beta"},
        )
        self.upsert_user(demo_user)

        master = MasterPlaylist(
            master_playlist_id="mpl_user_001",
            user_id=demo_user.user_id,
            playlist_ids=[default_pl.playlist_id],
            updated_at=now,
        )
        self.upsert_master_playlist(master)

    def _seed_postgres(self, target_video_count: int) -> None:
        conn = self._pg_conn()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT COUNT(*) AS c FROM videos")
                count = cur.fetchone()["c"]
                if count >= target_video_count:
                    return
        finally:
            conn.close()

        now = datetime.now(timezone.utc)
        creators = ["creator_alpha", "creator_beta", "creator_gamma", "creator_delta", "creator_omega"]
        resolutions = [("1080x1920", 2500), ("720x1280", 1400), ("540x960", 800)]

        seeded_ids = []
        for idx in range(target_video_count):
            title, url, base_dur, base_tags = SAMPLE_STREAMS[idx % len(SAMPLE_STREAMS)]
            res, bitrate = resolutions[idx % len(resolutions)]
            vid = f"vid_{idx + 1:03d}"
            creator = creators[idx % len(creators)]
            created = now - timedelta(hours=idx * 2)
            pop = round(max(10.0, 95.0 - idx * 2.8 + (idx % 4) * 5.0), 2)
            clip_tags = base_tags if idx < len(SAMPLE_STREAMS) else [*base_tags, f"remix_{idx}"]

            video = Video(
                video_id=vid,
                creator_id=creator,
                title=f"{title} #{idx + 1}",
                tags=clip_tags,
                duration_sec=max(10, base_dur - (idx % 3) * 5),
                resolution=res,
                bitrate_kbps=bitrate,
                video_url=url,
                created_at=created,
                base_popularity=pop,
            )
            self.insert_video_and_transcode(video)
            seeded_ids.append(vid)

        default_pl = Playlist(
            playlist_id="pl_default_trending",
            name="Default Trending Pool",
            video_ids=seeded_ids,
            created_at=now,
        )
        self.upsert_playlist(default_pl)

        demo_user = User(
            user_id="user_001",
            interests=["cars", "animation", "adventure", "scifi"],
            recent_watched_ids=["vid_001", "vid_004"],
            following_ids={"creator_alpha", "creator_gamma"},
            follower_ids={"creator_beta"},
        )
        self.upsert_user(demo_user)

        master = MasterPlaylist(
            master_playlist_id="mpl_user_001",
            user_id=demo_user.user_id,
            playlist_ids=[default_pl.playlist_id],
            updated_at=now,
        )
        self.upsert_master_playlist(master)

    def insert_video_and_transcode(self, video: Video) -> None:
        transcode = TranscodeVideo(
            transcode_id=f"tr_{video.video_id}",
            source_video_id=video.video_id,
            profile="passthrough_v1",
            resolution=video.resolution,
            bitrate_kbps=video.bitrate_kbps,
            playback_url=video.video_url,
            created_at=video.created_at,
        )
        if self.database_url:
            conn = self._pg_conn()
            try:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO videos (video_id, creator_id, title, tags_json, duration_sec,
                            resolution, bitrate_kbps, video_url, created_at, base_popularity, merged_from_json)
                        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                        ON CONFLICT (video_id) DO UPDATE SET
                            creator_id=EXCLUDED.creator_id,
                            title=EXCLUDED.title,
                            tags_json=EXCLUDED.tags_json,
                            duration_sec=EXCLUDED.duration_sec,
                            resolution=EXCLUDED.resolution,
                            bitrate_kbps=EXCLUDED.bitrate_kbps,
                            video_url=EXCLUDED.video_url,
                            created_at=EXCLUDED.created_at,
                            base_popularity=EXCLUDED.base_popularity,
                            merged_from_json=EXCLUDED.merged_from_json
                        """,
                        (
                            video.video_id, video.creator_id, video.title,
                            json.dumps(video.tags), video.duration_sec,
                            video.resolution, video.bitrate_kbps, video.video_url,
                            video.created_at.isoformat(), video.base_popularity,
                            json.dumps(video.merged_from_ids),
                        ),
                    )
                    cur.execute(
                        """
                        INSERT INTO transcode_videos (transcode_id, source_video_id, profile, resolution,
                            bitrate_kbps, playback_url, created_at)
                        VALUES (%s,%s,%s,%s,%s,%s,%s)
                        ON CONFLICT (transcode_id) DO UPDATE SET
                            source_video_id=EXCLUDED.source_video_id,
                            profile=EXCLUDED.profile,
                            resolution=EXCLUDED.resolution,
                            bitrate_kbps=EXCLUDED.bitrate_kbps,
                            playback_url=EXCLUDED.playback_url,
                            created_at=EXCLUDED.created_at
                        """,
                        (
                            transcode.transcode_id, transcode.source_video_id,
                            transcode.profile, transcode.resolution,
                            transcode.bitrate_kbps, transcode.playback_url,
                            transcode.created_at.isoformat(),
                        ),
                    )
            finally:
                conn.close()
        else:
            conn = self._connect_sqlite()
            try:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO videos (
                        video_id, creator_id, title, tags_json, duration_sec,
                        resolution, bitrate_kbps, video_url, created_at,
                        base_popularity, merged_from_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        video.video_id, video.creator_id, video.title,
                        json.dumps(video.tags), video.duration_sec,
                        video.resolution, video.bitrate_kbps, video.video_url,
                        video.created_at.isoformat(), video.base_popularity,
                        json.dumps(video.merged_from_ids),
                    ),
                )
                conn.execute(
                    """
                    INSERT OR REPLACE INTO transcode_videos (
                        transcode_id, source_video_id, profile, resolution,
                        bitrate_kbps, playback_url, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        transcode.transcode_id, transcode.source_video_id,
                        transcode.profile, transcode.resolution,
                        transcode.bitrate_kbps, transcode.playback_url,
                        transcode.created_at.isoformat(),
                    ),
                )
            finally:
                conn.close()

    def get_video(self, video_id: str) -> Optional[Video]:
        if self.database_url:
            conn = self._pg_conn()
            try:
                with conn.cursor() as cur:
                    cur.execute("SELECT * FROM videos WHERE video_id = %s", (video_id,))
                    row = cur.fetchone()
                    return self._row_to_video(row) if row else None
            finally:
                conn.close()
        else:
            conn = self._connect_sqlite()
            try:
                row = conn.execute("SELECT * FROM videos WHERE video_id = ?", (video_id,)).fetchone()
                return self._row_to_video(row) if row else None
            finally:
                conn.close()

    def get_videos_by_ids(self, video_ids: list[str]) -> list[Video]:
        if not video_ids:
            return []
        if self.database_url:
            conn = self._pg_conn()
            try:
                with conn.cursor() as cur:
                    placeholders = ",".join(["%s"] * len(video_ids))
                    cur.execute(f"SELECT * FROM videos WHERE video_id IN ({placeholders})", video_ids)
                    rows = cur.fetchall()
                    by_id = {r["video_id"]: self._row_to_video(r) for r in rows}
                    return [by_id[vid] for vid in video_ids if vid in by_id]
            finally:
                conn.close()
        else:
            placeholders = ",".join(["?"] * len(video_ids))
            conn = self._connect_sqlite()
            try:
                rows = conn.execute(
                    f"SELECT * FROM videos WHERE video_id IN ({placeholders})",
                    video_ids,
                ).fetchall()
                by_id = {r["video_id"]: self._row_to_video(r) for r in rows}
                return [by_id[vid] for vid in video_ids if vid in by_id]
            finally:
                conn.close()

    def list_all_videos(self) -> list[Video]:
        if self.database_url:
            conn = self._pg_conn()
            try:
                with conn.cursor() as cur:
                    cur.execute("SELECT * FROM videos")
                    rows = cur.fetchall()
                    return [self._row_to_video(r) for r in rows]
            finally:
                conn.close()
        else:
            conn = self._connect_sqlite()
            try:
                rows = conn.execute("SELECT * FROM videos").fetchall()
                return [self._row_to_video(r) for r in rows]
            finally:
                conn.close()

    def upsert_playlist(self, playlist: Playlist) -> None:
        if self.database_url:
            conn = self._pg_conn()
            try:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO playlist (playlist_id, name, video_ids_json, created_at)
                        VALUES (%s,%s,%s,%s)
                        ON CONFLICT (playlist_id) DO UPDATE SET
                            name=EXCLUDED.name,
                            video_ids_json=EXCLUDED.video_ids_json,
                            created_at=EXCLUDED.created_at
                        """,
                        (
                            playlist.playlist_id, playlist.name,
                            json.dumps(playlist.video_ids), playlist.created_at.isoformat(),
                        ),
                    )
            finally:
                conn.close()
        else:
            conn = self._connect_sqlite()
            try:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO playlist (playlist_id, name, video_ids_json, created_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        playlist.playlist_id, playlist.name,
                        json.dumps(playlist.video_ids),
                        playlist.created_at.isoformat(),
                    ),
                )
            finally:
                conn.close()

    def get_playlist(self, playlist_id: str) -> Optional[Playlist]:
        if self.database_url:
            conn = self._pg_conn()
            try:
                with conn.cursor() as cur:
                    cur.execute("SELECT * FROM playlist WHERE playlist_id = %s", (playlist_id,))
                    row = cur.fetchone()
                    if not row:
                        return None
                    return Playlist(
                        playlist_id=row["playlist_id"],
                        name=row["name"],
                        video_ids=json.loads(row["video_ids_json"]),
                        created_at=datetime.fromisoformat(row["created_at"]),
                    )
            finally:
                conn.close()
        else:
            conn = self._connect_sqlite()
            try:
                row = conn.execute("SELECT * FROM playlist WHERE playlist_id = ?", (playlist_id,)).fetchone()
                if not row:
                    return None
                return Playlist(
                    playlist_id=row["playlist_id"],
                    name=row["name"],
                    video_ids=json.loads(row["video_ids_json"]),
                    created_at=datetime.fromisoformat(row["created_at"]),
                )
            finally:
                conn.close()

    def upsert_master_playlist(self, mp: MasterPlaylist) -> None:
        if self.database_url:
            conn = self._pg_conn()
            try:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO master_playlist (master_playlist_id, user_id, playlist_ids_json, updated_at)
                        VALUES (%s,%s,%s,%s)
                        ON CONFLICT (master_playlist_id) DO UPDATE SET
                            user_id=EXCLUDED.user_id,
                            playlist_ids_json=EXCLUDED.playlist_ids_json,
                            updated_at=EXCLUDED.updated_at
                        """,
                        (
                            mp.master_playlist_id, mp.user_id,
                            json.dumps(mp.playlist_ids), mp.updated_at.isoformat(),
                        ),
                    )
            finally:
                conn.close()
        else:
            conn = self._connect_sqlite()
            try:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO master_playlist (master_playlist_id, user_id, playlist_ids_json, updated_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        mp.master_playlist_id, mp.user_id,
                        json.dumps(mp.playlist_ids),
                        mp.updated_at.isoformat(),
                    ),
                )
            finally:
                conn.close()

    def get_master_playlist_for_user(self, user_id: str) -> Optional[MasterPlaylist]:
        if self.database_url:
            conn = self._pg_conn()
            try:
                with conn.cursor() as cur:
                    cur.execute("SELECT * FROM master_playlist WHERE user_id = %s", (user_id,))
                    row = cur.fetchone()
                    if not row:
                        return None
                    return MasterPlaylist(
                        master_playlist_id=row["master_playlist_id"],
                        user_id=row["user_id"],
                        playlist_ids=json.loads(row["playlist_ids_json"]),
                        updated_at=datetime.fromisoformat(row["updated_at"]),
                    )
            finally:
                conn.close()
        else:
            conn = self._connect_sqlite()
            try:
                row = conn.execute(
                    "SELECT * FROM master_playlist WHERE user_id = ?",
                    (user_id,),
                ).fetchone()
                if not row:
                    return None
                return MasterPlaylist(
                    master_playlist_id=row["master_playlist_id"],
                    user_id=row["user_id"],
                    playlist_ids=json.loads(row["playlist_ids_json"]),
                    updated_at=datetime.fromisoformat(row["updated_at"]),
                )
            finally:
                conn.close()

    def upsert_user(self, user: User) -> None:
        if self.database_url:
            conn = self._pg_conn()
            try:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO users (user_id, interests_json, recent_watched_json, following_json, follower_json)
                        VALUES (%s,%s,%s,%s,%s)
                        ON CONFLICT (user_id) DO UPDATE SET
                            interests_json=EXCLUDED.interests_json,
                            recent_watched_json=EXCLUDED.recent_watched_json,
                            following_json=EXCLUDED.following_json,
                            follower_json=EXCLUDED.follower_json
                        """,
                        (
                            user.user_id,
                            json.dumps(user.interests),
                            json.dumps(user.recent_watched_ids),
                            json.dumps(sorted(user.following_ids)),
                            json.dumps(sorted(user.follower_ids)),
                        ),
                    )
            finally:
                conn.close()
        else:
            conn = self._connect_sqlite()
            try:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO users (
                        user_id, interests_json, recent_watched_json, following_json, follower_json
                    ) VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        user.user_id,
                        json.dumps(user.interests),
                        json.dumps(user.recent_watched_ids),
                        json.dumps(sorted(user.following_ids)),
                        json.dumps(sorted(user.follower_ids)),
                    ),
                )
            finally:
                conn.close()

    def get_user(self, user_id: str) -> Optional[User]:
        if self.database_url:
            conn = self._pg_conn()
            try:
                with conn.cursor() as cur:
                    cur.execute("SELECT * FROM users WHERE user_id = %s", (user_id,))
                    row = cur.fetchone()
                    if not row:
                        return None
                    return User(
                        user_id=row["user_id"],
                        interests=json.loads(row["interests_json"]),
                        recent_watched_ids=json.loads(row["recent_watched_json"]),
                        following_ids=set(json.loads(row["following_json"])),
                        follower_ids=set(json.loads(row["follower_json"])),
                    )
            finally:
                conn.close()
        else:
            conn = self._connect_sqlite()
            try:
                row = conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
                if not row:
                    return None
                return User(
                    user_id=row["user_id"],
                    interests=json.loads(row["interests_json"]),
                    recent_watched_ids=json.loads(row["recent_watched_json"]),
                    following_ids=set(json.loads(row["following_json"])),
                    follower_ids=set(json.loads(row["follower_json"])),
                )
            finally:
                conn.close()
