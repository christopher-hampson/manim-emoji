from __future__ import annotations

from pathlib import Path
from typing import Any

from manim import Group, ImageMobject, SVGMobject

from .config import emoji_config
from .registry import custom_provider, get_provider, register_custom_emoji


class Emoji(Group):
    """A lazily resolved emoji asset rendered as SVG or PNG.

    ``Emoji`` is a :class:`manim.Group`, rather than a ``VGroup``, because PNG
    emoji are ``ImageMobject`` instances and therefore are not VMobjects.
    """

    def __init__(
        self,
        value: str,
        *,
        width: float | None = 1.0,
        height: float | None = None,
        provider: str | None = None,
        set: str | None = None,
        version: str | None = None,
        format: str | None = None,
        resolution: int | None = None,
        download: bool | None = None,
        cache_dir: str | Path | None = None,
        **kwargs: Any,
    ) -> None:
        if provider is not None and set is not None and provider != set:
            raise ValueError("Use either provider= or set=, not two different values.")

        provider_name = provider or set
        custom = custom_provider()
        if provider_name is None and custom.contains(value):
            provider_name = "custom"
        provider_name = provider_name or emoji_config.default_provider

        asset_format = (format or emoji_config.default_format).lower()
        asset_resolution = resolution if resolution is not None else emoji_config.default_resolution
        allow_download = emoji_config.download if download is None else download
        root = Path(cache_dir) if cache_dir is not None else emoji_config.resolved_cache_dir()

        asset_provider = get_provider(provider_name)
        requested_version = version
        if requested_version is None and provider_name == emoji_config.default_provider:
            requested_version = emoji_config.default_version

        resolved_version = asset_provider.resolve_version(
            requested_version, timeout=emoji_config.timeout
        )
        asset_resolution = asset_provider.resolve_resolution(asset_format, asset_resolution)

        path = asset_provider.get_asset(
            value,
            version=resolved_version,
            format=asset_format,
            resolution=asset_resolution,
            cache_dir=root,
            download=allow_download,
            timeout=emoji_config.timeout,
        )

        actual_format = path.suffix.lower().lstrip(".")
        if actual_format == "svg":
            mobject = SVGMobject(path, **kwargs)
        elif actual_format == "png":
            mobject = ImageMobject(path, **kwargs)
        else:
            raise ValueError(f"Unsupported resolved emoji asset format: {path.suffix}")

        super().__init__(mobject)
        self.value = value
        self.provider = provider_name
        self.version = resolved_version
        self.format = actual_format
        self.resolution = asset_resolution if actual_format == "png" else None
        self.path = path
        self.emoji_mobject = mobject

        if width is not None:
            self.scale_to_fit_width(width)
        if height is not None:
            if width is None:
                self.scale_to_fit_height(height)
            else:
                self.stretch_to_fit_height(height)

    @classmethod
    def register(
        cls,
        name: str,
        source: str | Path,
        *,
        format: str | None = None,
        overwrite: bool = False,
    ) -> None:
        """Register a project-specific local or remote custom emoji."""
        register_custom_emoji(name, source, format=format, overwrite=overwrite)
