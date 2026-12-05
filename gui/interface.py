"""J.A.R.V.I.S. — Visual Control Interface [10/10 Upgrade]
Iron Man HUD Style | Dark Blue Theme
gui/interface.py

Innovations:
  + MEMORY tab: live memory list, statistics graph, refresh button
  + display_chart_card(): actual matplotlib chart → rendered in card as CTkImage
  + display_card(): Loads and displays an image with PIL if the image_path exists
  + Toast notification: "I learned ✓" — appears for 3 seconds when the memory is saved
  + Vision Status: Display analysis summary to HUD left panel
  + Graphics card color theme: Jarvis blue-cyan palette"""

import customtkinter as ctk
import tkinter as tk
import asyncio
import threading
import queue
import sys
import io
import os
import math
import time
import pyautogui
import win32gui
import win32con
from datetime import datetime
import logging
from core.user_settings import UserSettings

logger = logging.getLogger("JARVIS.GUI")

try:
    from staticmap import StaticMap, CircleMarker
    HAS_STATICMAP = True
except ImportError:
    HAS_STATICMAP = False
# Matplotlib — Agg backend for plotting outside the GUI thread
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg

# Pillow
try:
    from PIL import Image as PILImage, ImageTk
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

# ── Color Palette (Ultra-Clean Obsidian / Aeronautical Core) ─────────────────
BG_DEEP       = "#060709"
BG_PANEL      = "#090A0F"
BG_CARD       = "#10131B"
BG_CARD_HOVER = "#161A26"
ACCENT_BLUE   = "#38BDF8"
ACCENT_DIM    = "#181D2A"
ACCENT_RING   = "#0284C7"
ORANGE        = "#F59E0B"
GREEN_OK      = "#10B981"
RED_ERR       = "#EF4444"
TEXT_MAIN     = "#F1F5F9"
TEXT_MUTED    = "#94A3B8"
TEXT_DIM      = "#64748B"
LOG_JARVIS    = "#38BDF8"
LOG_USER      = "#93C5FD"
LOG_ERROR     = "#F87171"
LOG_SYSTEM    = "#64748B"
LOG_OK        = "#10B981"

# ── Language Strings ─────────────────────────────────────────────────────────
LANG = {
    "en": {
        "title":              "J.A.R.V.I.S. — System Control Center",
        "subtitle":           "AUTONOMOUS COGNITIVE OS // v5.9",
        "active":             "● ONLINE",
        "last_command":       "LAST COMMAND",
        "last_response":      "LAST RESPONSE",
        "screen_analysis":    "👁 SCREEN ANALYSIS",
        "waiting":            "Waiting...",
        "entry_mode":         "ENTRY MODE",
        "voice":              "🎙 Voice",
        "written":            "⌨ Written",
        "copyright":          "Oguz Emir |  J.A.R.V.I.S. ©",
        "logs_tab":           "LOGS",
        "mission_tab":        "MISSION CONTROL",
        "memory_tab":         "MEMORY",
        "system_logs":        "[ SYSTEM LOGS ]",
        "clear":              "Clear",
        "voice_mode_label":   "🎙 Voice mode active — You can give commands by speaking",
        "text_placeholder":   "⌨ Type your command and press Enter...",
        "send_btn":           "SEND →",
        "system_status":      "⚡ SYSTEM STATUS:",
        "dynamic_cards":      "⬢ DYNAMIC DATA CARDS",
        "system_ready":       "System Ready",
        "system_ready_desc":  "Mission Control is active. Graphics cards, display analysis, and proactive actions will appear here.",
        "memory_mgmt":        "🧠 MEMORY MANAGEMENT",
        "records":            "records",
        "refresh":            "↻ Refresh",
        "stats_loading":      "Statistics loading...",
        "engine_not_conn":    "The motor is not connected yet.",
        "no_memory":          "There is no saved memory.",
        "text_mode_active":   "[GUI] Text mode is active.",
        "voice_mode_active":  "[GUI] Voice mode is active.",
        "engine_started":     "[GUI] J.A.R.V.I.S. The v2.0 engine has been started.",
        "autostart_title":    "⬡ Auto Start",
        "autostart_question": "Sir, would you like me to accompany you every time Windows starts?",
        "autostart_yes":      "✓  Yes, always start with Windows",
        "autostart_no":       "✗ No, no need",
        "you_written":        "You (Written):",
        "starting":           "STARTING",
        "lang_btn":           "TR",
        "lang_note":          "[GUI] Language: English",
        "no_analysis":        "No analysis has been made yet.",
        "mem_dist":           "Memory Distribution",
        "avg_importance":     "Avg. Importance",
        "type_episodic":      "Episodic",
        "type_semantic":      "Semantic",
        "type_task":          "Task",
        "type_rule":          "Rule",
        "text_mode":          "⌨ TEXT MODE",
        "voice_mode":         "🎙 VOICE MODE",
        "listening":          "LISTENING",
        "recording":          "RECORDING...",
        "transcribing":       "TRANSCRIBING...",
        "thinking":           "THINKING...",
        "processing":         "PROCESSING",
        "working":            "WORKING",
        "awaiting_cmd":       "AWAITING CMD",
        "ready":              "READY",
        "settings_tab":       "SETTINGS",
        "scr_interval":       "Screen Analysis Interval",
        "interval_off":       "Off",
        "interval_5":         "5 min",
        "interval_10":        "10 min",
        "interval_15":        "15 min",
        "interval_30":        "30 min",
        "token_warning":      "Warning: Frequent analysis uses high API tokens!",
        "cmd_hint":           "Tip: Quick switch via '/analysis 5' or '/analysis off'",
        "auto_start_pc":      "Start with Windows",
        "language_select":    "Language",
        "vision_analysis":    "👁 VISION & ANALYSIS",
        "sys_prefs":          "⚙ SYSTEM & PREFERENCES",
        "proactive_title":    "PROACTIVE INTELLIGENCE STATUS",
        "proactive_status":   "ACTIVE — MONITORING MODE",
        "proactive_l1":       "> System resources optimized",
        "proactive_l2":       "> Context memory synchronized",
        "proactive_l3":       "> Background agents ready",
        "live_telemetry":     "LIVE TELEMETRY",
        "latency_label":      "LATENCY: 12 ms",
        "flow_label":         "DATA FLOW: 84 MB/s",
        "task_stream":        "TASK STREAM",
        "task_health":        "System Health Scan",
        "task_memory":        "Memory Indexing",
        "task_proactive":     "Proactive Analysis Engine",
        "task_network":       "Network Security Audit",
        "cpu_threads":        "CPU THREADS",
        "mem_reserved":       "MEMORY RESERVED",
    },
    "tr": {
        "title":              "J.A.R.V.I.S. — Sistem Kontrol Merkezi",
        "subtitle":           "OTONOM BİLİŞSEL İŞLETİM SİSTEMİ",
        "active":             "● ÇEVRİMİÇİ",
        "last_command":       "SON KOMUT",
        "last_response":      "SON YANIT",
        "screen_analysis":    "👁 EKRAN ANALİZİ",
        "waiting":            "Bekleniyor...",
        "entry_mode":         "GİRİŞ MODU",
        "voice":              "🎙 Ses",
        "written":            "⌨ Yazı",
        "copyright":          "Oguz Emir |  J.A.R.V.I.S. ©",
        "logs_tab":           "LOGLAR",
        "mission_tab":        "GÖREV MERKEZİ",
        "memory_tab":         "BELLEK",
        "system_logs":        "[ SİSTEM LOGLARI ]",
        "clear":              "Temizle",
        "voice_mode_label":   "🎙 Ses modu aktif — Konuşarak komut verebilirsiniz",
        "text_placeholder":   "⌨ Komutunuzu yazın ve Enter'a basın...",
        "send_btn":           "GÖNDER →",
        "system_status":      "⚡ SİSTEM DURUMU:",
        "dynamic_cards":      "⬢ DİNAMİK VERİ KARTLARI",
        "system_ready":       "Sistem Hazır",
        "system_ready_desc":  "Görev Merkezi aktif. Veri kartları, ekran analizi ve proaktif aksiyonlar burada görünecek.",
        "memory_mgmt":        "🧠 BELLEK YÖNETİMİ",
        "records":            "kayıt",
        "refresh":            "↻ Yenile",
        "stats_loading":      "İstatistikler yükleniyor...",
        "no_memory":          "Kayıtlı bellek yok.",
        "text_mode_active":   "[GUI] Yazı modu aktif.",
        "voice_mode_active":  "[GUI] Ses modu aktif.",
        "engine_started":     "[GUI] J.A.R.V.I.S. v2.0 motoru başlatıldı.",
        "autostart_title":    "⬡ Otomatik Başlat",
        "autostart_question": "Efendim, Windows her açıldığında yanınızda olmamı ister misiniz?",
        "autostart_yes":      "✓  Evet, Windows ile başlat",
        "autostart_no":       "✗ Hayır, gerek yok",
        "you_written":        "Siz (Yazı):",
        "starting":           "BAŞLATILIYOR",
        "lang_btn":           "EN",
        "lang_note":          "[GUI] Dil: Türkçe",
        "no_analysis":        "Henüz bir analiz yapılmadı.",
        "mem_dist":           "Bellek Dağılımı",
        "avg_importance":     "Ort. Önem",
        "type_episodic":      "Epizodik",
        "type_semantic":      "Semantik",
        "type_task":          "Görev",
        "type_rule":          "Kural",
        "text_mode":          "⌨ YAZILI MOD",
        "voice_mode":         "🎙 SESLİ MOD",
        "listening":          "DİNLİYOR",
        "recording":          "SES ALINIYOR...",
        "transcribing":       "SES ÇÖZÜLÜYOR...",
        "thinking":           "DÜŞÜNÜYOR...",
        "processing":         "İŞLENİYOR",
        "working":            "ÇALIŞIYOR",
        "awaiting_cmd":       "KOMUT BEKLENİYOR",
        "ready":              "HAZIR",
        "settings_tab":       "AYARLAR",
        "scr_interval":       "Ekran Analizi Süresi",
        "interval_off":       "Kapalı",
        "interval_5":         "5 dk",
        "interval_10":        "10 dk",
        "interval_15":        "15 dk",
        "interval_30":        "30 dk",
        "token_warning":      "Uyarı: Sık analiz yüksek API token tüketimine yol açabilir!",
        "cmd_hint":           "İpucu: Komutla '/analiz 5' veya '/analiz kapat' yazabilirsiniz.",
        "auto_start_pc":      "Windows ile Başlat",
        "language_select":    "Dil Seçimi",
        "vision_analysis":    "👁 GÖRÜŞ & ANALİZ",
        "sys_prefs":          "⚙ SİSTEM & TERCİHLER",
        "proactive_title":    "PROAKTİF ZEKA DURUMU",
        "proactive_status":   "AKTİF — İZLEME MODU",
        "proactive_l1":       "> Sistem kaynakları optimize edildi",
        "proactive_l2":       "> Bağlam belleği senkronize edildi",
        "proactive_l3":       "> Arka plan ajanları hazır",
        "live_telemetry":     "CANLI TELEMETRİ",
        "latency_label":      "GECİKME: 12 ms",
        "flow_label":         "VERİ AKIŞI: 84 MB/s",
        "task_stream":        "GÖREV AKIŞI",
        "task_health":        "Sistem Sağlık Taraması",
        "task_memory":        "Bellek İndeksleme",
        "task_proactive":     "Proaktif Analiz Motoru",
        "task_network":       "Ağ Güvenlik Denetimi",
        "cpu_threads":        "CPU KULLANIMI",
        "mem_reserved":       "BELLEK KULLANIMI",
    }
}

# Plot colors (hex for matplotlib)
CHART_COLORS = ["#00C8FF", "#FF6B35", "#00E87A", "#9B59B6", "#F1C40F",
                "#E74C3C", "#3498DB", "#2ECC71", "#E67E22", "#1ABC9C"]

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


