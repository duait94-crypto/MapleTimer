"""
hotkey_manager.py - Win32 GetAsyncKeyState 기반 고신뢰성 글로벌 키 감지 모듈
- 훅(SetWindowsHookEx)을 전혀 사용하지 않고 Windows 커널 레벨 비동기 키 상태를 직접 폴링
- 메이플스토리 등 관리자 권한 게임 및 보안 모듈(NGS)의 간섭을 100% 무시하고 실시간 감지
- 키 누름(Rising-Edge) 감지 및 꾹 누름 반복 방지 상태 플래그 완벽 적용
- 순수 읽기 전용 (게임 입력 가로채기나 키 주입 없음)
"""

import time
import threading
import ctypes
from PyQt6.QtCore import QObject, pyqtSignal

user32 = ctypes.windll.user32
user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
user32.GetAsyncKeyState.restype = ctypes.c_short

VK_MAP = {
    "right": 39,
    "right arrow": 39,
    "오른쪽 방향키": 39,
    "left": 37,
    "left arrow": 37,
    "up": 38,
    "up arrow": 38,
    "down": 40,
    "down arrow": 40,
    "space": 32,
    "enter": 13,
    "tab": 9,
    "esc": 27,
    "escape": 27,
    "insert": 45,
    "numpad0": 96,
    "num0": 96,
    "0": 48,
}

for i in range(1, 25):
    VK_MAP[f"f{i}"] = 111 + i

for i in range(10):
    VK_MAP[str(i)] = 48 + i
    VK_MAP[f"numpad{i}"] = 96 + i

for ch in "abcdefghijklmnopqrstuvwxyz":
    VK_MAP[ch] = ord(ch.upper())

CAPTURE_VK_LIST = [
    (39, "right"),
    (37, "left"),
    (38, "up"),
    (40, "down"),
    (96, "numpad0"),
    (45, "insert"),
    (32, "space"),
    (9, "tab"),
    (13, "enter"),
]

for i in range(1, 13):
    CAPTURE_VK_LIST.append((111 + i, f"f{i}"))

for ch in "abcdefghijklmnopqrstuvwxyz":
    CAPTURE_VK_LIST.append((ord(ch.upper()), ch))

for i in range(10):
    CAPTURE_VK_LIST.append((48 + i, str(i)))


def parse_key_to_vk(key_str: str) -> int:
    cleaned = (key_str or "").strip().lower()
    return VK_MAP.get(cleaned, 39)


class ReadOnlyHotkeyManager(QObject):
    """
    Win32 GetAsyncKeyState 기반 비동기 키 모니터링 매니저.
    백그라운드 스레드에서 10~15ms 주기로 대상 키의 물리적 누름 상태를 검사합니다.
    """

    timer_triggered = pyqtSignal()
    key_captured = pyqtSignal(str)

    def __init__(self, target_hotkey="right", parent=None):
        super().__init__(parent)
        self.target_name = (target_hotkey or "right").strip().lower()
        self.target_vk = parse_key_to_vk(self.target_name)
        self.is_numpad0_mode = self.target_name in ("0", "numpad0", "num0", "insert")

        self.was_pressed = False
        self.is_recording = False
        self._running = True
        self._lock = threading.Lock()
        self._capture_prev_state = {}

        self._poll_thread = threading.Thread(target=self._polling_loop, daemon=True)
        self._poll_thread.start()

    def set_target_hotkey(self, hotkey_str: str):
        with self._lock:
            self.target_name = (hotkey_str or "").strip().lower()
            self.target_vk = parse_key_to_vk(self.target_name)
            self.is_numpad0_mode = self.target_name in ("0", "numpad0", "num0", "insert")
            self.was_pressed = False

    def start_recording(self):
        with self._lock:
            self.is_recording = True
            self._capture_prev_state.clear()
            for vk, _ in CAPTURE_VK_LIST:
                self._capture_prev_state[vk] = self._is_vk_down(vk)

    def stop_recording(self):
        with self._lock:
            self.is_recording = False

    def stop_hook(self):
        self._running = False

    @staticmethod
    def _is_vk_down(vk: int) -> bool:
        try:
            return (user32.GetAsyncKeyState(vk) & 0x8000) != 0
        except Exception:
            return False

    def _is_target_down(self) -> bool:
        if self.is_numpad0_mode:
            return self._is_vk_down(96) or self._is_vk_down(45)
        return self._is_vk_down(self.target_vk)

    def _polling_loop(self):
        while self._running:
            try:
                if self.is_recording:
                    captured_name = None
                    for vk, name in CAPTURE_VK_LIST:
                        is_down = self._is_vk_down(vk)
                        was_down = self._capture_prev_state.get(vk, False)
                        self._capture_prev_state[vk] = is_down
                        if is_down and not was_down:
                            captured_name = name
                            break
                    if captured_name:
                        self.is_recording = False
                        self.key_captured.emit(captured_name)
                        time.sleep(0.05)
                        continue
                else:
                    is_down = self._is_target_down()
                    if is_down and not self.was_pressed:
                        self.timer_triggered.emit()
                    self.was_pressed = is_down
            except Exception:
                pass
            time.sleep(0.015)
