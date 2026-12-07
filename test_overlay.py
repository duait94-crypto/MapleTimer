import sys
import os
import tempfile

sys.path.insert(0, r"C:\Users\dongh\.gemini\antigravity\scratch\MapleTimer\src")

from PyQt6.QtWidgets import QApplication
from config import ConfigManager, DEFAULT_CONFIG
from overlay import (
    compute_overlay_scale,
    compute_overlay_position,
    select_target_screens,
    DesktopTimerOverlayWindow,
    MultiScreenDesktopOverlayManager,
    MultiScreenOverlayManager,
)
from timer_engine import TimerEngine
from sound_manager import SoundManager
from hotkey_manager import ReadOnlyHotkeyManager, parse_hotkey_to_vk_groups, CAPTURE_VK_LIST
from gui import MainWindow


def run_hotkey_tests():
    # Special / modifier keys
    assert parse_hotkey_to_vk_groups("ctrl") == [(0xA2, 0xA3, 0x11)]
    assert parse_hotkey_to_vk_groups("lctrl") == [(0xA2,)]
    assert parse_hotkey_to_vk_groups("rctrl") == [(0xA3,)]
    assert parse_hotkey_to_vk_groups("alt") == [(0xA4, 0xA5, 0x12)]
    assert parse_hotkey_to_vk_groups("lalt") == [(0xA4,)]
    assert parse_hotkey_to_vk_groups("ralt") == [(0xA5,)]
    assert parse_hotkey_to_vk_groups("shift") == [(0xA0, 0xA1, 0x10)]
    assert parse_hotkey_to_vk_groups("lshift") == [(0xA0,)]
    assert parse_hotkey_to_vk_groups("rshift") == [(0xA1,)]
    assert parse_hotkey_to_vk_groups("tab") == [(0x09,)]
    assert parse_hotkey_to_vk_groups("capslock") == [(0x14,)]
    assert parse_hotkey_to_vk_groups("backspace") == [(0x08,)]
    assert parse_hotkey_to_vk_groups("delete") == [(0x2E,)]
    assert parse_hotkey_to_vk_groups("home") == [(0x24,)]
    assert parse_hotkey_to_vk_groups("end") == [(0x23,)]
    assert parse_hotkey_to_vk_groups("pageup") == [(0x21,)]
    assert parse_hotkey_to_vk_groups("pagedown") == [(0x22,)]
    assert parse_hotkey_to_vk_groups("hangul") == [(0x15,)]
    assert parse_hotkey_to_vk_groups("hanja") == [(0x19,)]
    assert parse_hotkey_to_vk_groups("`") == [(0xC0,)]

    # Full tenkey / numpad (0~9 + operators)
    for i in range(10):
        assert parse_hotkey_to_vk_groups(f"numpad{i}") == [(0x60 + i,)]
        assert parse_hotkey_to_vk_groups(f"num{i}") == [(0x60 + i,)]
        assert parse_hotkey_to_vk_groups(str(i)) == [(0x30 + i,)]
    assert parse_hotkey_to_vk_groups("numpad*") == [(0x6A,)]
    assert parse_hotkey_to_vk_groups("numpad+") == [(0x6B,)]
    assert parse_hotkey_to_vk_groups("numpad-") == [(0x6D,)]
    assert parse_hotkey_to_vk_groups("numpad.") == [(0x6E,)]
    assert parse_hotkey_to_vk_groups("numpad/") == [(0x6F,)]

    # Combo hotkeys
    assert parse_hotkey_to_vk_groups("ctrl+q") == [(0xA2, 0xA3, 0x11), (0x51,)]
    assert parse_hotkey_to_vk_groups("alt+numpad1") == [(0xA4, 0xA5, 0x12), (0x61,)]
    assert parse_hotkey_to_vk_groups("shift+numpad+") == [(0xA0, 0xA1, 0x10), (0x6B,)]

    # Capture list coverage check
    captured_names = {name for _, name in CAPTURE_VK_LIST}
    for req in (
        "lctrl", "rctrl", "lalt", "ralt", "lshift", "rshift",
        "tab", "capslock", "esc", "backspace", "delete", "home", "end",
        "pageup", "pagedown", "numlock", "hangul", "hanja", "`",
        "numpad0", "numpad1", "numpad5", "numpad9", "numpad+", "numpad-", "numpad*", "numpad/", "numpad.",
    ):
        assert req in captured_names, f"Missing from CAPTURE_VK_LIST: {req}"
    print(f"Hotkey tests passed! ({len(CAPTURE_VK_LIST)} capturable keys)")


