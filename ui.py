from __future__ import annotations

from fasthtml.common import *

from abr import AbrMetadataSelector
from db import FeedDatabase
from feed_service import ShortVideoFeedService

db = FeedDatabase("feed_service.db")
db.seed_if_empty(target_video_count=25)
abr = AbrMetadataSelector()
service = ShortVideoFeedService(db, abr=abr)

app, rt = fast_app()


def _render_feed_section(
    user_id: str = "user_001",
    limit: int = 4,
    cursor: str | None = None,
    abr_mode: str = "auto",
):
    feed = service.get_feed(user_id=user_id, limit=limit, cursor_token=cursor, abr_mode=abr_mode)
    items = feed["items"]  # type: ignore[assignment]
    next_cursor = feed["next_cursor"]  # type: ignore[assignment]

    cards = []
    for item in items:
        v = item.video
        cards.append(
            Article(
                H3(f"{v.title} ({v.video_id})"),
                Video(
                    Source(src=item.playback.playback_url, type="video/mp4"),
                    controls=True,
                    style="width:100%;max-width:480px;border-radius:8px;",
                ),
                P(
                    f"Creator: {v.creator_id} | Score: {item.score} | {item.reason}",
                ),
                P(
                    f"Tags: {', '.join(v.tags)} | Duration: {v.duration_sec}s | "
                    f"ABR ({item.playback.requested_mode}): {item.playback.selected_resolution} "
                    f"@ {item.playback.selected_bitrate_kbps} kbps"
                ),
                P(f"Merged from: {', '.join(v.merged_from_ids)}") if v.merged_from_ids else None,
                style="border:1px solid #ddd;padding:12px;border-radius:10px;margin-bottom:12px;",
            )
        )

    nav_buttons = []
    if cursor:
        nav_buttons.append(
            Button(
                "Reset to Top",
                hx_get=f"/feed-page?user_id={user_id}&limit={limit}&abr_mode={abr_mode}",
                hx_target="#feed-container",
                hx_swap="innerHTML",
            )
        )
    if next_cursor:
        nav_buttons.append(
            Button(
                "Next Page →",
                hx_get=f"/feed-page?user_id={user_id}&limit={limit}&abr_mode={abr_mode}&cursor={next_cursor}",
                hx_target="#feed-container",
                hx_swap="innerHTML",
            )
        )

    return Div(*cards, Div(*nav_buttons, style="display:flex;gap:12px;margin-top:8px;"))


@rt("/")
def get():
    user = db.get_user("user_001")
    assert user is not None
    all_videos = db.list_all_videos()

    video_checkboxes = [
        Label(
            Input(type="checkbox", name="video_ids", value=v.video_id),
            f" {v.video_id} — {v.title} ({v.duration_sec}s)",
            style="display:block;margin:4px 0;",
        )
        for v in all_videos[:12]
    ]

    merge_form = Form(
        H2("Merge 2–3 Videos"),
        *video_checkboxes,
        Input(type="text", name="title", placeholder="Optional merged title"),
        Button("Merge Selected Videos", type="submit"),
        hx_post="/merge",
        hx_target="#merge-result",
        hx_swap="innerHTML",
        style="border:1px solid #ccc;padding:14px;border-radius:10px;margin-bottom:20px;",
    )

    return Titled(
        "Short Video Feed (FastHTML)",
        P(f"User: {user.user_id} | Interests: {', '.join(user.interests)}"),
        merge_form,
        Div(id="merge-result", style="margin-bottom:16px;"),
        H2("Ranked Feed"),
        Div(_render_feed_section(), id="feed-container"),
    )


@rt("/feed-page")
def get_feed_page(
    user_id: str = "user_001",
    limit: int = 4,
    cursor: str | None = None,
    abr_mode: str = "auto",
):
    return _render_feed_section(user_id=user_id, limit=limit, cursor=cursor, abr_mode=abr_mode)


@rt("/merge")
async def post_merge(req):
    form_data = await req.form()
    selected_ids = [str(v) for v in form_data.getlist("video_ids")]
    raw_title = str(form_data.get("title") or "").strip() or None

    try:
        merged_vid, merged_pl = service.merge_videos(
            video_ids=selected_ids,
            creator_id="user_001",
            title=raw_title,
        )
        return Div(
            P(
                f"Created {merged_vid.video_id} ({merged_vid.title}) — "
                f"Duration: {merged_vid.duration_sec}s, Playlist: {merged_pl.playlist_id}",
                style="color:green;font-weight:600;",
            ),
            Div(_render_feed_section(), hx_swap_oob="innerHTML", id="feed-container"),
        )
    except Exception as exc:
        return P(f"Merge error: {exc}", style="color:crimson;font-weight:600;")


serve()