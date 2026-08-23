from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path


class EmojiProvider(ABC):
    """Interface implemented by emoji asset providers."""

    name: str
    default_version: str | None = None
    supported_formats: tuple[str, ...] = ("svg", "png")
    license_name: str | None = None
    license_url: str | None = None

    @abstractmethod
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
        """Return a local path to an emoji asset, downloading if necessary."""

    def resolve_version(self, version: str | None, *, timeout: float) -> str | None:
        return version or self.default_version

    def resolve_resolution(self, format: str, resolution: int | None) -> int | None:
        return resolution

    def available_versions(self, *, timeout: float) -> tuple[str, ...]:
        return ()
