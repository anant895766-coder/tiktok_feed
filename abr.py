from __future__ import annotations

from models import AbrSelection, Video


class AbrMetadataSelector:
    """Client/metadata-side ABR selection option (no transcoding or manifest backend)."""

    def select_rendition(
        self,
        video: Video,
        mode: str = "auto",
        bandwidth_kbps: int | None = None,
    ) -> AbrSelection:
        normalized_mode = mode.lower().strip()
        if normalized_mode == "low" or (bandwidth_kbps is not None and bandwidth_kbps < 1000):
            return AbrSelection(
                video_id=video.video_id,
                requested_mode=normalized_mode,
                selected_resolution="540x960",
                selected_bitrate_kbps=min(video.bitrate_kbps, 800),
                playback_url=video.video_url,
                notes="Low-bandwidth metadata selection (stubbed; serving source URL).",
            )
        if normalized_mode == "high" or (bandwidth_kbps is not None and bandwidth_kbps >= 2200):
            return AbrSelection(
                video_id=video.video_id,
                requested_mode=normalized_mode,
                selected_resolution="1080x1920",
                selected_bitrate_kbps=max(video.bitrate_kbps, 2500),
                playback_url=video.video_url,
                notes="High-bitrate metadata selection (stubbed; serving source URL).",
            )
        return AbrSelection(
            video_id=video.video_id,
            requested_mode=normalized_mode,
            selected_resolution=video.resolution,
            selected_bitrate_kbps=video.bitrate_kbps,
            playback_url=video.video_url,
            notes="Auto/medium metadata selection (stubbed; serving source URL).",
        )