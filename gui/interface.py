"""J.A.R.V.I.S. — Masaüstü Kontrol Arayüzü (Prusya & Çelik Tema Sistemi).

Çift modlu (Açık / Koyu) Prusya & Çelik paleti kullanır; tüm renkler
`gui.theme` modülünden okunur ve tema geçişi `UserSettings` ile saklanır.
"""

import asyncio
import io
import logging
import os
import queue
import sys
import threading
import time
from datetime import datetime

import customtkinter as ctk
import pyautogui
import tkinter as tk
import win32con
import win32gui

from core.user_settings import UserSettings
from gui.theme import (
    DEFAULT_THEME,
    FONT_MONO,
    FONT_SANS,
    get_chart_colors,
    get_theme_tokens,
    normalize_theme,
)

logger = logging.getLogger("JARVIS.GUI")

try:
    from staticmap import StaticMap, CircleMarker
    HAS_STATICMAP = True
except ImportError:
    HAS_STATICMAP = False

# Matplotlib — GUI thread'i dışında çizim için Agg backend
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

try:
    from PIL import Image as PILImage
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

# Geriye dönük uyumluluk için modül düzeyi renk sabitleri (varsayılan koyu mod)
_DEFAULT_TOKENS = get_theme_tokens(DEFAULT_THEME)
BG_DEEP = _DEFAULT_TOKENS["bg_app"]
BG_PANEL = _DEFAULT_TOKENS["bg_surface"]
BG_CARD = _DEFAULT_TOKENS["bg_subtle"]
BG_CARD_HOVER = _DEFAULT_TOKENS["bg_hover"]
ACCENT_BLUE = _DEFAULT_TOKENS["accent"]
ACCENT_DIM = _DEFAULT_TOKENS["border"]
ACCENT_RING = _DEFAULT_TOKENS["accent_hover"]
ORANGE = _DEFAULT_TOKENS["secondary"]
GREEN_OK = _DEFAULT_TOKENS["ok"]
RED_ERR = _DEFAULT_TOKENS["err"]
TEXT_MAIN = _DEFAULT_TOKENS["text_main"]
TEXT_MUTED = _DEFAULT_TOKENS["text_muted"]
TEXT_DIM = _DEFAULT_TOKENS["text_dim"]
CHART_COLORS = get_chart_colors(DEFAULT_THEME)

# ── Dil Sözlüğü (Emojisiz, Sade ve Tutarlı) ──────────────────────────────────
LANG = {
    "en": {
        "title": "J.A.R.V.I.S. — System Control Center",
        "mission_tab": "Mission",
        "memory_tab": "Memory",
        "logs_tab": "Logs",
        "settings_tab": "Settings",
        "theme_light": "Light",
        "theme_dark": "Dark",
        "theme_label": "Appearance",
        "theme_btn_to_light": "Light",
        "theme_btn_to_dark": "Dark",
        "lang_btn": "TR",
        "lang_note": "[GUI] Language: English",
        "theme_note_light": "[GUI] Appearance: Light",
        "theme_note_dark": "[GUI] Appearance: Dark",
        "system_state": "Core status",
        "entry_mode": "Input mode",
        "voice": "Voice",
        "written": "Text",
        "system_metrics": "System resources",
        "cpu_label": "CPU",
        "ram_label": "RAM",
        "screen_analysis": "Screen analysis",
        "no_analysis": "No analysis yet.",
        "last_command": "Last command",
        "last_response": "Last response",
        "no_command": "No command received yet.",
        "no_response": "No response generated yet.",
        "task_stream": "Task stream",
        "task_count_unit": "entries",
        "no_tasks": "No active or completed tasks yet. New commands appear here.",
        "dynamic_outputs": "Dynamic outputs",
        "dynamic_outputs_hint": "Charts, maps and visual results",
        "empty_outputs_title": "No active output",
        "empty_outputs_desc": "Charts, location maps, or screen captures appear here when produced.",
        "waiting_status": "WAITING",
        "done_status": "DONE",
        "copyright": "Oguz Emir · J.A.R.V.I.S.",
        "system_logs": "System logs",
        "clear": "Clear",
        "voice_mode_label": "Voice mode active — speak a command or switch to Text mode.",
        "text_placeholder": "Type a command or shortcut (e.g. /analysis 15)...",
        "send_btn": "Send",
        "memory_mgmt": "Memory records",
        "records": "records",
        "refresh": "Refresh",
        "stats_loading": "Loading statistics...",
        "engine_not_conn": "Engine is not connected yet.",
        "no_memory": "No saved memory records.",
        "mem_dist": "Memory distribution",
        "avg_importance": "Avg. importance",
        "type_episodic": "Episodic",
        "type_semantic": "Semantic",
        "type_task": "Task",
        "type_rule": "Rule",
        "toast_learned": "Saved to memory",
        "text_mode_active": "[GUI] Text mode active.",
        "voice_mode_active": "[GUI] Voice mode active.",
        "engine_started": "[GUI] J.A.R.V.I.S. engine started.",
        "autostart_title": "Auto-start setup",
        "autostart_question": "Start J.A.R.V.I.S. automatically when Windows signs in?",
        "autostart_yes": "Yes, start with Windows",
        "autostart_no": "No, not now",
        "you_written": "You (Text):",
        "starting": "STARTING",
        "listening": "LISTENING",
        "recording": "RECORDING",
        "transcribing": "TRANSCRIBING",
        "thinking": "THINKING",
        "processing": "PROCESSING",
        "working": "WORKING",
        "awaiting_cmd": "TEXT MODE",
        "ready": "READY",
        "status_offline": "CONNECTING",
        "status_online": "ONLINE",
        "vision_analysis": "Vision and analysis",
        "sys_prefs": "System and preferences",
        "scr_interval": "Screen analysis interval",
        "interval_off": "Off",
        "interval_5": "5 min",
        "interval_10": "10 min",
        "interval_15": "15 min",
        "interval_30": "30 min",
        "token_warning": "Frequent analysis (5 min) increases API token usage.",
        "cmd_hint": "Shortcut: /analysis 5 or /analysis off",
        "auto_start_pc": "Start with Windows",
        "language_select": "Language",
        "map_error": "Failed to load map. Install staticmap and check connection.",
        "interval_off_short": "Off",
        "interval_on_short": "Every {m}m",
        "mode_voice_hint": "Microphone active; waiting for speech.",
        "mode_text_hint": "Keyboard input active.",
    },
    "tr": {
        "title": "J.A.R.V.I.S. — Sistem Kontrol Merkezi",
        "mission_tab": "Görev Merkezi",
        "memory_tab": "Bellek",
        "logs_tab": "Loglar",
        "settings_tab": "Ayarlar",
        "theme_light": "Açık",
        "theme_dark": "Koyu",
        "theme_label": "Görünüm",
        "theme_btn_to_light": "Açık",
        "theme_btn_to_dark": "Koyu",
        "lang_btn": "EN",
        "lang_note": "[GUI] Dil: Türkçe",
        "theme_note_light": "[GUI] Görünüm: Açık",
        "theme_note_dark": "[GUI] Görünüm: Koyu",
        "system_state": "Çekirdek durumu",
        "entry_mode": "Giriş modu",
        "voice": "Ses",
        "written": "Yazı",
        "system_metrics": "Sistem ölçümleri",
        "cpu_label": "CPU",
        "ram_label": "RAM",
        "screen_analysis": "Ekran analizi",
        "no_analysis": "Henüz analiz yapılmadı.",
        "last_command": "Son komut",
        "last_response": "Son yanıt",
        "no_command": "Henüz komut alınmadı.",
        "no_response": "Henüz yanıt üretilmedi.",
        "task_stream": "Görev akışı",
        "task_count_unit": "kayıt",
        "no_tasks": "Aktif veya tamamlanmış görev yok. Yeni komutlar burada listelenir.",
        "dynamic_outputs": "Dinamik çıktılar",
        "dynamic_outputs_hint": "Grafik, harita ve görsel sonuçlar",
        "empty_outputs_title": "Aktif çıktı yok",
        "empty_outputs_desc": "Motor bir grafik, konum haritası veya görsel sonuç döndürdüğünde burada görünür.",
        "waiting_status": "BEKLEMEDE",
        "done_status": "TAMAMLANDI",
        "copyright": "Oguz Emir · J.A.R.V.I.S.",
        "system_logs": "Sistem logları",
        "clear": "Temizle",
        "voice_mode_label": "Ses modu aktif — konuşabilir veya Yazı moduna geçebilirsiniz.",
        "text_placeholder": "Komut yazın veya /analiz 15 gibi kısayol kullanın...",
        "send_btn": "Gönder",
        "memory_mgmt": "Bellek kayıtları",
        "records": "kayıt",
        "refresh": "Yenile",
        "stats_loading": "İstatistikler yükleniyor...",
        "engine_not_conn": "Motor henüz bağlı değil.",
        "no_memory": "Kayıtlı bellek yok.",
        "mem_dist": "Bellek dağılımı",
        "avg_importance": "Ort. önem",
        "type_episodic": "Epizodik",
        "type_semantic": "Semantik",
        "type_task": "Görev",
        "type_rule": "Kural",
        "toast_learned": "Belleğe kaydedildi",
        "text_mode_active": "[GUI] Yazı modu aktif.",
        "voice_mode_active": "[GUI] Ses modu aktif.",
        "engine_started": "[GUI] J.A.R.V.I.S. motoru başlatıldı.",
        "autostart_title": "Otomatik başlatma",
        "autostart_question": "Windows açıldığında J.A.R.V.I.S. otomatik olarak başlatılsın mı?",
        "autostart_yes": "Evet, Windows ile başlat",
        "autostart_no": "Hayır, şimdilik değil",
        "you_written": "Siz (Yazı):",
        "starting": "BAŞLATILIYOR",
        "listening": "DİNLİYOR",
        "recording": "KAYDEDİYOR",
        "transcribing": "ÇÖZÜMLÜYOR",
        "thinking": "DÜŞÜNÜYOR",
        "processing": "İŞLENİYOR",
        "working": "ÇALIŞIYOR",
        "awaiting_cmd": "YAZILI MOD",
        "ready": "HAZIR",
        "status_offline": "BAĞLANIYOR",
        "status_online": "HAZIR",
        "vision_analysis": "Görüş ve analiz",
        "sys_prefs": "Sistem ve tercihler",
        "scr_interval": "Ekran analizi aralığı",
        "interval_off": "Kapalı",
        "interval_5": "5 dk",
        "interval_10": "10 dk",
        "interval_15": "15 dk",
        "interval_30": "30 dk",
        "token_warning": "Sık analiz (5 dk) API token tüketimini artırır.",
        "cmd_hint": "Kısayol: /analiz 5 veya /analiz kapat",
        "auto_start_pc": "Windows ile başlat",
        "language_select": "Dil seçimi",
        "map_error": "Harita yüklenemedi. staticmap kurulumunu ve bağlantıyı kontrol edin.",
        "interval_off_short": "Kapalı",
        "interval_on_short": "{m} dk arayla",
        "mode_voice_hint": "Mikrofon girişi hazır; konuşma bekleniyor.",
        "mode_text_hint": "Klavye komut girişi aktif.",
    },
}

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


# ── Matplotlib Yardımcıları (Tema Duyarlı) ───────────────────────────────────

def _fig_to_ctk_image(fig: Figure, width: int = 460, height: int = 230) -> "ctk.CTkImage | None":
    """Matplotlib figürünü CTkImage nesnesine dönüştürür."""
    if not HAS_PIL:
        return None
    try:
        canvas = FigureCanvasAgg(fig)
        canvas.draw()
        buf = canvas.buffer_rgba()
        pil_img = PILImage.frombuffer("RGBA", canvas.get_width_height(), buf, "raw", "RGBA", 0, 1)
        pil_img = pil_img.resize((width, height), PILImage.LANCZOS)
        return ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(width, height))
    except Exception:
        return None
    finally:
        plt.close(fig)


def _apply_jarvis_style(fig: Figure, ax, theme_mode: str = DEFAULT_THEME):
    """Grafik eksenlerini aktif Prusya & Çelik temasına göre biçimlendirir."""
    t = get_theme_tokens(theme_mode)
    fig.patch.set_facecolor(t["bg_surface"])
    ax.set_facecolor(t["bg_app"])
    ax.tick_params(colors=t["text_muted"], labelsize=7)
    ax.xaxis.label.set_color(t["text_muted"])
    ax.yaxis.label.set_color(t["text_muted"])
    ax.title.set_color(t["text_main"])
    for spine in ax.spines.values():
        spine.set_edgecolor(t["border"])
    ax.grid(color=t["border"], linestyle="-", linewidth=0.5, alpha=0.8)


def render_bar_chart(data: dict, title: str, theme_mode: str = DEFAULT_THEME) -> "ctk.CTkImage | None":
    labels = data.get("labels", [])
    values = data.get("values", [])
    ylabel = data.get("ylabel", "")
    if not labels or not values:
        return None

    t = get_theme_tokens(theme_mode)
    series = get_chart_colors(theme_mode)
    fig, ax = plt.subplots(figsize=(5.2, 2.5))
    bars = ax.bar(labels, values, color=series[:len(labels)], width=0.55, edgecolor="none")
    ax.set_ylabel(ylabel, fontsize=7)
    ax.set_title(title, fontsize=8.5, pad=6, fontweight="bold")
    _apply_jarvis_style(fig, ax, theme_mode)
    max_val = max(values) if values else 1
    for bar, val in zip(bars, values):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + max_val * 0.02,
            str(val),
            ha="center",
            va="bottom",
            color=t["text_main"],
            fontsize=7,
        )
    fig.tight_layout(pad=0.6)
    return _fig_to_ctk_image(fig)


