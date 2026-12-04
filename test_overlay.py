import sys
import os
import tempfile

sys.path.insert(0, r"C:\Users\dongh\.gemini\antigravity\scratch\MapleTimer\src")

from PyQt6.QtWidgets import QApplication
from config import ConfigManager, DEFAULT_CONFIG
from overlay import (
    compute_overlay_scale,
    compute_overlay_position,
    DesktopTimerOverlayWindow,
    MultiScreenOverlayManager,
)
from timer_engine import TimerEngine
from sound_manager import SoundManager
from hotkey_manager import ReadOnlyHotkeyManager
from gui import MainWindow


def run_tests():
    # 1. Verify no game-targeting or OpenProcess APIs exist in overlay.py
    overlay_src = open(r"C:\Users\dongh\.gemini\antigravity\scratch\MapleTimer\src\overlay.py", encoding="utf-8").read()
    for forbidden in ("OpenProcess", "EnumWindows", "MapleStoryClass", "maplestory.exe", "QueryFullProcessImageName"):
        assert forbidden not in overlay_src, f"Forbidden API/target found in overlay.py: {forbidden}"

    # 2. Verify defaults
    assert DEFAULT_CONFIG["desktop_overlay_enabled"] is True
    assert DEFAULT_CONFIG["desktop_overlay_edge"] == "top"
    assert DEFAULT_CONFIG["desktop_overlay_align"] == "center"
    assert DEFAULT_CONFIG["desktop_overlay_size"] == "mini"

    # 3. Verify scaling across resolutions and sizes
    for w, h in [(800, 600), (1366, 768), (1920, 1080), (2560, 1440), (3840, 2160)]:
        s_mini = compute_overlay_scale(w, h, 0.62)
        s_norm = compute_overlay_scale(w, h, 1.0)
        assert s_mini <= s_norm
        for edge in ("top", "bottom", "left", "right"):
            for align in ("left", "center", "right"):
                x, y = compute_overlay_position(0, 0, w, h, 80, 40, edge, align, 10)
                assert 0 <= x <= w - 80 and 0 <= y <= h - 40

    # 4. Full GUI + DesktopTimerOverlayWindow integration test
    app = QApplication([])
    with tempfile.TemporaryDirectory() as td:
        cfg = ConfigManager(os.path.join(td, "test_config.json"))
        snd = SoundManager()
        ov_mgr = MultiScreenOverlayManager()
        desk_ov = DesktopTimerOverlayWindow()
        hk = ReadOnlyHotkeyManager(target_hotkey="right")
        te = TimerEngine(duration_seconds=15.0, overlap_action="restart")
        win = MainWindow(cfg, hk, te, snd, ov_mgr, desk_ov)

        assert win.chk_desktop_overlay_enabled.isChecked() is True
        assert win.radio_desktop_edge_top.isChecked() is True
        assert win.radio_desktop_align_center.isChecked() is True
        assert win.radio_desktop_size_mini.isChecked() is True

        # Switch to normal size and verify larger box
        m_mini = desk_ov._compute_metrics(0.62)
        win.radio_desktop_size_normal.setChecked(True)
        assert win.cfg.get("desktop_overlay_size") == "normal"
        m_norm = desk_ov._compute_metrics(1.0)
        assert m_norm["box_w"] > m_mini["box_w"]

        # Switch edge & align
        win.radio_desktop_edge_left.setChecked(True)
        assert win.radio_desktop_align_left.text() == "좌측 (상단)"
        win.radio_desktop_edge_bottom.setChecked(True)
        win.radio_desktop_align_right.setChecked(True)
        assert win.cfg.get("desktop_overlay_edge") == "bottom"
        assert win.cfg.get("desktop_overlay_align") == "right"

        # Timer state sync
        te.start()
        assert desk_ov._state == "running"
        te.stop()
        assert desk_ov._state == "stopped"

        hk.stop_hook()
        ov_mgr.stop_all()
        desk_ov.stop()
        win.tray_icon.hide()
        win.close()

    print("ALL PURE OS OVERLAY & POLICY COMPLIANCE TESTS PASSED!")


if __name__ == "__main__":
    run_tests()