# ── Matplotlib Helpers ───────────────────────── ─────────────────────────

def _fig_to_ctk_image(fig: Figure, width: int = 460, height: int = 230) -> "ctk.CTkImage | None":
    """Matplotlib figure → CTkImage converter. Requires Pillow."""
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


def _apply_jarvis_style(fig: Figure, ax):
    """All graphics are J.A.R.V.I.S. Applies the dark theme."""
    fig.patch.set_facecolor(BG_CARD)
    ax.set_facecolor("#060F20")
    ax.tick_params(colors=TEXT_MAIN, labelsize=7)
    ax.xaxis.label.set_color(TEXT_MAIN)
    ax.yaxis.label.set_color(TEXT_MAIN)
    ax.title.set_color(ACCENT_BLUE)
    for spine in ax.spines.values():
        spine.set_edgecolor(ACCENT_DIM)
    ax.grid(color=ACCENT_DIM, linestyle="--", linewidth=0.4, alpha=0.6)


def render_bar_chart(data: dict, title: str) -> "ctk.CTkImage | None":
    labels = data.get("labels", [])
    values = data.get("values", [])
    ylabel = data.get("ylabel", "")
    if not labels or not values:
        return None

    fig, ax = plt.subplots(figsize=(5.2, 2.5))
    bars = ax.bar(labels, values, color=CHART_COLORS[:len(labels)], width=0.55, edgecolor="none")
    ax.set_ylabel(ylabel, fontsize=7)
    ax.set_title(title, fontsize=8, pad=6)
    _apply_jarvis_style(fig, ax)
    # Value labels
    for bar, val in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + max(values) * 0.02,
                str(val), ha='center', va='bottom', color=TEXT_MAIN, fontsize=7)
    fig.tight_layout(pad=0.6)
    return _fig_to_ctk_image(fig)


def render_line_chart(data: dict, title: str) -> "ctk.CTkImage | None":
    labels = data.get("labels", [])
    values = data.get("values", [])
    ylabel = data.get("ylabel", "")
    if not labels or not values:
        return None

    fig, ax = plt.subplots(figsize=(5.2, 2.5))
    ax.plot(labels, values, color=ACCENT_BLUE, linewidth=1.8, marker="o",
            markersize=4, markerfacecolor=ORANGE)
    ax.fill_between(range(len(labels)), values, alpha=0.12, color=ACCENT_BLUE)
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=15, ha="right", fontsize=6)
    ax.set_ylabel(ylabel, fontsize=7)
    ax.set_title(title, fontsize=8, pad=6)
    _apply_jarvis_style(fig, ax)
    fig.tight_layout(pad=0.6)
    return _fig_to_ctk_image(fig)


def render_area_chart(data: dict, title: str) -> "ctk.CTkImage | None":
    """Line + filled area — same as line, more specific fill."""
    labels = data.get("labels", [])
    values = data.get("values", [])
    ylabel = data.get("ylabel", "")
    if not labels or not values:
        return None

    fig, ax = plt.subplots(figsize=(5.2, 2.5))
    ax.fill_between(range(len(labels)), values, alpha=0.35, color=ACCENT_BLUE)
    ax.plot(labels, values, color=ACCENT_BLUE, linewidth=1.5)
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=15, ha="right", fontsize=6)
    ax.set_ylabel(ylabel, fontsize=7)
    ax.set_title(title, fontsize=8, pad=6)
    _apply_jarvis_style(fig, ax)
    fig.tight_layout(pad=0.6)
    return _fig_to_ctk_image(fig)


def render_pie_chart(data: dict, title: str) -> "ctk.CTkImage | None":
    labels = data.get("labels", [])
    values = data.get("values", [])
    if not labels or not values:
        return None

    fig, ax = plt.subplots(figsize=(3.8, 2.6))
    wedges, texts, autotexts = ax.pie(
        values, labels=labels,
        colors=CHART_COLORS[:len(labels)],
        autopct="%1.0f%%",
        startangle=140,
        textprops={"color": TEXT_MAIN, "fontsize": 7},
        wedgeprops={"edgecolor": BG_CARD, "linewidth": 1.2}
    )
    for at in autotexts:
        at.set_fontsize(6)
        at.set_color(BG_DEEP)
    ax.set_title(title, fontsize=8, pad=6, color=ACCENT_BLUE)
    fig.patch.set_facecolor(BG_CARD)
    fig.tight_layout(pad=0.4)
    return _fig_to_ctk_image(fig, width=380, height=240)


def render_chart(chart_type: str, data: dict, title: str) -> "ctk.CTkImage | None":
    """Calls the correct renderer based on the graphics type."""
    dispatch = {
        "bar":  render_bar_chart,
        "line": render_line_chart,
        "pie":  render_pie_chart,
        "area": render_area_chart,
    }
    fn = dispatch.get(chart_type, render_bar_chart)
    try:
        return fn(data, title)
    except Exception:
        return None


def render_map_card(lat: float, lon: float, zoom: int = 13,
                    width: int = 460, height: int = 260) -> "ctk.CTkImage | None":
    """Creates a static map image from OpenStreetMap tiles.
    Requires staticmap library: pip install staticmap"""
    if not HAS_STATICMAP or not HAS_PIL:
        return None
    try:
        m = StaticMap(width, height)
        m.add_marker(CircleMarker((lon, lat), "#1E90FF", 14))
        m.add_marker(CircleMarker((lon, lat), "#FFFFFF", 6))
        pil_img = m.render(zoom=zoom)
        return ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(width, height))
    except Exception as e:
        logger.warning(f"[MAP] Failed to create map: {e}")
        return None

# ── Stdout Router ─────────────────────────── ────────────────────────────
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


# ── Shutdown timing ──────────────────────────────────────────────────────────
# The engine lives in a daemon thread with its own asyncio loop, so the window
# must not close before that loop had a chance to release Playwright, ChromaDB
# and the background tasks.
ENGINE_SHUTDOWN_WAIT_S = 6.0   # engine breaks its input loop and cleans up itself
ENGINE_CLEANUP_WAIT_S  = 4.0   # fallback when the loop is parked (e.g. mid-listen)
FORCE_EXIT_GRACE_S     = 5.0   # last resort if interpreter exit itself hangs


