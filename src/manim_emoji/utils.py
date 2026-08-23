from __future__ import annotations

from collections.abc import Iterable, Sequence
from difflib import SequenceMatcher
from pathlib import Path
import re

import emoji as emoji_lib


VARIATION_SELECTOR_CODEPOINTS = {0xFE0E, 0xFE0F}
VARIATION_SELECTORS = {chr(point) for point in VARIATION_SELECTOR_CODEPOINTS}

_CODE_TOKEN_RE = re.compile(r"(?i)(?<![0-9a-f])([0-9a-f]{2,6})(?![0-9a-f])")


def normalize_emoji(value: str) -> str:
    """Convert a Unicode emoji or shortcode to its Unicode sequence."""
    if not isinstance(value, str) or not value:
        raise ValueError("Emoji value must be a non-empty string.")

    resolved = emoji_lib.emojize(value, language="alias")
    if not emoji_lib.is_emoji(resolved):
        raise ValueError(f"{value!r} does not resolve to a single emoji.")
    return resolved


def codepoints(value: str) -> tuple[int, ...]:
    """Return the Unicode code points in an emoji sequence."""
    return tuple(ord(char) for char in value)


def strip_variation_selectors(points: Sequence[int]) -> tuple[int, ...]:
    return tuple(point for point in points if point not in VARIATION_SELECTOR_CODEPOINTS)


def _format_codepoints(
    points: Sequence[int],
    *,
    separator: str,
    upper: bool = False,
    pad: int | None = None,
    prefix: str = "",
) -> str:
    tokens = []
    for point in points:
        token = f"{point:x}"
        if pad is not None:
            token = token.zfill(pad)
        if upper:
            token = token.upper()
        tokens.append(token)
    return prefix + separator.join(tokens)


def noto_code(value: str) -> str:
    """Return the canonical Noto-style emoji filename stem."""
    return _format_codepoints(codepoints(value), separator="_", prefix="emoji_u")


def noto_code_candidates(value: str) -> tuple[str, ...]:
    """Return likely Noto filename stems for an emoji sequence."""
    exact = noto_code(value)
    stripped = _format_codepoints(
        strip_variation_selectors(codepoints(value)), separator="_", prefix="emoji_u"
    )
    return tuple(dict.fromkeys((exact, stripped)))


def twemoji_code_candidates(value: str) -> tuple[str, ...]:
    """Return likely Twemoji filename stems."""
    points = codepoints(value)
    stripped = strip_variation_selectors(points)
    return tuple(
        dict.fromkeys(
            (
                _format_codepoints(stripped, separator="-"),
                _format_codepoints(points, separator="-"),
            )
        )
    )


def openmoji_code_candidates(value: str) -> tuple[str, ...]:
    """Return likely OpenMoji filename stems."""
    points = codepoints(value)
    stripped = strip_variation_selectors(points)
    return tuple(
        dict.fromkeys(
            (
                _format_codepoints(stripped, separator="-", upper=True, pad=4),
                _format_codepoints(points, separator="-", upper=True, pad=4),
                _format_codepoints(stripped, separator="-", upper=True),
                _format_codepoints(points, separator="-", upper=True),
            )
        )
    )


def common_code_candidates(value: str) -> tuple[str, ...]:
    """Generate common Unicode-to-filename encodings used by emoji sets.

    The list intentionally contains only deterministic representations of the
    same Unicode sequence.  Semantic approximation is left to explicit maps;
    we never guess a neighboring emoji merely because its hexadecimal code is
    textually similar.
    """
    points = codepoints(value)
    variants = tuple(dict.fromkeys((points, strip_variation_selectors(points))))
    candidates: list[str] = []

    for variant in variants:
        for separator in ("-", "_"):
            for upper in (False, True):
                for pad in (None, 4):
                    candidates.append(
                        _format_codepoints(
                            variant, separator=separator, upper=upper, pad=pad
                        )
                    )
        candidates.extend(
            (
                _format_codepoints(variant, separator="_", prefix="emoji_u"),
                _format_codepoints(variant, separator="_", prefix="emoji_U", upper=True),
            )
        )

    # Preserve order while deduplicating (many representations coincide for
    # code points that already contain four or more hexadecimal digits).
    return tuple(dict.fromkeys(candidates))


def code_candidates(value: str, styles: Sequence[str] = ()) -> tuple[str, ...]:
    """Return provider-preferred candidates followed by common encodings."""
    builders = {
        "noto": noto_code_candidates,
        "twemoji": twemoji_code_candidates,
        "openmoji": openmoji_code_candidates,
    }
    result: list[str] = []
    for style in styles:
        try:
            result.extend(builders[style](value))
        except KeyError as exc:
            raise ValueError(f"Unknown emoji filename style: {style!r}") from exc
    result.extend(common_code_candidates(value))
    return tuple(dict.fromkeys(result))


def extract_codepoint_tokens(stem: str) -> tuple[int, ...]:
    """Extract plausible Unicode code-point tokens from an asset stem."""
    stem = Path(stem).stem
    # Strip the common Noto prefix before tokenisation so the leading ``e`` in
    # ``emoji`` is never treated as hexadecimal data.
    lowered = stem.lower()
    for prefix in ("emoji_u", "emoji-", "emoji_", "unicode_", "unicode-"):
        if lowered.startswith(prefix):
            stem = stem[len(prefix) :]
            break

    result: list[int] = []
    for match in _CODE_TOKEN_RE.finditer(stem):
        try:
            point = int(match.group(1), 16)
        except ValueError:
            continue
        if 0 <= point <= 0x10FFFF:
            result.append(point)
    return tuple(result)


def _semantic_sequence(stem: str) -> tuple[int, ...]:
    return strip_variation_selectors(extract_codepoint_tokens(stem))


def fuzzy_asset_match(
    value: str,
    filenames: Iterable[str],
    *,
    tolerance: float = 0.15,
) -> str | None:
    """Find a conservative fuzzy filename match for ``value``.

    ``tolerance`` is the maximum fractional filename difference (0.15 means
    15%).  Candidates must first encode the *same* Unicode code-point sequence
    after optional variation selectors are removed.  Fuzzy scoring therefore
    handles prefixes, suffixes, separators, case and similar naming noise, but
    cannot silently substitute a different emoji.
    """
    if not 0 <= tolerance <= 1:
        raise ValueError("fuzzy tolerance must be between 0 and 1")

    target_sequence = strip_variation_selectors(codepoints(value))
    target_names = common_code_candidates(value)
    best_name: str | None = None
    best_score = -1.0
    second_score = -1.0

    for filename in filenames:
        stem = Path(filename).stem
        if _semantic_sequence(stem) != target_sequence:
            continue

        score = max(
            SequenceMatcher(None, stem.casefold(), candidate.casefold()).ratio()
            for candidate in target_names
        )
        if score > best_score:
            second_score = best_score
            best_score = score
            best_name = filename
        elif score > second_score:
            second_score = score

    if best_name is None or (1.0 - best_score) > tolerance:
        return None

    # Do not choose arbitrarily if two convention variants are essentially
    # tied.  Exact mappings or a provider-specific naming style can resolve
    # such a set explicitly.
    if second_score >= 0 and best_score - second_score < 0.01:
        return None
    return best_name


def first_non_none(values: Iterable[object | None]) -> object | None:
    return next((value for value in values if value is not None), None)
