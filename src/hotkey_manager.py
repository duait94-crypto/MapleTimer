"""
hotkey_manager.py - Win32 GetAsyncKeyState 기반 고신뢰성 글로벌 키 감지 모듈
- 훅(SetWindowsHookEx)을 전혀 사용하지 않고 Windows 커널 레벨 비동기 키 상태를 직접 폴링
- 키 누름(Rising-Edge) 감지 및 꾹 누름 반복 방지 상태 플래그 완벽 적용
- 일반 키, 특수키(Ctrl/Alt/Shift/Tab/CapsLock 등), 텐키(Numpad 전체), 기호키, 조합키(ctrl+q 등) 지원
- 순수 읽기 전용 (입력 가로채기나 키 주입 없음)
"""

import time
import threading
import ctypes
from PyQt6.QtCore import QObject, pyqtSignal

user32 = ctypes.windll.user32
user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
user32.GetAsyncKeyState.restype = ctypes.c_short

# 단일 키 이름 -> Win32 Virtual-Key 코드(또는 다중 VK 튜플) 매핑
VK_MAP = {
    # 방향키
    "right": (0x27,),
    "right arrow": (0x27,),
    "오른쪽 방향키": (0x27,),
    "left": (0x25,),
    "left arrow": (0x25,),
    "왼쪽 방향키": (0x25,),
    "up": (0x26,),
    "up arrow": (0x26,),
    "위쪽 방향키": (0x26,),
    "down": (0x28,),
    "down arrow": (0x28,),
    "아래쪽 방향키": (0x28,),

    # 수정자(특수) 키 — 좌/우 공용 및 좌/우 구분 모두 지원
    "ctrl": (0xA2, 0xA3, 0x11),
    "control": (0xA2, 0xA3, 0x11),
    "lctrl": (0xA2,),
    "left ctrl": (0xA2,),
    "rctrl": (0xA3,),
    "right ctrl": (0xA3,),

    "alt": (0xA4, 0xA5, 0x12),
    "menu": (0x5D,),
    "apps": (0x5D,),
    "lalt": (0xA4,),
    "left alt": (0xA4,),
    "ralt": (0xA5,),
    "right alt": (0xA5,),

    "shift": (0xA0, 0xA1, 0x10),
    "lshift": (0xA0,),
    "left shift": (0xA0,),
    "rshift": (0xA1,),
    "right shift": (0xA1,),

    "win": (0x5B, 0x5C),
    "lwin": (0x5B,),
    "rwin": (0x5C,),

    # 주요 특수 / 제어 / 편집 / 탐색 키
    "tab": (0x09,),
    "capslock": (0x14,),
    "caps": (0x14,),
    "caps lock": (0x14,),
    "space": (0x20,),
    "spacebar": (0x20,),
    "enter": (0x0D,),
    "return": (0x0D,),
    "backspace": (0x08,),
    "back": (0x08,),
    "bs": (0x08,),
    "esc": (0x1B,),
    "escape": (0x1B,),
    "insert": (0x2D,),
    "ins": (0x2D,),
    "delete": (0x2E,),
    "del": (0x2E,),
    "home": (0x24,),
    "end": (0x23,),
    "pageup": (0x21,),
    "pgup": (0x21,),
    "page up": (0x21,),
    "pagedown": (0x22,),
    "pgdn": (0x22,),
    "page down": (0x22,),
    "printscreen": (0x2C,),
    "prtsc": (0x2C,),
    "scrolllock": (0x91,),
    "pause": (0x13,),
    "numlock": (0x90,),

    # 한글 키보드 전용 키 (한/영, 한자)
    "hangul": (0x15,),
    "한영": (0x15,),
    "hanja": (0x19,),
    "한자": (0x19,),

    # 텐키(Numpad) 연산자 키
    "numpad*": (0x6A,),
    "num*": (0x6A,),
    "multiply": (0x6A,),
    "numpad+": (0x6B,),
    "num+": (0x6B,),
    "add": (0x6B,),
    "numpad-": (0x6D,),
    "num-": (0x6D,),
    "subtract": (0x6D,),
    "numpad.": (0x6E,),
    "num.": (0x6E,),
    "decimal": (0x6E,),
    "numpad/": (0x6F,),
    "num/": (0x6F,),
    "divide": (0x6F,),

    # 기호 / OEM 키
    "`": (0xC0,),
    "~": (0xC0,),
    "tilde": (0xC0,),
    "grave": (0xC0,),
    "-": (0xBD,),
    "minus": (0xBD,),
    "=": (0xBB,),
    "equal": (0xBB,),
    "[": (0xDB,),
    "lbracket": (0xDB,),
    "]": (0xDD,),
    "rbracket": (0xDD,),
    "\\": (0xDC,),
    "backslash": (0xDC,),
    ";": (0xBA,),
    "semicolon": (0xBA,),
    "'": (0xDE,),
    "quote": (0xDE,),
    ",": (0xBC,),
    "comma": (0xBC,),
    ".": (0xBE,),
    "period": (0xBE,),
    "/": (0xBF,),
    "slash": (0xBF,),
}

# F1 ~ F24
for i in range(1, 25):
    VK_MAP[f"f{i}"] = (0x6F + i,)

# 상단 숫자키 0~9 및 텐키(Numpad) 0~9
for i in range(10):
    VK_MAP[str(i)] = (0x30 + i,)
    VK_MAP[f"numpad{i}"] = (0x60 + i,)
    VK_MAP[f"num{i}"] = (0x60 + i,)

