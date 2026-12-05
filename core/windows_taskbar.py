"""
Windows Görev Çubuğu Uygulama Kimliği (AppUserModelID) Yardımcısı.
Pythonw.exe ile açılan GUI pencerelerinin görev çubuğunda Python ikonu yerine
uygulamanın kendi ikonunu göstermesini sağlar.
"""

import os
import ctypes
import logging

logger = logging.getLogger("JARVIS.Taskbar")


def set_app_user_model_id(app_id: str = "JARVIS.CognitiveOS.Desktop") -> bool:
    """Windows üzerinde süreç için özel AppUserModelID atar."""
    if os.name != "nt":
        return False
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_id)
        return True
    except Exception as e:
        logger.debug(f"AppUserModelID atanamadı: {e}")
        return False
