from __future__ import annotations

import os
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from filelock import FileLock

from ..exceptions import EmojiDownloadError, EmojiNotFoundError
from .base import EmojiProvider


@dataclass(frozen=True, slots=True)
class CustomEmojiSpec:
    source: str | Path
    format: str | None = None


class CustomEmojiProvider(EmojiProvider):
    """Runtime registry for project-specific local or remote emoji assets."""

    name = "custom"
    default_version = None

    def __init__(self) -> None:
        self._items: dict[str, CustomEmojiSpec] = {}

    @staticmethod
    def normalize_name(name: str) -> str:
        return name.strip().strip(":")

    def register(
        self,
        name: str,
        source: str | Path,
        *,
        format: str | None = None,
        overwrite: bool = False,
    ) -> None:
        key = self.normalize_name(name)
        if not key:
            raise ValueError("Custom emoji name cannot be empty.")
        if key in self._items and not overwrite:
            raise ValueError(f"Custom emoji {name!r} is already registered.")
        if format is not None and format.lower() not in self.supported_formats:
            raise ValueError("Custom emoji format must be 'svg' or 'png'.")
        self._items[key] = CustomEmojiSpec(source=source, format=format.lower() if format else None)

    def contains(self, name: str) -> bool:
        return self.normalize_name(name) in self._items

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
        del version, resolution
        key = self.normalize_name(value)
        try:
            spec = self._items[key]
        except KeyError as exc:
            raise EmojiNotFoundError(f"Custom emoji {value!r} is not registered.") from exc

        source = str(spec.source)
        parsed = urlparse(source)
        is_remote = parsed.scheme in {"http", "https"}
        source_suffix = Path(parsed.path if is_remote else source).suffix.lower().lstrip(".")
        asset_format = (spec.format or source_suffix or format).lower()
        if asset_format not in self.supported_formats:
            raise ValueError(f"Cannot infer SVG or PNG format for custom emoji {value!r}.")

        if not is_remote:
            path = Path(source).expanduser()
            if not path.is_file():
                raise EmojiNotFoundError(f"Custom emoji file does not exist: {path}")
            return path.resolve()

        target = cache_dir / self.name / f"{key}.{asset_format}"
        if target.is_file():
            return target
        if not download:
            raise EmojiNotFoundError(f"Custom emoji {value!r} is not cached.")

        self._download(source, target, timeout=timeout)
        return target

    @staticmethod
    def _download(url: str, target: Path, *, timeout: float) -> None:
        lock = FileLock(str(target) + ".lock")
        with lock:
            if target.is_file():
                return
            target.parent.mkdir(parents=True, exist_ok=True)
            tmp_name: str | None = None
            try:
                request = Request(url, headers={"User-Agent": "manim-emoji"})
                with urlopen(request, timeout=timeout) as response:
                    with tempfile.NamedTemporaryFile(
                        mode="wb", dir=target.parent, suffix=".tmp", delete=False
                    ) as tmp:
                        tmp_name = tmp.name
                        shutil.copyfileobj(response, tmp)
                os.replace(tmp_name, target)
            except (HTTPError, URLError, OSError) as exc:
                raise EmojiDownloadError(f"Unable to download custom emoji: {url}") from exc
            finally:
                if tmp_name is not None:
                    Path(tmp_name).unlink(missing_ok=True)