# ── Main GUI Class ────────────────────────────── ──────────────────────────────
class JarvisInterface:
    def __init__(self):
        self.root = ctk.CTk()
        self.root.title("J.A.R.V.I.S. — System Control Center")
        self.root.geometry("1100x760")
        self.root.minsize(900, 640)
        self.root.configure(fg_color=BG_DEEP)

        self.root.update_idletasks()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        self.root.geometry(f"+{(sw - 1100) // 2}+{(sh - 760) // 2}")
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        # State variables
        self.text_mode   = False
        self.input_queue = queue.Queue()
        self._status     = "STARTING"
        self._running    = True
        self._anim_angle = 0.0
        self._anim_pulse = 0.0
        self._anim_dir   = 1
        self._anim_glow  = 0.0
        self.engine      = None

        # Shutdown coordination with the engine thread
        self._closing        = False
        self._engine_loop    = None              # engine's asyncio loop
        self._engine_stopped = threading.Event()  # set when that loop exits

        # [LANG] Language: "en" or "tr"
        # Load from user settings
        self._user_settings = UserSettings()
        self._lang = self._user_settings.get("language", "en")

        # [10/10] Vision final summary
        self._last_vision_summary = "No analysis has been made yet."

        # [10/10] Toast tail
        self._toast_queue: queue.Queue = queue.Queue()
        self._toast_visible = False

        self._build_ui()
        self._redirect_stdout()
        self._start_jarvis()
        self._animate()
        self._poll_toast()

    # ─────────────────────────────────────────────────────────────────────────
    # LANGUAGE HELPERS
    # ─────────────────────────────────────────────────────────────────────────
    def _t(self, key: str) -> str:
        """Returns the UI string for the current language."""
        return LANG.get(self._lang, LANG["en"]).get(key, LANG["en"].get(key, key))

    def _toggle_language(self):
        """Switches between EN and TR UI language. TTS output is always English."""
        self._lang = "tr" if self._lang == "en" else "en"
        self._user_settings.set("language", self._lang)
        self._apply_language()
        self._append_log(self._t("lang_note"), "system")

    def _apply_language(self):
        """Re-applies all language-dependent labels across the UI."""
        L = self._lang
        strings = LANG[L]

        # Top bar
        self.root.title(strings["title"])
        self.subtitle_lbl.configure(text=strings["subtitle"])
        self.version_lbl.configure(text=strings["active"])
        self.lang_btn.configure(text=strings["lang_btn"])

        # HUD panel labels
        self.last_cmd_lbl.configure(text=strings["last_command"])
        self.last_resp_lbl.configure(text=strings["last_response"])
        self.screen_lbl.configure(text=strings["screen_analysis"])
        if hasattr(self, "cpu_title_lbl"):
            self.cpu_title_lbl.configure(text=strings["cpu_threads"])
        if hasattr(self, "ram_title_lbl"):
            self.ram_title_lbl.configure(text=strings["mem_reserved"])
        if hasattr(self, "btn_mode_voice"):
            self.btn_mode_voice.configure(text=strings["voice"])
        if hasattr(self, "btn_mode_text"):
            self.btn_mode_text.configure(text=strings["written"])
        self.copyright_lbl.configure(text=strings["copyright"])

        # Update vision_lbl if it is currently showing the waiting placeholder
        current_vision = self.vision_lbl.cget("text")
        if current_vision in (LANG["en"]["waiting"], LANG["tr"]["waiting"]):
            self.vision_lbl.configure(text=strings["waiting"])
            
        # Re-apply the current status translation
        if hasattr(self, '_status'):
            self._update_status(self._status)

        # Tabs
        # Update tab names by directly modifying the underlying segmented button text
        try:
            btn_dict = self.tabview._segmented_button._buttons_dict
            if "LOGS" in btn_dict:
                btn_dict["LOGS"].configure(text=strings["logs_tab"])
            if "MISSION CONTROL" in btn_dict:
                btn_dict["MISSION CONTROL"].configure(text=strings["mission_tab"])
            if "MEMORY" in btn_dict:
                btn_dict["MEMORY"].configure(text=strings["memory_tab"])
            if "SETTINGS" in btn_dict:
                btn_dict["SETTINGS"].configure(text=strings["settings_tab"])
        except Exception:
            pass

        # Log panel
        self.log_header_lbl.configure(text=strings["system_logs"])
        self.log_clear_btn.configure(text=strings["clear"])

        # Bottom bar
        self.voice_lbl.configure(text=strings["voice_mode_label"])
        
        # [FIX] Manually update the CTkTextbox placeholder text for language change
        current_text = self.text_entry.get("1.0", "end-1c")
        # If it was showing the old placeholder, update it to the new one
        if current_text in (LANG["en"]["text_placeholder"], LANG["tr"]["text_placeholder"]):
            self.text_entry.delete("1.0", "end")
            self.text_entry.insert("1.0", strings["text_placeholder"])
            self.text_entry.configure(text_color=TEXT_DIM)
            
        self.send_btn.configure(text=strings["send_btn"])

        # Mission Control cards translation
        if hasattr(self, "proactive_title_lbl"):
            self.proactive_title_lbl.configure(text=strings["proactive_title"])
            self.proactive_status_lbl.configure(text=strings["proactive_status"])
            for idx, lbl in enumerate(getattr(self, "proactive_line_lbls", [])):
                lbl.configure(text=strings[f"proactive_l{idx + 1}"])
        if hasattr(self, "telemetry_title_lbl"):
            self.telemetry_title_lbl.configure(text=strings["live_telemetry"])
            self.lat_lbl.configure(text=strings["latency_label"])
            self.flow_lbl.configure(text=strings["flow_label"])
        if hasattr(self, "task_stream_title_lbl"):
            self.task_stream_title_lbl.configure(text=strings["task_stream"])
            # Başlangıç görev isimlerini mevcut dile çevir
            other_lang = "en" if L == "tr" else "tr"
            key_map = {
                LANG[other_lang]["task_health"]: strings["task_health"],
                LANG[other_lang]["task_memory"]: strings["task_memory"],
                LANG[other_lang]["task_proactive"]: strings["task_proactive"],
                LANG[other_lang]["task_network"]: strings["task_network"],
            }
            if hasattr(self, "_task_rows"):
                self._task_rows = [
                    (key_map.get(name, name), ts, col)
                    for name, ts, col in self._task_rows
                ]
                self._render_task_rows()

        # Memory panel
        self.mem_title_lbl.configure(text=strings["memory_mgmt"])
        self.mem_refresh_btn.configure(text=strings["refresh"])
        self.mem_stats_lbl.configure(text=strings["stats_loading"])
        # Update count label unit (preserve the number, only change the unit word)
        current_count_text = self.mem_count_lbl.cget("text")
        try:
            count_num = int(current_count_text.split()[0])
            self.mem_count_lbl.configure(text=f"{count_num} {strings['records']}")
        except (ValueError, IndexError):
            self.mem_count_lbl.configure(text=f"0 {strings['records']}")
            
        # Update the vision status if it is in a default waiting state
        if self.vision_lbl.cget("text") == LANG["en"]["waiting"] or self.vision_lbl.cget("text") == LANG["tr"]["waiting"]:
            self.vision_lbl.configure(text=strings["waiting"])
            
        # Update settings panel strings
        if hasattr(self, 'set_scr_interval_lbl'):
            self.set_scr_interval_lbl.configure(text=strings["scr_interval"])
            
            # Sub-headers
            self.set_vision_header.configure(text=strings.get("vision_analysis", "👁 VISION & ANALYSIS"))
            self.set_sys_header.configure(text=strings.get("sys_prefs", "⚙ SYSTEM & PREFERENCES"))
            
            # Update combobox values while keeping current selection mapped
            cv = self.set_scr_interval_combo.get()
            current_map = {"Off": 0, "Kapalı": 0, "5 min": 300, "5 dk": 300, "10 min": 600, "10 dk": 600, "15 min": 900, "15 dk": 900, "30 min": 1800, "30 dk": 1800}
            current_val = current_map.get(cv, 900)
            
            vals = [strings["interval_off"], strings["interval_5"], strings["interval_10"], strings["interval_15"], strings["interval_30"]]
            self.set_scr_interval_combo.configure(values=vals)
            
            # Re-select the correct string based on the underlying value
            val_to_str = {0: strings["interval_off"], 300: strings["interval_5"], 600: strings["interval_10"], 900: strings["interval_15"], 1800: strings["interval_30"]}
            self.set_scr_interval_combo.set(val_to_str.get(current_val, strings["interval_15"]))
            
            self.set_token_warning_lbl.configure(text=strings["token_warning"])
            self.set_cmd_hint_lbl.configure(text=strings["cmd_hint"])
            self.set_auto_start_switch.configure(text=strings["auto_start_pc"])
            self.set_lang_lbl.configure(text=strings["language_select"])
            
            # Sync language combobox selection with current language
            self.set_lang_combo.set("Türkçe" if L == "tr" else "English")
            
        # Re-apply the current status translation
        self._update_status(self._status)


    # ─────────────────────────────────────────────────────────────────────────
    # UI BUILDING
    # ─────────────────────────────────────────────────────────────────────────
    def _build_ui(self):
        # Top Bar (Clean Minimalist Obsidian)
        topbar = tk.Frame(self.root, bg="#07080D", height=50)
        topbar.pack(fill="x", side="top")
        topbar.pack_propagate(False)

        tk.Label(topbar, text="  ⬡  J·A·R·V·I·S",
                 font=("Consolas", 15, "bold"),
                 fg=ACCENT_BLUE, bg="#07080D").pack(side="left", padx=16, pady=10)

        self.subtitle_lbl = tk.Label(topbar, text=self._t("subtitle"),
                 font=("Consolas", 8), fg=TEXT_DIM, bg="#07080D")
        self.subtitle_lbl.pack(side="left", pady=16)

        self.version_lbl = tk.Label(topbar, text=self._t("active"),
                                    font=("Consolas", 9, "bold"),
                                    fg=ACCENT_BLUE, bg="#07080D")
        self.version_lbl.pack(side="right", padx=14)

        # [LANG] Language toggle button (Clean Pill)
        self.lang_btn = tk.Label(
            topbar, text=self._t("lang_btn"),
            font=("Consolas", 9, "bold"),
            fg=TEXT_MAIN, bg=BG_CARD,
            cursor="hand2", padx=10, pady=3,
            relief="flat", highlightbackground=ACCENT_DIM, highlightthickness=1
        )
        self.lang_btn.pack(side="right", padx=(0, 10), pady=12)
        self.lang_btn.bind("<Button-1>", lambda e: self._toggle_language())
        self.lang_btn.bind("<Enter>", lambda e: self.lang_btn.configure(bg=BG_CARD_HOVER, fg=ACCENT_BLUE))
        self.lang_btn.bind("<Leave>", lambda e: self.lang_btn.configure(bg=BG_CARD, fg=TEXT_MAIN))

        tk.Frame(self.root, bg=ACCENT_DIM, height=1).pack(fill="x")

        # Medium Content
        content = tk.Frame(self.root, bg=BG_DEEP)
        content.pack(fill="both", expand=True, padx=8, pady=(6, 0))

        # Left HUD
        left = tk.Frame(content, bg=BG_PANEL, width=320,
                        highlightbackground=ACCENT_DIM, highlightthickness=1)
        left.pack(side="left", fill="y", padx=(0, 5), pady=2)
        left.pack_propagate(False)
        self._build_hud_panel(left)

        # Right Tabs
        right = tk.Frame(content, bg=BG_PANEL,
                         highlightbackground=ACCENT_DIM, highlightthickness=1)
        right.pack(side="left", fill="both", expand=True, pady=2)

        self.tabview = ctk.CTkTabview(
            right, fg_color=BG_PANEL,
            segmented_button_fg_color=BG_PANEL,
            segmented_button_selected_color=ACCENT_BLUE,
            segmented_button_selected_hover_color=ACCENT_RING,
            segmented_button_unselected_color=BG_CARD,
            segmented_button_unselected_hover_color=BG_CARD_HOVER,
            text_color=TEXT_MAIN,
            border_width=0
        )
        self.tabview.pack(fill="both", expand=True, padx=2, pady=2)

        tab_mission = self.tabview.add("MISSION CONTROL")
        tab_memory  = self.tabview.add("MEMORY")
        tab_log     = self.tabview.add("LOGS")
        tab_settings = self.tabview.add("SETTINGS")

        self._build_mission_panel(tab_mission)
        self._build_memory_panel(tab_memory)
        self._build_log_panel(tab_log)
        self._build_settings_panel(tab_settings)

        # Mission Control sekmesini varsayılan yap
        self.tabview.set("MISSION CONTROL")

        # Bottom Entry
        tk.Frame(self.root, bg=ACCENT_DIM, height=1).pack(fill="x")
        bottom = tk.Frame(self.root, bg=BG_PANEL, height=62)
        bottom.pack(fill="x", side="bottom")
        bottom.pack_propagate(False)
        self._build_bottom_bar(bottom)

    # ─────────────────────────────────────────────────────────────────────────
    # HUD PANEL
    # ─────────────────────────────────────────────────────────────────────────
    def _build_hud_panel(self, parent):
        # ── Minimalist Bilişsel Çekirdek (Orb / Core) ──
        self.canvas = tk.Canvas(parent, width=290, height=210,
                                bg=BG_PANEL, highlightthickness=0)
        self.canvas.pack(pady=(8, 0))

        # Durum Göstergesi
        self.status_lbl = tk.Label(parent, text=f"● {self._t('starting')}",
                                   font=("Consolas", 10, "bold"),
                                   fg=ACCENT_BLUE, bg=BG_PANEL)
        self.status_lbl.pack(pady=(2, 6))

        # ── Telemetri Barları (CPU & RAM) ──
        telemetry_box = ctk.CTkFrame(parent, fg_color=BG_CARD, corner_radius=10,
                                     border_width=1, border_color=ACCENT_DIM)
        telemetry_box.pack(fill="x", padx=12, pady=(0, 6))

        # CPU
        cpu_header = tk.Frame(telemetry_box, bg=BG_CARD)
        cpu_header.pack(fill="x", padx=10, pady=(6, 2))
        self.cpu_title_lbl = tk.Label(cpu_header, text=self._t("cpu_threads"), font=("Consolas", 8), fg=TEXT_DIM, bg=BG_CARD)
        self.cpu_title_lbl.pack(side="left")
        self.cpu_lbl = tk.Label(cpu_header, text="0%", font=("Consolas", 8, "bold"), fg=TEXT_MAIN, bg=BG_CARD)
        self.cpu_lbl.pack(side="right")

        self.cpu_bar = ctk.CTkProgressBar(telemetry_box, height=4, corner_radius=2,
                                          fg_color="#181D2A", progress_color=ACCENT_BLUE)
        self.cpu_bar.set(0.0)
        self.cpu_bar.pack(fill="x", padx=10, pady=(0, 6))

        # RAM
        ram_header = tk.Frame(telemetry_box, bg=BG_CARD)
        ram_header.pack(fill="x", padx=10, pady=(2, 2))
        self.ram_title_lbl = tk.Label(ram_header, text=self._t("mem_reserved"), font=("Consolas", 8), fg=TEXT_DIM, bg=BG_CARD)
        self.ram_title_lbl.pack(side="left")
        self.ram_lbl = tk.Label(ram_header, text="0%", font=("Consolas", 8, "bold"), fg=TEXT_MAIN, bg=BG_CARD)
        self.ram_lbl.pack(side="right")

        self.ram_bar = ctk.CTkProgressBar(telemetry_box, height=4, corner_radius=2,
                                          fg_color="#181D2A", progress_color=TEXT_MUTED)
        self.ram_bar.set(0.0)
        self.ram_bar.pack(fill="x", padx=10, pady=(0, 8))

        # ── Sesli / Yazılı Mod Seçici (Segmented Pill) ──
        mode_pill = ctk.CTkFrame(parent, fg_color="#12151F", corner_radius=10,
                                 border_width=1, border_color=ACCENT_DIM)
        mode_pill.pack(fill="x", padx=12, pady=(0, 8))

        self.btn_mode_voice = ctk.CTkButton(
            mode_pill, text=self._t("voice"), height=30, corner_radius=8,
            font=("Consolas", 10, "bold"),
            fg_color=ACCENT_BLUE, text_color="#0A0C12",
            hover_color=ACCENT_RING,
            command=lambda: self._set_entry_mode(False)
        )
        self.btn_mode_voice.pack(side="left", fill="x", expand=True, padx=2, pady=2)

        self.btn_mode_text = ctk.CTkButton(
            mode_pill, text=self._t("written"), height=30, corner_radius=8,
            font=("Consolas", 10),
            fg_color="transparent", text_color=TEXT_MUTED,
            hover_color=BG_CARD_HOVER,
            command=lambda: self._set_entry_mode(True)
        )
        self.btn_mode_text.pack(side="left", fill="x", expand=True, padx=2, pady=2)

        # ── Son İstek ve Son Yanıt (Kompakt ve Temiz) ──
        cmd_box = ctk.CTkFrame(parent, fg_color=BG_CARD, corner_radius=10,
                               border_width=1, border_color=ACCENT_DIM)
        cmd_box.pack(fill="x", padx=12, pady=(0, 4))

        self.last_cmd_lbl = tk.Label(cmd_box, text=self._t("last_command"), font=("Consolas", 7, "bold"),
                                     fg=TEXT_DIM, bg=BG_CARD)
        self.last_cmd_lbl.pack(padx=10, pady=(6, 1), anchor="w")
        self.last_cmd = tk.Label(cmd_box, text="—", font=("Consolas", 9),
                                 fg=TEXT_MAIN, bg=BG_CARD, wraplength=270,
                                 justify="left", anchor="w")
        self.last_cmd.pack(padx=10, pady=(0, 6), anchor="w")

        resp_box = ctk.CTkFrame(parent, fg_color=BG_CARD, corner_radius=10,
                                border_width=1, border_color=ACCENT_DIM)
        resp_box.pack(fill="x", padx=12, pady=(0, 4))

        self.last_resp_lbl = tk.Label(resp_box, text=self._t("last_response"), font=("Consolas", 7, "bold"),
                                      fg=TEXT_DIM, bg=BG_CARD)
        self.last_resp_lbl.pack(padx=10, pady=(6, 1), anchor="w")
        self.last_resp = tk.Label(resp_box, text="—", font=("Consolas", 9),
                                  fg=ACCENT_BLUE, bg=BG_CARD, wraplength=270,
                                  justify="left", anchor="w")
        self.last_resp.pack(padx=10, pady=(0, 6), anchor="w")

        # Ekran Analizi Durumu
        vision_box = ctk.CTkFrame(parent, fg_color=BG_CARD, corner_radius=10,
                                  border_width=1, border_color=ACCENT_DIM)
        vision_box.pack(fill="x", padx=12, pady=(0, 6))
        self.screen_lbl = tk.Label(vision_box, text=self._t("screen_analysis"), font=("Consolas", 7),
                                   fg=TEXT_DIM, bg=BG_CARD)
        self.screen_lbl.pack(padx=10, pady=(4, 1), anchor="w")
        self.vision_lbl = tk.Label(vision_box, text=self._t("waiting"),
                                   font=("Consolas", 8), fg="#77AABB", bg=BG_CARD,
                                   wraplength=270, justify="left", anchor="w")
        self.vision_lbl.pack(padx=10, pady=(0, 6), anchor="w")

        self.copyright_lbl = tk.Label(parent, text=self._t("copyright"),
                                      font=("Consolas", 8), fg=TEXT_DIM, bg=BG_PANEL)
        self.copyright_lbl.pack(side="bottom", pady=4)

    def _set_entry_mode(self, is_text: bool):
        """Giriş modunu (Sesli / Yazılı) dinamik günceller."""
        self.text_mode = is_text
        if self.engine:
            self.engine.text_mode = is_text

        if is_text:
            self.btn_mode_text.configure(fg_color=ACCENT_BLUE, text_color="#0A0C12", font=("Consolas", 10, "bold"))
            self.btn_mode_voice.configure(fg_color="transparent", text_color=TEXT_MUTED, font=("Consolas", 10))
            if hasattr(self, "voice_lbl"):
                self.voice_lbl.pack_forget()
            if hasattr(self, "text_entry"):
                self.text_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
            if hasattr(self, "send_btn"):
                self.send_btn.pack(side="right")
            self._update_status("text_mode")
            self._append_log(self._t("text_mode_active"), "system")
        else:
            self.btn_mode_voice.configure(fg_color=ACCENT_BLUE, text_color="#0A0C12", font=("Consolas", 10, "bold"))
            self.btn_mode_text.configure(fg_color="transparent", text_color=TEXT_MUTED, font=("Consolas", 10))
            if hasattr(self, "text_entry"):
                self.text_entry.pack_forget()
            if hasattr(self, "send_btn"):
                self.send_btn.pack_forget()
            if hasattr(self, "voice_lbl"):
                self.voice_lbl.pack(side="left", expand=True)
            self._update_status("voice_mode")
            self._append_log(self._t("voice_mode_active"), "system")
            if self.engine:
                self.engine.reset_audio()


    # ─────────────────────────────────────────────────────────────────────────
    # MISSION CONTROL — Rich Cards
    # ─────────────────────────────────────────────────────────────────────────
    def _build_mission_panel(self, parent):
        # Ana Taşıyıcı Scrollable Alan (Ferah ve Obsidyen)
        self.mission_main_scroll = ctk.CTkScrollableFrame(
            parent, fg_color=BG_PANEL,
            scrollbar_button_color=ACCENT_DIM,
            scrollbar_button_hover_color=ACCENT_BLUE
        )
        self.mission_main_scroll.pack(fill="both", expand=True, padx=4, pady=4)

        # ── ÜST SATIR: Proaktif Zeka Durumu & Canlı Telemetri (2 Kart Yan Yana) ──
        top_grid = ctk.CTkFrame(self.mission_main_scroll, fg_color="transparent")
        top_grid.pack(fill="x", pady=(2, 10))
        top_grid.grid_columnconfigure((0, 1), weight=1, uniform="group1")

        # KART 1: PROAKTİF ZEKA DURUMU
        self.card_proactive = ctk.CTkFrame(
            top_grid, fg_color=BG_CARD, corner_radius=14,
            border_width=1, border_color=ACCENT_DIM
        )
        self.card_proactive.grid(row=0, column=0, sticky="nsew", padx=(0, 6), pady=0)

        # Başlık ve Durum
        self.proactive_title_lbl = tk.Label(self.card_proactive, text=self._t("proactive_title"),
                 font=("Consolas", 8, "bold"), fg=TEXT_DIM, bg=BG_CARD)
        self.proactive_title_lbl.pack(anchor="w", padx=16, pady=(14, 2))
        
        self.proactive_status_lbl = tk.Label(self.card_proactive, text=self._t("proactive_status"),
                 font=("Consolas", 11, "bold"), fg=TEXT_MAIN, bg=BG_CARD)
        self.proactive_status_lbl.pack(anchor="w", padx=16, pady=(0, 4))

        # EKG / Nabız Dalgası (Canvas)
        self.ekg_canvas = tk.Canvas(self.card_proactive, height=26, bg=BG_CARD, highlightthickness=0)
        self.ekg_canvas.pack(fill="x", padx=16, pady=2)
        self._draw_ekg_wave()

        # 3 Satırlık Monospaced Durum Akışı
        proactive_lines = tk.Frame(self.card_proactive, bg=BG_CARD)
        proactive_lines.pack(fill="x", padx=16, pady=(2, 14), anchor="w")
        self.proactive_line_lbls = []
        for key in ("proactive_l1", "proactive_l2", "proactive_l3"):
            lbl = tk.Label(proactive_lines, text=self._t(key), font=("Consolas", 8),
                           fg=TEXT_MUTED, bg=BG_CARD)
            lbl.pack(anchor="w", pady=1)
            self.proactive_line_lbls.append(lbl)

        # KART 2: CANLI TELEMETRİ
        self.card_telemetry = ctk.CTkFrame(
            top_grid, fg_color=BG_CARD, corner_radius=14,
            border_width=1, border_color=ACCENT_DIM
        )
        self.card_telemetry.grid(row=0, column=1, sticky="nsew", padx=(6, 0), pady=0)

        self.telemetry_title_lbl = tk.Label(self.card_telemetry, text=self._t("live_telemetry"),
                 font=("Consolas", 8, "bold"), fg=TEXT_DIM, bg=BG_CARD)
        self.telemetry_title_lbl.pack(anchor="w", padx=16, pady=(14, 2))

        # Canlı Dalga Grafiği Canvas
        self.telemetry_canvas = tk.Canvas(self.card_telemetry, height=52, bg=BG_CARD, highlightthickness=0)
        self.telemetry_canvas.pack(fill="x", padx=16, pady=4)
        self._telemetry_phase = 0
        self._draw_live_telemetry()

        # Metrik Bilgileri (Gecikme & Veri Akışı)
        telemetry_bottom = tk.Frame(self.card_telemetry, bg=BG_CARD)
        telemetry_bottom.pack(fill="x", padx=16, pady=(4, 12))
        
        self.lat_lbl = tk.Label(telemetry_bottom, text=self._t("latency_label"), font=("Consolas", 8, "bold"),
                                fg=TEXT_MUTED, bg=BG_CARD)
        self.lat_lbl.pack(side="left")

        self.flow_lbl = tk.Label(telemetry_bottom, text=self._t("flow_label"), font=("Consolas", 8, "bold"),
                                 fg=TEXT_MUTED, bg=BG_CARD)
        self.flow_lbl.pack(side="right")

        # ── ALT KART: GÖREV AKIŞI (Geniş & Zaman Damgalı Liste) ──
        self.card_tasks = ctk.CTkFrame(
            self.mission_main_scroll, fg_color=BG_CARD, corner_radius=14,
            border_width=1, border_color=ACCENT_DIM
        )
        self.card_tasks.pack(fill="x", pady=(0, 10))

        self.task_stream_title_lbl = tk.Label(self.card_tasks, text=self._t("task_stream"),
                 font=("Consolas", 8, "bold"), fg=TEXT_DIM, bg=BG_CARD)
        self.task_stream_title_lbl.pack(anchor="w", padx=16, pady=(14, 8))

        self.tasks_list_frame = tk.Frame(self.card_tasks, bg=BG_CARD)
        self.tasks_list_frame.pack(fill="x", padx=16, pady=(0, 14))

        # Örnek başlangıç görevleri (gerçek zaman damgalarıyla)
        now_str = datetime.now().strftime("%H:%M:%S")
        self._task_rows = [
            (self._t("task_health"), now_str, ACCENT_BLUE),
            (self._t("task_memory"), now_str, GREEN_OK),
            (self._t("task_proactive"), now_str, TEXT_DIM),
            (self._t("task_network"), now_str, TEXT_DIM),
        ]
        self._render_task_rows()

        # ── DİNAMİK VERİ KARTLARI KONTEYNERI (Resim, Harita, Özel Çıktılar) ──
        self.card_container = ctk.CTkFrame(self.mission_main_scroll, fg_color="transparent")
        self.card_container.pack(fill="both", expand=True, pady=4)

        self._poll_vitals()

    def _draw_ekg_wave(self):
        """Kart 1 için zarif EKG / nabız dalgası çizer."""
        self.ekg_canvas.delete("all")
        w = 260
        h = 24
        mid = h / 2
        points = [
            (0, mid), (70, mid), (76, mid - 10), (82, mid + 10),
            (88, mid - 5), (94, mid + 3), (100, mid), (w, mid)
        ]
        flat_pts = []
        for x, y in points:
            flat_pts.extend([x, y])
        self.ekg_canvas.create_line(flat_pts, fill=ACCENT_BLUE, width=1.5, smooth=True)

    def _draw_live_telemetry(self):
        """Kart 2 için dalgalanan yumuşak telemetri eğrisi çizer."""
        if not hasattr(self, "telemetry_canvas") or not self.telemetry_canvas.winfo_exists():
            return
        self.telemetry_canvas.delete("all")
        w = 260
        h = 50
        import math
        self._telemetry_phase = getattr(self, "_telemetry_phase", 0) + 0.15
        
        pts = []
        for i in range(0, int(w) + 1, 10):
            norm = i / w
            y = (h / 2) + math.sin(norm * 4 * math.pi + self._telemetry_phase) * 12 + math.sin(norm * 8 * math.pi - self._telemetry_phase) * 6
            # Orta kısımda hafif peak
            if 0.4 < norm < 0.6:
                y -= 8
            pts.extend([i, max(4, min(h - 4, y))])
        
        if len(pts) >= 4:
            self.telemetry_canvas.create_line(pts, fill=ACCENT_BLUE, width=1.8, smooth=True)
        self.root.after(300, self._draw_live_telemetry)

    def _render_task_rows(self):
        """Görev akışı kartındaki satırları temiz ve ferah render eder."""
        for child in self.tasks_list_frame.winfo_children():
            child.destroy()
        
        for name, time_str, dot_color in self._task_rows[:5]:
            row = tk.Frame(self.tasks_list_frame, bg=BG_CARD)
            row.pack(fill="x", pady=2)

            left_box = tk.Frame(row, bg=BG_CARD)
            left_box.pack(side="left")
            tk.Label(left_box, text="●", font=("Consolas", 7), fg=dot_color, bg=BG_CARD).pack(side="left", padx=(0, 8))
            tk.Label(left_box, text=name, font=("Consolas", 9), fg=TEXT_MAIN, bg=BG_CARD).pack(side="left")

            tk.Label(row, text=time_str, font=("Consolas", 8), fg=TEXT_DIM, bg=BG_CARD).pack(side="right")

    def _poll_vitals(self):
        try:
            import psutil
            cpu = psutil.cpu_percent()
            ram = psutil.virtual_memory().percent
            if hasattr(self, "cpu_lbl"):
                self.cpu_lbl.configure(text=f"{cpu}%")
            if hasattr(self, "cpu_bar"):
                self.cpu_bar.set(cpu / 100.0)
            if hasattr(self, "ram_lbl"):
                self.ram_lbl.configure(text=f"{ram}%")
            if hasattr(self, "ram_bar"):
                self.ram_bar.set(ram / 100.0)
        except Exception:
            pass
        self.root.after(2000, self._poll_vitals)

    def add_task_to_feed(self, title: str):
        """Görev akışı kartına dinamik olarak yeni bir görev ekler."""
        if not hasattr(self, "_task_rows"):
            return
        now_str = datetime.now().strftime("%H:%M:%S")
        self._task_rows.insert(0, (title, now_str, ACCENT_BLUE))
        self._render_task_rows()

    def display_card(self, title: str, content: str, image_path: str = None):
        """Card with text + optional image. Thread-safe."""
        self.root.after(0, lambda: self._create_card_ui(title, content, image_path))

    def _create_card_ui(self, title: str, content: str, image_path: str = None):
        self.tabview.set("MISSION CONTROL")

        card = ctk.CTkFrame(self.card_container, fg_color=BG_CARD,
                            corner_radius=10, border_width=1, border_color=ACCENT_DIM)
        card.pack(fill="x", padx=10, pady=8, side="top")

        # Header line
        header = tk.Frame(card, bg=BG_CARD)
        header.pack(fill="x", padx=15, pady=(12, 0))

        tk.Label(header, text=f"⌬ {title.upper()}",
                 font=("Consolas", 11, "bold"),
                 fg=ACCENT_BLUE, bg=BG_CARD).pack(side="left")

        ts = datetime.now().strftime("%H:%M")
        tk.Label(header, text=ts, font=("Consolas", 8),
                 fg=TEXT_DIM, bg=BG_CARD).pack(side="right")

        tk.Frame(card, bg=ACCENT_DIM, height=1).pack(fill="x", padx=15, pady=(5, 0))

        # Content text
        tk.Label(card, text=content, font=("Consolas", 10),
                 fg=TEXT_MAIN, bg=BG_CARD, wraplength=480,
                 justify="left", anchor="w").pack(padx=15, pady=(8, 8), anchor="w")

        # [10/10] Uploading images
        if image_path and HAS_PIL and os.path.exists(image_path):
            try:
                pil_img = PILImage.open(image_path)
                max_w = 460
                ratio = max_w / pil_img.width
                new_h = int(pil_img.height * ratio)
                pil_img = pil_img.resize((max_w, new_h), PILImage.LANCZOS)
                ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img,
                                       size=(max_w, new_h))
                img_lbl = ctk.CTkLabel(card, image=ctk_img, text="")
                img_lbl.image = ctk_img  # keep reference
                img_lbl.pack(padx=15, pady=(0, 10))
            except Exception:
                pass  # If the image cannot be loaded, only the text remains

        # Glow animation
        def glow():
            if card.winfo_exists():
                card.configure(border_color=ACCENT_BLUE)
                self.root.after(600, lambda: card.configure(border_color=ACCENT_DIM)
                                if card.winfo_exists() else None)
        glow()

    def display_chart_card(self, title: str, data: dict, chart_type: str = "bar"):
        """[10/10] Create real matplotlib graphics card. Thread-safe."""
        self.root.after(0, lambda: self._create_chart_card_ui(title, data, chart_type))

    

    def display_map_card(self, title: str, lat: float, lon: float, zoom: int = 13):
        """[MAP] Create map card. Thread-safe."""
        self.root.after(0, lambda: self._create_map_card_ui(title, lat, lon, zoom))

    def _create_map_card_ui(self, title: str, lat: float, lon: float, zoom: int):
        self.tabview.set("MISSION CONTROL")

        card = ctk.CTkFrame(self.card_container, fg_color=BG_CARD,
                            corner_radius=10, border_width=1, border_color=ACCENT_DIM)
        card.pack(fill="x", padx=10, pady=8, side="top")

        # Title
        header = tk.Frame(card, bg=BG_CARD)
        header.pack(fill="x", padx=15, pady=(12, 0))

        tk.Label(header, text=f"🗺 {title.upper()}",
                font=("Consolas", 11, "bold"),
                fg=ACCENT_BLUE, bg=BG_CARD).pack(side="left")

        ts = datetime.now().strftime("%H:%M")
        tk.Label(header, text=ts, font=("Consolas", 8),
                fg=TEXT_DIM, bg=BG_CARD).pack(side="right")

        tk.Frame(card, bg=ACCENT_DIM, height=1).pack(fill="x", padx=15, pady=(5, 0))

        # Coordinate info
        tk.Label(card, text=f"📍 {lat:.5f}, {lon:.5f}  —  zoom {zoom}",
                font=("Consolas", 9), fg=TEXT_DIM, bg=BG_CARD).pack(
                padx=15, pady=(6, 4), anchor="w")

        # Map view
        ctk_img = render_map_card(lat, lon, zoom)
        if ctk_img:
            img_lbl = ctk.CTkLabel(card, image=ctk_img, text="")
            img_lbl.image = ctk_img
            img_lbl.pack(padx=15, pady=(0, 12))
        else:
            # no staticmap or no internet — show info
            tk.Label(card, text="⚠ Failed to load map. (pip install staticmap)",
                    font=("Consolas", 9), fg="#FF6B35", bg=BG_CARD).pack(
                    padx=15, pady=(0, 12), anchor="w")

        # Glow
        def glow():
            if card.winfo_exists():
                card.configure(border_color=ACCENT_BLUE)
                self.root.after(600, lambda: card.configure(border_color=ACCENT_DIM)
                                if card.winfo_exists() else None)
        glow()











    def _create_chart_card_ui(self, title: str, data: dict, chart_type: str):
        self.tabview.set("MISSION CONTROL")

        card = ctk.CTkFrame(self.card_container, fg_color=BG_CARD,
                            corner_radius=10, border_width=1, border_color=ACCENT_DIM)
        card.pack(fill="x", padx=10, pady=8, side="top")

        # Title
        header = tk.Frame(card, bg=BG_CARD)
        header.pack(fill="x", padx=15, pady=(12, 0))

        type_icons = {"bar": "📊", "line": "📈", "pie": "🥧", "area": "🌊"}
        icon = type_icons.get(chart_type, "📊")

        tk.Label(header, text=f"{icon} {title.upper()}",
                 font=("Consolas", 11, "bold"),
                 fg=ACCENT_BLUE, bg=BG_CARD).pack(side="left")

        ts = datetime.now().strftime("%H:%M")
        tk.Label(header, text=ts, font=("Consolas", 8),
                 fg=TEXT_DIM, bg=BG_CARD).pack(side="right")

        tk.Frame(card, bg=ACCENT_DIM, height=1).pack(fill="x", padx=15, pady=(5, 0))

        # Create graph (Agg backend — thread-safe)
        ctk_img = render_chart(chart_type, data, title)

        if ctk_img and HAS_PIL:
            img_lbl = ctk.CTkLabel(card, image=ctk_img, text="")
            img_lbl.image = ctk_img
            img_lbl.pack(padx=15, pady=(8, 12))
        else:
            # Fallback: Plain text list if no Pillow
            labels = data.get("labels", [])
            values = data.get("values", [])
            fallback = "\n".join(f"  {l}: {v}" for l, v in zip(labels, values))
            tk.Label(card, text=fallback or str(data),
                     font=("Consolas", 10), fg=TEXT_MAIN, bg=BG_CARD,
                     justify="left", anchor="w").pack(padx=15, pady=(8, 12), anchor="w")

        # Glow
        def glow():
            if card.winfo_exists():
                card.configure(border_color=GREEN_OK)
                self.root.after(700, lambda: card.configure(border_color=ACCENT_DIM)
                                if card.winfo_exists() else None)
        glow()

    # ─────────────────────────────────────────────────────────────────────────
    # MEMORY TAB — [10/10]
    # ─────────────────────────────────────────────────────────────────────────
    def _build_memory_panel(self, parent):
        """Live memory list + statistics bar + refresh button."""
        # Top toolbar
        toolbar = tk.Frame(parent, bg=BG_PANEL)
        toolbar.pack(fill="x", padx=12, pady=(10, 4))

        self.mem_title_lbl = tk.Label(toolbar, text=self._t("memory_mgmt"),
                 font=("Consolas", 10, "bold"),
                 fg=ACCENT_BLUE, bg=BG_PANEL)
        self.mem_title_lbl.pack(side="left")

        self.mem_count_lbl = tk.Label(toolbar, text=f"0 {self._t('records')}",
                                      font=("Consolas", 9), fg=TEXT_DIM, bg=BG_PANEL)
        self.mem_count_lbl.pack(side="left", padx=14)

        self.mem_refresh_btn = ctk.CTkButton(
            toolbar, text=self._t("refresh"),
            font=("Consolas", 10), height=28, width=80,
            fg_color=ACCENT_DIM, hover_color=ACCENT_BLUE,
            text_color=TEXT_MAIN,
            command=self._refresh_memory_panel
        )
        self.mem_refresh_btn.pack(side="right")

        # Statistics box
        self.mem_stats_frame = tk.Frame(parent, bg=BG_CARD,
                                        highlightbackground=ACCENT_DIM, highlightthickness=1)
        self.mem_stats_frame.pack(fill="x", padx=12, pady=(0, 6))

        self.mem_stats_lbl = tk.Label(
            self.mem_stats_frame,
            text=self._t("stats_loading"),
            font=("Consolas", 9), fg=TEXT_DIM, bg=BG_CARD,
            anchor="w", justify="left", padx=12, pady=6
        )
        self.mem_stats_lbl.pack(fill="x")

        # Statistics chart (pie)
        self.mem_chart_frame = tk.Frame(parent, bg=BG_CARD, highlightbackground=ACCENT_DIM, highlightthickness=1)
        self.mem_chart_frame.pack(pady=(4, 8), padx=12)
        self.mem_chart_lbl = ctk.CTkLabel(self.mem_chart_frame, text="", image=None)
        self.mem_chart_lbl.pack(padx=4, pady=4)

        # Memory list
        self.mem_list_frame = ctk.CTkScrollableFrame(
            parent, fg_color=BG_PANEL,
            label_text="", scrollbar_button_color=ACCENT_DIM
        )
        self.mem_list_frame.pack(fill="both", expand=True, padx=8, pady=(0, 8))

    def _refresh_memory_panel(self):
        """Refreshes the memory list and statistics."""
        if not (self.engine and hasattr(self.engine, 'memory') and self.engine.memory):
            self.mem_stats_lbl.configure(text=self._t("engine_not_conn"))
            return

        threading.Thread(target=self._load_memory_data, daemon=True).start()

    def _load_memory_data(self):
        """It fetches memory data in the background and sends it to the GUI thread."""
        try:
            memories = self.engine.memory.get_display_memories(60)
            stats    = self.engine.memory.get_stats()
            self.root.after(0, lambda: self._render_memory_panel(memories, stats))
        except Exception as e:
            err_msg = str(e)
            self.root.after(0, lambda: self.mem_stats_lbl.configure(
                text=f"Error: {err_msg}"
            ))

    def _render_memory_panel(self, memories: list, stats: dict):
        # Counter
        total = stats.get("total", 0)
        self.mem_count_lbl.configure(text=f"{total} {self._t('records')}")

        # Statistics text
        by_type = stats.get("by_type", {})
        avg_imp = stats.get("avg_importance", 0.0)
        type_labels = {
            "episodic":    self._t("type_episodic"),
            "semantic":    self._t("type_semantic"),
            "task":        self._t("type_task"),
            "pattern_rule":self._t("type_rule")
        }
        stats_parts = [f"{type_labels.get(k, k)}: {v}" for k, v in by_type.items()]
        stats_text = "  |  ".join(stats_parts) + f"  |  {self._t('avg_importance')}: {avg_imp:.2f}"
        self.mem_stats_lbl.configure(text=stats_text if stats_parts else self._t("no_memory"))

        # Pie chart (if data available)
        if by_type and HAS_PIL:
            chart_data = {
                "labels": [type_labels.get(k, k) for k in by_type],
                "values": list(by_type.values())
            }
            ctk_img = render_pie_chart(chart_data, self._t("mem_dist"))
            if ctk_img:
                self.mem_chart_lbl.configure(image=ctk_img)
                self.mem_chart_lbl.image = ctk_img

        # Clear previous lines
        for widget in self.mem_list_frame.winfo_children():
            widget.destroy()

        if not memories:
            tk.Label(self.mem_list_frame, text=self._t("no_memory"),
                     font=("Consolas", 10), fg=TEXT_DIM, bg=BG_PANEL).pack(pady=20)
            return

        # Rows for each memory
        type_colors = {
            "episodic":    "#00C8FF",
            "semantic":    "#00E87A",
            "task":        "#FF6B35",
            "pattern_rule":"#9B59B6",
        }
        type_icons = {
            "episodic": "💬", "semantic": "📚", "task": "✅", "pattern_rule": "⚙"
        }

        for mem in memories:
            row = tk.Frame(self.mem_list_frame, bg=BG_CARD,
                           highlightbackground=ACCENT_DIM, highlightthickness=1)
            row.pack(fill="x", padx=4, pady=3)

            # Left color stripe
            mtype = mem.get("memory_type", "semantic")
            stripe_color = type_colors.get(mtype, ACCENT_BLUE)
            tk.Frame(row, bg=stripe_color, width=3).pack(side="left", fill="y")

            # Contents
            inner = tk.Frame(row, bg=BG_CARD)
            inner.pack(side="left", fill="both", expand=True, padx=(8, 8), pady=6)

            # Top row: type icon + age + importance
            meta_row = tk.Frame(inner, bg=BG_CARD)
            meta_row.pack(fill="x")

            icon = type_icons.get(mtype, "•")
            tk.Label(meta_row, text=f"{icon} {mtype.upper()}",
                     font=("Consolas", 7, "bold"),
                     fg=stripe_color, bg=BG_CARD).pack(side="left")

            imp = mem.get("importance", 0.5)
            imp_bar = "█" * int(imp * 8) + "░" * (8 - int(imp * 8))
            tk.Label(meta_row, text=imp_bar,
                     font=("Consolas", 7),
                     fg=stripe_color, bg=BG_CARD).pack(side="left", padx=8)

            tk.Label(meta_row, text=mem.get("age_label", ""),
                     font=("Consolas", 7),
                     fg=TEXT_DIM, bg=BG_CARD).pack(side="right")

            # Text
            text = mem.get("text", "")
            display_text = text[:120] + ("..." if len(text) > 120 else "")
            tk.Label(inner, text=display_text,
                     font=("Consolas", 9), fg=TEXT_MAIN, bg=BG_CARD,
                     wraplength=520, justify="left", anchor="w").pack(anchor="w", pady=(2, 0))

    # ─────────────────────────────────────────────────────────────────────────
    # SETTINGS TAB
    # ─────────────────────────────────────────────────────────────────────────
    def _build_settings_panel(self, parent):
        """Builds the Settings control panel."""
        container = tk.Frame(parent, bg=BG_PANEL)
        container.pack(fill="both", expand=True, padx=12, pady=12)
        
        # Screen Analysis Section
        analysis_frame = tk.Frame(container, bg=BG_CARD, highlightbackground=ACCENT_DIM, highlightthickness=1)
        analysis_frame.pack(fill="x", pady=(0, 10))
        
        self.set_vision_header = tk.Label(analysis_frame, text=self._t("vision_analysis"), font=("Consolas", 10, "bold"), fg=ACCENT_BLUE, bg=BG_CARD)
        self.set_vision_header.pack(anchor="w", padx=15, pady=(12, 5))
        tk.Frame(analysis_frame, bg=ACCENT_DIM, height=1).pack(fill="x", padx=15, pady=2)
        
        row1 = tk.Frame(analysis_frame, bg=BG_CARD)
        row1.pack(fill="x", padx=15, pady=(8, 4))
        self.set_scr_interval_lbl = tk.Label(row1, text=self._t("scr_interval"), font=("Consolas", 10), fg=TEXT_MAIN, bg=BG_CARD)
        self.set_scr_interval_lbl.pack(side="left")
        
        self.set_scr_interval_combo = ctk.CTkComboBox(
            row1, 
            values=[self._t("interval_off"), self._t("interval_5"), self._t("interval_10"), self._t("interval_15"), self._t("interval_30")],
            width=120, fg_color=BG_PANEL, border_color=ACCENT_DIM, button_color=ACCENT_DIM, button_hover_color=ACCENT_BLUE,
            dropdown_fg_color=BG_PANEL, text_color=TEXT_MAIN,
            state="readonly",
            command=self._on_interval_change
        )
        self.set_scr_interval_combo.pack(side="right")
        
        # Determine initial selection based on settings
        curr_val = self._user_settings.get("screen_analysis_interval", 900)
        val_to_str = {0: self._t("interval_off"), 300: self._t("interval_5"), 600: self._t("interval_10"), 900: self._t("interval_15"), 1800: self._t("interval_30")}
        self.set_scr_interval_combo.set(val_to_str.get(curr_val, self._t("interval_15")))
        
        self.set_token_warning_lbl = tk.Label(analysis_frame, text=self._t("token_warning"), font=("Consolas", 8), fg="#FF6B35", bg=BG_CARD)
        if curr_val == 300:
            self.set_token_warning_lbl.pack(anchor="e", padx=15, pady=(0, 5))
            
        self.set_cmd_hint_lbl = tk.Label(analysis_frame, text=self._t("cmd_hint"), font=("Consolas", 8, "italic"), fg=TEXT_DIM, bg=BG_CARD)
        self.set_cmd_hint_lbl.pack(anchor="w", padx=15, pady=(0, 12))
        
        # System Settings Section
        sys_frame = tk.Frame(container, bg=BG_CARD, highlightbackground=ACCENT_DIM, highlightthickness=1)
        sys_frame.pack(fill="x", pady=10)
        
        self.set_sys_header = tk.Label(sys_frame, text=self._t("sys_prefs"), font=("Consolas", 10, "bold"), fg=ACCENT_BLUE, bg=BG_CARD)
        self.set_sys_header.pack(anchor="w", padx=15, pady=(12, 5))
        tk.Frame(sys_frame, bg=ACCENT_DIM, height=1).pack(fill="x", padx=15, pady=2)
        
        row2 = tk.Frame(sys_frame, bg=BG_CARD)
        row2.pack(fill="x", padx=15, pady=(10, 5))
        
        self.set_auto_start_switch = ctk.CTkSwitch(
            row2, text=self._t("auto_start_pc"), text_color=TEXT_MAIN, font=("Consolas", 10),
            fg_color=ACCENT_DIM, progress_color=GREEN_OK, command=self._on_auto_start_change
        )
        self.set_auto_start_switch.pack(side="left")
        if self._user_settings.get("auto_start", False):
            self.set_auto_start_switch.select()
            
        row3 = tk.Frame(sys_frame, bg=BG_CARD)
        row3.pack(fill="x", padx=15, pady=(10, 15))
        self.set_lang_lbl = tk.Label(row3, text=self._t("language_select"), font=("Consolas", 10), fg=TEXT_MAIN, bg=BG_CARD)
        self.set_lang_lbl.pack(side="left")
        
        self.set_lang_combo = ctk.CTkComboBox(
            row3, values=["English", "Türkçe"],
            width=120, fg_color=BG_PANEL, border_color=ACCENT_DIM, button_color=ACCENT_DIM, button_hover_color=ACCENT_BLUE,
            dropdown_fg_color=BG_PANEL, text_color=TEXT_MAIN,
            state="readonly",
            command=self._on_lang_combo_change
        )
        self.set_lang_combo.pack(side="right")
        self.set_lang_combo.set("Türkçe" if self._lang == "tr" else "English")

    def _on_interval_change(self, choice):
        str_to_val = {
            self._t("interval_off"): 0, 
            self._t("interval_5"): 300, 
            self._t("interval_10"): 600, 
            self._t("interval_15"): 900, 
            self._t("interval_30"): 1800
        }
        val = str_to_val.get(choice, 900)
        self._user_settings.set("screen_analysis_interval", val)
        
        if val == 300:
            self.set_token_warning_lbl.pack(anchor="e", padx=15, pady=(0, 5), before=self.set_cmd_hint_lbl)
        else:
            self.set_token_warning_lbl.pack_forget()
            
        # Update engine watcher if available
        if hasattr(self, 'engine') and self.engine and hasattr(self.engine, 'watcher'):
            self.engine.watcher.MIN_INTERVAL_SECONDS = val
            self.engine.watcher.MAX_INTERVAL_SECONDS = val * 2 if val > 0 else 0
            self.engine.watcher._current_interval = val

    def _on_auto_start_change(self):
        enabled = self.set_auto_start_switch.get() == 1
        self._user_settings.update_auto_start(enabled)

    def _on_lang_combo_change(self, choice):
        target_lang = "tr" if choice == "Türkçe" else "en"
        if target_lang != self._lang:
            self._user_settings.set("language", target_lang)
            self._toggle_language()
            
    # ─────────────────────────────────────────────────────────────────────────
    # TOAST NOTIFICATION — [10/10] “I Learned ✓”
    # ─────────────────────────────────────────────────────────────────────────
    def _poll_toast(self):
        """Toast queue listener connected to the main loop."""
        if not self._toast_queue.empty() and not self._toast_visible:
            try:
                msg = self._toast_queue.get_nowait()
                self._show_toast(msg)
            except queue.Empty:
                pass
        self.root.after(200, self._poll_toast)

    def show_memory_toast(self, text: str, memory_type: str, importance: float):
        """[10/10] Memory declaration called via io_bridge.
        Safe: Can be called from outside the GUI thread."""
        short = text[:45] + ("..." if len(text) > 45 else "")
        type_icons = {"episodic": "💬", "semantic": "📚", "task": "✅", "pattern_rule": "⚙"}
        icon = type_icons.get(memory_type, "🧠")
        msg = f"{icon} I learned ✓ — {short}"
        self._toast_queue.put(msg)

    def _show_toast(self, message: str):
        """3-second toast notification window in the lower right corner of the screen."""
        self._toast_visible = True

        toast = tk.Toplevel(self.root)
        toast.overrideredirect(True)
        toast.attributes("-topmost", True)
        toast.configure(bg=BG_CARD)

        try:
            toast.attributes("-alpha", 0.0)
        except Exception as e:
            logger.debug(f"GUI Error (toast alpha init): {e}")

        # Contents
        frm = tk.Frame(toast, bg="#0D1E35",
                       highlightbackground=GREEN_OK, highlightthickness=1)
        frm.pack(padx=2, pady=2)

        tk.Label(frm, text=message,
                 font=("Consolas", 10), fg=GREEN_OK, bg="#0D1E35",
                 padx=16, pady=10).pack()

        # Position: bottom right corner
        toast.update_idletasks()
        tw = toast.winfo_width()
        th = toast.winfo_height()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        toast.geometry(f"+{sw - tw - 30}+{sh - th - 60}")

        # Fade in
        def fade_in(alpha=0.0):
            if alpha < 0.92:
                try:
                    toast.attributes("-alpha", alpha)
                except Exception as e:
                    logger.debug(f"GUI Error (toast fade_in): {e}")
                self.root.after(30, lambda: fade_in(alpha + 0.08))

        # Fade out + kapat
        def fade_out(alpha=0.92):
            if alpha > 0.0:
                try:
                    toast.attributes("-alpha", alpha)
                except Exception as e:
                    logger.debug(f"GUI Error (toast fade_out): {e}")
                self.root.after(40, lambda: fade_out(alpha - 0.08))
            else:
                toast.destroy()
                self._toast_visible = False

        fade_in()
        self.root.after(3000, fade_out)

    # ─────────────────────────────────────────────────────────────────────────
    # VISION STATUS UPDATE — [10/10]
    # ─────────────────────────────────────────────────────────────────────────
    def update_vision_status(self, summary: str, screenshot_path: str = None):
        """Called by Watcher — Updates the vision tag in the HUD."""
        short = summary[:80] + ("..." if len(summary) > 80 else "")
        self._last_vision_summary = summary
        self.root.after(0, lambda: self.vision_lbl.configure(
            text=short, fg="#77AABB"
        ))

    # ─────────────────────────────────────────────────────────────────────────
    # LOG PANEL
    # ─────────────────────────────────────────────────────────────────────────
    def _build_log_panel(self, parent):
        header = tk.Frame(parent, bg=BG_PANEL)
        header.pack(fill="x", padx=12, pady=(10, 4))
        self.log_header_lbl = tk.Label(header, text=self._t("system_logs"), font=("Consolas", 9),
                 fg=TEXT_DIM, bg=BG_PANEL)
        self.log_header_lbl.pack(side="left")
        self.log_clear_btn = tk.Button(header, text=self._t("clear"), font=("Consolas", 8),
                  fg=TEXT_DIM, bg=BG_CARD, bd=0, relief="flat", cursor="hand2",
                  command=self._clear_logs)
        self.log_clear_btn.pack(side="right")

        self.log_box = tk.Text(parent, font=("Consolas", 11),
                               bg=BG_CARD, fg=TEXT_MAIN, wrap="word",
                               state="disabled", bd=0, relief="flat",
                               insertbackground=ACCENT_BLUE, selectbackground=ACCENT_DIM,
                               padx=10, pady=6)
        self.log_box.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        sb = ctk.CTkScrollbar(parent, command=self.log_box.yview, fg_color=BG_PANEL, button_color=ACCENT_DIM, button_hover_color=ACCENT_BLUE)
        sb.pack(side="right", fill="y", padx=(0, 10), pady=(0, 10))
        self.log_box.configure(yscrollcommand=sb.set)

        self.log_box.tag_configure("jarvis", foreground=LOG_JARVIS)
        self.log_box.tag_configure("user",   foreground=LOG_USER)
        self.log_box.tag_configure("error",  foreground=LOG_ERROR)
        self.log_box.tag_configure("error_bg", foreground="#FF8888", background="#3A1010") # Critical Error
        self.log_box.tag_configure("brain_bg", foreground="#77AABB", background="#0A1830") # Highlighted Brain Log
        self.log_box.tag_configure("system", foreground=LOG_SYSTEM)
        self.log_box.tag_configure("ok",     foreground=LOG_OK)
        self.log_box.tag_configure("time",   foreground="#223344")

    # ─────────────────────────────────────────────────────────────────────────
    # ALT BAR
    # ─────────────────────────────────────────────────────────────────────────
    def _build_bottom_bar(self, parent):
        inner = tk.Frame(parent, bg=BG_PANEL)
        inner.pack(fill="both", expand=True, padx=14, pady=10)

        self.voice_lbl = tk.Label(inner,
                                  text=self._t("voice_mode_label"),
                                  font=("Consolas", 11), fg=TEXT_DIM, bg=BG_PANEL)
        self.voice_lbl.pack(side="left", expand=True)

        self.text_entry = ctk.CTkTextbox(
            inner,
            font=("Consolas", 12), fg_color=BG_CARD,
            border_color=ACCENT_DIM, text_color=TEXT_MAIN, height=40,
            wrap="word", border_width=1
        )
        # Bind events for the textbox
        self.text_entry.bind("<Return>", self._send_text)
        self.text_entry.bind("<Shift-Return>", self._insert_newline)
        self.text_entry.bind("<FocusIn>", self._on_entry_focus_in)
        self.text_entry.bind("<FocusOut>", self._on_entry_focus_out)
        
        # Initialize placeholder manually since CTkTextbox lacks placeholder_text
        self._on_entry_focus_out(None)

        self.send_btn = ctk.CTkButton(
            inner, text=self._t("send_btn"),
            font=("Consolas", 12, "bold"),
            fg_color=ACCENT_DIM, hover_color=ACCENT_BLUE,
            text_color=TEXT_MAIN, height=40, width=120,
            command=self._send_text
        )

    # ─────────────────────────────────────────────────────────────────────────
    # ANIMATION
    # ─────────────────────────────────────────────────────────────────────────
    def _animate(self):
        if not self._running:
            return

        canvas = self.canvas
        canvas.delete("all")

        cx, cy = 145, 105
        r_orbit = 82

        # Dış İnce Yörünge Halkası
        canvas.create_oval(cx - r_orbit, cy - r_orbit, cx + r_orbit, cy + r_orbit,
                          outline=ACCENT_DIM, width=1)

        # Yörünge üzerinde hareket eden zarif yay (accent arc)
        start_angle = self._anim_angle % 360
        canvas.create_arc(
            cx - r_orbit, cy - r_orbit, cx + r_orbit, cy + r_orbit,
            start=start_angle, extent=80,
            style="arc", outline=ACCENT_BLUE, width=1.5
        )

        # Karşıt küçük yay
        canvas.create_arc(
            cx - r_orbit, cy - r_orbit, cx + r_orbit, cy + r_orbit,
            start=(start_angle + 180) % 360, extent=40,
            style="arc", outline=ACCENT_RING, width=1.2
        )

        # Nefes alan iç çekirdek küresi (Luminous Core)
        pulse = math.sin(math.radians(self._anim_pulse))
        r_core = 52 + int(3 * pulse)

        # Dış yumuşak aura çemberi
        canvas.create_oval(cx - r_core - 6, cy - r_core - 6, cx + r_core + 6, cy + r_core + 6,
                          outline="#102338", width=1)

        # Ana küre gövdesi
        canvas.create_oval(cx - r_core, cy - r_core, cx + r_core, cy + r_core,
                          fill="#0D121D", outline=ACCENT_RING, width=1.2)

        # Merkez Tipografi
        canvas.create_text(cx, cy - 8, text="JARVIS",
                          fill="#F1F5F9", font=("Consolas", 12, "bold"))

        status_short, status_color = self._get_status_info()
        canvas.create_text(cx, cy + 10, text=status_short,
                          fill=status_color, font=("Consolas", 8, "bold"))

        # Yörüngede dönen minimal parlak nokta (Satellite Dot)
        sat_angle = math.radians(self._anim_angle)
        sx = cx + r_orbit * math.cos(sat_angle)
        sy = cy - r_orbit * math.sin(sat_angle)
        canvas.create_oval(sx - 2.5, sy - 2.5, sx + 2.5, sy + 2.5,
                          fill=ACCENT_BLUE, outline="")

        speed = 2.5 if "LISTENING" in self._status else 1.0
        self._anim_angle += speed
        self._anim_pulse += 3 * self._anim_dir
        if self._anim_pulse > 90 or self._anim_pulse < 0:
            self._anim_dir *= -1
        self._anim_glow += 2.0

        self.root.after(35, self._animate)

    def _lerp_color(self, c1, c2, t):
        try:
            r1, g1, b1 = int(c1[1:3], 16), int(c1[3:5], 16), int(c1[5:7], 16)
            r2, g2, b2 = int(c2[1:3], 16), int(c2[3:5], 16), int(c2[5:7], 16)
            return f"#{int(r1+(r2-r1)*t):02x}{int(g1+(g2-g1)*t):02x}{int(b1+(b2-b1)*t):02x}"
        except Exception:
            return c1

    def _get_status_info(self):
        s = self._status.upper()
        if "RECORD" in s: return self._t("recording"), "#FF6B35"
        if "TRANSCRIB" in s: return self._t("transcribing"), "#FFD700"
        if "THINK" in s: return self._t("thinking"), "#A855F7"
        if "LISTENING" in s or "DİNLİYOR" in s:   return self._t("listening"),     "#00C8FF"
        if any(x in s for x in ["PROCESSING", "WORKING", "İŞLENİYOR", "ÇALIŞIYOR"]):
            return self._t("processing"), "#A855F7"
        if any(x in s for x in ["SPEAKING", "DICTATION"]):   return self._t("working"),   ACCENT_BLUE
        if "STARTING" in s or "BAŞLANIYOR" in s: return self._t("starting"), TEXT_DIM
        if any(x in s for x in ["WRITTEN", "TEXT", "KOMUT BEKLENİYOR", "YAZILI"]):   return self._t("awaiting_cmd"), ORANGE
        return self._t("ready"), ACCENT_DIM

    # ─────────────────────────────────────────────────────────────────────────
    # MODE SWITCH
    # ─────────────────────────────────────────────────────────────────────────
    def _toggle_mode(self):
        self.text_mode = bool(self.mode_switch.get())
        if self.engine:
            self.engine.text_mode = self.text_mode

        if self.text_mode:
            self.voice_lbl.pack_forget()
            self.text_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
            self.send_btn.pack(side="right")
            self._update_status("text_mode")
            self._append_log(self._t("text_mode_active"), "system")
        else:
            self.text_entry.pack_forget()
            self.send_btn.pack_forget()
            self.voice_lbl.pack(side="left", expand=True)
            self._update_status("voice_mode")
            self._append_log(self._t("voice_mode_active"), "system")
            if self.engine:
                self.engine.reset_audio()

    # ─────────────────────────────────────────────────────────────────────────
    # TEXT ENTRY
    # ─────────────────────────────────────────────────────────────────────────
    def _insert_newline(self, event=None):
        # Shift+Enter handles newline natively in Tkinter Text widget, we just let it happen.
        return None
        
    def _on_entry_focus_in(self, event=None):
        text = self.text_entry.get("1.0", "end-1c")
        if text in (LANG["en"]["text_placeholder"], LANG["tr"]["text_placeholder"]):
            self.text_entry.delete("1.0", "end")
            self.text_entry.configure(text_color=TEXT_MAIN)

    def _on_entry_focus_out(self, event=None):
        text = self.text_entry.get("1.0", "end-1c").strip()
        if not text:
            self.text_entry.delete("1.0", "end")
            self.text_entry.insert("1.0", self._t("text_placeholder"))
            self.text_entry.configure(text_color=TEXT_DIM)

    def _send_text(self, event=None):
        text = self.text_entry.get("1.0", "end-1c").strip()
        
        # Prevent sending if it's empty or just the placeholder
        if not text or text in (LANG["en"]["text_placeholder"], LANG["tr"]["text_placeholder"]):
            return "break"
            
        self.text_entry.delete("1.0", "end")
        
        # Intercept settings slash commands
        cmd_lower = text.lower()
        if cmd_lower in ["/analiz kapat", "/analysis off"]:
            self.set_scr_interval_combo.set(self._t("interval_off"))
            self._on_interval_change(self._t("interval_off"))
            self._append_log("[SETTINGS] Screen Analysis has been disabled.", "system")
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
                    self._append_log(f"[SETTINGS] Screen Analysis interval set to {mins} minutes.", "system")
                else:
                    self._append_log(f"[SETTINGS] Invalid interval. Valid options: {valid_mins}", "error")
                self.root.after(10, lambda: self._on_entry_focus_out(None))
                return "break"
        
        self._append_log(f"{self._t('you_written')} {text}", "user")
        
        self.root.after(0, lambda: self.last_cmd.configure(
            text=text[:55] + ("..." if len(text) > 55 else "")
        ))
        self.input_queue.put(text)
        
        # We manually trigger focus out to restore placeholder since text is now empty
        self.root.after(10, lambda: self._on_entry_focus_out(None))
        
        # Stop default Enter behaviour (newline insertion)
        return "break"

    # ─────────────────────────────────────────────────────────────────────────
    # LOG
    # ─────────────────────────────────────────────────────────────────────────
    def _redirect_stdout(self):
        sys.stdout = GUIStream(self._append_log_auto)

        class StderrStream(io.IOBase):
            # [V16.7] Akıllı stderr filtreleme — sahte CRITICAL ERROR önleme
            # Sadece gerçek Python Traceback/Exception → [CRITICAL ERROR]
            # WARNING/Deprecation → [WARNING] (bastırılabilir)
            # Kütüphane gürültüsü → tamamen filtrelenir
            _NOISE_KEYWORDS = frozenset([
                "Loading weights", "BertModel LOAD REPORT", "embeddings.position_ids",
                "UNEXPECTED", "HF_TOKEN", "unauthenticated requests", "huggingface.co",
                "Key                     | Status", "------------------------+",
                "Notes:", "can be ignored when loading",
                # Yaygın kütüphane gürültüleri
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
                """Satırı sınıflandırıp uygun etiketle GUI'ye gönderir."""
                if not line_stripped:
                    return
                # Kütüphane gürültüsü → tamamen atla
                if any(kw in line_stripped for kw in self._NOISE_KEYWORDS):
                    return
                # Gerçek hata belirteci → [CRITICAL ERROR]
                if any(em in line_stripped for em in self._ERROR_MARKERS):
                    self.callback(f"[CRITICAL ERROR] {line_stripped}")
                    return
                # WARNING içeriyorsa → [WARNING]
                if "WARNING" in line_stripped or "Warning" in line_stripped:
                    self.callback(f"[WARNING] {line_stripped}")
                    return
                # Geri kalan → [SYSTEM LOG] (zararsız çıktı)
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

        if "sen (sesli):" in tl or "you (written):" in tl or "you (voice):" in tl or "sen (yazili):" in tl or "sen (yazılı):" in tl:
            tag = "user"
            content = t.split(":", 1)[-1].strip()
            self.root.after(0, lambda c=content: self.last_cmd.configure(
                text=c[:55] + ("..." if len(c) > 55 else "")
            ))
        elif "[j.a.r.v.i.s.]:" in tl and "error" not in tl and "unsuccessful" not in tl:
            tag = "jarvis"
            if "]: " in t:
                resp = t.split("]: ", 1)[-1]
                self.root.after(0, lambda r=resp: self.last_resp.configure(
                    text=r[:72] + ("..." if len(r) > 72 else "")
                ))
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
    # ENGINE START
    # ─────────────────────────────────────────────────────────────────────────
    def _attach_voice(self, engine) -> None:
        """Wires TTS and STT into the engine.

        Voice is optional — the engine keeps working in text mode — so a failure
        here must not stop startup. It must still be reported: swallowed
        silently it looks like a mute assistant or a dead microphone."""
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
                    # _on_close() schedules the engine's cleanup onto this loop
                    self._engine_loop = asyncio.get_running_loop()

                    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                    if project_root not in sys.path:
                        sys.path.insert(0, project_root)

                    try:
                        from core.engine import ExecutionEngine
                        from core.config import EngineConfig
                    except ModuleNotFoundError as mne:
                        self._append_log(f"[SELF-HEALING] Eksik modül tespit edildi: {mne.name}. Otomatik onarılıyor...", "warning")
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

                    # [10/10] Bind all callbacks
                    self.engine.io_bridge.set_card_callback(self.display_card)
                    self.engine.io_bridge.set_chart_card_callback(self.display_chart_card)
                    self.engine.io_bridge.set_vision_status_callback(self.update_vision_status)
                    self.engine.io_bridge.set_memory_notify_callback(self.show_memory_toast)
                    self.engine.io_bridge.set_memory_refresh_callback(self._refresh_memory_panel)
                    self.engine.io_bridge.set_map_card_callback(self.display_map_card)

                    # [10/10] Bind memory register callback
                    if hasattr(self.engine, 'memory') and self.engine.memory:
                        self.engine.memory.set_on_save_callback(
                            self.engine.io_bridge.notify_memory_saved
                        )

                    await self.engine.initialize()

                    # Rebind the callback if there is memory after initialize()
                    if hasattr(self.engine, 'memory') and self.engine.memory:
                        self.engine.memory.set_on_save_callback(
                            self.engine.io_bridge.notify_memory_saved
                        )

                    self._append_log(self._t("engine_started"), "ok")
                    self._update_status("listening")

                    # Automatically load the memory tab upon startup
                    self.root.after(2000, self._refresh_memory_panel)

                    await self.engine.start()

                except Exception as e:
                    self._append_log(f"[CRITICAL ERROR] Engine error: {e}", "error")

            try:
                asyncio.run(_async_launch())
            finally:
                # Reached only after engine.shutdown() completed (or crashed),
                # so _on_close() can use this as the "cleanup is done" signal.
                self._engine_stopped.set()

        threading.Thread(target=launch, daemon=True).start()

    # ─────────────────────────────────────────────────────────────────────────
    # AUTOSTART (existing logic preserved)
    # ─────────────────────────────────────────────────────────────────────────
    def _check_autostart(self):
        import time as _t
        config_file = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            ".jarvis_autostart"
        )
        if os.path.exists(config_file):
            return
        _t.sleep(6)
        self.root.after(0, self._show_autostart_dialog)

    def _show_autostart_dialog(self):
        dialog = ctk.CTkToplevel(self.root)
        dialog.title("J.A.R.V.I.S. — Initial Setting")
        dialog.geometry("460x210")
        dialog.configure(fg_color=BG_PANEL)
        dialog.grab_set()
        dialog.resizable(False, False)
        self.root.update_idletasks()
        x = self.root.winfo_x() + (self.root.winfo_width() - 460) // 2
        y = self.root.winfo_y() + (self.root.winfo_height() - 210) // 2
        dialog.geometry(f"+{x}+{y}")
        tk.Label(dialog, text=self._t("autostart_title"),
                 font=("Consolas", 14, "bold"), fg=ACCENT_BLUE, bg=BG_PANEL).pack(pady=(18, 6))
        tk.Label(dialog,
                 text=self._t("autostart_question"),
                 font=("Consolas", 11), fg=TEXT_MAIN, bg=BG_PANEL, wraplength=400).pack(pady=8)
        btn_row = tk.Frame(dialog, bg=BG_PANEL)
        btn_row.pack(pady=14)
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
        ctk.CTkButton(btn_row, text=self._t("autostart_yes"),
                      font=("Consolas", 11, "bold"), fg_color=ACCENT_DIM,
                      hover_color=ACCENT_BLUE, text_color=TEXT_MAIN,
                      width=200, height=36, command=on_yes).pack(side="left", padx=8)
        ctk.CTkButton(btn_row, text=self._t("autostart_no"),
                      font=("Consolas", 11), fg_color="#1A0A0A",
                      hover_color="#3A1010", text_color="#AA6655",
                      width=160, height=36, command=on_no).pack(side="left", padx=8)

    def _setup_autostart(self):
        try:
            project_dir  = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            launcher_pyw = os.path.join(project_dir, "launch_jarvis.pyw")
            icon_path    = os.path.join(project_dir, "assets", "jarvis_icon.ico")
            startup_paths = [
                os.path.join(os.environ.get('APPDATA', ''),
                             r"Microsoft\Windows\Start Menu\Programs\Startup"),
            ]
            import subprocess, sys as _sys
            pythonw = _sys.executable.replace("python.exe", "pythonw.exe")
            if not os.path.exists(pythonw):
                pythonw = _sys.executable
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
            self._append_log("[AUTOSTART] Installed! It will be active at Windows startup.", "ok")
        except Exception as e:
            self._append_log(f"[AUTOSTART ERROR] {e}", "error")

    # ─────────────────────────────────────────────────────────────────────────
    # STATUS UPDATE
    # ─────────────────────────────────────────────────────────────────────────
    def _update_status(self, status: str):
        self._status = status.upper()
        
        # Translate for display
        status_key = status.lower().replace(" ", "_").replace("⌨_", "").replace("🎙_", "")
        display_text = self._t(status_key)
        
        # If it wasn't translated (same as key), just use the original status
        if display_text == status_key:
            display_text = status
            
        # Determine status indicator color
        status_upper = status.upper()
        if "RECORD" in status_upper:
            fg_color = "#FF6B35"  # Orange/Amber
        elif "TRANSCRIB" in status_upper:
            fg_color = "#FFD700"  # Gold/Yellow
        elif "THINK" in status_upper or "PROCESS" in status_upper:
            fg_color = "#A855F7"  # Purple/Cyan
        elif "LISTEN" in status_upper:
            fg_color = "#00C8FF"  # Cyan/Blue
        elif "READY" in status_upper:
            fg_color = "#00E87A"  # Green
        else:
            fg_color = ACCENT_BLUE

        self.root.after(0, lambda: self.status_lbl.configure(text=f"● {display_text}", fg=fg_color))
        if "FOCUS" in status:
            self.bring_to_front()
        if status.upper() in ("KAPATILIYOR", "SHUTTING DOWN", "CLOSING"):
            self.root.after(800, self._on_close)

    def bring_to_front(self):
        try:
            target_title = "J.A.R.V.I.S. — System Control Center"
            hwnd = win32gui.FindWindow(None, target_title)
            if hwnd:
                pyautogui.press('alt')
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
    # CLOSE / SHUTDOWN
    # ─────────────────────────────────────────────────────────────────────────
    def _on_close(self):
        # Re-entrant: request_shutdown() below echoes a "SHUTTING DOWN" status
        # back through _update_status(), which schedules _on_close() again.
        if self._closing:
            return
        self._closing = True
        self._running = False

        # Restore stdout first so engine shutdown logs go to the console instead
        # of Tk widgets that are about to be destroyed.
        try:
            sys.stdout = sys.__stdout__
        except Exception as e:
            logger.warning(f"stdout could not be restored: {e}")

        self._shutdown_engine()

        self._arm_force_exit(FORCE_EXIT_GRACE_S)
        self.root.destroy()

    def _shutdown_engine(self) -> bool:
        """Lets the engine thread close its subsystems before the process dies.

        Returns True if the engine reported a clean shutdown."""
        engine = self.engine
        if engine is None:
            return True

        # 1. Break the input loop: sets the shutdown flag and drops the
        #    "__SHUTDOWN__" sentinel into the input queue.
        try:
            engine.io_bridge.request_shutdown()
        except Exception as e:
            logger.warning(f"Shutdown signal could not be delivered: {e}")

        # 2. Preferred path — engine.start() falls through to engine.shutdown()
        #    and the thread's asyncio.run() returns.
        if self._engine_stopped.wait(ENGINE_SHUTDOWN_WAIT_S):
            logger.info("Engine shut down cleanly.")
            return True

        # 3. Fallback — the loop is parked somewhere that ignores the sentinel
        #    (a long STT listen, a running tool). Release the subsystems from
        #    here instead of killing the process with them still open.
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
        """Guarantees the process dies even if interpreter exit hangs.

        Cleanup has already run by this point, so a hard exit here is safe —
        unlike calling os._exit() before the engine had a chance to close.
        A normal exit wins the race and this daemon timer never fires."""
        def _kill():
            time.sleep(delay)
            logger.warning("Exit hung; forcing process termination.")
            os._exit(0)

        threading.Thread(target=_kill, daemon=True, name="jarvis-force-exit").start()

    def run(self):
        self.root.mainloop()


# ── Launcher ──────────────────────────────── ─────────────────────────────────
def launch_gui():
    app = JarvisInterface()
    app.run()


if __name__ == "__main__":
    launch_gui()