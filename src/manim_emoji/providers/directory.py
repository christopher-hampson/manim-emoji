from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path

from ..exceptions import EmojiNotFoundError
from ..utils import code_candidates, fuzzy_asset_match, normalize_emoji
from .base import EmojiProvider
from .github import AssetPaths


class DirectoryEmojiProvider(EmojiProvider):
    """Emoji set resolved from a user-managed local directory."""

    def __init__(
        self,
        *,
        name: str,
        directory: str | Path,
        asset_paths: AssetPaths,
        default_version: str = "local",
        preferred_styles: Sequence[str] = (),
        filename_map: Mapping[str, str] | None = None,
        fuzzy_tolerance: float = 0.50,
        license_name: str | None = None,
        license_url: str | None = None,
        default_png_resolution: int | None = None,
    ) -> None:
        self.name = name.lower()
        self.directory = Path(directory).expanduser()
        self.asset_paths = dict(asset_paths)
        self.default_version = default_version
        self.preferred_styles = tuple(preferred_styles)
        self.filename_map: dict[str, str] = {}
        for key, mapped in (filename_map or {}).items():
            self.filename_map[key] = mapped
            try:
                self.filename_map[normalize_emoji(key)] = mapped
            except ValueError:
                pass
        self.fuzzy_tolerance = fuzzy_tolerance
        self.license_name = license_name
        self.license_url = license_url
        self.default_png_resolution = default_png_resolution
        self.supported_formats = tuple(self.asset_paths)

    def resolve_resolution(self, format: str, resolution: int | None) -> int | None:
        if format.lower() != "png":
            return None
        if resolution is not None:
            return resolution
        if self.default_png_resolution is not None:
            return self.default_png_resolution
        png = self.asset_paths.get("png")
        if isinstance(png, Mapping) and len(png) == 1:
            return next(iter(png))
        return None

    def _asset_dir(self, format: str, resolution: int | None) -> Path:
        try:
            configured = self.asset_paths[format]
        except KeyError as exc:
            raise ValueError(f"{self.name} does not support {format!r}.") from exc
        if isinstance(configured, Mapping):
            resolution = self.resolve_resolution(format, resolution)
            try:
                configured = configured[resolution]
            except KeyError as exc:
                raise ValueError(
                    f"Unsupported {self.name} PNG resolution {resolution}. Choose from: "
                    f"{', '.join(map(str, sorted(configured)))}."
                ) from exc
        return self.directory / str(configured)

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
        del cache_dir, download, timeout, version
        raw_value = value
        value = normalize_emoji(value)
        format = format.lower()
        directory = self._asset_dir(format, resolution)

        mapped = self.filename_map.get(raw_value) or self.filename_map.get(value)
        names: list[str] = []
        if mapped:
            names.append(mapped if Path(mapped).suffix else f"{mapped}.{format}")
        names.extend(
            f"{stem}.{format}" for stem in code_candidates(value, self.preferred_styles)
        )

        for filename in dict.fromkeys(names):
            path = directory / Path(filename).name
            if path.is_file():
                return path.resolve()

        match = fuzzy_asset_match(
            value,
            (path.name for path in directory.glob(f"*.{format}")),
            tolerance=self.fuzzy_tolerance,
        )
        if match:
            return (directory / match).resolve()

        raise EmojiNotFoundError(
            f"Local emoji set {self.name!r} does not contain {value!r} in {directory}."
        )
