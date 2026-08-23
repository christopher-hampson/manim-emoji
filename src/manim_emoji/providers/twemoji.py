from __future__ import annotations

from collections.abc import Mapping

from ..config import DEFAULT_TWEMOJI_VERSION
from .github import GitHubEmojiProvider


class TwemojiProvider(GitHubEmojiProvider):
    """Twemoji graphics provider (CC BY 4.0)."""

    def __init__(
        self,
        *,
        filename_map: Mapping[str, str] | None = None,
        fuzzy_tolerance: float = 0.50,
    ) -> None:
        super().__init__(
            name="twemoji",
            repo="jdecked/twemoji",
            default_version=DEFAULT_TWEMOJI_VERSION,
            asset_paths={"svg": "assets/svg", "png": {72: "assets/72x72"}},
            preferred_styles=("twemoji",),
            filename_map=filename_map,
            fuzzy_tolerance=fuzzy_tolerance,
            license_name="CC-BY-4.0 (graphics)",
            license_url="https://github.com/jdecked/twemoji/blob/main/LICENSE-GRAPHICS",
            default_png_resolution=72,
        )