# 알파벳 A~Z
for ch in "abcdefghijklmnopqrstuvwxyz":
    VK_MAP[ch] = (ord(ch.upper()),)


# '키 감지 등록' 시 감지할 전체 키보드 VK 목록 (중복 일반 수정자 0x10/0x11/0x12 제외하고 좌/우 개별 코드 사용)
CAPTURE_VK_LIST = [
    # 수정자 및 특수키
    (0xA2, "lctrl"),
    (0xA3, "rctrl"),
    (0xA4, "lalt"),
    (0xA5, "ralt"),
    (0xA0, "lshift"),
    (0xA1, "rshift"),
    (0x09, "tab"),
    (0x14, "capslock"),
    (0x1B, "esc"),
    (0x20, "space"),
    (0x0D, "enter"),
    (0x08, "backspace"),
    (0x2D, "insert"),
    (0x2E, "delete"),
    (0x24, "home"),
    (0x23, "end"),
    (0x21, "pageup"),
    (0x22, "pagedown"),
    (0x2C, "printscreen"),
    (0x91, "scrolllock"),
    (0x13, "pause"),
    (0x90, "numlock"),
    (0x15, "hangul"),
    (0x19, "hanja"),
    (0x5B, "lwin"),
    (0x5C, "rwin"),
    (0x5D, "menu"),
    # 방향키
    (0x27, "right"),
    (0x25, "left"),
    (0x26, "up"),
    (0x28, "down"),
    # 텐키(Numpad) 전체 (0~9 + 연산자)
    (0x60, "numpad0"),
    (0x61, "numpad1"),
    (0x62, "numpad2"),
    (0x63, "numpad3"),
    (0x64, "numpad4"),
    (0x65, "numpad5"),
    (0x66, "numpad6"),
    (0x67, "numpad7"),
    (0x68, "numpad8"),
    (0x69, "numpad9"),
    (0x6A, "numpad*"),
    (0x6B, "numpad+"),
    (0x6D, "numpad-"),
    (0x6E, "numpad."),
    (0x6F, "numpad/"),
    # 기호 / OEM 키
    (0xC0, "`"),
    (0xBD, "-"),
    (0xBB, "="),
    (0xDB, "["),
    (0xDD, "]"),
    (0xDC, "\\"),
    (0xBA, ";"),
    (0xDE, "'"),
    (0xBC, ","),
    (0xBE, "."),
    (0xBF, "/"),
]

# F1 ~ F24
for i in range(1, 25):
    CAPTURE_VK_LIST.append((0x6F + i, f"f{i}"))

# 알파벳 a ~ z
for ch in "abcdefghijklmnopqrstuvwxyz":
    CAPTURE_VK_LIST.append((ord(ch.upper()), ch))

# 상단 숫자키 0 ~ 9
for i in range(10):
    CAPTURE_VK_LIST.append((0x30 + i, str(i)))


def parse_hotkey_to_vk_groups(hotkey_str: str):
    """
    단축키 문자열을 VK 그룹 리스트로 파싱.
    - 단일 키: 'capslock' -> [(0x14,)], 'ctrl' -> [(0xA2, 0xA3, 0x11)], 'numpad+' -> [(0x6B,)]
    - 조합 키: 'ctrl+q' -> [(0xA2, 0xA3, 0x11), (0x51,)], 'shift+numpad+' -> [(0xA0, 0xA1, 0x10), (0x6B,)]
    인식할 수 없는 입력이면 기본값 [(0x27,)] (right) 반환.
    """
    cleaned = (hotkey_str or "").strip().lower()
    if not cleaned:
        return [(0x27,)]

    # 전체 문자열이 단일 키로 직접 매칭되면 바로 반환 (예: 'numpad+', 'num+', 'left ctrl')
    if cleaned in VK_MAP:
        return [VK_MAP[cleaned]]

    # 조합 키 파싱 ('+' 구분자, 단 끝의 'numpad+' / 'num+' 보존)
    normalized = cleaned.replace("numpad+", "add").replace("num+", "add")
    tokens = [t.strip() for t in normalized.split("+") if t.strip()]
    if not tokens:
        return [(0x27,)]

    groups = []
    for tok in tokens:
        if tok in VK_MAP:
            groups.append(VK_MAP[tok])
        else:
            return [(0x27,)]
    return groups


def parse_key_to_vk(key_str: str) -> int:
    """하위 호환용: 단일 키의 대표 VK 코드 반환"""
    groups = parse_hotkey_to_vk_groups(key_str)
    return groups[0][0]


class ReadOnlyHotkeyManager(QObject):
    """
    Win32 GetAsyncKeyState 기반 비동기 키 모니터링 매니저.
    백그라운드 스레드에서 15ms 주기로 대상 키(단일 키 또는 조합 키)의 물리적 누름 상태를 검사합니다.
    """

    timer_triggered = pyqtSignal()
    key_captured = pyqtSignal(str)

    def __init__(self, target_hotkey="right", parent=None):
        super().__init__(parent)
        self.target_name = (target_hotkey or "right").strip().lower()
        self.target_vk_groups = parse_hotkey_to_vk_groups(self.target_name)
        self.target_vk = self.target_vk_groups[0][0]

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
            self.target_vk_groups = parse_hotkey_to_vk_groups(self.target_name)
            self.target_vk = self.target_vk_groups[0][0]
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
        with self._lock:
            groups = list(self.target_vk_groups)
        return all(any(self._is_vk_down(vk) for vk in group) for group in groups)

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
