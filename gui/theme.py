"""J.A.R.V.I.S. — Prusya & Çelik çift modlu (Açık / Koyu) tema tanımları.

Tüm arayüz bileşenleri ve matplotlib grafikleri renklerini doğrudan
bu modülden alır; böylece tema değiştiğinde tüm yüzeyler, kenarlıklar,
tipografi ve grafikler tek noktadan tutarlı biçimde güncellenir.
"""

from typing import Dict

# Varsayılan tema modu
DEFAULT_THEME = "dark"
VALID_THEMES = ("light", "dark")

# Windows yerel tipografi — gövde ve teknik veri ayrımı
FONT_SANS = "Segoe UI"
FONT_MONO = "Consolas"

# Prusya & Çelik paleti: tek renk ailesi (mürekkep laciverti + çelik grisi)
# ile nötr yüzeyler, yüksek kontrastlı metin ve ölçülü anlamsal vurgu.
THEMES: Dict[str, Dict[str, str]] = {
    "light": {
        "bg_app": "#F3F5F8",
        "bg_surface": "#FFFFFF",
        "bg_subtle": "#E6EAF0",
        "bg_hover": "#ECEFF4",
        "border": "#D2D8E2",
        "border_strong": "#B3BDD0",
        "text_main": "#141C26",
        "text_muted": "#526071",
        "text_dim": "#6E7D90",
        "accent": "#1D3C5C",
        "accent_hover": "#16304B",
        "accent_fg": "#FFFFFF",
        "accent_soft": "#E4ECF4",
        "secondary": "#8F6526",
        "ok": "#2B7259",
        "err": "#B42318",
        "err_soft": "#FBEAEA",
        "brain_bg": "#E9F0F7",
        "log_jarvis": "#1D3C5C",
        "log_user": "#2F5882",
        "log_system": "#5A6878",
        "log_time": "#7D8B9B",
    },
    "dark": {
        "bg_app": "#10151C",
        "bg_surface": "#171E28",
        "bg_subtle": "#202A38",
        "bg_hover": "#253142",
        "border": "#263140",
        "border_strong": "#38465A",
        "text_main": "#E4EAF2",
        "text_muted": "#94A5BA",
        "text_dim": "#6E8096",
        "accent": "#6EA0CF",
        "accent_hover": "#82B0DA",
        "accent_fg": "#0D151F",
        "accent_soft": "#1B2A3C",
        "secondary": "#CCA05A",
        "ok": "#5EB093",
        "err": "#E0635A",
        "err_soft": "#2E191A",
        "brain_bg": "#182433",
        "log_jarvis": "#6EA0CF",
        "log_user": "#A6C5E2",
        "log_system": "#8596AC",
        "log_time": "#5E7086",
    },
}

# Grafik serileri için mat, uyumlu renkler (tema bazlı)
CHART_SERIES: Dict[str, list[str]] = {
    "light": ["#1D3C5C", "#2B7259", "#8F6526", "#4A6FA5", "#B42318", "#5B6F82"],
    "dark": ["#6EA0CF", "#5EB093", "#CCA05A", "#89A4C7", "#E0635A", "#7A8EA6"],
}


def normalize_theme(mode: str | None) -> str:
    """Geçersiz veya boş tema değerlerini güvenli varsayılana çevirir."""
    if isinstance(mode, str):
        candidate = mode.strip().lower()
        if candidate in VALID_THEMES:
            return candidate
    return DEFAULT_THEME


def get_theme_tokens(mode: str | None) -> Dict[str, str]:
    """İstenen tema modu için renk sözlüğünü döndürür."""
    return dict(THEMES[normalize_theme(mode)])


def get_chart_colors(mode: str | None) -> list[str]:
    """İstenen tema modu için matplotlib grafik renk dizisini döndürür."""
    return list(CHART_SERIES[normalize_theme(mode)])
