from manim import DOWN, RIGHT, Scene, Text

from manim_emoji import Emoji


class EmojiStyles(Scene):
    def construct(self):
        rows = []
        for provider in ("noto", "twemoji", "openmoji"):
            emoji = Emoji("😀", set=provider)
            label = Text(provider)
            rows.append(emoji.copy().next_to(label, RIGHT).add(label))

        group = rows[0]
        for row in rows[1:]:
            row.next_to(group, DOWN, aligned_edge=RIGHT)
            group.add(row)
        self.add(group)
