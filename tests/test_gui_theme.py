"""Prusya & Çelik tema modülü ve GUI dil/grafik yardımcıları için birim testler."""

from gui.theme import (
    DEFAULT_THEME,
    VALID_THEMES,
    get_chart_colors,
    get_theme_tokens,
    normalize_theme,
)
import gui.interface as gui_interface


def test_normalize_theme_valid_and_fallback():
    assert normalize_theme("light") == "light"
    assert normalize_theme("DARK") == "dark"
    assert normalize_theme("  Light ") == "light"
    assert normalize_theme("invalid") == DEFAULT_THEME
    assert normalize_theme(None) == DEFAULT_THEME


def test_theme_tokens_share_same_keys_across_modes():
    light = get_theme_tokens("light")
    dark = get_theme_tokens("dark")
    assert set(light.keys()) == set(dark.keys())
    assert light["accent"] == "#1D3C5C"
    assert dark["accent"] == "#6EA0CF"
    assert light["bg_app"] != dark["bg_app"]


def test_chart_colors_match_theme():
    for mode in VALID_THEMES:
        colors = get_chart_colors(mode)
        assert len(colors) >= 4
        assert all(c.startswith("#") and len(c) == 7 for c in colors)


def test_lang_dictionaries_have_matching_keys():
    en_keys = set(gui_interface.LANG["en"].keys())
    tr_keys = set(gui_interface.LANG["tr"].keys())
    assert en_keys == tr_keys


def test_no_fake_telemetry_strings_in_gui():
    for lang_dict in gui_interface.LANG.values():
        joined = " ".join(lang_dict.values())
        assert "12 ms" not in joined
        assert "84 MB/s" not in joined
        assert "v5.9" not in joined
        assert "v2.0" not in joined


def test_theme_charts_render_without_crash():
    sample = {"labels": ["A", "B", "C"], "values": [3, 5, 2], "ylabel": "Adet"}
    for mode in VALID_THEMES:
        for chart_type in ("bar", "line", "area", "pie"):
            img = gui_interface.render_chart(chart_type, sample, "Test", mode)
            # Pillow yoksa None dönebilir; hata fırlatmaması gerekir
            assert img is None or hasattr(img, "cget")
