from __future__ import annotations

from collections.abc import Mapping

from ..config import DEFAULT_NOTO_VERSION
from .github import GitHubEmojiProvider


class NotoEmojiProvider(GitHubEmojiProvider):
    """Google Noto Emoji provider backed by tagged GitHub assets."""

    def __init__(
        self,
        *,
        filename_map: Mapping[str, str] | None = None,
        fuzzy_tolerance: float = 0.50,
    ) -> None:
        super().__init__(
            name="noto",
            repo="googlefonts/noto-emoji",
            default_version=DEFAULT_NOTO_VERSION,
            asset_paths={
                "svg": "svg",
                "png": {32: "png/32", 72: "png/72", 128: "png/128", 512: "png/512"},
            },
            preferred_styles=("noto",),
            filename_map=filename_map,
            fuzzy_tolerance=fuzzy_tolerance,
            license_name="Apache-2.0 (image resources)",
            license_url="https://github.com/googlefonts/noto-emoji/blob/main/svg/LICENSE",
            default_png_resolution=512,
        )
