# manim-emoji

Lazy, versioned emoji assets for Manim.

`manim-emoji` downloads only the emoji graphics a scene actually uses and stores them in the project's Manim assets directory rather than inside the installed package. It ships first-class providers for three openly licensed sets:

| Set | Default version | SVG | PNG | Graphics licence |
| --- | --- | --- | --- | --- |
| Noto Emoji | `v2.051` | yes | 32, 72, 128, 512 | Apache-2.0 |
| Twemoji | `v17.0.3` | yes | 72 | CC BY 4.0 |
| OpenMoji | `17.0.0` | yes | 72, 618 | CC BY-SA 4.0 |

The provider/registration API is public so users can register other emoji collections themselves without `manim-emoji` distributing or endorsing those assets.

## Development with `uv`

```bash
uv sync
uv run pytest
```

## Basic use

```python
from manim import Scene
from manim_emoji import Emoji


class EmojiScene(Scene):
    def construct(self):
        face = Emoji("😀")  # Noto by default
        self.add(face)
```

SVG is the default and produces an `SVGMobject` child. PNG produces an `ImageMobject` child. `Emoji` subclasses Manim's `Group` (not `VGroup`), so either kind of mobject can be contained safely:

```python
Emoji("😀", format="svg")
Emoji("😀", format="png")  # provider-specific default resolution
Emoji("😀", format="png", resolution=128)
```

The first use downloads the required file. Later renders reuse the cached copy.

## Built-in styles

```python
Emoji("😀", set="noto")
Emoji("😀", set="twemoji")
Emoji("😀", set="openmoji")
```

Each provider pins a stable default version. Historical/upstream release tags can be requested explicitly:

```python
Emoji("😀", set="noto", version="v2.051")
Emoji("😀", set="twemoji", version="v17.0.3")
Emoji("😀", set="openmoji", version="17.0.0")
Emoji("😀", set="twemoji", version="latest")
```

Different versions are cached side-by-side.

## Asset cache

By default downloads live under:

```text
assets/
└── emoji/
    ├── noto/
    ├── twemoji/
    ├── openmoji/
    └── custom/
```

If Manim's `assets_dir` is configured, the emoji cache is placed beneath it. Manim's normal `assets_dir = ./` default is treated specially and becomes `./assets/emoji` to avoid cluttering the project root.

Downloads are protected by file locks and written through temporary files plus atomic renames, so parallel renders cannot leave half-written assets.

## Shortcodes

The `emoji` Python package provides shortcode resolution:

```python
Emoji(":grinning_face:")
```

## Offline mode

Require an already-cached asset:

```python
Emoji("😀", download=False)
```

or globally:

```python
from manim_emoji import emoji_config

emoji_config.download = False
```

## One-off custom emoji

Register a local SVG or PNG:

```python
from manim_emoji import Emoji

Emoji.register("manim", "assets/custom/manim.svg")
logo = Emoji(":manim:")
```

Remote custom assets are downloaded once and cached:

```python
Emoji.register("project-logo", "https://example.com/project-logo.svg")
logo = Emoji(":project-logo:")
```

## Registering a complete emoji set

Most new sets do not need a custom Python provider. A GitHub-backed collection can use the generic registration API:

```python
from manim_emoji import Emoji, register_emoji_set

register_emoji_set(
    "my-set",
    repository="owner/repository",
    default_version="v1.2.0",
    svg_path="assets/svg",
    png_paths={72: "assets/72x72", 512: "assets/512x512"},
    default_png_resolution=512,
)

Emoji("😀", set="my-set")
```

A user-managed local set uses exactly the same matching system:

```python
register_emoji_set(
    "private-set",
    directory="/path/to/private-emoji",
    svg_path="svg",
    png_paths={160: "png/160"},
)

Emoji("😀", set="private-set")
```

This is also the intended route for proprietary or otherwise user-supplied artwork. `manim-emoji` does not download such collections itself unless the user supplies a repository configuration.

## Filename resolution

Emoji repositories differ in case, separators, prefixes, zero-padding, and treatment of variation selectors. Resolution therefore proceeds in this order:

1. an explicit `filename_map` supplied for the set;
2. the set's preferred convention (`noto`, `twemoji`, `openmoji`, etc.);
3. common representations such as `1f600`, `1F600`, `emoji_u1f600`, hyphenated/underscored sequences, padded forms, and versions with/without variation selectors;
4. a fuzzy lookup against the cached/repository asset index.

The fuzzy stage is deliberately conservative: a candidate must encode the same Unicode code-point sequence after optional variation selectors are removed. The tolerance therefore applies to *filename convention noise*, not to the emoji identity. A nearby code such as `1F601` will never be accepted for `1F600` merely because the strings are similar.

The default fuzzy tolerance is 50%, and can be changed per registered set:

```python
register_emoji_set(
    "odd-names",
    directory="emoji",
    svg_path="svg",
    fuzzy_tolerance=0.30,
)
```

### Explicit mappings

For exceptional files, mappings always take priority:

```python
register_emoji_set(
    "legacy-set",
    directory="legacy-emoji",
    svg_path="svg",
    filename_map={
        "❤️": "heart-red.svg",
        "😀": "happy-face.svg",
    },
)
```

Shortcode keys are also normalized when possible:

```python
filename_map={":heart:": "heart-red.svg"}
```

## Custom provider escape hatch

Sets requiring dynamic generation or some non-file repository can still implement `EmojiProvider` directly:

```python
from pathlib import Path
from manim_emoji import EmojiProvider, register_provider


class MyProvider(EmojiProvider):
    name = "generated"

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
        ...


register_provider(MyProvider())
```

## CLI

Prefetch assets from any built-in set:

```bash
uv run manim-emoji download 😀 🥳
uv run manim-emoji download 😀 --set twemoji
uv run manim-emoji download 😀 --set openmoji --format png --resolution 618
uv run manim-emoji download 😀 --set noto --version v2.051
```

Inspect providers, versions, licensing metadata and the cache location:

```bash
uv run manim-emoji providers
uv run manim-emoji versions --set twemoji
uv run manim-emoji info --set openmoji
uv run manim-emoji cache
```

## Licensing of downloaded artwork

The Python package does not vendor complete emoji collections; it downloads individual requested assets from their upstream projects. Users remain responsible for satisfying the relevant artwork licence, including attribution requirements.

- **Noto Emoji** image resources: Apache-2.0. See the upstream Noto Emoji SVG licence.
- **Twemoji** graphics: CC BY 4.0. Twemoji specifically requests attribution in a README, About/legal section, footer, or similar location.
- **OpenMoji** graphics: CC BY-SA 4.0. OpenMoji requires attribution and its ShareAlike terms apply to adaptations of the artwork.

Use `manim-emoji info --set <name>` to inspect the licence metadata recorded for a built-in provider.

## Lock file

Run `uv lock` (or simply `uv sync`) on a networked development machine to create/update `uv.lock`. The source archive intentionally does not contain a hand-written lock file.