def render_line_chart(data: dict, title: str, theme_mode: str = DEFAULT_THEME) -> "ctk.CTkImage | None":
    labels = data.get("labels", [])
    values = data.get("values", [])
    ylabel = data.get("ylabel", "")
    if not labels or not values:
        return None

    t = get_theme_tokens(theme_mode)
    fig, ax = plt.subplots(figsize=(5.2, 2.5))
    ax.plot(
        labels,
        values,
        color=t["accent"],
        linewidth=1.8,
        marker="o",
        markersize=4,
        markerfacecolor=t["secondary"],
    )
    ax.fill_between(range(len(labels)), values, alpha=0.14, color=t["accent"])
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=15, ha="right", fontsize=6.5)
    ax.set_ylabel(ylabel, fontsize=7)
    ax.set_title(title, fontsize=8.5, pad=6, fontweight="bold")
    _apply_jarvis_style(fig, ax, theme_mode)
    fig.tight_layout(pad=0.6)
    return _fig_to_ctk_image(fig)


def render_area_chart(data: dict, title: str, theme_mode: str = DEFAULT_THEME) -> "ctk.CTkImage | None":
    labels = data.get("labels", [])
    values = data.get("values", [])
    ylabel = data.get("ylabel", "")
    if not labels or not values:
        return None

    t = get_theme_tokens(theme_mode)
    fig, ax = plt.subplots(figsize=(5.2, 2.5))
    ax.fill_between(range(len(labels)), values, alpha=0.3, color=t["accent"])
    ax.plot(labels, values, color=t["accent"], linewidth=1.6)
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=15, ha="right", fontsize=6.5)
    ax.set_ylabel(ylabel, fontsize=7)
    ax.set_title(title, fontsize=8.5, pad=6, fontweight="bold")
    _apply_jarvis_style(fig, ax, theme_mode)
    fig.tight_layout(pad=0.6)
    return _fig_to_ctk_image(fig)


def render_pie_chart(data: dict, title: str, theme_mode: str = DEFAULT_THEME) -> "ctk.CTkImage | None":
    labels = data.get("labels", [])
    values = data.get("values", [])
    if not labels or not values:
        return None

    t = get_theme_tokens(theme_mode)
    series = get_chart_colors(theme_mode)
    fig, ax = plt.subplots(figsize=(3.8, 2.5))
    _, _, autotexts = ax.pie(
        values,
        labels=labels,
        colors=series[:len(labels)],
        autopct="%1.0f%%",
        startangle=140,
        textprops={"color": t["text_main"], "fontsize": 7},
        wedgeprops={"edgecolor": t["bg_surface"], "linewidth": 1.2},
    )
    for at in autotexts:
        at.set_fontsize(6.5)
        at.set_color(t["accent_fg"])
    ax.set_title(title, fontsize=8.5, pad=6, color=t["text_main"], fontweight="bold")
    fig.patch.set_facecolor(t["bg_surface"])
    fig.tight_layout(pad=0.4)
    return _fig_to_ctk_image(fig, width=360, height=220)


def render_chart(
    chart_type: str, data: dict, title: str, theme_mode: str = DEFAULT_THEME
) -> "ctk.CTkImage | None":
    """Grafik türüne göre ilgili çiziciyi çağırır."""
    dispatch = {
        "bar": render_bar_chart,
        "line": render_line_chart,
        "pie": render_pie_chart,
        "area": render_area_chart,
    }
    fn = dispatch.get(chart_type, render_bar_chart)
    try:
        return fn(data, title, theme_mode)
    except Exception:
        return None


def render_map_card(
    lat: float, lon: float, zoom: int = 13, width: int = 460, height: int = 260
) -> "ctk.CTkImage | None":
    """OpenStreetMap parçalarından statik harita görseli üretir."""
    if not HAS_STATICMAP or not HAS_PIL:
        return None
    try:
        m = StaticMap(width, height)
        m.add_marker(CircleMarker((lon, lat), "#1D3C5C", 14))
        m.add_marker(CircleMarker((lon, lat), "#FFFFFF", 6))
        pil_img = m.render(zoom=zoom)
        return ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(width, height))
    except Exception as e:
        logger.warning(f"[MAP] Failed to create map: {e}")
        return None


# ── Stdout Yönlendirici ──────────────────────────────────────────────────────
class GUIStream(io.IOBase):
    def __init__(self, callback):
        self.callback = callback
        self._buf = ""

    def write(self, text):
        self._buf += text
        if "\n" in self._buf:
            lines = self._buf.split("\n")
            for line in lines[:-1]:
                if line.strip():
                    self.callback(line.strip())
            self._buf = lines[-1]
        return len(text)

    def flush(self):
        if self._buf.strip():
            self.callback(self._buf.strip())
            self._buf = ""

    def readable(self): return False
    def writable(self): return True
    def seekable(self): return False


# ── Kapanış Zamanlama Sabitleri ──────────────────────────────────────────────
ENGINE_SHUTDOWN_WAIT_S = 6.0
ENGINE_CLEANUP_WAIT_S = 4.0
FORCE_EXIT_GRACE_S = 5.0