def run_tests():
    run_hotkey_tests()
    # 1. Verify no game-targeting or OpenProcess APIs exist in overlay.py
    overlay_src = open(r"C:\Users\dongh\.gemini\antigravity\scratch\MapleTimer\src\overlay.py", encoding="utf-8").read()
    for forbidden in ("OpenProcess", "EnumWindows", "MapleStoryClass", "maplestory.exe", "QueryFullProcessImageName"):
        assert forbidden not in overlay_src, f"Forbidden API/target found in overlay.py: {forbidden}"

    # 2. Verify defaults
    assert DEFAULT_CONFIG["desktop_overlay_enabled"] is True
    assert DEFAULT_CONFIG["desktop_overlay_edge"] == "top"
    assert DEFAULT_CONFIG["desktop_overlay_align"] == "center"
    assert DEFAULT_CONFIG["desktop_overlay_size"] == "mini"
    assert DEFAULT_CONFIG["desktop_overlay_monitors"] == "primary"

    # 2b. Verify multi-monitor target selection logic
    fake_screens = ["M1", "M2", "M3"]
    assert select_target_screens(fake_screens, "M1", "all") == ["M1", "M2", "M3"]
    assert select_target_screens(fake_screens, "M1", "primary") == ["M1"]
    assert select_target_screens(fake_screens, "M1", "secondary") == ["M2", "M3"]
    assert select_target_screens(fake_screens, "M1", "screen:0") == ["M1"]
    assert select_target_screens(fake_screens, "M1", "screen:1") == ["M2"]
    assert select_target_screens(fake_screens, "M1", "screen:2") == ["M3"]
    assert select_target_screens(fake_screens, "M1", "screen:99") == ["M1"]
    assert select_target_screens(["M1"], "M1", "secondary") == []
    print("Multi-monitor selection tests passed!")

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
        desk_ov = MultiScreenDesktopOverlayManager()
        hk = ReadOnlyHotkeyManager(target_hotkey="right")
        te = TimerEngine(duration_seconds=15.0, overlap_action="restart")
        win = MainWindow(cfg, hk, te, snd, ov_mgr, desk_ov)

        assert win.chk_desktop_overlay_enabled.isChecked() is True
        assert win.radio_desktop_edge_top.isChecked() is True
        assert win.radio_desktop_align_center.isChecked() is True
        assert win.radio_desktop_size_mini.isChecked() is True
        assert win._get_selected_desktop_monitors() == "primary"

        # Switch target monitor modes via combo
        idx_all = win.combo_desktop_monitors.findData("all")
        assert idx_all >= 0
        win.combo_desktop_monitors.setCurrentIndex(idx_all)
        assert win.cfg.get("desktop_overlay_monitors") == "all"

        idx_sub = win.combo_desktop_monitors.findData("secondary")
        assert idx_sub >= 0
        win.combo_desktop_monitors.setCurrentIndex(idx_sub)
        assert win.cfg.get("desktop_overlay_monitors") == "secondary"

        idx_s0 = win.combo_desktop_monitors.findData("screen:0")
        assert idx_s0 >= 0
        win.combo_desktop_monitors.setCurrentIndex(idx_s0)
        assert win.cfg.get("desktop_overlay_monitors") == "screen:0"

        # Switch to normal size and verify larger box
        first_ov = desk_ov.overlays[0][1]
        m_mini = first_ov._compute_metrics(0.62)
        win.radio_desktop_size_normal.setChecked(True)
        assert win.cfg.get("desktop_overlay_size") == "normal"
        m_norm = first_ov._compute_metrics(1.0)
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
        assert desk_ov._state == "running" and first_ov._state == "running"
        te.stop()
        assert desk_ov._state == "stopped" and first_ov._state == "stopped"

        hk.stop_hook()
        ov_mgr.stop_all()
        desk_ov.stop()
        win.tray_icon.hide()
        win.close()

    print("ALL PURE OS OVERLAY & POLICY COMPLIANCE TESTS PASSED!")


if __name__ == "__main__":
    run_tests()
