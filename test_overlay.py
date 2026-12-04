import sys
import os
import tempfile

sys.path.insert(0, r"C:\Users\dongh\.gemini\antigravity\scratch\MapleTimer\src")

import win32gui
from PyQt6.QtWidgets import QApplication, QWidget
from config import ConfigManager, DEFAULT_CONFIG
from overlay import (
    compute_overlay_scale,
    compute_overlay_position,
    is_rect_occluded_above,
    TimerOverlayWindow,
    DesktopTimerOverlayWindow,
    MultiScreenOverlayManager,
)
from timer_engine import TimerEngine
from sound_manager import SoundManager
from hotkey_manager import ReadOnlyHotkeyManager
from gui import MainWindow


def run_tests():
    # 1. Verify defaults for both overlays
    assert DEFAULT_CONFIG["timer_overlay_enabled"] is True
    assert DEFAULT_CONFIG["timer_overlay_edge"] == "top"
    assert DEFAULT_CONFIG["timer_overlay_align"] == "center"
    assert DEFAULT_CONFIG["desktop_overlay_enabled"] is True
    assert DEFAULT_CONFIG["desktop_overlay_edge"] == "top"
    assert DEFAULT_CONFIG["desktop_overlay_align"] == "center"

    # 2. Verify compact scale vs normal scale
    s_game = compute_overlay_scale(1920, 1080, 1.0)
    s_desk = compute_overlay_scale(1920, 1080, 0.62)
    assert s_game == 1.0
    assert abs(s_desk - 0.62) < 1e-6
    print(f"1080p scales: game={s_game:.2f}, desktop_mini={s_desk:.2f}")

    app = QApplication([])

    # 3. Live Win32 Z-order occlusion test (simulating MapleStory covered by Browser)
    game_win = QWidget()
    game_win.setGeometry(200, 200, 400, 300)
    game_win.show()

    cover_win = QWidget()
    cover_win.setGeometry(200, 200, 400, 300)
    cover_win.show()
    cover_win.raise_()
    app.processEvents()

    game_hwnd = int(game_win.winId())
    gl, gt, gr, gb = win32gui.GetWindowRect(game_hwnd)
    ov_rect = (gl + 150, gt + 20, gl + 250, gt + 60)

    occluded_when_covered = is_rect_occluded_above(game_hwnd, ov_rect)
    print("Occluded when browser covers game:", occluded_when_covered)
    assert occluded_when_covered is True, "Expected occlusion=True when cover_win is on top"

    # Move cover_win away (e.g., to another part of screen)
    cover_win.move(900, 200)
    app.processEvents()
    occluded_when_side = is_rect_occluded_above(game_hwnd, ov_rect)
    print("Occluded when browser moved aside:", occluded_when_side)
    assert occluded_when_side is False, "Expected occlusion=False when cover_win does not overlap"

    # Hide cover_win
    cover_win.hide()
    game_win.close()
    cover_win.close()

    # 4. Full GUI + both overlays integration test
    with tempfile.TemporaryDirectory() as td:
        cfg = ConfigManager(os.path.join(td, "test_config.json"))
        snd = SoundManager()
        ov_mgr = MultiScreenOverlayManager()
        timer_ov = TimerOverlayWindow()
        desk_ov = DesktopTimerOverlayWindow(game_overlay=timer_ov)
        hk = ReadOnlyHotkeyManager(target_hotkey="right")
        te = TimerEngine(duration_seconds=15.0, overlap_action="restart")
        win = MainWindow(cfg, hk, te, snd, ov_mgr, timer_ov, desk_ov)

        # Defaults loaded into UI
        assert win.chk_timer_overlay_enabled.isChecked() is True
        assert win.radio_edge_top.isChecked() is True
        assert win.radio_align_center.isChecked() is True

        assert win.chk_desktop_overlay_enabled.isChecked() is True
        assert win.radio_desktop_edge_top.isChecked() is True
        assert win.radio_desktop_align_center.isChecked() is True

        # Switch desktop overlay to bottom-right
        win.radio_desktop_edge_bottom.setChecked(True)
        win.radio_desktop_align_right.setChecked(True)
        assert win.cfg.get("desktop_overlay_edge") == "bottom"
        assert win.cfg.get("desktop_overlay_align") == "right"

        # Switch desktop overlay to left edge and verify label updates
        win.radio_desktop_edge_left.setChecked(True)
        assert win.radio_desktop_align_left.text() == "좌측 (상단)"

        # Verify compact rendering size < game overlay rendering size
        m_game = timer_ov._compute_metrics(1.0)
        m_desk = desk_ov._compute_metrics(0.62)
        print(f"Box size at 1080p: game={m_game['box_w']}x{m_game['box_h']} ({m_game['font_px']}px), "
              f"desktop_mini={m_desk['box_w']}x{m_desk['box_h']} ({m_desk['font_px']}px)")
        assert m_desk["box_w"] < m_game["box_w"] and m_desk["box_h"] < m_game["box_h"]

        # Simultaneous operation check: desktop overlay stays visible even when game overlay is active
        timer_ov._track_timer.stop()
        timer_ov._set_game_visible_state(True)
        app.processEvents()
        assert desk_ov.isVisible() is True

        timer_ov._set_game_visible_state(False)
        app.processEvents()
        assert desk_ov.isVisible() is True

        # Timer state syncs to both overlays
        te.start()
        assert timer_ov._state == "running" and desk_ov._state == "running"
        te.stop()
        assert timer_ov._state == "stopped" and desk_ov._state == "stopped"

        hk.stop_hook()
        ov_mgr.stop_all()
        timer_ov.stop()
        desk_ov.stop()
        win.tray_icon.hide()
        win.close()

    print("ALL OCCLUSION + DESKTOP MINI OVERLAY TESTS PASSED!")


if __name__ == "__main__":
    run_tests()
