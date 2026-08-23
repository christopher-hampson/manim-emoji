from __future__ import annotations

from collections.abc import Mapping, Sequence
import json
import os
import tempfile
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from filelock import FileLock

from ..exceptions import EmojiDownloadError, EmojiNotFoundError
from ..utils import code_candidates, fuzzy_asset_match, normalize_emoji
from .base import EmojiProvider


AssetPaths = Mapping[str, str | Mapping[int, str]]


class GitHubEmojiProvider(EmojiProvider):
    """Configurable emoji provider backed by files in a GitHub repository."""

    def __init__(
        self,
        *,
        name: str,
        repo: str,
        default_version: str,
        asset_paths: AssetPaths,
        preferred_styles: Sequence[str] = (),
        filename_map: Mapping[str, str] | None = None,
        fuzzy_tolerance: float = 0.50,
        license_name: str | None = None,
        license_url: str | None = None,
        default_png_resolution: int | None = None,
    ) -> None:
        if not 0 <= fuzzy_tolerance <= 1:
            raise ValueError("fuzzy_tolerance must be between 0 and 1")
        self.name = name.lower()
        self.repo = repo
        self.default_version = default_version
        self.asset_paths = dict(asset_paths)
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
        png = self.asset_paths.get("png")
        self.supported_png_resolutions = (
            tuple(sorted(png)) if isinstance(png, Mapping) else ()
        )

    @property
    def raw_base_url(self) -> str:
        return f"https://raw.githubusercontent.com/{self.repo}"

    @property
    def api_base_url(self) -> str:
        return f"https://api.github.com/repos/{self.repo}"

    def resolve_version(self, version: str | None, *, timeout: float) -> str:
        version = version or self.default_version
        if version != "latest":
            return version

        data = self._get_json(f"{self.api_base_url}/releases/latest", timeout=timeout)
        try:
            return str(data["tag_name"])
        except (KeyError, TypeError) as exc:
            raise EmojiDownloadError(
                f"GitHub did not return a release tag for {self.name}."
            ) from exc

    def available_versions(self, *, timeout: float) -> tuple[str, ...]:
        data = self._get_json(
            f"{self.api_base_url}/releases?per_page=100", timeout=timeout
        )
        if not isinstance(data, list):
            raise EmojiDownloadError(
                f"GitHub returned an unexpected release response for {self.name}."
            )
        return tuple(str(item["tag_name"]) for item in data if item.get("tag_name"))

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

    def _asset_dir(self, format: str, resolution: int | None) -> str:
        try:
            configured = self.asset_paths[format]
        except KeyError as exc:
            raise ValueError(
                f"{self.name} does not support format {format!r}; "
                f"choose from {', '.join(self.supported_formats)}."
            ) from exc

        if isinstance(configured, Mapping):
            if resolution is None:
                if len(configured) == 1:
                    resolution = next(iter(configured))
                else:
                    raise ValueError(
                        f"{self.name} requires a PNG resolution; choose from "
                        f"{', '.join(map(str, sorted(configured)))}."
                    )
            try:
                return configured[resolution]
            except KeyError as exc:
                raise ValueError(
                    f"Unsupported {self.name} {format.upper()} resolution {resolution}. "
                    f"Choose from: {', '.join(map(str, sorted(configured)))}."
                ) from exc
        return configured

    def _mapped_filename(self, raw_value: str, normalized: str) -> str | None:
        return self.filename_map.get(raw_value) or self.filename_map.get(normalized)

    def _filenames(self, value: str, *, format: str) -> tuple[str, ...]:
        mapped = self._mapped_filename(value, normalize_emoji(value))
        names: list[str] = []
        if mapped:
            names.append(mapped if Path(mapped).suffix else f"{mapped}.{format}")

        normalized = normalize_emoji(value)
        names.extend(f"{stem}.{format}" for stem in code_candidates(normalized, self.preferred_styles))
        return tuple(dict.fromkeys(names))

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
        raw_value = value
        value = normalize_emoji(value)
        format = format.lower()
        resolved_version = self.resolve_version(version, timeout=timeout)
        resolution = self.resolve_resolution(format, resolution)
        remote_dir = self._asset_dir(format, resolution)
        local_dir = cache_dir / self.name / resolved_version / remote_dir
        local_dir.mkdir(parents=True, exist_ok=True)

        filenames = self._filenames(raw_value, format=format)
        for filename in filenames:
            target = local_dir / Path(filename).name
            if target.is_file():
                return target

        # A locally cached set may contain a convention we did not predict.
        local_match = fuzzy_asset_match(
            value,
            (path.name for path in local_dir.glob(f"*.{format}")),
            tolerance=self.fuzzy_tolerance,
        )
        if local_match:
            return local_dir / local_match

        if not download:
            raise EmojiNotFoundError(
                f"Emoji is not cached for {self.name} {resolved_version}; "
                f"tried {len(filenames)} filename convention(s)."
            )

        for filename in filenames:
            target = local_dir / Path(filename).name
            url = self._raw_url(resolved_version, remote_dir, filename)
            try:
                self._download(url, target, timeout=timeout)
                return target
            except EmojiNotFoundError:
                pass

        # Only pay the cost of listing the repository when all deterministic
        # conventions failed.  The resulting index is cached for later misses.
        available = self._asset_index(
            resolved_version, remote_dir, format, cache_dir=cache_dir, timeout=timeout
        )
        fuzzy = fuzzy_asset_match(value, available, tolerance=self.fuzzy_tolerance)
        if fuzzy:
            target = local_dir / Path(fuzzy).name
            self._download(
                self._raw_url(resolved_version, remote_dir, fuzzy),
                target,
                timeout=timeout,
            )
            return target

        raise EmojiNotFoundError(
            f"{self.name} {resolved_version} does not contain {value!r} in {format} "
            f"format within a {self.fuzzy_tolerance:.0%} filename tolerance."
        )

    def _raw_url(self, version: str, remote_dir: str, filename: str) -> str:
        path = "/".join(
            part.strip("/") for part in (remote_dir, Path(filename).name) if part
        )
        return f"{self.raw_base_url}/{quote(version, safe='')}/{quote(path, safe='/')}"

    def _asset_index(
        self,
        version: str,
        remote_dir: str,
        format: str,
        *,
        cache_dir: Path,
        timeout: float,
    ) -> tuple[str, ...]:
        index_dir = cache_dir / self.name / version
        index_file = index_dir / ".asset-index.json"
        lock = FileLock(str(index_file) + ".lock")
        key = f"{remote_dir}|{format}"

        with lock:
            data: dict[str, list[str]] = {}
            if index_file.is_file():
                try:
                    loaded = json.loads(index_file.read_text(encoding="utf-8"))
                    if isinstance(loaded, dict):
                        data = {
                            str(k): [str(item) for item in v]
                            for k, v in loaded.items()
                            if isinstance(v, list)
                        }
                except (OSError, json.JSONDecodeError):
                    data = {}
            if key in data:
                return tuple(data[key])

            paths = self._repository_tree(version, timeout=timeout)
            prefix = remote_dir.strip("/") + "/"
            names = sorted(
                Path(path).name
                for path in paths
                if path.startswith(prefix) and path.lower().endswith(f".{format}")
            )
            data[key] = names
            index_dir.mkdir(parents=True, exist_ok=True)
            self._atomic_json(index_file, data)
            return tuple(names)

    def _repository_tree(self, version: str, *, timeout: float) -> tuple[str, ...]:
        object_info = None
        encoded = quote(version, safe="")
        for namespace in ("tags", "heads"):
            try:
                ref = self._get_json(
                    f"{self.api_base_url}/git/ref/{namespace}/{encoded}", timeout=timeout
                )
                object_info = ref["object"]
                break
            except EmojiNotFoundError:
                continue
            except (KeyError, TypeError) as exc:
                raise EmojiDownloadError(
                    f"GitHub returned an invalid ref for {self.name} {version}."
                ) from exc

        if object_info is None:
            raise EmojiDownloadError(
                f"Unable to resolve GitHub ref {version!r} for {self.repo}."
            )

        object_type = object_info.get("type")
        object_sha = object_info.get("sha")
        if object_type == "tag":
            tag = self._get_json(
                f"{self.api_base_url}/git/tags/{object_sha}", timeout=timeout
            )
            object_info = tag.get("object", {})
            object_type = object_info.get("type")
            object_sha = object_info.get("sha")

        if object_type == "commit":
            commit = self._get_json(
                f"{self.api_base_url}/git/commits/{object_sha}", timeout=timeout
            )
            try:
                tree_sha = commit["tree"]["sha"]
            except (KeyError, TypeError) as exc:
                raise EmojiDownloadError(
                    f"GitHub returned an invalid commit for {self.name} {version}."
                ) from exc
        elif object_type == "tree":
            tree_sha = object_sha
        else:
            raise EmojiDownloadError(
                f"Unsupported GitHub ref object {object_type!r} for {self.name}."
            )

        tree = self._get_json(
            f"{self.api_base_url}/git/trees/{tree_sha}?recursive=1", timeout=timeout
        )
        if tree.get("truncated"):
            raise EmojiDownloadError(
                f"GitHub truncated the repository tree for {self.name}; "
                "provide an explicit filename mapping for this emoji."
            )
        return tuple(
            str(item["path"])
            for item in tree.get("tree", ())
            if item.get("type") == "blob" and item.get("path")
        )

    @staticmethod
    def _request(url: str) -> Request:
        return Request(
            url,
            headers={
                "User-Agent": "manim-emoji",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            },
        )

    @classmethod
    def _get_json(cls, url: str, *, timeout: float):
        try:
            with urlopen(cls._request(url), timeout=timeout) as response:
                return json.load(response)
        except HTTPError as exc:
            if exc.code == 404:
                raise EmojiNotFoundError(f"GitHub resource not found: {url}") from exc
            raise EmojiDownloadError(f"Unable to query GitHub: {url}") from exc
        except (URLError, OSError, json.JSONDecodeError) as exc:
            raise EmojiDownloadError(f"Unable to query GitHub: {url}") from exc

    @classmethod
    def _download(cls, url: str, target: Path, *, timeout: float) -> None:
        lock = FileLock(str(target) + ".lock")
        with lock:
            if target.is_file():
                return

            tmp_name: str | None = None
            try:
                with urlopen(cls._request(url), timeout=timeout) as response:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with tempfile.NamedTemporaryFile(
                        mode="wb",
                        dir=target.parent,
                        prefix=target.name + ".",
                        suffix=".tmp",
                        delete=False,
                    ) as tmp:
                        tmp_name = tmp.name
                        while chunk := response.read(1024 * 64):
                            tmp.write(chunk)
                os.replace(tmp_name, target)
            except HTTPError as exc:
                if exc.code == 404:
                    raise EmojiNotFoundError(f"Emoji asset not found: {url}") from exc
                raise EmojiDownloadError(f"Unable to download emoji asset: {url}") from exc
            except (URLError, OSError) as exc:
                raise EmojiDownloadError(f"Unable to download emoji asset: {url}") from exc
            finally:
                if tmp_name is not None:
                    Path(tmp_name).unlink(missing_ok=True)

    @staticmethod
    def _atomic_json(path: Path, value: object) -> None:
        tmp_name: str | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=path.parent,
                prefix=path.name + ".",
                suffix=".tmp",
                delete=False,
            ) as tmp:
                tmp_name = tmp.name
                json.dump(value, tmp, indent=2, sort_keys=True)
            os.replace(tmp_name, path)
        finally:
            if tmp_name is not None:
                Path(tmp_name).unlink(missing_ok=True)
