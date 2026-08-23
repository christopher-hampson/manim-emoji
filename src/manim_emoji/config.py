from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from manim import config as manim_config


DEFAULT_NOTO_VERSION = "v2.051"
DEFAULT_TWEMOJI_VERSION = "v17.0.3"
DEFAULT_OPENMOJI_VERSION = "17.0.0"


@dataclass(slots=True)
class EmojiConfig:
    """Runtime defaults for emoji resolution and caching."""

    default_provider: str = "noto"
    default_version: str = DEFAULT_NOTO_VERSION
    default_format: str = "svg"
    default_resolution: int | None = None
    download: bool = True
    timeout: float = 20.0
    cache_dir: Path | None = None

    def resolved_cache_dir(self) -> Path:
        if self.cache_dir is not None:
            return Path(self.cache_dir).expanduser().resolve()

        assets_dir = manim_config.get_dir("assets_dir")
        # Manim defaults assets_dir to the project root ("./"). Keep emoji
        # downloads in an explicit project assets folder in that case.
        if assets_dir is None or Path(assets_dir) == Path("."):
            assets_dir = Path.cwd() / "assets"
        return Path(assets_dir) / "emoji"


emoji_config = EmojiConfig()