# ── Ana Arayüz Sınıfı ────────────────────────────────────────────────────────
class JarvisInterface:
    def __init__(self):
        self._user_settings = UserSettings()
        self._lang = self._user_settings.get("language", "tr")
        if self._lang not in LANG:
            self._lang = "tr"
        self._theme_mode = normalize_theme(self._user_settings.get("theme", DEFAULT_THEME))
        self._tokens = get_theme_tokens(self._theme_mode)
        ctk.set_appearance_mode(self._theme_mode)

        self.root = ctk.CTk()
        self.root.title(self._t("title"))
        self.root.geometry("1100x760")
        self.root.minsize(920, 640)
        self.root.configure(fg_color=self._tokens["bg_app"])

        self.root.update_idletasks()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        self.root.geometry(f"+{(sw - 1100) // 2}+{(sh - 760) // 2}")
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        # Çalışma durumu değişkenleri
        self.text_mode = False
        self.input_queue = queue.Queue()
        self._status = "STARTING"
        self._engine_online = False
        self._running = True
        self._active_tab = "mission"
        self.engine = None

        # Kapanış koordinasyonu
        self._closing = False
        self._engine_loop = None
        self._engine_stopped = threading.Event()

        # Görev ve bellek önbellekleri (sahte başlangıç verisi yok)
        self._task_rows: list[tuple[str, str, str]] = []
        self._last_memories: list[dict] = []
        self._last_memory_stats: dict | None = None
        self._last_vision_summary = self._t("no_analysis")

        # Toast kuyruğu
        self._toast_queue: queue.Queue = queue.Queue()
        self._toast_visible = False

        # Dinamik kart sayaçları ve referansları
        self._has_dynamic_card = False

        self._build_ui()
        self._apply_theme()
        self._redirect_stdout()
        self._start_jarvis()
        self._poll_toast()
        self._poll_vitals()

    # ─────────────────────────────────────────────────────────────────────────
    # YARDIMCI METOTLAR (DİL & TEMA)
    # ─────────────────────────────────────────────────────────────────────────
    def _t(self, key: str) -> str:
        """Aktif dil için metni döndürür."""
        return LANG.get(self._lang, LANG["en"]).get(key, LANG["en"].get(key, key))

    def _toggle_theme(self):
        """Açık ve Koyu tema arasında geçiş yapar ve tercihi kaydeder."""
        target = "light" if self._theme_mode == "dark" else "dark"
        self._set_theme(target)

    def _set_theme(self, mode: str):
        """Belirtilen tema modunu uygular."""
        target = normalize_theme(mode)
        if target == self._theme_mode and hasattr(self, "topbar"):
            return
        self._theme_mode = target
        self._tokens = get_theme_tokens(target)
        self._user_settings.set("theme", target)
        ctk.set_appearance_mode(target)
        self._apply_theme()
        if hasattr(self, "set_theme_combo"):
            self.set_theme_combo.set(
                self._t("theme_light") if target == "light" else self._t("theme_dark")
            )
        note_key = "theme_note_light" if target == "light" else "theme_note_dark"
        self._append_log(self._t(note_key), "system")

    def _toggle_language(self):
        """Arayüz dilini TR / EN arasında değiştirir."""
        self._lang = "tr" if self._lang == "en" else "en"
        self._user_settings.set("language", self._lang)
        self._apply_language()
        self._append_log(self._t("lang_note"), "system")

    def _on_theme_combo_change(self, choice: str):
        target = "light" if choice in (LANG["tr"]["theme_light"], LANG["en"]["theme_light"]) else "dark"
        if target != self._theme_mode:
            self._set_theme(target)

    def _on_lang_combo_change(self, choice: str):
        target_lang = "tr" if choice == "Türkçe" else "en"
        if target_lang != self._lang:
            self._toggle_language()

    # ─────────────────────────────────────────────────────────────────────────
    # ARAYÜZ İNŞASI (Birleşik Üst Çubuk + Sol Geniş Alan + Sağ Sistem Sütunu)
    # ─────────────────────────────────────────────────────────────────────────
    def _build_ui(self):
        t = self._tokens

        # ── Üst Çubuk (46px) ──
        self.topbar = tk.Frame(self.root, bg=t["bg_surface"], height=46)
        self.topbar.pack(fill="x", side="top")
        self.topbar.pack_propagate(False)

        # Sol: Marka ve bağlantı noktası
        self.brand_frame = tk.Frame(self.topbar, bg=t["bg_surface"])
        self.brand_frame.pack(side="left", padx=(16, 0), fill="y")

        self.brand_dot = tk.Canvas(
            self.brand_frame, width=10, height=10, bg=t["bg_surface"], highlightthickness=0
        )
        self.brand_dot.pack(side="left", pady=18)
        self._brand_dot_id = self.brand_dot.create_rectangle(1, 1, 9, 9, fill=t["secondary"], outline="")

        self.brand_lbl = tk.Label(
            self.brand_frame,
            text="J.A.R.V.I.S.",
            font=(FONT_MONO, 11, "bold"),
            fg=t["text_main"],
            bg=t["bg_surface"],
        )
        self.brand_lbl.pack(side="left", padx=(8, 0))

        # Orta: Sekme gezinme düğmeleri
        self.nav_frame = tk.Frame(self.topbar, bg=t["bg_surface"])
        self.nav_frame.pack(side="left", expand=True, fill="y")

        self.nav_inner = tk.Frame(self.nav_frame, bg=t["bg_surface"])
        self.nav_inner.pack(expand=True, fill="y")

        self._nav_buttons: dict[str, tuple[tk.Frame, tk.Button, tk.Frame]] = {}
        tab_defs = [
            ("mission", "mission_tab"),
            ("memory", "memory_tab"),
            ("logs", "logs_tab"),
            ("settings", "settings_tab"),
        ]
        for tab_id, lang_key in tab_defs:
            wrap = tk.Frame(self.nav_inner, bg=t["bg_surface"])
            wrap.pack(side="left", fill="y", padx=4)
            btn = tk.Button(
                wrap,
                text=self._t(lang_key),
                font=(FONT_SANS, 10),
                bd=0,
                relief="flat",
                cursor="hand2",
                padx=12,
                activebackground=t["bg_surface"],
                command=lambda tid=tab_id: self._select_tab(tid),
            )
            btn.pack(fill="both", expand=True)
            indicator = tk.Frame(wrap, height=2, bg=t["bg_surface"])
            indicator.pack(fill="x", side="bottom")
            self._nav_buttons[tab_id] = (wrap, btn, indicator)

        # Sağ: Bağlantı metni, Tema ve Dil düğmeleri
        self.top_right = tk.Frame(self.topbar, bg=t["bg_surface"])
        self.top_right.pack(side="right", padx=(0, 14), fill="y")

        self.version_lbl = tk.Label(
            self.top_right,
            text=self._t("status_offline"),
            font=(FONT_MONO, 8, "bold"),
            fg=t["text_muted"],
            bg=t["bg_surface"],
        )
        self.version_lbl.pack(side="left", padx=(0, 10))

        self.theme_btn = tk.Button(
            self.top_right,
            text=self._t("theme_btn_to_light") if self._theme_mode == "dark" else self._t("theme_btn_to_dark"),
            font=(FONT_MONO, 8, "bold"),
            bd=1,
            relief="solid",
            padx=9,
            pady=2,
            cursor="hand2",
            command=self._toggle_theme,
        )
        self.theme_btn.pack(side="left", padx=(0, 6), pady=11)

        self.lang_btn = tk.Button(
            self.top_right,
            text=self._t("lang_btn"),
            font=(FONT_MONO, 8, "bold"),
            bd=1,
            relief="solid",
            padx=8,
            pady=2,
            cursor="hand2",
            command=self._toggle_language,
        )
        self.lang_btn.pack(side="left", pady=11)

        self.top_divider = tk.Frame(self.root, height=1, bg=t["border"])
        self.top_divider.pack(fill="x")

        # ── Orta Çalışma Alanı ──
        self.workspace = tk.Frame(self.root, bg=t["bg_app"])
        self.workspace.pack(fill="both", expand=True)

        # Sol geniş içerik alanı
        self.primary_pane = tk.Frame(self.workspace, bg=t["bg_surface"])
        self.primary_pane.pack(side="left", fill="both", expand=True)

        # Dikey ayraç
        self.mid_divider = tk.Frame(self.workspace, width=1, bg=t["border"])
        self.mid_divider.pack(side="left", fill="y")

        # Sağ kompakt sistem sütunu (296px)
        self.sidebar = tk.Frame(self.workspace, width=296, bg=t["bg_app"])
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        # Sekme içerik çerçeveleri
        self._tab_frames: dict[str, tk.Frame] = {
            "mission": tk.Frame(self.primary_pane, bg=t["bg_surface"]),
            "memory": tk.Frame(self.primary_pane, bg=t["bg_surface"]),
            "logs": tk.Frame(self.primary_pane, bg=t["bg_surface"]),
            "settings": tk.Frame(self.primary_pane, bg=t["bg_surface"]),
        }

        self._build_mission_panel(self._tab_frames["mission"])
        self._build_memory_panel(self._tab_frames["memory"])
        self._build_log_panel(self._tab_frames["logs"])
        self._build_settings_panel(self._tab_frames["settings"])
        self._build_sidebar(self.sidebar)

        # ── Alt Komut Çubuğu (54px) ──
        self.bot_divider = tk.Frame(self.root, height=1, bg=t["border"])
        self.bot_divider.pack(fill="x")

        self.bottombar = tk.Frame(self.root, height=54, bg=t["bg_surface"])
        self.bottombar.pack(fill="x", side="bottom")
        self.bottombar.pack_propagate(False)
        self._build_bottom_bar(self.bottombar)

        self._select_tab("mission")

    def _select_tab(self, tab_id: str):
        """Belirtilen sekmeyi görünür yapar ve üst gezinme göstergesini günceller."""
        if tab_id not in self._tab_frames:
            return
        self._active_tab = tab_id
        for tid, frame in self._tab_frames.items():
            if tid == tab_id:
                frame.pack(fill="both", expand=True)
            else:
                frame.pack_forget()
        self._update_nav_styles()

    def _update_nav_styles(self):
        t = self._tokens
        for tid, (wrap, btn, ind) in self._nav_buttons.items():
            active = tid == self._active_tab
            wrap.configure(bg=t["bg_surface"])
            btn.configure(
                bg=t["bg_surface"],
                activebackground=t["bg_surface"],
                activeforeground=t["text_main"],
                fg=t["text_main"] if active else t["text_muted"],
                font=(FONT_SANS, 10, "bold" if active else "normal"),
            )
            ind.configure(bg=t["accent"] if active else t["bg_surface"])

    # ─────────────────────────────────────────────────────────────────────────
    # SAĞ SİSTEM SÜTUNU (Durum + Mod + Gerçek CPU/RAM + Ekran Analizi)
    # ─────────────────────────────────────────────────────────────────────────
    def _build_sidebar(self, parent):
        t = self._tokens
        self.side_pad = tk.Frame(parent, bg=t["bg_app"])
        self.side_pad.pack(fill="both", expand=True, padx=16, pady=16)

        # Çekirdek durumu
        self.sec_state = tk.Frame(self.side_pad, bg=t["bg_app"])
        self.sec_state.pack(fill="x", pady=(0, 14))

        self.side_state_title = tk.Label(
            self.sec_state, text=self._t("system_state"), font=(FONT_SANS, 9, "bold"),
            fg=t["text_dim"], bg=t["bg_app"], anchor="w"
        )
        self.side_state_title.pack(fill="x", pady=(0, 6))

        self.status_row = tk.Frame(self.sec_state, bg=t["bg_app"])
        self.status_row.pack(fill="x")

        self.status_dot = tk.Canvas(
            self.status_row, width=10, height=10, bg=t["bg_app"], highlightthickness=0
        )
        self.status_dot.pack(side="left", pady=4)
        self._status_dot_id = self.status_dot.create_oval(1, 1, 9, 9, fill=t["accent"], outline="")

        self.status_lbl = tk.Label(
            self.status_row, text=self._t("starting"), font=(FONT_MONO, 10, "bold"),
            fg=t["text_main"], bg=t["bg_app"]
        )
        self.status_lbl.pack(side="left", padx=(8, 0))

        self.mode_hint_lbl = tk.Label(
            self.sec_state, text=self._t("mode_voice_hint"), font=(FONT_SANS, 9),
            fg=t["text_muted"], bg=t["bg_app"], wraplength=256, justify="left", anchor="w"
        )
        self.mode_hint_lbl.pack(fill="x", pady=(6, 0))

        self.side_div1 = tk.Frame(self.side_pad, height=1, bg=t["border"])
        self.side_div1.pack(fill="x", pady=(0, 14))

        # Giriş modu seçici
        self.sec_mode = tk.Frame(self.side_pad, bg=t["bg_app"])
        self.sec_mode.pack(fill="x", pady=(0, 14))

        self.side_mode_title = tk.Label(
            self.sec_mode, text=self._t("entry_mode"), font=(FONT_SANS, 9, "bold"),
            fg=t["text_dim"], bg=t["bg_app"], anchor="w"
        )
        self.side_mode_title.pack(fill="x", pady=(0, 8))

        self.mode_frame = tk.Frame(
            self.sec_mode, bg=t["bg_surface"], highlightbackground=t["border_strong"], highlightthickness=1
        )
        self.mode_frame.pack(fill="x")

        self.btn_mode_voice = tk.Button(
            self.mode_frame, text=self._t("voice"), font=(FONT_SANS, 9, "bold"),
            bd=0, relief="flat", pady=7, cursor="hand2",
            command=lambda: self._set_entry_mode(False),
        )
        self.btn_mode_voice.pack(side="left", fill="x", expand=True)

        self.btn_mode_text = tk.Button(
            self.mode_frame, text=self._t("written"), font=(FONT_SANS, 9),
            bd=0, relief="flat", pady=7, cursor="hand2",
            command=lambda: self._set_entry_mode(True),
        )
        self.btn_mode_text.pack(side="left", fill="x", expand=True)

        self.side_div2 = tk.Frame(self.side_pad, height=1, bg=t["border"])
        self.side_div2.pack(fill="x", pady=(0, 14))

        # Sistem ölçümleri (CPU / RAM)
        self.sec_metrics = tk.Frame(self.side_pad, bg=t["bg_app"])
        self.sec_metrics.pack(fill="x", pady=(0, 14))

        self.side_metrics_title = tk.Label(
            self.sec_metrics, text=self._t("system_metrics"), font=(FONT_SANS, 9, "bold"),
            fg=t["text_dim"], bg=t["bg_app"], anchor="w"
        )
        self.side_metrics_title.pack(fill="x", pady=(0, 8))

        self.cpu_head = tk.Frame(self.sec_metrics, bg=t["bg_app"])
        self.cpu_head.pack(fill="x")
        self.cpu_title_lbl = tk.Label(
            self.cpu_head, text=self._t("cpu_label"), font=(FONT_SANS, 9), fg=t["text_muted"], bg=t["bg_app"]
        )
        self.cpu_title_lbl.pack(side="left")
        self.cpu_lbl = tk.Label(
            self.cpu_head, text="—%", font=(FONT_MONO, 9, "bold"), fg=t["text_main"], bg=t["bg_app"]
        )
        self.cpu_lbl.pack(side="right")

        self.cpu_bar = ctk.CTkProgressBar(
            self.sec_metrics, height=5, corner_radius=0,
            fg_color=t["bg_subtle"], progress_color=t["accent"]
        )
        self.cpu_bar.set(0.0)
        self.cpu_bar.pack(fill="x", pady=(4, 10))

        self.ram_head = tk.Frame(self.sec_metrics, bg=t["bg_app"])
        self.ram_head.pack(fill="x")
        self.ram_title_lbl = tk.Label(
            self.ram_head, text=self._t("ram_label"), font=(FONT_SANS, 9), fg=t["text_muted"], bg=t["bg_app"]
        )
        self.ram_title_lbl.pack(side="left")
        self.ram_lbl = tk.Label(
            self.ram_head, text="—%", font=(FONT_MONO, 9, "bold"), fg=t["text_main"], bg=t["bg_app"]
        )
        self.ram_lbl.pack(side="right")

        self.ram_bar = ctk.CTkProgressBar(
            self.sec_metrics, height=5, corner_radius=0,
            fg_color=t["bg_subtle"], progress_color=t["secondary"]
        )
        self.ram_bar.set(0.0)
        self.ram_bar.pack(fill="x", pady=(4, 0))

        self.side_div3 = tk.Frame(self.side_pad, height=1, bg=t["border"])
        self.side_div3.pack(fill="x", pady=(0, 14))

        # Ekran analizi özeti
        self.sec_vision = tk.Frame(self.side_pad, bg=t["bg_app"])
        self.sec_vision.pack(fill="x")

        self.vision_head = tk.Frame(self.sec_vision, bg=t["bg_app"])
        self.vision_head.pack(fill="x", pady=(0, 6))
        self.screen_lbl = tk.Label(
            self.vision_head, text=self._t("screen_analysis"), font=(FONT_SANS, 9, "bold"),
            fg=t["text_dim"], bg=t["bg_app"]
        )
        self.screen_lbl.pack(side="left")
        self.vision_interval_badge = tk.Label(
            self.vision_head, text=self._format_interval_short(), font=(FONT_MONO, 8),
            fg=t["text_muted"], bg=t["bg_app"]
        )
        self.vision_interval_badge.pack(side="right")

        self.vision_box = tk.Frame(
            self.sec_vision, bg=t["bg_surface"], highlightbackground=t["border"], highlightthickness=1
        )
        self.vision_box.pack(fill="x")
        self.vision_lbl = tk.Label(
            self.vision_box, text=self._t("no_analysis"), font=(FONT_SANS, 9),
            fg=t["text_muted"], bg=t["bg_surface"], wraplength=238, justify="left", anchor="w",
            padx=10, pady=10
        )
        self.vision_lbl.pack(fill="x")

        # Alt telif satırı
        self.copyright_lbl = tk.Label(
            self.side_pad, text=self._t("copyright"), font=(FONT_MONO, 8),
            fg=t["text_dim"], bg=t["bg_app"], anchor="w"
        )
        self.copyright_lbl.pack(side="bottom", anchor="w")

    def _format_interval_short(self) -> str:
        val = self._user_settings.get("screen_analysis_interval", 900)
        if not val:
            return self._t("interval_off_short")
        return self._t("interval_on_short").format(m=int(val // 60))

    # ─────────────────────────────────────────────────────────────────────────
    # GÖREV MERKEZİ SEKMESİ (Sahte veri ve animasyon yok)
    # ─────────────────────────────────────────────────────────────────────────
    def _build_mission_panel(self, parent):
        t = self._tokens
        self.mission_scroll = ctk.CTkScrollableFrame(
            parent, fg_color=t["bg_surface"],
            scrollbar_button_color=t["border_strong"],
            scrollbar_button_hover_color=t["accent"],
        )
        self.mission_scroll.pack(fill="both", expand=True, padx=18, pady=14)

        # Üst başlık satırı
        self.mission_head = tk.Frame(self.mission_scroll, bg=t["bg_surface"])
        self.mission_head.pack(fill="x", pady=(2, 10))
        self.mission_title_lbl = tk.Label(
            self.mission_head, text=self._t("mission_tab"),
            font=(FONT_SANS, 14, "bold"), fg=t["text_main"], bg=t["bg_surface"]
        )
        self.mission_title_lbl.pack(side="left")

        self.mission_state_badge = tk.Label(
            self.mission_head, text=self._t("starting"),
            font=(FONT_MONO, 8, "bold"), fg=t["accent"], bg=t["accent_soft"],
            padx=9, pady=3
        )
        self.mission_state_badge.pack(side="right")

        self.mission_div1 = tk.Frame(self.mission_scroll, height=1, bg=t["border"])
        self.mission_div1.pack(fill="x", pady=(0, 14))

        # Son komut ve son yanıt (iki kolonlu temiz kutu)
        self.io_grid = tk.Frame(self.mission_scroll, bg=t["bg_surface"])
        self.io_grid.pack(fill="x", pady=(0, 20))
        self.io_grid.grid_columnconfigure((0, 1), weight=1, uniform="io")

        self.cmd_box = tk.Frame(
            self.io_grid, bg=t["bg_app"], highlightbackground=t["border"], highlightthickness=1
        )
        self.cmd_box.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        self.last_cmd_lbl = tk.Label(
            self.cmd_box, text=self._t("last_command"), font=(FONT_SANS, 9, "bold"),
            fg=t["text_dim"], bg=t["bg_app"], anchor="w"
        )
        self.last_cmd_lbl.pack(fill="x", padx=12, pady=(10, 3))
        self.last_cmd = tk.Label(
            self.cmd_box, text=self._t("no_command"), font=(FONT_SANS, 10),
            fg=t["text_muted"], bg=t["bg_app"], wraplength=300, justify="left", anchor="w"
        )
        self.last_cmd.pack(fill="x", padx=12, pady=(0, 12))

        self.resp_box = tk.Frame(
            self.io_grid, bg=t["bg_app"], highlightbackground=t["border"], highlightthickness=1
        )
        self.resp_box.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        self.last_resp_lbl = tk.Label(
            self.resp_box, text=self._t("last_response"), font=(FONT_SANS, 9, "bold"),
            fg=t["text_dim"], bg=t["bg_app"], anchor="w"
        )
        self.last_resp_lbl.pack(fill="x", padx=12, pady=(10, 3))
        self.last_resp = tk.Label(
            self.resp_box, text=self._t("no_response"), font=(FONT_SANS, 10),
            fg=t["text_muted"], bg=t["bg_app"], wraplength=300, justify="left", anchor="w"
        )
        self.last_resp.pack(fill="x", padx=12, pady=(0, 12))

        # Görev akışı
        self.tasks_head = tk.Frame(self.mission_scroll, bg=t["bg_surface"])
        self.tasks_head.pack(fill="x", pady=(0, 6))
        self.task_stream_title_lbl = tk.Label(
            self.tasks_head, text=self._t("task_stream"),
            font=(FONT_SANS, 10, "bold"), fg=t["text_main"], bg=t["bg_surface"]
        )
        self.task_stream_title_lbl.pack(side="left")
        self.task_count_lbl = tk.Label(
            self.tasks_head, text=f"0 {self._t('task_count_unit')}",
            font=(FONT_MONO, 8), fg=t["text_dim"], bg=t["bg_surface"]
        )
        self.task_count_lbl.pack(side="right")

        self.tasks_top_div = tk.Frame(self.mission_scroll, height=1, bg=t["border_strong"])
        self.tasks_top_div.pack(fill="x")

        self.tasks_list_frame = tk.Frame(self.mission_scroll, bg=t["bg_surface"])
        self.tasks_list_frame.pack(fill="x", pady=(0, 22))
        self._render_task_rows()

        # Dinamik çıktılar alanı
        self.out_head = tk.Frame(self.mission_scroll, bg=t["bg_surface"])
        self.out_head.pack(fill="x", pady=(0, 6))
        self.out_title_lbl = tk.Label(
            self.out_head, text=self._t("dynamic_outputs"),
            font=(FONT_SANS, 10, "bold"), fg=t["text_main"], bg=t["bg_surface"]
        )
        self.out_title_lbl.pack(side="left")
        self.out_hint_lbl = tk.Label(
            self.out_head, text=self._t("dynamic_outputs_hint"),
            font=(FONT_MONO, 8), fg=t["text_dim"], bg=t["bg_surface"]
        )
        self.out_hint_lbl.pack(side="right")

        self.out_top_div = tk.Frame(self.mission_scroll, height=1, bg=t["border_strong"])
        self.out_top_div.pack(fill="x", pady=(0, 10))

        self.card_container = tk.Frame(self.mission_scroll, bg=t["bg_surface"])
        self.card_container.pack(fill="both", expand=True)

        self.empty_outputs_frame = tk.Frame(
            self.card_container, bg=t["bg_app"], highlightbackground=t["border"], highlightthickness=1
        )
        self.empty_outputs_frame.pack(fill="x", pady=4)
        self.empty_outputs_title = tk.Label(
            self.empty_outputs_frame, text=self._t("empty_outputs_title"),
            font=(FONT_SANS, 10, "bold"), fg=t["text_main"], bg=t["bg_app"], anchor="w"
        )
        self.empty_outputs_title.pack(fill="x", padx=14, pady=(12, 2))
        self.empty_outputs_desc = tk.Label(
            self.empty_outputs_frame, text=self._t("empty_outputs_desc"),
            font=(FONT_SANS, 9), fg=t["text_muted"], bg=t["bg_app"], anchor="w", wraplength=600, justify="left"
        )
        self.empty_outputs_desc.pack(fill="x", padx=14, pady=(0, 12))

    def _render_task_rows(self):
        t = self._tokens
        for child in self.tasks_list_frame.winfo_children():
            child.destroy()

        count = len(self._task_rows)
        if hasattr(self, "task_count_lbl"):
            self.task_count_lbl.configure(text=f"{count} {self._t('task_count_unit')}")

        if not self._task_rows:
            row = tk.Frame(self.tasks_list_frame, bg=t["bg_surface"])
            row.pack(fill="x")
            tk.Label(
                row, text="—:—:—", font=(FONT_MONO, 9), fg=t["text_dim"], bg=t["bg_surface"], width=9, anchor="w"
            ).pack(side="left", pady=12)
            tk.Label(
                row, text=self._t("no_tasks"), font=(FONT_SANS, 9), fg=t["text_muted"], bg=t["bg_surface"], anchor="w"
            ).pack(side="left", fill="x", expand=True, padx=8, pady=12)
            tk.Label(
                row, text=self._t("waiting_status"), font=(FONT_MONO, 8), fg=t["text_dim"], bg=t["bg_surface"]
            ).pack(side="right", pady=12)
            tk.Frame(self.tasks_list_frame, height=1, bg=t["border"]).pack(fill="x")
            return

        for name, ts, status_kind in self._task_rows[:12]:
            row = tk.Frame(self.tasks_list_frame, bg=t["bg_surface"])
            row.pack(fill="x")
            tk.Label(
                row, text=ts, font=(FONT_MONO, 9), fg=t["text_dim"], bg=t["bg_surface"], width=9, anchor="w"
            ).pack(side="left", pady=9)
            tk.Label(
                row, text=name, font=(FONT_SANS, 9.5), fg=t["text_main"], bg=t["bg_surface"],
                anchor="w", wraplength=480, justify="left"
            ).pack(side="left", fill="x", expand=True, padx=8, pady=9)
            st_color = t["ok"] if status_kind == "ok" else t["err"] if status_kind == "err" else t["accent"]
            st_text = self._t("done_status") if status_kind == "ok" else status_kind.upper()
            tk.Label(
                row, text=st_text, font=(FONT_MONO, 8, "bold"), fg=st_color, bg=t["bg_surface"]
            ).pack(side="right", pady=9)
            tk.Frame(self.tasks_list_frame, height=1, bg=t["border"]).pack(fill="x")

    def _clear_empty_output_notice(self):
        if not self._has_dynamic_card and hasattr(self, "empty_outputs_frame"):
            if self.empty_outputs_frame.winfo_exists():
                self.empty_outputs_frame.destroy()
            self._has_dynamic_card = True

    def add_task_to_feed(self, title: str, status_kind: str = "ok"):
        """Görev akışına dinamik olarak yeni bir görev ekler."""
        now_str = datetime.now().strftime("%H:%M:%S")
        self._task_rows.insert(0, (title, now_str, status_kind))
        self.root.after(0, self._render_task_rows)

    def _poll_vitals(self):
        try:
            import psutil
            cpu = psutil.cpu_percent()
            ram = psutil.virtual_memory().percent
            if hasattr(self, "cpu_lbl"):
                self.cpu_lbl.configure(text=f"{cpu:.0f}%")
            if hasattr(self, "cpu_bar"):
                self.cpu_bar.set(max(0.0, min(1.0, cpu / 100.0)))
            if hasattr(self, "ram_lbl"):
                self.ram_lbl.configure(text=f"{ram:.0f}%")
            if hasattr(self, "ram_bar"):
                self.ram_bar.set(max(0.0, min(1.0, ram / 100.0)))
        except Exception:
            pass
        if self._running:
            self.root.after(2000, self._poll_vitals)

    def display_card(self, title: str, content: str, image_path: str = None):
        """Metin + isteğe bağlı görsel kartı ekler (thread-safe)."""
        self.root.after(0, lambda: self._create_card_ui(title, content, image_path))

    def _create_card_ui(self, title: str, content: str, image_path: str = None):
        t = self._tokens
        self._select_tab("mission")
        self._clear_empty_output_notice()

        card = tk.Frame(
            self.card_container, bg=t["bg_app"], highlightbackground=t["border"], highlightthickness=1
        )
        card.pack(fill="x", pady=(0, 10), side="top")

        header = tk.Frame(card, bg=t["bg_app"])
        header.pack(fill="x", padx=14, pady=(10, 6))
        tk.Label(
            header, text=title, font=(FONT_SANS, 10, "bold"), fg=t["text_main"], bg=t["bg_app"]
        ).pack(side="left")
        tk.Label(
            header, text=datetime.now().strftime("%H:%M"), font=(FONT_MONO, 8), fg=t["text_dim"], bg=t["bg_app"]
        ).pack(side="right")

        tk.Frame(card, bg=t["border"], height=1).pack(fill="x", padx=14)

        tk.Label(
            card, text=content, font=(FONT_SANS, 9.5), fg=t["text_main"], bg=t["bg_app"],
            wraplength=580, justify="left", anchor="w"
        ).pack(fill="x", padx=14, pady=(8, 10))

        if image_path and HAS_PIL and os.path.exists(image_path):
            try:
                pil_img = PILImage.open(image_path)
                max_w = 520
                ratio = max_w / pil_img.width
                new_h = int(pil_img.height * ratio)
                pil_img = pil_img.resize((max_w, new_h), PILImage.LANCZOS)
                ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(max_w, new_h))
                img_lbl = ctk.CTkLabel(card, image=ctk_img, text="")
                img_lbl.image = ctk_img
                img_lbl.pack(padx=14, pady=(0, 12))
            except Exception:
                pass

    def display_chart_card(self, title: str, data: dict, chart_type: str = "bar"):
        """Gerçek matplotlib grafik kartı oluşturur (thread-safe)."""
        self.root.after(0, lambda: self._create_chart_card_ui(title, data, chart_type))

    def _create_chart_card_ui(self, title: str, data: dict, chart_type: str):
        t = self._tokens
        self._select_tab("mission")
        self._clear_empty_output_notice()

        card = tk.Frame(
            self.card_container, bg=t["bg_app"], highlightbackground=t["border"], highlightthickness=1
        )
        card.pack(fill="x", pady=(0, 10), side="top")

        header = tk.Frame(card, bg=t["bg_app"])
        header.pack(fill="x", padx=14, pady=(10, 6))
        tk.Label(
            header, text=f"{title}  [{chart_type}]", font=(FONT_SANS, 10, "bold"),
            fg=t["text_main"], bg=t["bg_app"]
        ).pack(side="left")
        tk.Label(
            header, text=datetime.now().strftime("%H:%M"), font=(FONT_MONO, 8), fg=t["text_dim"], bg=t["bg_app"]
        ).pack(side="right")

        tk.Frame(card, bg=t["border"], height=1).pack(fill="x", padx=14)

        ctk_img = render_chart(chart_type, data, title, self._theme_mode)
        if ctk_img and HAS_PIL:
            img_lbl = ctk.CTkLabel(card, image=ctk_img, text="")
            img_lbl.image = ctk_img
            img_lbl.pack(padx=14, pady=(10, 12))
        else:
            labels = data.get("labels", [])
            values = data.get("values", [])
            fallback = "\n".join(f"{l}: {v}" for l, v in zip(labels, values))
            tk.Label(
                card, text=fallback or str(data), font=(FONT_MONO, 9),
                fg=t["text_main"], bg=t["bg_app"], justify="left", anchor="w"
            ).pack(fill="x", padx=14, pady=(10, 12))

    def display_map_card(self, title: str, lat: float, lon: float, zoom: int = 13):
        """Harita kartı oluşturur (thread-safe)."""
        self.root.after(0, lambda: self._create_map_card_ui(title, lat, lon, zoom))

    def _create_map_card_ui(self, title: str, lat: float, lon: float, zoom: int):
        t = self._tokens
        self._select_tab("mission")
        self._clear_empty_output_notice()

        card = tk.Frame(
            self.card_container, bg=t["bg_app"], highlightbackground=t["border"], highlightthickness=1
        )
        card.pack(fill="x", pady=(0, 10), side="top")

        header = tk.Frame(card, bg=t["bg_app"])
        header.pack(fill="x", padx=14, pady=(10, 6))
        tk.Label(
            header, text=title, font=(FONT_SANS, 10, "bold"), fg=t["text_main"], bg=t["bg_app"]
        ).pack(side="left")
        tk.Label(
            header, text=datetime.now().strftime("%H:%M"), font=(FONT_MONO, 8), fg=t["text_dim"], bg=t["bg_app"]
        ).pack(side="right")

        tk.Frame(card, bg=t["border"], height=1).pack(fill="x", padx=14)
        tk.Label(
            card, text=f"{lat:.5f}, {lon:.5f}  (zoom {zoom})", font=(FONT_MONO, 8.5),
            fg=t["text_muted"], bg=t["bg_app"], anchor="w"
        ).pack(fill="x", padx=14, pady=(8, 6))

        ctk_img = render_map_card(lat, lon, zoom)
        if ctk_img:
            img_lbl = ctk.CTkLabel(card, image=ctk_img, text="")
            img_lbl.image = ctk_img
            img_lbl.pack(padx=14, pady=(0, 12))
        else:
            tk.Label(
                card, text=self._t("map_error"), font=(FONT_SANS, 9),
                fg=t["err"], bg=t["bg_app"], anchor="w"
            ).pack(fill="x", padx=14, pady=(0, 12))

    # ─────────────────────────────────────────────────────────────────────────
    # BELLEK SEKMESİ
    # ─────────────────────────────────────────────────────────────────────────
    def _build_memory_panel(self, parent):
        t = self._tokens
        self.mem_toolbar = tk.Frame(parent, bg=t["bg_surface"])
        self.mem_toolbar.pack(fill="x", padx=18, pady=(16, 10))

        self.mem_title_lbl = tk.Label(
            self.mem_toolbar, text=self._t("memory_mgmt"),
            font=(FONT_SANS, 14, "bold"), fg=t["text_main"], bg=t["bg_surface"]
        )
        self.mem_title_lbl.pack(side="left")

        self.mem_count_lbl = tk.Label(
            self.mem_toolbar, text=f"0 {self._t('records')}",
            font=(FONT_MONO, 9), fg=t["text_dim"], bg=t["bg_surface"]
        )
        self.mem_count_lbl.pack(side="left", padx=12)

        self.mem_refresh_btn = tk.Button(
            self.mem_toolbar, text=self._t("refresh"), font=(FONT_SANS, 9, "bold"),
            bd=1, relief="solid", padx=12, pady=4, cursor="hand2",
            command=self._refresh_memory_panel
        )
        self.mem_refresh_btn.pack(side="right")

        self.mem_stats_frame = tk.Frame(
            parent, bg=t["bg_app"], highlightbackground=t["border"], highlightthickness=1
        )
        self.mem_stats_frame.pack(fill="x", padx=18, pady=(0, 10))
        self.mem_stats_lbl = tk.Label(
            self.mem_stats_frame, text=self._t("stats_loading"),
            font=(FONT_MONO, 9), fg=t["text_muted"], bg=t["bg_app"],
            anchor="w", justify="left", padx=12, pady=8
        )
        self.mem_stats_lbl.pack(fill="x")

        self.mem_chart_frame = tk.Frame(
            parent, bg=t["bg_surface"], highlightbackground=t["border"], highlightthickness=1
        )
        self.mem_chart_frame.pack(padx=18, pady=(0, 10))
        self.mem_chart_lbl = ctk.CTkLabel(self.mem_chart_frame, text="", image=None)
        self.mem_chart_lbl.pack(padx=6, pady=6)

        self.mem_list_frame = ctk.CTkScrollableFrame(
            parent, fg_color=t["bg_surface"],
            scrollbar_button_color=t["border_strong"],
            scrollbar_button_hover_color=t["accent"],
        )
        self.mem_list_frame.pack(fill="both", expand=True, padx=14, pady=(0, 12))

    def _refresh_memory_panel(self):
        """Bellek listesini ve istatistiklerini arka planda yeniler."""
        if not (self.engine and hasattr(self.engine, "memory") and self.engine.memory):
            self.mem_stats_lbl.configure(text=self._t("engine_not_conn"))
            return
        threading.Thread(target=self._load_memory_data, daemon=True).start()

    def _load_memory_data(self):
        try:
            memories = self.engine.memory.get_display_memories(60)
            stats = self.engine.memory.get_stats()
            self.root.after(0, lambda: self._render_memory_panel(memories, stats))
        except Exception as e:
            err_msg = str(e)
            self.root.after(0, lambda: self.mem_stats_lbl.configure(
                text=f"Error: {err_msg}", fg=self._tokens["err"]
            ))

    def _render_memory_panel(self, memories: list, stats: dict):
        t = self._tokens
        self._last_memories = memories
        self._last_memory_stats = stats

        total = stats.get("total", 0)
        self.mem_count_lbl.configure(text=f"{total} {self._t('records')}")

        by_type = stats.get("by_type", {})
        avg_imp = stats.get("avg_importance", 0.0)
        type_labels = {
            "episodic": self._t("type_episodic"),
            "semantic": self._t("type_semantic"),
            "task": self._t("type_task"),
            "pattern_rule": self._t("type_rule"),
        }
        stats_parts = [f"{type_labels.get(k, k)}: {v}" for k, v in by_type.items()]
        stats_text = "  |  ".join(stats_parts) + f"  |  {self._t('avg_importance')}: {avg_imp:.2f}"
        self.mem_stats_lbl.configure(
            text=stats_text if stats_parts else self._t("no_memory"),
            fg=t["text_muted"],
        )

        if by_type and HAS_PIL:
            chart_data = {
                "labels": [type_labels.get(k, k) for k in by_type],
                "values": list(by_type.values()),
            }
            ctk_img = render_pie_chart(chart_data, self._t("mem_dist"), self._theme_mode)
            if ctk_img:
                self.mem_chart_lbl.configure(image=ctk_img)
                self.mem_chart_lbl.image = ctk_img

        for widget in self.mem_list_frame.winfo_children():
            widget.destroy()

        if not memories:
            tk.Label(
                self.mem_list_frame, text=self._t("no_memory"),
                font=(FONT_SANS, 10), fg=t["text_dim"], bg=t["bg_surface"]
            ).pack(pady=24)
            return

        series = get_chart_colors(self._theme_mode)
        type_colors = {
            "episodic": series[0],
            "semantic": series[1],
            "task": series[2],
            "pattern_rule": series[3],
        }

        for mem in memories:
            row = tk.Frame(
                self.mem_list_frame, bg=t["bg_app"], highlightbackground=t["border"], highlightthickness=1
            )
            row.pack(fill="x", padx=4, pady=3)

            mtype = mem.get("memory_type", "semantic")
            stripe_color = type_colors.get(mtype, t["accent"])
            tk.Frame(row, bg=stripe_color, width=3).pack(side="left", fill="y")

            inner = tk.Frame(row, bg=t["bg_app"])
            inner.pack(side="left", fill="both", expand=True, padx=10, pady=7)

            meta_row = tk.Frame(inner, bg=t["bg_app"])
            meta_row.pack(fill="x")
            tk.Label(
                meta_row, text=type_labels.get(mtype, mtype).upper(),
                font=(FONT_MONO, 7.5, "bold"), fg=stripe_color, bg=t["bg_app"]
            ).pack(side="left")

            imp = mem.get("importance", 0.5)
            tk.Label(
                meta_row, text=f"{imp:.2f}", font=(FONT_MONO, 7.5),
                fg=t["text_muted"], bg=t["bg_app"]
            ).pack(side="left", padx=10)
            tk.Label(
                meta_row, text=mem.get("age_label", ""), font=(FONT_MONO, 7.5),
                fg=t["text_dim"], bg=t["bg_app"]
            ).pack(side="right")

            text = mem.get("text", "")
            display_text = text[:140] + ("..." if len(text) > 140 else "")
            tk.Label(
                inner, text=display_text, font=(FONT_SANS, 9), fg=t["text_main"],
                bg=t["bg_app"], wraplength=580, justify="left", anchor="w"
            ).pack(anchor="w", pady=(3, 0))

    # ─────────────────────────────────────────────────────────────────────────
    # LOGLAR SEKMESİ
    # ─────────────────────────────────────────────────────────────────────────
    def _build_log_panel(self, parent):
        t = self._tokens
        self.log_header = tk.Frame(parent, bg=t["bg_surface"])
        self.log_header.pack(fill="x", padx=18, pady=(16, 10))

        self.log_header_lbl = tk.Label(
            self.log_header, text=self._t("system_logs"),
            font=(FONT_SANS, 14, "bold"), fg=t["text_main"], bg=t["bg_surface"]
        )
        self.log_header_lbl.pack(side="left")

        self.log_clear_btn = tk.Button(
            self.log_header, text=self._t("clear"), font=(FONT_SANS, 9),
            bd=1, relief="solid", padx=12, pady=3, cursor="hand2",
            command=self._clear_logs
        )
        self.log_clear_btn.pack(side="right")

        self.log_body = tk.Frame(parent, bg=t["bg_surface"])
        self.log_body.pack(fill="both", expand=True, padx=18, pady=(0, 14))

        self.log_box = tk.Text(
            self.log_body, font=(FONT_MONO, 10), bg=t["bg_app"], fg=t["text_main"],
            wrap="word", state="disabled", bd=1, relief="solid",
            insertbackground=t["accent"], selectbackground=t["accent_soft"],
            padx=12, pady=10
        )
        self.log_box.pack(side="left", fill="both", expand=True)

        self.log_sb = ctk.CTkScrollbar(
            self.log_body, command=self.log_box.yview,
            fg_color=t["bg_surface"], button_color=t["border_strong"],
            button_hover_color=t["accent"]
        )
        self.log_sb.pack(side="right", fill="y", padx=(6, 0))
        self.log_box.configure(yscrollcommand=self.log_sb.set)
        self._apply_log_tags()

    def _apply_log_tags(self):
        t = self._tokens
        self.log_box.tag_configure("jarvis", foreground=t["log_jarvis"])
        self.log_box.tag_configure("user", foreground=t["log_user"])
        self.log_box.tag_configure("error", foreground=t["err"])
        self.log_box.tag_configure("error_bg", foreground=t["err"], background=t["err_soft"])
        self.log_box.tag_configure("brain_bg", foreground=t["text_main"], background=t["brain_bg"])
        self.log_box.tag_configure("system", foreground=t["log_system"])
        self.log_box.tag_configure("ok", foreground=t["ok"])
        self.log_box.tag_configure("time", foreground=t["log_time"])

    # ─────────────────────────────────────────────────────────────────────────
    # AYARLAR SEKMESİ (Görüş, Sistem ve Açık/Koyu Tema Seçimi)
    # ─────────────────────────────────────────────────────────────────────────
    def _build_settings_panel(self, parent):
        t = self._tokens
        self.settings_container = tk.Frame(parent, bg=t["bg_surface"])
        self.settings_container.pack(fill="both", expand=True, padx=18, pady=16)

        self.settings_title_lbl = tk.Label(
            self.settings_container, text=self._t("settings_tab"),
            font=(FONT_SANS, 14, "bold"), fg=t["text_main"], bg=t["bg_surface"], anchor="w"
        )
        self.settings_title_lbl.pack(fill="x", pady=(0, 12))

        # Bölüm 1: Görüş ve analiz
        self.analysis_frame = tk.Frame(
            self.settings_container, bg=t["bg_app"], highlightbackground=t["border"], highlightthickness=1
        )
        self.analysis_frame.pack(fill="x", pady=(0, 12))

        self.set_vision_header = tk.Label(
            self.analysis_frame, text=self._t("vision_analysis"),
            font=(FONT_SANS, 10, "bold"), fg=t["text_main"], bg=t["bg_app"]
        )
        self.set_vision_header.pack(anchor="w", padx=16, pady=(12, 6))
        self.set_div1 = tk.Frame(self.analysis_frame, bg=t["border"], height=1)
        self.set_div1.pack(fill="x", padx=16)

        self.set_row1 = tk.Frame(self.analysis_frame, bg=t["bg_app"])
        self.set_row1.pack(fill="x", padx=16, pady=(12, 4))
        self.set_scr_interval_lbl = tk.Label(
            self.set_row1, text=self._t("scr_interval"),
            font=(FONT_SANS, 9.5), fg=t["text_main"], bg=t["bg_app"]
        )
        self.set_scr_interval_lbl.pack(side="left")

        self.set_scr_interval_combo = ctk.CTkComboBox(
            self.set_row1,
            values=[
                self._t("interval_off"), self._t("interval_5"),
                self._t("interval_10"), self._t("interval_15"), self._t("interval_30"),
            ],
            width=130, fg_color=t["bg_surface"], border_color=t["border_strong"],
            button_color=t["border"], button_hover_color=t["accent"],
            dropdown_fg_color=t["bg_surface"], text_color=t["text_main"],
            state="readonly", command=self._on_interval_change,
        )
        self.set_scr_interval_combo.pack(side="right")

        curr_val = self._user_settings.get("screen_analysis_interval", 900)
        val_to_str = {
            0: self._t("interval_off"), 300: self._t("interval_5"),
            600: self._t("interval_10"), 900: self._t("interval_15"), 1800: self._t("interval_30"),
        }
        self.set_scr_interval_combo.set(val_to_str.get(curr_val, self._t("interval_15")))

        self.set_token_warning_lbl = tk.Label(
            self.analysis_frame, text=self._t("token_warning"),
            font=(FONT_SANS, 8.5), fg=t["secondary"], bg=t["bg_app"]
        )
        if curr_val == 300:
            self.set_token_warning_lbl.pack(anchor="e", padx=16, pady=(2, 4))

        self.set_cmd_hint_lbl = tk.Label(
            self.analysis_frame, text=self._t("cmd_hint"),
            font=(FONT_MONO, 8), fg=t["text_dim"], bg=t["bg_app"]
        )
        self.set_cmd_hint_lbl.pack(anchor="w", padx=16, pady=(2, 14))

        # Bölüm 2: Sistem ve tercihler
        self.sys_frame = tk.Frame(
            self.settings_container, bg=t["bg_app"], highlightbackground=t["border"], highlightthickness=1
        )
        self.sys_frame.pack(fill="x")

        self.set_sys_header = tk.Label(
            self.sys_frame, text=self._t("sys_prefs"),
            font=(FONT_SANS, 10, "bold"), fg=t["text_main"], bg=t["bg_app"]
        )
        self.set_sys_header.pack(anchor="w", padx=16, pady=(12, 6))
        self.set_div2 = tk.Frame(self.sys_frame, bg=t["border"], height=1)
        self.set_div2.pack(fill="x", padx=16)

        self.set_row2 = tk.Frame(self.sys_frame, bg=t["bg_app"])
        self.set_row2.pack(fill="x", padx=16, pady=(12, 8))
        self.set_auto_start_switch = ctk.CTkSwitch(
            self.set_row2, text=self._t("auto_start_pc"), text_color=t["text_main"],
            font=(FONT_SANS, 9.5), fg_color=t["border_strong"], progress_color=t["accent"],
            command=self._on_auto_start_change,
        )
        self.set_auto_start_switch.pack(side="left")
        if self._user_settings.get("auto_start", False):
            self.set_auto_start_switch.select()

        # Tema seçimi (Açık / Koyu)
        self.set_row_theme = tk.Frame(self.sys_frame, bg=t["bg_app"])
        self.set_row_theme.pack(fill="x", padx=16, pady=(8, 8))
        self.set_theme_lbl = tk.Label(
            self.set_row_theme, text=self._t("theme_label"),
            font=(FONT_SANS, 9.5), fg=t["text_main"], bg=t["bg_app"]
        )
        self.set_theme_lbl.pack(side="left")

        self.set_theme_combo = ctk.CTkComboBox(
            self.set_row_theme,
            values=[self._t("theme_dark"), self._t("theme_light")],
            width=130, fg_color=t["bg_surface"], border_color=t["border_strong"],
            button_color=t["border"], button_hover_color=t["accent"],
            dropdown_fg_color=t["bg_surface"], text_color=t["text_main"],
            state="readonly", command=self._on_theme_combo_change,
        )
        self.set_theme_combo.pack(side="right")
        self.set_theme_combo.set(
            self._t("theme_light") if self._theme_mode == "light" else self._t("theme_dark")
        )

        # Dil seçimi
        self.set_row3 = tk.Frame(self.sys_frame, bg=t["bg_app"])
        self.set_row3.pack(fill="x", padx=16, pady=(8, 16))
        self.set_lang_lbl = tk.Label(
            self.set_row3, text=self._t("language_select"),
            font=(FONT_SANS, 9.5), fg=t["text_main"], bg=t["bg_app"]
        )
        self.set_lang_lbl.pack(side="left")

        self.set_lang_combo = ctk.CTkComboBox(
            self.set_row3, values=["Türkçe", "English"],
            width=130, fg_color=t["bg_surface"], border_color=t["border_strong"],
            button_color=t["border"], button_hover_color=t["accent"],
            dropdown_fg_color=t["bg_surface"], text_color=t["text_main"],
            state="readonly", command=self._on_lang_combo_change,
        )
        self.set_lang_combo.pack(side="right")
        self.set_lang_combo.set("Türkçe" if self._lang == "tr" else "English")

    def _on_interval_change(self, choice):
        str_to_val = {
            self._t("interval_off"): 0,
            self._t("interval_5"): 300,
            self._t("interval_10"): 600,
            self._t("interval_15"): 900,
            self._t("interval_30"): 1800,
        }
        val = str_to_val.get(choice, 900)
        self._user_settings.set("screen_analysis_interval", val)
        if hasattr(self, "vision_interval_badge"):
            self.vision_interval_badge.configure(text=self._format_interval_short())

        if val == 300:
            self.set_token_warning_lbl.pack(anchor="e", padx=16, pady=(2, 4), before=self.set_cmd_hint_lbl)
        else:
            self.set_token_warning_lbl.pack_forget()

        if hasattr(self, "engine") and self.engine and hasattr(self.engine, "watcher"):
            self.engine.watcher.MIN_INTERVAL_SECONDS = val
            self.engine.watcher.MAX_INTERVAL_SECONDS = val * 2 if val > 0 else 0
            self.engine.watcher._current_interval = val

    def _on_auto_start_change(self):
        enabled = self.set_auto_start_switch.get() == 1
        self._user_settings.update_auto_start(enabled)

    # ─────────────────────────────────────────────────────────────────────────
    # ALT KOMUT ÇUBUĞU
    # ─────────────────────────────────────────────────────────────────────────
    def _build_bottom_bar(self, parent):
        t = self._tokens
        self.bottom_inner = tk.Frame(parent, bg=t["bg_surface"])
        self.bottom_inner.pack(fill="both", expand=True, padx=16, pady=9)

        self.prompt_lbl = tk.Label(
            self.bottom_inner, text=">", font=(FONT_MONO, 11, "bold"),
            fg=t["accent"], bg=t["bg_surface"]
        )
        self.prompt_lbl.pack(side="left", padx=(0, 8))

        self.voice_lbl = tk.Label(
            self.bottom_inner, text=self._t("voice_mode_label"),
            font=(FONT_SANS, 9.5), fg=t["text_muted"], bg=t["bg_surface"], anchor="w"
        )
        self.voice_lbl.pack(side="left", fill="x", expand=True)

        self.text_entry = ctk.CTkTextbox(
            self.bottom_inner, font=(FONT_MONO, 10.5),
            fg_color=t["bg_app"], border_color=t["border_strong"],
            text_color=t["text_main"], height=34, wrap="word", border_width=1,
            corner_radius=2,
        )
        self.text_entry.bind("<Return>", self._send_text)
        self.text_entry.bind("<Shift-Return>", self._insert_newline)
        self.text_entry.bind("<FocusIn>", self._on_entry_focus_in)
        self.text_entry.bind("<FocusOut>", self._on_entry_focus_out)
        self._on_entry_focus_out(None)

        self.send_btn = ctk.CTkButton(
            self.bottom_inner, text=self._t("send_btn"),
            font=(FONT_SANS, 10, "bold"),
            fg_color=t["accent"], hover_color=t["accent_hover"],
            text_color=t["accent_fg"], height=34, width=96, corner_radius=2,
            command=self._send_text,
        )

    # ─────────────────────────────────────────────────────────────────────────
    # TEMA VE DİL UYGULAMA
    # ─────────────────────────────────────────────────────────────────────────
    def _apply_theme(self):
        """Tüm aktif widget'lara seçili Prusya & Çelik renk tokenlarını uygular."""
        t = self._tokens
        self.root.configure(fg_color=t["bg_app"])

        # Üst çubuk
        self.topbar.configure(bg=t["bg_surface"])
        self.brand_frame.configure(bg=t["bg_surface"])
        self.brand_dot.configure(bg=t["bg_surface"])
        self.brand_dot.itemconfig(
            self._brand_dot_id, fill=t["ok"] if self._engine_online else t["secondary"]
        )
        self.brand_lbl.configure(bg=t["bg_surface"], fg=t["text_main"])
        self.nav_frame.configure(bg=t["bg_surface"])
        self.nav_inner.configure(bg=t["bg_surface"])
        self.top_right.configure(bg=t["bg_surface"])
        self.version_lbl.configure(bg=t["bg_surface"], fg=t["ok"] if self._engine_online else t["text_muted"])

        self.theme_btn.configure(
            text=self._t("theme_btn_to_light") if self._theme_mode == "dark" else self._t("theme_btn_to_dark"),
            bg=t["bg_subtle"], fg=t["text_main"],
            activebackground=t["bg_hover"], activeforeground=t["text_main"],
            highlightbackground=t["border_strong"],
        )
        self.lang_btn.configure(
            bg=t["bg_subtle"], fg=t["text_main"],
            activebackground=t["bg_hover"], activeforeground=t["text_main"],
            highlightbackground=t["border_strong"],
        )
        self.top_divider.configure(bg=t["border"])
        self.mid_divider.configure(bg=t["border"])
        self.bot_divider.configure(bg=t["border"])
        self.workspace.configure(bg=t["bg_app"])
        self.primary_pane.configure(bg=t["bg_surface"])
        self.sidebar.configure(bg=t["bg_app"])

        for frame in self._tab_frames.values():
            frame.configure(bg=t["bg_surface"])
        self._update_nav_styles()

        # Sağ sistem sütunu
        for w in (
            self.side_pad, self.sec_state, self.status_row, self.sec_mode,
            self.sec_metrics, self.cpu_head, self.ram_head, self.sec_vision, self.vision_head,
        ):
            w.configure(bg=t["bg_app"])
        for d in (self.side_div1, self.side_div2, self.side_div3):
            d.configure(bg=t["border"])
        self.status_dot.configure(bg=t["bg_app"])
        self.side_state_title.configure(bg=t["bg_app"], fg=t["text_dim"])
        self.status_lbl.configure(bg=t["bg_app"], fg=t["text_main"])
        self.mode_hint_lbl.configure(bg=t["bg_app"], fg=t["text_muted"])
        self.side_mode_title.configure(bg=t["bg_app"], fg=t["text_dim"])
        self.mode_frame.configure(bg=t["bg_surface"], highlightbackground=t["border_strong"])
        self._update_mode_buttons()
        self.side_metrics_title.configure(bg=t["bg_app"], fg=t["text_dim"])
        self.cpu_title_lbl.configure(bg=t["bg_app"], fg=t["text_muted"])
        self.cpu_lbl.configure(bg=t["bg_app"], fg=t["text_main"])
        self.cpu_bar.configure(fg_color=t["bg_subtle"], progress_color=t["accent"])
        self.ram_title_lbl.configure(bg=t["bg_app"], fg=t["text_muted"])
        self.ram_lbl.configure(bg=t["bg_app"], fg=t["text_main"])
        self.ram_bar.configure(fg_color=t["bg_subtle"], progress_color=t["secondary"])
        self.screen_lbl.configure(bg=t["bg_app"], fg=t["text_dim"])
        self.vision_interval_badge.configure(bg=t["bg_app"], fg=t["text_muted"])
        self.vision_box.configure(bg=t["bg_surface"], highlightbackground=t["border"])
        self.vision_lbl.configure(bg=t["bg_surface"], fg=t["text_muted"])
        self.copyright_lbl.configure(bg=t["bg_app"], fg=t["text_dim"])

        # Görev Merkezi
        self.mission_scroll.configure(
            fg_color=t["bg_surface"],
            scrollbar_button_color=t["border_strong"],
            scrollbar_button_hover_color=t["accent"],
        )
        self.mission_head.configure(bg=t["bg_surface"])
        self.mission_title_lbl.configure(bg=t["bg_surface"], fg=t["text_main"])
        self.mission_state_badge.configure(bg=t["accent_soft"], fg=t["accent"])
        self.mission_div1.configure(bg=t["border"])
        self.io_grid.configure(bg=t["bg_surface"])
        self.cmd_box.configure(bg=t["bg_app"], highlightbackground=t["border"])
        self.last_cmd_lbl.configure(bg=t["bg_app"], fg=t["text_dim"])
        self.last_cmd.configure(bg=t["bg_app"], fg=t["text_muted"])
        self.resp_box.configure(bg=t["bg_app"], highlightbackground=t["border"])
        self.last_resp_lbl.configure(bg=t["bg_app"], fg=t["text_dim"])
        self.last_resp.configure(bg=t["bg_app"], fg=t["text_muted"])
        self.tasks_head.configure(bg=t["bg_surface"])
        self.task_stream_title_lbl.configure(bg=t["bg_surface"], fg=t["text_main"])
        self.task_count_lbl.configure(bg=t["bg_surface"], fg=t["text_dim"])
        self.tasks_top_div.configure(bg=t["border_strong"])
        self.tasks_list_frame.configure(bg=t["bg_surface"])
        self._render_task_rows()
        self.out_head.configure(bg=t["bg_surface"])
        self.out_title_lbl.configure(bg=t["bg_surface"], fg=t["text_main"])
        self.out_hint_lbl.configure(bg=t["bg_surface"], fg=t["text_dim"])
        self.out_top_div.configure(bg=t["border_strong"])
        self.card_container.configure(bg=t["bg_surface"])
        if hasattr(self, "empty_outputs_frame") and self.empty_outputs_frame.winfo_exists():
            self.empty_outputs_frame.configure(bg=t["bg_app"], highlightbackground=t["border"])
            self.empty_outputs_title.configure(bg=t["bg_app"], fg=t["text_main"])
            self.empty_outputs_desc.configure(bg=t["bg_app"], fg=t["text_muted"])

        # Bellek
        self.mem_toolbar.configure(bg=t["bg_surface"])
        self.mem_title_lbl.configure(bg=t["bg_surface"], fg=t["text_main"])
        self.mem_count_lbl.configure(bg=t["bg_surface"], fg=t["text_dim"])
        self.mem_refresh_btn.configure(
            bg=t["bg_subtle"], fg=t["text_main"],
            activebackground=t["bg_hover"], activeforeground=t["text_main"],
        )
        self.mem_stats_frame.configure(bg=t["bg_app"], highlightbackground=t["border"])
        self.mem_stats_lbl.configure(bg=t["bg_app"], fg=t["text_muted"])
        self.mem_chart_frame.configure(bg=t["bg_surface"], highlightbackground=t["border"])
        self.mem_list_frame.configure(
            fg_color=t["bg_surface"],
            scrollbar_button_color=t["border_strong"],
            scrollbar_button_hover_color=t["accent"],
        )
        if self._last_memory_stats is not None:
            self._render_memory_panel(self._last_memories, self._last_memory_stats)

        # Loglar
        self.log_header.configure(bg=t["bg_surface"])
        self.log_header_lbl.configure(bg=t["bg_surface"], fg=t["text_main"])
        self.log_clear_btn.configure(
            bg=t["bg_subtle"], fg=t["text_main"],
            activebackground=t["bg_hover"], activeforeground=t["text_main"],
        )
        self.log_body.configure(bg=t["bg_surface"])
        self.log_box.configure(
            bg=t["bg_app"], fg=t["text_main"],
            insertbackground=t["accent"], selectbackground=t["accent_soft"],
        )
        self.log_sb.configure(
            fg_color=t["bg_surface"], button_color=t["border_strong"],
            button_hover_color=t["accent"],
        )
        self._apply_log_tags()

        # Ayarlar
        self.settings_container.configure(bg=t["bg_surface"])
        self.settings_title_lbl.configure(bg=t["bg_surface"], fg=t["text_main"])
        for f in (self.analysis_frame, self.sys_frame):
            f.configure(bg=t["bg_app"], highlightbackground=t["border"])
        for d in (self.set_div1, self.set_div2):
            d.configure(bg=t["border"])
        for r in (self.set_row1, self.set_row2, self.set_row_theme, self.set_row3):
            r.configure(bg=t["bg_app"])
        for lbl in (
            self.set_vision_header, self.set_scr_interval_lbl,
            self.set_sys_header, self.set_theme_lbl, self.set_lang_lbl,
        ):
            lbl.configure(bg=t["bg_app"], fg=t["text_main"])
        self.set_token_warning_lbl.configure(bg=t["bg_app"], fg=t["secondary"])
        self.set_cmd_hint_lbl.configure(bg=t["bg_app"], fg=t["text_dim"])
        self.set_auto_start_switch.configure(
            text_color=t["text_main"], fg_color=t["border_strong"], progress_color=t["accent"]
        )
        for combo in (self.set_scr_interval_combo, self.set_theme_combo, self.set_lang_combo):
            combo.configure(
                fg_color=t["bg_surface"], border_color=t["border_strong"],
                button_color=t["border"], button_hover_color=t["accent"],
                dropdown_fg_color=t["bg_surface"], text_color=t["text_main"],
            )

        # Alt çubuk
        self.bottombar.configure(bg=t["bg_surface"])
        self.bottom_inner.configure(bg=t["bg_surface"])
        self.prompt_lbl.configure(bg=t["bg_surface"], fg=t["accent"])
        self.voice_lbl.configure(bg=t["bg_surface"], fg=t["text_muted"])
        self.text_entry.configure(
            fg_color=t["bg_app"], border_color=t["border_strong"],
            text_color=t["text_dim"] if self._is_placeholder_active() else t["text_main"],
        )
        self.send_btn.configure(
            fg_color=t["accent"], hover_color=t["accent_hover"], text_color=t["accent_fg"]
        )
        self._update_status(self._status)

    def _update_mode_buttons(self):
        t = self._tokens
        if self.text_mode:
            self.btn_mode_text.configure(
                bg=t["accent"], fg=t["accent_fg"],
                activebackground=t["accent"], activeforeground=t["accent_fg"],
                font=(FONT_SANS, 9, "bold"),
            )
            self.btn_mode_voice.configure(
                bg=t["bg_surface"], fg=t["text_muted"],
                activebackground=t["bg_hover"], activeforeground=t["text_main"],
                font=(FONT_SANS, 9),
            )
        else:
            self.btn_mode_voice.configure(
                bg=t["accent"], fg=t["accent_fg"],
                activebackground=t["accent"], activeforeground=t["accent_fg"],
                font=(FONT_SANS, 9, "bold"),
            )
            self.btn_mode_text.configure(
                bg=t["bg_surface"], fg=t["text_muted"],
                activebackground=t["bg_hover"], activeforeground=t["text_main"],
                font=(FONT_SANS, 9),
            )

    def _apply_language(self):
        """Tüm arayüz metinlerini aktif dile günceller."""
        self.root.title(self._t("title"))
        self.version_lbl.configure(
            text=self._t("status_online") if self._engine_online else self._t("status_offline")
        )
        self.theme_btn.configure(
            text=self._t("theme_btn_to_light") if self._theme_mode == "dark" else self._t("theme_btn_to_dark")
        )
        self.lang_btn.configure(text=self._t("lang_btn"))

        key_map = {
            "mission": "mission_tab",
            "memory": "memory_tab",
            "logs": "logs_tab",
            "settings": "settings_tab",
        }
        for tid, (_, btn, _) in self._nav_buttons.items():
            btn.configure(text=self._t(key_map[tid]))

        self.side_state_title.configure(text=self._t("system_state"))
        self.side_mode_title.configure(text=self._t("entry_mode"))
        self.btn_mode_voice.configure(text=self._t("voice"))
        self.btn_mode_text.configure(text=self._t("written"))
        self.mode_hint_lbl.configure(
            text=self._t("mode_text_hint") if self.text_mode else self._t("mode_voice_hint")
        )
        self.side_metrics_title.configure(text=self._t("system_metrics"))
        self.cpu_title_lbl.configure(text=self._t("cpu_label"))
        self.ram_title_lbl.configure(text=self._t("ram_label"))
        self.screen_lbl.configure(text=self._t("screen_analysis"))
        self.vision_interval_badge.configure(text=self._format_interval_short())
        if self.vision_lbl.cget("text") in (LANG["en"]["no_analysis"], LANG["tr"]["no_analysis"]):
            self.vision_lbl.configure(text=self._t("no_analysis"))
        self.copyright_lbl.configure(text=self._t("copyright"))

        self.mission_title_lbl.configure(text=self._t("mission_tab"))
        self.last_cmd_lbl.configure(text=self._t("last_command"))
        if self.last_cmd.cget("text") in (LANG["en"]["no_command"], LANG["tr"]["no_command"]):
            self.last_cmd.configure(text=self._t("no_command"))
        self.last_resp_lbl.configure(text=self._t("last_response"))
        if self.last_resp.cget("text") in (LANG["en"]["no_response"], LANG["tr"]["no_response"]):
            self.last_resp.configure(text=self._t("no_response"))
        self.task_stream_title_lbl.configure(text=self._t("task_stream"))
        self._render_task_rows()
        self.out_title_lbl.configure(text=self._t("dynamic_outputs"))
        self.out_hint_lbl.configure(text=self._t("dynamic_outputs_hint"))
        if hasattr(self, "empty_outputs_frame") and self.empty_outputs_frame.winfo_exists():
            self.empty_outputs_title.configure(text=self._t("empty_outputs_title"))
            self.empty_outputs_desc.configure(text=self._t("empty_outputs_desc"))

        self.mem_title_lbl.configure(text=self._t("memory_mgmt"))
        self.mem_refresh_btn.configure(text=self._t("refresh"))
        if self._last_memory_stats is not None:
            self._render_memory_panel(self._last_memories, self._last_memory_stats)
        else:
            self.mem_count_lbl.configure(text=f"0 {self._t('records')}")
            self.mem_stats_lbl.configure(text=self._t("stats_loading"))

        self.log_header_lbl.configure(text=self._t("system_logs"))
        self.log_clear_btn.configure(text=self._t("clear"))

        self.settings_title_lbl.configure(text=self._t("settings_tab"))
        self.set_vision_header.configure(text=self._t("vision_analysis"))
        self.set_scr_interval_lbl.configure(text=self._t("scr_interval"))
        self.set_sys_header.configure(text=self._t("sys_prefs"))
        cv = self.set_scr_interval_combo.get()
        cmap = {
            "Off": 0, "Kapalı": 0, "5 min": 300, "5 dk": 300,
            "10 min": 600, "10 dk": 600, "15 min": 900, "15 dk": 900,
            "30 min": 1800, "30 dk": 1800,
        }
        cval = cmap.get(cv, 900)
        vals = [
            self._t("interval_off"), self._t("interval_5"),
            self._t("interval_10"), self._t("interval_15"), self._t("interval_30"),
        ]
        self.set_scr_interval_combo.configure(values=vals)
        vmap = {0: vals[0], 300: vals[1], 600: vals[2], 900: vals[3], 1800: vals[4]}
        self.set_scr_interval_combo.set(vmap.get(cval, vals[3]))
        self.set_token_warning_lbl.configure(text=self._t("token_warning"))
        self.set_cmd_hint_lbl.configure(text=self._t("cmd_hint"))
        self.set_auto_start_switch.configure(text=self._t("auto_start_pc"))
        self.set_theme_lbl.configure(text=self._t("theme_label"))
        self.set_theme_combo.configure(values=[self._t("theme_dark"), self._t("theme_light")])
        self.set_theme_combo.set(
            self._t("theme_light") if self._theme_mode == "light" else self._t("theme_dark")
        )
        self.set_lang_lbl.configure(text=self._t("language_select"))
        self.set_lang_combo.set("Türkçe" if self._lang == "tr" else "English")

        self.voice_lbl.configure(text=self._t("voice_mode_label"))
        if self._is_placeholder_active():
            self.text_entry.delete("1.0", "end")
            self.text_entry.insert("1.0", self._t("text_placeholder"))
            self.text_entry.configure(text_color=self._tokens["text_dim"])
        self.send_btn.configure(text=self._t("send_btn"))
        self._update_status(self._status)

    # ─────────────────────────────────────────────────────────────────────────
    # GİRİŞ MODU & METİN GİRİŞİ
    # ─────────────────────────────────────────────────────────────────────────
    def _set_entry_mode(self, is_text: bool):
        self.text_mode = is_text
        if self.engine:
            self.engine.text_mode = is_text
        self._update_mode_buttons()

        if is_text:
            self.voice_lbl.pack_forget()
            self.text_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
            self.send_btn.pack(side="right")
            self.mode_hint_lbl.configure(text=self._t("mode_text_hint"))
            self._update_status("text_mode")
            self._append_log(self._t("text_mode_active"), "system")
        else:
            self.text_entry.pack_forget()
            self.send_btn.pack_forget()
            self.voice_lbl.pack(side="left", fill="x", expand=True)
            self.mode_hint_lbl.configure(text=self._t("mode_voice_hint"))
            self._update_status("voice_mode")
            self._append_log(self._t("voice_mode_active"), "system")
            if self.engine:
                self.engine.reset_audio()

    def _is_placeholder_active(self) -> bool:
        try:
            text = self.text_entry.get("1.0", "end-1c")
            return text in (LANG["en"]["text_placeholder"], LANG["tr"]["text_placeholder"])
        except Exception:
            return False

    def _insert_newline(self, event=None):
        return None

    def _on_entry_focus_in(self, event=None):
        if self._is_placeholder_active():
            self.text_entry.delete("1.0", "end")
            self.text_entry.configure(text_color=self._tokens["text_main"])

    def _on_entry_focus_out(self, event=None):
        text = self.text_entry.get("1.0", "end-1c").strip()
        if not text:
            self.text_entry.delete("1.0", "end")
            self.text_entry.insert("1.0", self._t("text_placeholder"))
            self.text_entry.configure(text_color=self._tokens["text_dim"])

    def _send_text(self, event=None):
        text = self.text_entry.get("1.0", "end-1c").strip()
        if not text or text in (LANG["en"]["text_placeholder"], LANG["tr"]["text_placeholder"]):
            return "break"

        self.text_entry.delete("1.0", "end")
        cmd_lower = text.lower()
        if cmd_lower in ("/analiz kapat", "/analysis off"):
            self.set_scr_interval_combo.set(self._t("interval_off"))
            self._on_interval_change(self._t("interval_off"))
            self._append_log("[SETTINGS] Screen analysis disabled.", "system")
            self.root.after(10, lambda: self._on_entry_focus_out(None))
            return "break"
        elif cmd_lower.startswith("/analiz ") or cmd_lower.startswith("/analysis "):
            parts = cmd_lower.split(" ")
            if len(parts) == 2 and parts[1].isdigit():
                mins = int(parts[1])
                valid_mins = [5, 10, 15, 30]
                if mins in valid_mins:
                    choice_str = self._t(f"interval_{mins}")
                    self.set_scr_interval_combo.set(choice_str)
                    self._on_interval_change(choice_str)
                    self._append_log(f"[SETTINGS] Screen analysis interval set to {mins} min.", "system")
                else:
                    self._append_log(f"[SETTINGS] Invalid interval. Valid options: {valid_mins}", "error")
                self.root.after(10, lambda: self._on_entry_focus_out(None))
                return "break"

        self._append_log(f"{self._t('you_written')} {text}", "user")
        short_cmd = text[:80] + ("..." if len(text) > 80 else "")
        self.root.after(0, lambda: self.last_cmd.configure(text=short_cmd, fg=self._tokens["text_main"]))
        self.add_task_to_feed(short_cmd, "ok")
        self.input_queue.put(text)
        self.root.after(10, lambda: self._on_entry_focus_out(None))
        return "break"

    # ─────────────────────────────────────────────────────────────────────────
    # TOAST BİLDİRİMİ
    # ─────────────────────────────────────────────────────────────────────────
    def _poll_toast(self):
        if not self._toast_queue.empty() and not self._toast_visible:
            try:
                msg = self._toast_queue.get_nowait()
                self._show_toast(msg)
            except queue.Empty:
                pass
        if self._running:
            self.root.after(200, self._poll_toast)

    def show_memory_toast(self, text: str, memory_type: str, importance: float):
        short = text[:52] + ("..." if len(text) > 52 else "")
        msg = f"{self._t('toast_learned')} ({memory_type}): {short}"
        self._toast_queue.put(msg)

    def _show_toast(self, message: str):
        t = self._tokens
        self._toast_visible = True
        toast = tk.Toplevel(self.root)
        toast.overrideredirect(True)
        toast.attributes("-topmost", True)
        toast.configure(bg=t["bg_surface"])

        frm = tk.Frame(
            toast, bg=t["bg_surface"], highlightbackground=t["border_strong"], highlightthickness=1
        )
        frm.pack(fill="both", expand=True)
        tk.Frame(frm, bg=t["ok"], width=3).pack(side="left", fill="y")
        tk.Label(
            frm, text=message, font=(FONT_SANS, 9.5), fg=t["text_main"], bg=t["bg_surface"],
            padx=14, pady=10
        ).pack(side="left")

        toast.update_idletasks()
        tw, th = toast.winfo_width(), toast.winfo_height()
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        toast.geometry(f"+{sw - tw - 28}+{sh - th - 58}")

        def close_toast():
            if toast.winfo_exists():
                toast.destroy()
            self._toast_visible = False

        self.root.after(3000, close_toast)

    def update_vision_status(self, summary: str, screenshot_path: str = None):
        short = summary[:100] + ("..." if len(summary) > 100 else "")
        self._last_vision_summary = summary
        self.root.after(0, lambda: self.vision_lbl.configure(text=short, fg=self._tokens["text_main"]))

    # ─────────────────────────────────────────────────────────────────────────
    # LOG AKIŞI
    # ─────────────────────────────────────────────────────────────────────────
    def _redirect_stdout(self):
        sys.stdout = GUIStream(self._append_log_auto)

        class StderrStream(io.IOBase):
            _NOISE_KEYWORDS = frozenset([
                "Loading weights", "BertModel LOAD REPORT", "embeddings.position_ids",
                "UNEXPECTED", "HF_TOKEN", "unauthenticated requests", "huggingface.co",
                "Key                     | Status", "------------------------+",
                "Notes:", "can be ignored when loading",
                "pygame", "comtypes", "urllib3", "asyncio", "charset_normalizer",
                "numba", "tqdm", "pkg_resources", "DeprecationWarning",
                "FutureWarning", "UserWarning", "ResourceWarning",
                "RuntimeWarning", "PendingDeprecationWarning",
                "InsecureRequestWarning", "NotOpenSSLWarning",
            ])
            _ERROR_MARKERS = frozenset([
                "Traceback (most recent call last)", "Error:", "Exception:",
                "CRITICAL", "FATAL", "raise ", "AssertionError",
            ])

            def __init__(self, callback):
                self.callback = callback
                self._buf = ""

            def _classify_and_emit(self, line_stripped):
                if not line_stripped:
                    return
                if any(kw in line_stripped for kw in self._NOISE_KEYWORDS):
                    return
                if any(em in line_stripped for em in self._ERROR_MARKERS):
                    self.callback(f"[CRITICAL ERROR] {line_stripped}")
                    return
                if "WARNING" in line_stripped or "Warning" in line_stripped:
                    self.callback(f"[WARNING] {line_stripped}")
                    return
                self.callback(f"[SYSTEM LOG] {line_stripped}")

            def write(self, text):
                self._buf += text
                if "\n" in self._buf:
                    lines = self._buf.split("\n")
                    for line in lines[:-1]:
                        self._classify_and_emit(line.strip())
                    self._buf = lines[-1]
                return len(text)

            def flush(self):
                if self._buf.strip():
                    self._classify_and_emit(self._buf.strip())
                    self._buf = ""

        sys.stderr = StderrStream(self._append_log_auto)

    def _append_log_auto(self, text):
        t = text.strip()
        if not t:
            return
        tl = t.lower()

        if any(k in tl for k in ("sen (sesli):", "you (written):", "you (voice):", "sen (yazili):", "sen (yazılı):")):
            tag = "user"
            content = t.split(":", 1)[-1].strip()
            short = content[:80] + ("..." if len(content) > 80 else "")
            self.root.after(0, lambda c=short: self.last_cmd.configure(text=c, fg=self._tokens["text_main"]))
        elif "[j.a.r.v.i.s.]:" in tl and "error" not in tl and "unsuccessful" not in tl:
            tag = "jarvis"
            if "]: " in t:
                resp = t.split("]: ", 1)[-1]
                short = resp[:100] + ("..." if len(resp) > 100 else "")
                self.root.after(0, lambda r=short: self.last_resp.configure(text=r, fg=self._tokens["text_main"]))
        elif "successful" in tl:
            tag = "ok"
        elif "unsuccessful" in tl or "error" in tl or "critical" in tl:
            tag = "error_bg" if "[critical error]" in tl else "error"
        elif "[brain log]" in tl or "[beyin logu]" in tl or "[beyi̇n logu]" in tl:
            tag = "brain_bg"
        elif "listening" in tl:
            tag = "system"
            self.root.after(0, lambda: self._update_status("listening"))
        else:
            tag = "system"

        self.root.after(0, lambda: self._append_log(t, tag))

    def _append_log(self, text, tag="system"):
        ts = datetime.now().strftime("%H:%M:%S")
        try:
            self.log_box.configure(state="normal")
            self.log_box.insert("end", f"[{ts}] ", "time")
            self.log_box.insert("end", f"{text}\n", tag)
            self.log_box.see("end")
            self.log_box.configure(state="disabled")
        except Exception as e:
            logger.debug(f"GUI Error (log_box insert): {e}")

    def _clear_logs(self):
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.configure(state="disabled")

    # ─────────────────────────────────────────────────────────────────────────
    # MOTOR BAŞLATMA VE SES BAĞLANTISI
    # ─────────────────────────────────────────────────────────────────────────
    def _attach_voice(self, engine) -> None:
        """TTS ve STT modüllerini motora bağlar; hata olursa açıkça raporlar."""
        try:
            from audio.tts import TextToSpeech
            tts = TextToSpeech()
            engine.set_tts(tts.speak)
        except Exception as e:
            logger.warning(f"TTS unavailable: {e}", exc_info=True)
            self._append_log(
                f"[VOICE] TTS could not start — replies stay text-only: {e}",
                "error",
            )

        try:
            from audio.stt import SpeechToText
            stt = SpeechToText()
            engine.set_stt(stt.listen)
            engine.set_stt_instance(stt)
        except Exception as e:
            logger.warning(f"STT unavailable: {e}", exc_info=True)
            self._append_log(
                f"[VOICE] STT could not start — microphone disabled, use text mode: {e}",
                "error",
            )

    def _start_jarvis(self):
        icon_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "assets", "jarvis_icon.ico"
        )
        if os.path.exists(icon_path):
            try:
                self.root.iconbitmap(icon_path)
            except Exception as e:
                logger.debug(f"GUI Error (icon loading): {e}")

        threading.Thread(target=self._check_autostart, daemon=True).start()

        def launch():
            async def _async_launch():
                try:
                    self._engine_loop = asyncio.get_running_loop()
                    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                    if project_root not in sys.path:
                        sys.path.insert(0, project_root)

                    try:
                        from core.engine import ExecutionEngine
                        from core.config import EngineConfig
                    except ModuleNotFoundError as mne:
                        self._append_log(
                            f"[SELF-HEALING] Eksik modül tespit edildi: {mne.name}. Otomatik onarılıyor...",
                            "system",
                        )
                        try:
                            from core.dependency_guard import ensure_dependencies
                            ensure_dependencies(project_root, auto_install=True)
                        except Exception as guard_err:
                            logger.error(f"Dependency guard error: {guard_err}")
                        from core.engine import ExecutionEngine
                        from core.config import EngineConfig

                    config = EngineConfig()
                    self.engine = ExecutionEngine(config)
                    self.engine.text_mode = self.text_mode
                    self.engine.text_input_queue = self.input_queue
                    self.engine.set_gui_callback(self._update_status)

                    self._attach_voice(self.engine)

                    self.engine.io_bridge.set_card_callback(self.display_card)
                    self.engine.io_bridge.set_chart_card_callback(self.display_chart_card)
                    self.engine.io_bridge.set_vision_status_callback(self.update_vision_status)
                    self.engine.io_bridge.set_memory_notify_callback(self.show_memory_toast)
                    self.engine.io_bridge.set_memory_refresh_callback(self._refresh_memory_panel)
                    self.engine.io_bridge.set_map_card_callback(self.display_map_card)

                    if hasattr(self.engine, "memory") and self.engine.memory:
                        self.engine.memory.set_on_save_callback(
                            self.engine.io_bridge.notify_memory_saved
                        )

                    await self.engine.initialize()

                    if hasattr(self.engine, "memory") and self.engine.memory:
                        self.engine.memory.set_on_save_callback(
                            self.engine.io_bridge.notify_memory_saved
                        )

                    self._engine_online = True
                    self.root.after(0, self._mark_online)
                    self._append_log(self._t("engine_started"), "ok")
                    self._update_status("listening")
                    self.root.after(2000, self._refresh_memory_panel)

                    await self.engine.start()
                except Exception as e:
                    self._append_log(f"[CRITICAL ERROR] Engine error: {e}", "error")

            try:
                asyncio.run(_async_launch())
            finally:
                self._engine_stopped.set()

        threading.Thread(target=launch, daemon=True).start()

    def _mark_online(self):
        t = self._tokens
        self.brand_dot.itemconfig(self._brand_dot_id, fill=t["ok"])
        self.version_lbl.configure(text=self._t("status_online"), fg=t["ok"])

    # ─────────────────────────────────────────────────────────────────────────
    # OTOMATİK BAŞLATMA DİYALOĞU
    # ─────────────────────────────────────────────────────────────────────────
    def _check_autostart(self):
        config_file = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            ".jarvis_autostart"
        )
        if os.path.exists(config_file):
            return
        time.sleep(6)
        self.root.after(0, self._show_autostart_dialog)

    def _show_autostart_dialog(self):
        t = self._tokens
        dialog = ctk.CTkToplevel(self.root)
        dialog.title(self._t("autostart_title"))
        dialog.geometry("440x190")
        dialog.configure(fg_color=t["bg_surface"])
        dialog.grab_set()
        dialog.resizable(False, False)
        self.root.update_idletasks()
        x = self.root.winfo_x() + (self.root.winfo_width() - 440) // 2
        y = self.root.winfo_y() + (self.root.winfo_height() - 190) // 2
        dialog.geometry(f"+{x}+{y}")

        tk.Label(
            dialog, text=self._t("autostart_title"),
            font=(FONT_SANS, 12, "bold"), fg=t["text_main"], bg=t["bg_surface"], anchor="w"
        ).pack(fill="x", padx=22, pady=(20, 6))
        tk.Label(
            dialog, text=self._t("autostart_question"),
            font=(FONT_SANS, 9.5), fg=t["text_muted"], bg=t["bg_surface"],
            wraplength=396, justify="left", anchor="w"
        ).pack(fill="x", padx=22, pady=(0, 18))

        btn_row = tk.Frame(dialog, bg=t["bg_surface"])
        btn_row.pack(fill="x", padx=22)

        def on_yes():
            dialog.destroy()
            self._setup_autostart()

        def on_no():
            config_file = os.path.join(
                os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                ".jarvis_autostart"
            )
            with open(config_file, "w") as f:
                f.write("declined")
            dialog.destroy()

        ctk.CTkButton(
            btn_row, text=self._t("autostart_yes"), font=(FONT_SANS, 9.5, "bold"),
            fg_color=t["accent"], hover_color=t["accent_hover"], text_color=t["accent_fg"],
            height=34, corner_radius=2, command=on_yes
        ).pack(side="right", padx=(8, 0))
        ctk.CTkButton(
            btn_row, text=self._t("autostart_no"), font=(FONT_SANS, 9.5),
            fg_color=t["bg_subtle"], hover_color=t["bg_hover"], text_color=t["text_main"],
            height=34, corner_radius=2, command=on_no
        ).pack(side="right")

    def _setup_autostart(self):
        try:
            project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            launcher_pyw = os.path.join(project_dir, "launch_jarvis.pyw")
            icon_path = os.path.join(project_dir, "assets", "jarvis_icon.ico")
            startup_paths = [
                os.path.join(os.environ.get("APPDATA", ""), r"Microsoft\Windows\Start Menu\Programs\Startup"),
            ]
            import subprocess
            pythonw = sys.executable.replace("python.exe", "pythonw.exe")
            if not os.path.exists(pythonw):
                pythonw = sys.executable
            for startup in startup_paths:
                if not os.path.exists(startup):
                    continue
                lnk_path = os.path.join(startup, "JARVIS.lnk")
                ps = f'''
$ws = New-Object -ComObject WScript.Shell
$s  = $ws.CreateShortcut("{lnk_path}")
$s.TargetPath      = "{pythonw}"
$s.Arguments       = '"{launcher_pyw}"'
$s.WorkingDirectory = "{project_dir}"
$s.Description     = "J.A.R.V.I.S. AI Assistant"
'''
                if os.path.exists(icon_path):
                    ps += f'$s.IconLocation = "{icon_path},0"\n'
                ps += "$s.Save()"
                subprocess.run(["powershell", "-Command", ps], capture_output=True, timeout=10)
            config_file = os.path.join(project_dir, ".jarvis_autostart")
            with open(config_file, "w") as f:
                f.write("enabled")
            self._append_log("[AUTOSTART] Installed for Windows startup.", "ok")
        except Exception as e:
            self._append_log(f"[AUTOSTART ERROR] {e}", "error")

    # ─────────────────────────────────────────────────────────────────────────
    # DURUM GÜNCELLEME & PENCERE ODAĞI
    # ─────────────────────────────────────────────────────────────────────────
    def _update_status(self, status: str):
        self._status = status.upper()
        t = self._tokens
        status_key = status.lower().replace(" ", "_")
        display_text = self._t(status_key)
        if display_text == status_key:
            display_text = status.upper()

        su = self._status
        if "RECORD" in su:
            dot_color = t["secondary"]
        elif "TRANSCRIB" in su or "THINK" in su or "PROCESS" in su:
            dot_color = t["secondary"]
        elif "LISTEN" in su or "READY" in su:
            dot_color = t["ok"]
        elif "ERROR" in su:
            dot_color = t["err"]
        else:
            dot_color = t["accent"]

        def _apply():
            if hasattr(self, "status_lbl"):
                self.status_lbl.configure(text=display_text, fg=t["text_main"])
            if hasattr(self, "status_dot"):
                self.status_dot.itemconfig(self._status_dot_id, fill=dot_color)
            if hasattr(self, "mission_state_badge"):
                self.mission_state_badge.configure(text=display_text, fg=dot_color, bg=t["accent_soft"])

        self.root.after(0, _apply)
        if "FOCUS" in status:
            self.bring_to_front()
        if su in ("KAPATILIYOR", "SHUTTING DOWN", "CLOSING"):
            self.root.after(800, self._on_close)

    def bring_to_front(self):
        try:
            target_title = self._t("title")
            hwnd = win32gui.FindWindow(None, target_title)
            if not hwnd:
                hwnd = win32gui.FindWindow(None, "J.A.R.V.I.S. — System Control Center")
            if hwnd:
                pyautogui.press("alt")
                if win32gui.IsIconic(hwnd):
                    win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
                win32gui.ShowWindow(hwnd, win32con.SW_SHOW)
                win32gui.SetForegroundWindow(hwnd)
            self.root.attributes("-topmost", True)
            self.root.after(150, lambda: self.root.attributes("-topmost", False))
            self.root.focus_force()
        except Exception as e:
            print(f"[FOCUS_SHIELD] Window focus blocked: {e}")

    # ─────────────────────────────────────────────────────────────────────────
    # KAPANIŞ KOORDİNASYONU
    # ─────────────────────────────────────────────────────────────────────────
    def _on_close(self):
        if self._closing:
            return
        self._closing = True
        self._running = False

        try:
            sys.stdout = sys.__stdout__
        except Exception as e:
            logger.warning(f"stdout could not be restored: {e}")

        self._shutdown_engine()
        self._arm_force_exit(FORCE_EXIT_GRACE_S)
        self.root.destroy()

    def _shutdown_engine(self) -> bool:
        engine = self.engine
        if engine is None:
            return True

        try:
            engine.io_bridge.request_shutdown()
        except Exception as e:
            logger.warning(f"Shutdown signal could not be delivered: {e}")

        if self._engine_stopped.wait(ENGINE_SHUTDOWN_WAIT_S):
            logger.info("Engine shut down cleanly.")
            return True

        loop = self._engine_loop
        if loop is None or loop.is_closed():
            logger.warning("Engine loop unavailable; subsystems may not be released.")
            return False

        try:
            future = asyncio.run_coroutine_threadsafe(engine.shutdown(), loop)
            future.result(ENGINE_CLEANUP_WAIT_S)
            logger.info("Engine subsystems released via fallback path.")
            return True
        except Exception as e:
            logger.warning(f"Engine cleanup incomplete: {e}")
            return False

    @staticmethod
    def _arm_force_exit(delay: float) -> None:
        def _kill():
            time.sleep(delay)
            logger.warning("Exit hung; forcing process termination.")
            os._exit(0)

        threading.Thread(target=_kill, daemon=True, name="jarvis-force-exit").start()

    def run(self):
        self.root.mainloop()


def launch_gui():
    app = JarvisInterface()
    app.run()


if __name__ == "__main__":
    launch_gui()
