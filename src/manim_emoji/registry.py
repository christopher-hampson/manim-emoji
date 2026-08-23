from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path

from .exceptions import EmojiProviderError
from .providers import (
    CustomEmojiProvider,
    DirectoryEmojiProvider,
    EmojiProvider,
    GitHubEmojiProvider,
    NotoEmojiProvider,
    OpenMojiProvider,
    TwemojiProvider,
)


_PROVIDERS: dict[str, EmojiProvider] = {}


def register_provider(provider: EmojiProvider, *, overwrite: bool = False) -> None:
    name = provider.name.lower()
    if name in _PROVIDERS and not overwrite:
        raise EmojiProviderError(f"Emoji provider {name!r} is already registered.")
    _PROVIDERS[name] = provider


def register_emoji_set(
    name: str,
    *,
    repository: str | None = None,
    directory: str | Path | None = None,
    default_version: str | None = None,
    svg_path: str | None = None,
    png_paths: Mapping[int, str] | None = None,
    preferred_styles: Sequence[str] = (),
    filename_map: Mapping[str, str] | None = None,
    fuzzy_tolerance: float = 0.50,
    default_png_resolution: int | None = None,
    license_name: str | None = None,
    license_url: str | None = None,
    overwrite: bool = False,
) -> EmojiProvider:
    """Register a complete emoji set using the generic matching machinery.

    Exactly one of ``repository`` (``owner/repo`` on GitHub) or ``directory``
    must be supplied. ``filename_map`` takes priority over all automatic
    Unicode filename conventions and may map either Unicode emoji or shortcodes
    to a filename/stem.
    """
    if (repository is None) == (directory is None):
        raise ValueError("Provide exactly one of repository= or directory=.")
    if svg_path is None and not png_paths:
        raise ValueError("At least one of svg_path= or png_paths= is required.")

    asset_paths: dict[str, str | Mapping[int, str]] = {}
    if svg_path is not None:
        asset_paths["svg"] = svg_path
    if png_paths:
        asset_paths["png"] = dict(png_paths)

    common = dict(
        name=name,
        asset_paths=asset_paths,
        preferred_styles=preferred_styles,
        filename_map=filename_map,
        fuzzy_tolerance=fuzzy_tolerance,
        license_name=license_name,
        license_url=license_url,
        default_png_resolution=default_png_resolution,
    )
    if repository is not None:
        provider: EmojiProvider = GitHubEmojiProvider(
            repo=repository,
            default_version=default_version or "latest",
            **common,
        )
    else:
        provider = DirectoryEmojiProvider(
            directory=directory,
            default_version=default_version or "local",
            **common,
        )

    register_provider(provider, overwrite=overwrite)
    return provider


def get_provider(name: str) -> EmojiProvider:
    try:
        return _PROVIDERS[name.lower()]
    except KeyError as exc:
        available = ", ".join(sorted(_PROVIDERS)) or "none"
        raise EmojiProviderError(
            f"Unknown emoji provider {name!r}. Registered providers: {available}."
        ) from exc


def providers() -> tuple[str, ...]:
    return tuple(sorted(_PROVIDERS))


def custom_provider() -> CustomEmojiProvider:
    provider = get_provider("custom")
    assert isinstance(provider, CustomEmojiProvider)
    return provider


def register_custom_emoji(
    name: str,
    source: str | Path,
    *,
    format: str | None = None,
    overwrite: bool = False,
) -> None:
    custom_provider().register(name, source, format=format, overwrite=overwrite)


register_provider(NotoEmojiProvider())
register_provider(TwemojiProvider())
register_provider(OpenMojiProvider())
register_provider(CustomEmojiProvider())
