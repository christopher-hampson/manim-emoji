from __future__ import annotations

from collections.abc import Mapping

from ..config import DEFAULT_OPENMOJI_VERSION
from .github import GitHubEmojiProvider


class OpenMojiProvider(GitHubEmojiProvider):
    """OpenMoji colour graphics provider (CC BY-SA 4.0)."""

    def __init__(
        self,
        *,
        filename_map: Mapping[str, str] | None = None,
        fuzzy_tolerance: float = 0.50,
    ) -> None:
        super().__init__(
            name="openmoji",
            repo="hfg-gmuend/openmoji",
            default_version=DEFAULT_OPENMOJI_VERSION,
            asset_paths={
                "svg": "color/svg",
                "png": {72: "color/72x72", 618: "color/618x618"},
            },
            preferred_styles=("openmoji",),
            filename_map=filename_map,
            fuzzy_tolerance=fuzzy_tolerance,
            license_name="CC-BY-SA-4.0 (graphics)",
            license_url="https://github.com/hfg-gmuend/openmoji/blob/master/LICENSE.txt",
            default_png_resolution=618,
        )
