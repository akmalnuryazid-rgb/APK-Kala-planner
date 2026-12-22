"""
Peluncur aplikasi desktop Kala menggunakan pywebview + Flask.
Otomatis menjalankan server Flask lokal di latar belakang lalu membuka
tampilan Kala dalam jendela desktop tersendiri (tanpa tab browser),
lengkap dengan ikon khusus Kala di titlebar dan taskbar Windows.
"""
import inspect
import os
import socket
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

from werkzeug.serving import make_server

# Pastikan impor relatif di folder backend selalu bekerja dari direktori mana pun
BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import create_app

APP_TITLE = "Kala — Daily Schedule Dashboard"
APP_ICON_ICO = BACKEND_DIR / "kala.ico"
APP_ICON_PNG = BACKEND_DIR / "kala.png"


def _set_windows_app_id() -> None:
    """Pisahkan identitas taskbar Windows dari python.exe agar ikon Kala tampil."""
    if sys.platform != "win32":
        return
    try:
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            "kala.planner.desktop"
        )
    except Exception:
        pass


def _get_default_window_size() -> tuple[int, int]:
    """Sesuaikan tinggi jendela agar tidak tertutup taskbar laptop."""
    width, height = 450, 740
    if sys.platform == "win32":
        try:
            import ctypes
            from ctypes import wintypes

            rect = wintypes.RECT()
            SPI_GETWORKAREA = 0x0030
            if ctypes.windll.user32.SystemParametersInfoW(
                SPI_GETWORKAREA, 0, ctypes.byref(rect), 0
            ):
                work_h = rect.bottom - rect.top
                height = max(620, min(780, work_h - 40))
        except Exception:
            pass
    return width, height


def _apply_windows_window_icon(window_title: str, ico_path: Path) -> None:
    """Terapkan file kala.ico langsung ke HWND jendela (titlebar + taskbar Windows)."""
    if sys.platform != "win32" or not ico_path.exists():
        return
    try:
        import ctypes

        user32 = ctypes.windll.user32
        WM_SETICON = 0x0080
        ICON_SMALL = 0
        ICON_BIG = 1
        IMAGE_ICON = 1
        LR_LOADFROMFILE = 0x0010

        hwnd = 0
        for _ in range(40):
            hwnd = user32.FindWindowW(None, window_title)
            if hwnd:
                break
            time.sleep(0.1)

        if not hwnd:
            return

        hicon_big = user32.LoadImageW(
            0, str(ico_path), IMAGE_ICON, 256, 256, LR_LOADFROMFILE
        )
        hicon_small = user32.LoadImageW(
            0, str(ico_path), IMAGE_ICON, 32, 32, LR_LOADFROMFILE
        )
        if hicon_big:
            user32.SendMessageW(hwnd, WM_SETICON, ICON_BIG, hicon_big)
        if hicon_small:
            user32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, hicon_small)
    except Exception:
        pass


def _find_available_port(preferred: int = 5000) -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind(("127.0.0.1", preferred))
            return preferred
        except OSError:
            pass
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _wait_until_ready(url: str, timeout_sec: float = 8.0) -> bool:
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=1.0) as resp:
                if resp.status == 200:
                    return True
        except (urllib.error.URLError, OSError):
            time.sleep(0.15)
    return False


def main() -> None:
    try:
        import webview
    except ImportError:
        print(
            "Library 'pywebview' belum terpasang.\n"
            "Jalankan dulu perintah:\n"
            "  py -m pip install -r backend\\requirements.txt"
        )
        sys.exit(1)

    _set_windows_app_id()

    preferred_port = int(os.environ.get("PORT", "5000"))
    port = _find_available_port(preferred_port)

    try:
        flask_app = create_app()
    except Exception as exc:
        print(
            "Gagal memulai backend Kala.\n"
            f"Detail: {exc}\n\n"
            "Jika USE_MYSQL=true di backend/.env, pastikan MySQL di XAMPP sudah Start\n"
            "dan file backend/schema.sql sudah di-import di phpMyAdmin."
        )
        sys.exit(1)

    server = make_server("127.0.0.1", port, flask_app, threaded=True)
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()

    base_url = f"http://127.0.0.1:{port}"
    if not _wait_until_ready(f"{base_url}/api/health"):
        server.shutdown()
        print(f"Server lokal tidak merespons di {base_url}.")
        sys.exit(1)

    print(f"Kala Desktop berjalan di {base_url}")

    width, height = _get_default_window_size()
    try:
        win = webview.create_window(
            title=APP_TITLE,
            url=base_url,
            width=width,
            height=height,
            min_size=(380, 620),
            resizable=True,
            background_color="#172534",
        )

        # Terapkan ikon Kala segera setelah jendela Windows muncul
        if sys.platform == "win32" and APP_ICON_ICO.exists():
            icon_started = {"done": False}

            def _trigger_icon() -> None:
                if icon_started["done"]:
                    return
                icon_started["done"] = True
                threading.Thread(
                    target=_apply_windows_window_icon,
                    args=(APP_TITLE, APP_ICON_ICO),
                    daemon=True,
                ).start()

            win.events.shown += _trigger_icon

        start_kwargs: dict = {"debug": False}
        if "icon" in inspect.signature(webview.start).parameters:
            chosen_icon = APP_ICON_ICO if (sys.platform == "win32" and APP_ICON_ICO.exists()) else APP_ICON_PNG
            if chosen_icon.exists():
                start_kwargs["icon"] = str(chosen_icon)

        webview.start(**start_kwargs)
    finally:
        server.shutdown()


if __name__ == "__main__":
    main()
