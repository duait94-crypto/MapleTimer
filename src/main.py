"""
main.py - 글로벌 단축키 화면 테두리 점등 & 사운드 타이머 프로그램 진입점
- 관리자 권한(UAC) 자동 점검 및 승인 (메이플스토리 UIPI 권한 장벽 해결)
- Win32 GetAsyncKeyState 기반 무간섭 키 감지
- High DPI 완벽 대응, 테두리 점등, 사운드 알림 및 메이플스토리 인게임 타이머 오버레이
"""

import sys
import os
import ctypes


def is_admin() -> bool:
    try:
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except Exception:
        return False


def ensure_admin_rights():
    """관리자 권한이 아닌 경우 자동으로 UAC 승인 창을 띄워 권한 상승 재실행"""
    if not is_admin():
        try:
            params = " ".join([f'"{arg}"' for arg in sys.argv[1:]])
            if getattr(sys, "frozen", False):
                exe = sys.executable
                ret = ctypes.windll.shell32.ShellExecuteW(
                    None, "runas", exe, params, None, 1
                )
            else:
                exe = sys.executable
                script = os.path.abspath(sys.argv[0])
                cmd_params = f'"{script}" {params}'.strip()
                ret = ctypes.windll.shell32.ShellExecuteW(
                    None, "runas", exe, cmd_params, None, 1
                )
            if ret > 32:
                sys.exit(0)
        except Exception as e:
            print(f"[Admin] 관리자 권한 상승 실패: {e}")


if "--no-uac" not in sys.argv:
    ensure_admin_rights()

os.environ["QT_AUTO_SCREEN_SCALE_FACTOR"] = "1"
os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "1"

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


def get_base_dir() -> str:
    """실행 파일(.exe) 또는 스크립트가 위치한 실제 디렉터리 경로 반환"""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon

from config import ConfigManager
from sound_manager import SoundManager
from overlay import MultiScreenOverlayManager, TimerOverlayWindow, DesktopTimerOverlayWindow
from hotkey_manager import ReadOnlyHotkeyManager
from timer_engine import TimerEngine
from gui import MainWindow


def main():
    if hasattr(Qt.HighDpiScaleFactorRoundingPolicy, "PassThrough"):
        QApplication.setHighDpiScaleFactorRoundingPolicy(
            Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
        )

    app = QApplication(sys.argv)
    app.setApplicationName("MapleTimer")
    app.setQuitOnLastWindowClosed(True)

    icon_path = os.path.join(get_base_dir(), "app_icon.ico")
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))

    config_mgr = ConfigManager()
    sound_mgr = SoundManager()
    overlay_mgr = MultiScreenOverlayManager()
    timer_overlay = TimerOverlayWindow()
    desktop_overlay = DesktopTimerOverlayWindow(game_overlay=timer_overlay)

    target_hotkey = config_mgr.get("hotkey", "right")
    hotkey_mgr = ReadOnlyHotkeyManager(target_hotkey=target_hotkey)

    duration = config_mgr.get("timer_seconds", 15.0)
    overlap = config_mgr.get("overlap_action", "restart")
    timer_engine = TimerEngine(
        duration_seconds=duration,
        overlap_action=overlap,
    )

    main_window = MainWindow(
        config_manager=config_mgr,
        hotkey_manager=hotkey_mgr,
        timer_engine=timer_engine,
        sound_manager=sound_mgr,
        overlay_manager=overlay_mgr,
        timer_overlay=timer_overlay,
        desktop_overlay=desktop_overlay,
    )
    main_window.show()

    def on_app_exit():
        hotkey_mgr.stop_hook()
        overlay_mgr.stop_all()
        timer_overlay.stop()
        desktop_overlay.stop()

    app.aboutToQuit.connect(on_app_exit)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
