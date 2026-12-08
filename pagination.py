from __future__ import annotations

import base64
import json
from dataclasses import dataclass

import sys

_DATACLASS_KWARGS = {"slots": True} if sys.version_info >= (3, 10) else {}


@dataclass(**_DATACLASS_KWARGS)
class FeedCursor:
    last_score: float
    last_video_id: str
    page_number: int = 1


def encode_cursor(cursor: FeedCursor) -> str:
    payload = {
        "s": round(cursor.last_score, 6),
        "v": cursor.last_video_id,
        "p": cursor.page_number,
    }
    raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def decode_cursor(token: str | None) -> FeedCursor | None:
    if not token:
        return None
    padded = token + "=" * (-len(token) % 4)
    try:
        raw = base64.urlsafe_b64decode(padded.encode("ascii"))
        data = json.loads(raw.decode("utf-8"))
        return FeedCursor(
            last_score=float(data["s"]),
            last_video_id=str(data["v"]),
            page_number=int(data.get("p", 1)),
        )
    except Exception as exc:
        raise ValueError(f"Invalid cursor token: {token}") from exc