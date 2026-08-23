from __future__ import annotations

import argparse
from pathlib import Path

from .config import emoji_config
from .registry import get_provider, providers


def _download(args: argparse.Namespace) -> int:
    provider = get_provider(args.provider)
    cache_dir = Path(args.cache_dir) if args.cache_dir else emoji_config.resolved_cache_dir()
    for value in args.emoji:
        resolution = provider.resolve_resolution(args.format, args.resolution)
        path = provider.get_asset(
            value,
            version=args.version,
            format=args.format,
            resolution=resolution,
            cache_dir=cache_dir,
            download=True,
            timeout=emoji_config.timeout,
        )
        print(path)
    return 0


def _versions(args: argparse.Namespace) -> int:
    provider = get_provider(args.provider)
    versions = provider.available_versions(timeout=emoji_config.timeout)
    if not versions:
        print(f"Provider {args.provider!r} does not expose version discovery.")
        return 0
    print("\n".join(versions))
    return 0


def _cache(args: argparse.Namespace) -> int:
    print(emoji_config.resolved_cache_dir())
    return 0


def _provider_info(args: argparse.Namespace) -> int:
    provider = get_provider(args.provider)
    print(f"name: {provider.name}")
    print(f"default version: {provider.default_version or '-'}")
    print(f"formats: {', '.join(provider.supported_formats)}")
    if provider.license_name:
        print(f"license: {provider.license_name}")
    if provider.license_url:
        print(f"license url: {provider.license_url}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="manim-emoji")
    subparsers = parser.add_subparsers(dest="command", required=True)

    download = subparsers.add_parser("download", help="Download emoji assets into the cache.")
    download.add_argument("emoji", nargs="+")
    download.add_argument("--provider", "--set", default="noto", dest="provider")
    download.add_argument("--version")
    download.add_argument("--format", choices=("svg", "png"), default="svg")
    download.add_argument("--resolution", type=int)
    download.add_argument("--cache-dir")
    download.set_defaults(func=_download)

    versions = subparsers.add_parser("versions", help="List provider releases.")
    versions.add_argument("--provider", "--set", default="noto", dest="provider")
    versions.set_defaults(func=_versions)

    info = subparsers.add_parser("info", help="Show provider license and capabilities.")
    info.add_argument("--provider", "--set", default="noto", dest="provider")
    info.set_defaults(func=_provider_info)

    cache = subparsers.add_parser("cache", help="Print the active emoji cache directory.")
    cache.set_defaults(func=_cache)

    list_providers = subparsers.add_parser("providers", help="List registered providers.")
    list_providers.set_defaults(func=lambda args: print("\n".join(providers())) or 0)
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)
