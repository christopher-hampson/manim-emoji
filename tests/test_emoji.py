from pathlib import Path

from manim import Group, SVGMobject

from manim_emoji import Emoji


SIMPLE_SVG = """\
<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100" viewBox="0 0 100 100">
  <circle cx="50" cy="50" r="40" fill="#ffcc00" />
</svg>
"""


def test_custom_svg_emoji_is_group(tmp_path: Path):
    path = tmp_path / "custom.svg"
    path.write_text(SIMPLE_SVG, encoding="utf-8")
    Emoji.register("test-custom-svg", path, overwrite=True)

    obj = Emoji(":test-custom-svg:")

    assert isinstance(obj, Group)
    assert isinstance(obj.emoji_mobject, SVGMobject)
    assert obj.submobjects == [obj.emoji_mobject]
    assert obj.path == path.resolve()
