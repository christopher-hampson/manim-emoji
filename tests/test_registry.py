from pathlib import Path

import pytest

from manim_emoji.providers.base import EmojiProvider
from manim_emoji.registry import get_provider, register_provider


class DummyProvider(EmojiProvider):
    name = "dummy-test"

    def get_asset(
        self,
        value: str,
        *,
        version: str | None,
        format: str,
        resolution: int | None,
        cache_dir: Path,
        download: bool,
        timeout: float,
    ) -> Path:
        return cache_dir / f"{value}.{format}"


def test_provider_registration():
    provider = DummyProvider()
    register_provider(provider, overwrite=True)
    assert get_provider("dummy-test") is provider


def test_duplicate_provider_rejected():
    register_provider(DummyProvider(), overwrite=True)
    with pytest.raises(Exception):
        register_provider(DummyProvider())
