from pathlib import Path

from manim_emoji import get_provider, register_emoji_set
from manim_emoji.providers.openmoji import OpenMojiProvider
from manim_emoji.providers.twemoji import TwemojiProvider


def test_built_in_provider_defaults():
    twemoji = get_provider("twemoji")
    openmoji = get_provider("openmoji")
    assert isinstance(twemoji, TwemojiProvider)
    assert isinstance(openmoji, OpenMojiProvider)
    assert twemoji.resolve_resolution("png", None) == 72
    assert openmoji.resolve_resolution("png", None) == 618


def test_register_local_set_with_explicit_mapping(tmp_path: Path):
    svg_dir = tmp_path / "svg"
    svg_dir.mkdir()
    expected = svg_dir / "happy-face.svg"
    expected.write_text("<svg/>", encoding="utf-8")

    provider = register_emoji_set(
        "mapped-local-test",
        directory=tmp_path,
        svg_path="svg",
        filename_map={"😀": "happy-face.svg"},
        overwrite=True,
    )

    actual = provider.get_asset(
        "😀",
        version=None,
        format="svg",
        resolution=None,
        cache_dir=tmp_path / "unused-cache",
        download=False,
        timeout=1,
    )
    assert actual == expected.resolve()


def test_register_local_set_uses_fuzzy_same_codepoint(tmp_path: Path):
    svg_dir = tmp_path / "svg"
    svg_dir.mkdir()
    expected = svg_dir / "color-1F600.svg"
    expected.write_text("<svg/>", encoding="utf-8")

    provider = register_emoji_set(
        "fuzzy-local-test",
        directory=tmp_path,
        svg_path="svg",
        fuzzy_tolerance=0.50,
        overwrite=True,
    )

    actual = provider.get_asset(
        "😀",
        version=None,
        format="svg",
        resolution=None,
        cache_dir=tmp_path / "unused-cache",
        download=False,
        timeout=1,
    )
    assert actual == expected.resolve()
