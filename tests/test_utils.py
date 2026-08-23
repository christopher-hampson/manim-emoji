from manim_emoji import (
    common_code_candidates,
    fuzzy_asset_match,
    normalize_emoji,
    noto_code,
    noto_code_candidates,
    openmoji_code_candidates,
    twemoji_code_candidates,
)


def test_shortcode_normalization():
    assert normalize_emoji(":grinning_face:") == "😀"


def test_noto_code():
    assert noto_code("😀") == "emoji_u1f600"


def test_variation_selector_candidate():
    candidates = noto_code_candidates("❤️")
    assert candidates[0] == "emoji_u2764_fe0f"
    assert "emoji_u2764" in candidates


def test_twemoji_candidates_strip_variation_selector():
    assert twemoji_code_candidates("❤️")[0] == "2764"


def test_openmoji_candidates_are_uppercase():
    assert openmoji_code_candidates("😀")[0] == "1F600"


def test_common_candidates_cover_hyphen_and_underscore():
    candidates = common_code_candidates("👩‍💻")
    assert "1f469-200d-1f4bb" in candidates
    assert "emoji_u1f469_200d_1f4bb" in candidates


def test_fuzzy_match_allows_filename_decoration_for_same_emoji():
    assert (
        fuzzy_asset_match(
            "😀",
            ["other-1F601.svg", "color-1F600.svg"],
            tolerance=0.50,
        )
        == "color-1F600.svg"
    )


def test_fuzzy_match_never_chooses_neighboring_codepoint():
    assert fuzzy_asset_match("😀", ["1F601.svg"], tolerance=1.0) is None
