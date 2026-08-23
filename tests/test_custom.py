from pathlib import Path

from manim_emoji.providers.custom import CustomEmojiProvider


def test_local_custom_asset(tmp_path: Path):
    source = tmp_path / "face.svg"
    source.write_text("<svg xmlns='http://www.w3.org/2000/svg'/>", encoding="utf-8")

    provider = CustomEmojiProvider()
    provider.register("face", source)
    resolved = provider.get_asset(
        ":face:",
        version=None,
        format="svg",
        resolution=None,
        cache_dir=tmp_path / "cache",
        download=False,
        timeout=1,
    )
    assert resolved == source.resolve()
