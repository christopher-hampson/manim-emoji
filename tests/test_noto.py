from pathlib import Path

import pytest

from manim_emoji.exceptions import EmojiNotFoundError
from manim_emoji.providers.noto import NotoEmojiProvider


def test_noto_uses_cached_svg_without_network(tmp_path: Path):
    provider = NotoEmojiProvider()
    target = tmp_path / "noto" / "v2.051" / "svg" / "emoji_u1f600.svg"
    target.parent.mkdir(parents=True)
    target.write_text("<svg/>", encoding="utf-8")

    resolved = provider.get_asset(
        "😀",
        version="v2.051",
        format="svg",
        resolution=None,
        cache_dir=tmp_path,
        download=False,
        timeout=1,
    )
    assert resolved == target


def test_noto_offline_cache_miss(tmp_path: Path):
    provider = NotoEmojiProvider()
    with pytest.raises(EmojiNotFoundError):
        provider.get_asset(
            "😀",
            version="v2.051",
            format="svg",
            resolution=None,
            cache_dir=tmp_path,
            download=False,
            timeout=1,
        )
