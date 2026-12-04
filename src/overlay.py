"""
overlay.py - 화면 테두리 점등(Flash/Blink) 효과, 메이플스토리 인게임 타이머 오버레이,
및 윈도우 화면 미니 타이머 오버레이 모듈
Win32 클릭 스루, Z-Order 가림 감지, High DPI, 멀티 모니터 및 해상도 비율 자동 조정 완벽 대응
"""

import math
import ctypes
import win32api
import win32gui
import win32con
from PyQt6.QtWidgets import QWidget, QApplication
from PyQt6.QtCore import Qt, QRectF, QVariantAnimation, QTimer, pyqtSignal
from PyQt6.QtGui import QPainter, QColor, QPen, QFont, QFontMetrics, QLinearGradient


# Win32 API 상수 및 핸들
_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
_DWMWA_CLOAKED = 14
_kernel32 = ctypes.windll.kernel32
_user32 = ctypes.windll.user32
try:
    _dwmapi = ctypes.windll.dwmapi
except Exception:
    _dwmapi = None

# 자체 오버레이 HWND 집합 (Z-order 가림 판정에서 제외)
_OWN_OVERLAY_HWNDS = set()


def _is_window_cloaked(hwnd: int) -> bool:
    """Windows 10/11의 숨겨진(Cloaked) UWP/가상데스크톱 창 여부 확인"""
    if _dwmapi is None:
        return False
    try:
        cloaked = ctypes.c_int(0)
        res = _dwmapi.DwmGetWindowAttribute(
            hwnd,
            _DWMWA_CLOAKED,
            ctypes.byref(cloaked),
            ctypes.sizeof(cloaked),
        )
        return res == 0 and cloaked.value != 0
    except Exception:
        return False


def _get_process_basename(hwnd: int) -> str:
    """HWND에서 실행 파일명(소문자) 추출. 실패 시 빈 문자열 반환."""
    try:
        pid = ctypes.c_ulong(0)
        _user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if not pid.value:
            return ""
        hproc = _kernel32.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION, False, pid.value)
        if not hproc:
            return ""
        try:
            buf_size = ctypes.c_ulong(512)
            buf = ctypes.create_unicode_buffer(512)
            if _kernel32.QueryFullProcessImageNameW(hproc, 0, buf, ctypes.byref(buf_size)):
                full_path = buf.value
                return full_path.rsplit("\\", 1)[-1].lower()
        finally:
            _kernel32.CloseHandle(hproc)
    except Exception:
        pass
    return ""


def find_maplestory_window():
    """
    실행 중인 메이플스토리 게임 창을 찾아 (hwnd, px_x, px_y, px_w, px_h) 반환.
    창이 없거나 최소화/숨김 상태이면 None 반환.
    """
    candidates = []

    def _enum_cb(hwnd, _):
        try:
            if not win32gui.IsWindowVisible(hwnd) or win32gui.IsIconic(hwnd):
                return True
            if _is_window_cloaked(hwnd):
                return True
            cls = win32gui.GetClassName(hwnd) or ""
            title = win32gui.GetWindowText(hwnd) or ""

            # MapleTimer 자체 창 제외
            if "mapletimer" in title.lower():
                return True

            priority = 0
            if cls.lower() == "maplestoryclass":
                priority = 3
            elif title.strip().lower() in ("maplestory", "메이플스토리"):
                priority = 2
            else:
                proc = _get_process_basename(hwnd)
                if proc in ("maplestory.exe", "maplestoryt.exe"):
                    priority = 1

            if priority > 0:
                l, t, r, b = win32gui.GetClientRect(hwnd)
                w, h = r - l, b - t
                if w >= 200 and h >= 150:
                    sx, sy = win32gui.ClientToScreen(hwnd, (0, 0))
                    candidates.append((priority, w * h, hwnd, sx, sy, w, h))
        except Exception:
            pass
        return True

    try:
        win32gui.EnumWindows(_enum_cb, None)
    except Exception:
        return None

    if not candidates:
        return None

    candidates.sort(key=lambda item: (item[0], item[1]), reverse=True)
    _, _, hwnd, sx, sy, w, h = candidates[0]
    return (hwnd, sx, sy, w, h)


def is_rect_occluded_above(target_hwnd: int, phys_rect, ignore_hwnds=None) -> bool:
    """
    target_hwnd보다 Z-order 위쪽에 있는 다른 일반 창(브라우저 등)이
    phys_rect (left, top, right, bottom) 영역을 가리고 있는지 검사.
    """
    if not target_hwnd:
        return True
    ignore = set(_OWN_OVERLAY_HWNDS)
    if ignore_hwnds:
        ignore.update(ignore_hwnds)

    ol, ot, or_, ob = phys_rect
    if or_ <= ol or ob <= ot:
        return False

    try:
        cur = win32gui.GetWindow(target_hwnd, win32con.GW_HWNDPREV)
        steps = 0
        while cur and steps < 500:
            steps += 1
            if cur not in ignore:
                if win32gui.IsWindowVisible(cur) and not win32gui.IsIconic(cur) and not _is_window_cloaked(cur):
                    ex_style = win32gui.GetWindowLong(cur, win32con.GWL_EXSTYLE)
                    # 클릭 스루 오버레이/투명 툴팁 등은 가림으로 간주하지 않음
                    if not (ex_style & win32con.WS_EX_TRANSPARENT):
                        wl, wt, wr, wb = win32gui.GetWindowRect(cur)
                        if (wr - wl) >= 40 and (wb - wt) >= 40:
                            # 사각형 겹침 검사
                            inter_l = max(ol, wl)
                            inter_t = max(ot, wt)
                            inter_r = min(or_, wr)
                            inter_b = min(ob, wb)
                            if inter_r > inter_l and inter_b > inter_t:
                                return True
            cur = win32gui.GetWindow(cur, win32con.GW_HWNDPREV)
    except Exception:
        pass
    return False


def physical_rect_to_logical_with_meta(hwnd: int, sx: int, sy: int, pw: int, ph: int):
    """
    Win32 물리 픽셀 클라이언트 영역 (sx, sy, pw, ph)을
    Qt 논리 좌표 (lx, ly, lw, lh) 및 역변환 메타데이터 (sg_x, sg_y, mon_l, mon_t, dpr)로 변환.
    """
    primary = QApplication.primaryScreen()
    try:
        hmon = win32api.MonitorFromWindow(hwnd, win32con.MONITOR_DEFAULTTONEAREST)
        mon_info = win32api.GetMonitorInfo(hmon)
        mon_l, mon_t, mon_r, mon_b = mon_info["Monitor"]
        mon_dev = mon_info.get("Device", "")

        matched_screen = None
        screens = QApplication.screens()
        for scr in screens:
            if mon_dev and scr.name() == mon_dev:
                matched_screen = scr
                break

        if matched_screen is None:
            cx = sx + pw / 2.0
            cy = sy + ph / 2.0
            for scr in screens:
                g = scr.geometry()
                dpr = scr.devicePixelRatio() or 1.0
                if (g.x() * dpr <= cx <= (g.x() + g.width()) * dpr and
                        g.y() * dpr <= cy <= (g.y() + g.height()) * dpr):
                    matched_screen = scr
                    break

        if matched_screen is None:
            matched_screen = primary

        if matched_screen is not None:
            sg = matched_screen.geometry()
            dpr = matched_screen.devicePixelRatio() or 1.0
            lx = sg.x() + (sx - mon_l) / dpr
            ly = sg.y() + (sy - mon_t) / dpr
            lw = pw / dpr
            lh = ph / dpr
            return (lx, ly, lw, lh), (sg.x(), sg.y(), mon_l, mon_t, dpr)
    except Exception:
        pass

    dpr = (primary.devicePixelRatio() if primary else 1.0) or 1.0
    return (sx / dpr, sy / dpr, pw / dpr, ph / dpr), (0, 0, 0, 0, dpr)


def physical_rect_to_logical(hwnd: int, sx: int, sy: int, pw: int, ph: int):
    logical, _ = physical_rect_to_logical_with_meta(hwnd, sx, sy, pw, ph)
    return logical


def compute_overlay_scale(logical_w: float, logical_h: float, scale_multiplier: float = 1.0) -> float:
    """
    기준 해상도 1920x1080 대비 자동 비율 계산.
    scale_multiplier로 인게임(1.0) vs 윈도우 미니 오버레이(예: 0.62) 크기를 조절합니다.
    """
    if logical_w <= 0 or logical_h <= 0:
        return max(0.35, min(2.5, 1.0 * scale_multiplier))
    raw = min(logical_w / 1920.0, logical_h / 1080.0) * scale_multiplier
    min_scale = 0.35 if scale_multiplier < 0.8 else 0.45
    return max(min_scale, min(2.5, raw))


def compute_overlay_position(
    area_x: float,
    area_y: float,
    area_w: float,
    area_h: float,
    box_w: int,
    box_h: int,
    edge: str,
    align: str,
    margin: int,
):
    """
    대상 화면 영역 (area_x, area_y, area_w, area_h) 내에서
    변(top/bottom/left/right)과 정렬(left/center/right)에 따른 오버레이 좌상단 좌표 계산.
    - 상단/하단 변: left=좌측, center=중앙, right=우측
    - 좌측/우측 변: left=상단(좌), center=중앙, right=하단(우)
    """
    edge = edge if edge in ("top", "bottom", "left", "right") else "top"
    align = align if align in ("left", "center", "right") else "center"

    if edge in ("top", "bottom"):
        y = area_y + margin if edge == "top" else area_y + area_h - box_h - margin
        if align == "left":
            x = area_x + margin
        elif align == "right":
            x = area_x + area_w - box_w - margin
        else:
            x = area_x + (area_w - box_w) / 2.0
    else:
        x = area_x + margin if edge == "left" else area_x + area_w - box_w - margin
        if align == "left":
            y = area_y + margin
        elif align == "right":
            y = area_y + area_h - box_h - margin
        else:
            y = area_y + (area_h - box_h) / 2.0

    max_x = area_x + max(0.0, area_w - box_w)
    max_y = area_y + max(0.0, area_h - box_h)
    x = max(area_x, min(x, max_x))
    y = max(area_y, min(y, max_y))
    return (int(round(x)), int(round(y)))


class BorderOverlayWindow(QWidget):
    """
    모니터 전체를 덮는 무테두리 투명 최상위 윈도우.
    Win32 WS_EX_TRANSPARENT를 적용하여 게임이나 다른 프로그램 조작을 전혀 방해하지 않고
    테두리 점등 애니메이션만 표시합니다.
    """

    def __init__(self, screen, parent=None):
        super().__init__(parent)
        self.target_screen = screen

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowTransparentForInput
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)

        if self.target_screen:
            self.setGeometry(self.target_screen.geometry())

        self.border_color = QColor("#00FF66")
        self.border_width = 14
        self.current_alpha = 0.0
        self.blink_count = 3

        self.animation = QVariantAnimation(self)
        self.animation.setStartValue(0.0)
        self.animation.setEndValue(1.0)
        self.animation.valueChanged.connect(self._on_anim_value_changed)
        self.animation.finished.connect(self._on_anim_finished)

    def showEvent(self, event):
        super().showEvent(event)
        self._sync_geometry()
        self._apply_win32_clickthrough()

    def _sync_geometry(self):
        if self.target_screen:
            self.setGeometry(self.target_screen.geometry())

    def _apply_win32_clickthrough(self):
        try:
            hwnd = int(self.winId())
            _OWN_OVERLAY_HWNDS.add(hwnd)
            ex_style = win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE)
            win32gui.SetWindowLong(
                hwnd,
                win32con.GWL_EXSTYLE,
                ex_style
                | win32con.WS_EX_TRANSPARENT
                | win32con.WS_EX_LAYERED
                | win32con.WS_EX_TOOLWINDOW
                | win32con.WS_EX_NOACTIVATE,
            )
            win32gui.SetWindowPos(
                hwnd,
                win32con.HWND_TOPMOST,
                0,
                0,
                0,
                0,
                win32con.SWP_NOMOVE
                | win32con.SWP_NOSIZE
                | win32con.SWP_NOACTIVATE
                | win32con.SWP_SHOWWINDOW,
            )
        except Exception as e:
            print(f"[Overlay] Win32 속성 설정 오류: {e}")

    def flash(self, color_hex="#00FF66", width=14, duration=1.5, blink_count=3):
        self.border_color = QColor(color_hex)
        self.border_width = max(2, int(width))
        self.blink_count = max(1, int(blink_count))
        self.current_alpha = 0.0

        self.animation.stop()
        self.animation.setDuration(max(300, int(duration * 1000)))

        self._sync_geometry()
        self.show()
        self._apply_win32_clickthrough()
        self.animation.start()

    def _on_anim_value_changed(self, progress: float):
        phase = progress * math.pi * self.blink_count
        val = abs(math.sin(phase))
        self.current_alpha = max(0.0, min(1.0, val ** 1.2))
        self.update()

    def _on_anim_finished(self):
        self.current_alpha = 0.0
        self.hide()

    def paintEvent(self, event):
        if self.current_alpha <= 0.005:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        bw = float(self.border_width)
        half_bw = bw / 2.0
        client_rect = self.rect()

        glow_alpha = int(self.current_alpha * 90)
        if glow_alpha > 0:
            glow_color = QColor(self.border_color)
            glow_color.setAlpha(glow_alpha)
            glow_pen = QPen(glow_color, bw * 1.5)
            glow_pen.setJoinStyle(Qt.PenJoinStyle.MiterJoin)
            painter.setPen(glow_pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)

            glow_rect = QRectF(client_rect).adjusted(half_bw, half_bw, -half_bw, -half_bw)
            painter.drawRect(glow_rect)

        main_alpha = int(self.current_alpha * 255)
        core_color = QColor(self.border_color)
        core_color.setAlpha(main_alpha)

        pen = QPen(core_color, bw)
        pen.setJoinStyle(Qt.PenJoinStyle.MiterJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)

        main_rect = QRectF(client_rect).adjusted(half_bw, half_bw, -half_bw, -half_bw)
        painter.drawRect(main_rect)


class MultiScreenOverlayManager:
    """모든 연결된 모니터에 대한 오버레이 창을 생성하고 통합 제어하는 매니저"""

    def __init__(self):
        self.overlays = []
        self._init_overlays()

    def _init_overlays(self):
        for _, ov in self.overlays:
            ov.close()
        self.overlays.clear()

        screens = QApplication.screens()
        for screen in screens:
            ov = BorderOverlayWindow(screen)
            self.overlays.append((screen, ov))

    def refresh_screens(self):
        self._init_overlays()

    def flash(self, color_hex="#00FF66", width=14, duration=1.5, blink_count=3, target="all"):
        primary_screen = QApplication.primaryScreen()

        for screen, ov in self.overlays:
            if target == "primary":
                if screen != primary_screen:
                    continue
                ov.flash(color_hex, width, duration, blink_count)
            else:
                ov.flash(color_hex, width, duration, blink_count)

    def stop_all(self):
        for _, ov in self.overlays:
            ov.animation.stop()
            ov.hide()


class BaseTimerOverlayWindow(QWidget):
    """
    타이머 시간초 UI(다크 카드 #12141c, Consolas ExtraBold #38bdf8, 그라데이션 진행 바)를
    클릭 스루 최상위 오버레이로 렌더링하는 공통 베이스 클래스.
    """

    def __init__(self, scale_multiplier: float = 1.0, parent=None):
        super().__init__(parent)
        self._scale_multiplier = float(scale_multiplier)

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowTransparentForInput
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)

        self.enabled = True
        self.edge = "top"
        self.align = "center"
        self.only_running = False

        self._remaining = 0.0
        self._progress = 0.0
        self._state = "idle"  # 'idle', 'running', 'finished', 'stopped'
        self._scale = self._scale_multiplier
        self._display_text = "00.0s"

        self._preview_active = False
        self._preview_timer = QTimer(self)
        self._preview_timer.setSingleShot(True)
        self._preview_timer.timeout.connect(self._on_preview_timeout)

        self._last_logical_rect = None

    def set_timer_state(self, remaining: float, progress: float, state: str):
        self._remaining = max(0.0, float(remaining))
        self._progress = max(0.0, min(1.0, float(progress)))
        self._state = state
        new_text = f"{self._remaining:04.1f}s"
        text_len_changed = len(new_text) != len(self._display_text)
        self._display_text = new_text

        self._sync_to_target(force_reposition=text_len_changed)
        if self.isVisible():
            self.update()

    def start_preview(self, duration_ms: int = 3000):
        self._preview_active = True
        self._preview_timer.start(max(500, int(duration_ms)))
        self._sync_to_target(force_reposition=True)

    def _on_preview_timeout(self):
        self._preview_active = False
        self._sync_to_target(force_reposition=True)

    def _sync_to_target(self, force_reposition: bool = False):
        raise NotImplementedError

    def showEvent(self, event):
        super().showEvent(event)
        self._apply_win32_clickthrough()

    def _apply_win32_clickthrough(self):
        try:
            hwnd = int(self.winId())
            _OWN_OVERLAY_HWNDS.add(hwnd)
            ex_style = win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE)
            win32gui.SetWindowLong(
                hwnd,
                win32con.GWL_EXSTYLE,
                ex_style
                | win32con.WS_EX_TRANSPARENT
                | win32con.WS_EX_LAYERED
                | win32con.WS_EX_TOOLWINDOW
                | win32con.WS_EX_NOACTIVATE,
            )
            win32gui.SetWindowPos(
                hwnd,
                win32con.HWND_TOPMOST,
                0,
                0,
                0,
                0,
                win32con.SWP_NOMOVE
                | win32con.SWP_NOSIZE
                | win32con.SWP_NOACTIVATE
                | win32con.SWP_SHOWWINDOW,
            )
        except Exception as e:
            print(f"[TimerOverlay] Win32 속성 설정 오류: {e}")

    def _ensure_topmost(self):
        try:
            hwnd_self = int(self.winId())
            _OWN_OVERLAY_HWNDS.add(hwnd_self)
            win32gui.SetWindowPos(
                hwnd_self,
                win32con.HWND_TOPMOST,
                0,
                0,
                0,
                0,
                win32con.SWP_NOMOVE | win32con.SWP_NOSIZE | win32con.SWP_NOACTIVATE,
            )
        except Exception:
            pass

    def _compute_metrics(self, scale: float):
        font_px = max(10, int(round(28 * scale)))
        pad_x = max(6, int(round(18 * scale)))
        pad_y = max(3, int(round(8 * scale)))
        bar_h = max(2, int(round(4 * scale)))
        bar_gap = max(2, int(round(5 * scale)))
        radius = max(4, int(round(10 * scale)))
        margin = max(6, int(round(16 * scale)))

        font = QFont("Consolas")
        font.setPixelSize(font_px)
        font.setWeight(QFont.Weight.ExtraBold)
        fm = QFontMetrics(font)

        int_digits = max(2, len(self._display_text) - 3)
        digit_template = "0" * int_digits + ".0s"
        if len(self._display_text) > len(digit_template):
            digit_template = self._display_text
        text_w = max(fm.horizontalAdvance(digit_template), fm.horizontalAdvance(self._display_text))
        text_h = fm.height()

        box_w = text_w + pad_x * 2
        box_h = text_h + pad_y * 2 + bar_gap + bar_h
        return {
            "font": font,
            "font_px": font_px,
            "pad_x": pad_x,
            "pad_y": pad_y,
            "bar_h": bar_h,
            "bar_gap": bar_gap,
            "radius": radius,
            "margin": margin,
            "box_w": box_w,
            "box_h": box_h,
        }

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)

        m = self._compute_metrics(self._scale)
        rect = QRectF(self.rect())

        bg_color = QColor(18, 20, 28, 218)
        if self._state == "running":
            border_color = QColor(16, 185, 129, 200)
        elif self._state == "finished":
            border_color = QColor(245, 158, 11, 230)
        elif self._state == "stopped":
            border_color = QColor(239, 68, 68, 180)
        else:
            border_color = QColor(40, 48, 68, 220)

        border_w = max(1.0, 1.2 * self._scale)
        inset = border_w / 2.0
        card_rect = rect.adjusted(inset, inset, -inset, -inset)

        painter.setBrush(bg_color)
        painter.setPen(QPen(border_color, border_w))
        painter.drawRoundedRect(card_rect, m["radius"], m["radius"])

        painter.setFont(m["font"])
        if self._state == "finished":
            text_color = QColor("#f59e0b")
        elif self._state == "idle" and not self._preview_active:
            text_color = QColor(56, 189, 248, 200)
        else:
            text_color = QColor("#38bdf8")

        text_rect = QRectF(
            m["pad_x"],
            m["pad_y"],
            rect.width() - m["pad_x"] * 2,
            rect.height() - m["pad_y"] * 2 - m["bar_gap"] - m["bar_h"],
        )
        painter.setPen(text_color)
        painter.drawText(text_rect, Qt.AlignmentFlag.AlignCenter, self._display_text)

        bar_x = m["pad_x"]
        bar_w = max(4.0, rect.width() - m["pad_x"] * 2)
        bar_y = rect.height() - m["pad_y"] - m["bar_h"]
        bar_rect = QRectF(bar_x, bar_y, bar_w, m["bar_h"])
        bar_r = m["bar_h"] / 2.0

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(20, 23, 32, 220))
        painter.drawRoundedRect(bar_rect, bar_r, bar_r)

        fill_ratio = self._progress
        if self._preview_active and self._state == "idle":
            fill_ratio = 0.65

        if fill_ratio > 0.005:
            fill_rect = QRectF(bar_x, bar_y, bar_w * fill_ratio, m["bar_h"])
            grad = QLinearGradient(bar_x, bar_y, bar_x + bar_w, bar_y)
            grad.setColorAt(0.0, QColor("#10b981"))
            grad.setColorAt(1.0, QColor("#06b6d4"))
            painter.setBrush(grad)
            painter.drawRoundedRect(fill_rect, bar_r, bar_r)


class TimerOverlayWindow(BaseTimerOverlayWindow):
    """
    메이플스토리 게임 화면 내부에 남은 시간(초)을 표시하는 클릭 스루 오버레이 윈도우.
    - 메이플스토리 창이 브라우저 등 다른 창에 가려지면 자동으로 숨김 (Z-order 가림 감지)
    - 메이플스토리 창 위치 및 해상도 변경 시 비율과 위치를 자동 조정
    """

    game_status_changed = pyqtSignal(bool, int, int)
    visibility_changed = pyqtSignal(bool)

    def __init__(self, parent=None):
        super().__init__(scale_multiplier=1.0, parent=parent)

        self._last_game_detected = None
        self._last_game_res = (0, 0)
        self._actively_visible_on_game = False

        self._track_timer = QTimer(self)
        self._track_timer.setInterval(100)
        self._track_timer.timeout.connect(self._sync_to_target)
        self._track_timer.start()

    @property
    def is_showing_on_game(self) -> bool:
        return self._actively_visible_on_game

    def configure(self, enabled: bool, edge: str, align: str, only_running: bool = False):
        self.enabled = bool(enabled)
        self.edge = edge if edge in ("top", "bottom", "left", "right") else "top"
        self.align = align if align in ("left", "center", "right") else "center"
        self.only_running = bool(only_running)
        self._sync_to_target(force_reposition=True)

    def stop(self):
        self._preview_timer.stop()
        self._track_timer.stop()
        self._set_game_visible_state(False)
        self.hide()

    def _set_game_visible_state(self, active: bool):
        if active != self._actively_visible_on_game:
            self._actively_visible_on_game = active
            self.visibility_changed.emit(active)

    def _sync_to_target(self, force_reposition: bool = False):
        game_info = find_maplestory_window()
        detected = game_info is not None
        phys_w = game_info[3] if detected else 0
        phys_h = game_info[4] if detected else 0

        if detected != self._last_game_detected or (phys_w, phys_h) != self._last_game_res:
            self._last_game_detected = detected
            self._last_game_res = (phys_w, phys_h)
            self.game_status_changed.emit(detected, phys_w, phys_h)

        # 표시 가능 여부 1차 판정
        if self._preview_active:
            should_show = True
        else:
            if not self.enabled or not detected:
                should_show = False
            elif self.only_running and self._state != "running":
                should_show = False
            else:
                should_show = True

        if not should_show:
            if self.isVisible():
                self.hide()
            self._set_game_visible_state(False)
            return

        # 대상 논리 영역 및 위치 계산
        meta = None
        if detected:
            hwnd, sx, sy, pw, ph = game_info
            logical_rect, meta = physical_rect_to_logical_with_meta(hwnd, sx, sy, pw, ph)
        else:
            primary = QApplication.primaryScreen()
            if primary is None:
                return
            sg = primary.geometry()
            logical_rect = (float(sg.x()), float(sg.y()), float(sg.width()), float(sg.height()))

        lx, ly, lw, lh = logical_rect
        scale = compute_overlay_scale(lw, lh, self._scale_multiplier)
        m = self._compute_metrics(scale)
        x, y = compute_overlay_position(
            lx, ly, lw, lh,
            m["box_w"], m["box_h"],
            self.edge, self.align, m["margin"],
        )

        # 핵심 수정: 메이플스토리 창 위의 오버레이 위치가 브라우저 등 다른 창에 가려져 있으면 즉시 숨김
        if detected and not self._preview_active and meta is not None:
            sg_x, sg_y, mon_l, mon_t, dpr = meta
            ov_pl = int(round(mon_l + (x - sg_x) * dpr))
            ov_pt = int(round(mon_t + (y - sg_y) * dpr))
            ov_pr = int(round(ov_pl + m["box_w"] * dpr))
            ov_pb = int(round(ov_pt + m["box_h"] * dpr))
            if is_rect_occluded_above(game_info[0], (ov_pl, ov_pt, ov_pr, ov_pb)):
                if self.isVisible():
                    self.hide()
                self._set_game_visible_state(False)
                return

        rect_changed = (
            self._last_logical_rect is None
            or any(abs(a - b) > 0.5 for a, b in zip(logical_rect, self._last_logical_rect))
            or abs(scale - self._scale) > 0.001
        )

        if force_reposition or rect_changed or not self.isVisible():
            self._last_logical_rect = logical_rect
            self._scale = scale
            self.setGeometry(x, y, m["box_w"], m["box_h"])

            if not self.isVisible():
                self.show()
                self._apply_win32_clickthrough()
            else:
                self._ensure_topmost()
            self.update()

        self._set_game_visible_state(detected)


class DesktopTimerOverlayWindow(BaseTimerOverlayWindow):
    """
    윈도우 자체 화면(작업표시줄 제외 영역)의 원하는 변/구석에 작게 표시되는
    컴팩트 클릭 스루 미니 타이머 오버레이 윈도우.
    - 기본 위치: 상단 중앙 (상/하/좌/우 변 × 좌측/중앙/우측 선택 가능)
    - 해상도 변경에 맞춰 자동으로 비율 조정 (인게임 오버레이 대비 약 0.62배 컴팩트 크기)
    - 메이플스토리 인게임 오버레이와 독립적으로 항시 동시 작동
    """

    def __init__(self, game_overlay: TimerOverlayWindow = None, parent=None):
        super().__init__(scale_multiplier=0.62, parent=parent)
        self._game_overlay = game_overlay

        self._track_timer = QTimer(self)
        self._track_timer.setInterval(250)
        self._track_timer.timeout.connect(self._sync_to_target)
        self._track_timer.start()

    def configure(
        self,
        enabled: bool,
        edge: str,
        align: str,
        only_running: bool = False,
    ):
        self.enabled = bool(enabled)
        self.edge = edge if edge in ("top", "bottom", "left", "right") else "top"
        self.align = align if align in ("left", "center", "right") else "center"
        self.only_running = bool(only_running)
        self._sync_to_target(force_reposition=True)

    def stop(self):
        self._preview_timer.stop()
        self._track_timer.stop()
        self.hide()

    def _sync_to_target(self, force_reposition: bool = False):
        if self._preview_active:
            should_show = True
        else:
            if not self.enabled:
                should_show = False
            elif self.only_running and self._state != "running":
                should_show = False
            else:
                should_show = True

        if not should_show:
            if self.isVisible():
                self.hide()
            return

        primary = QApplication.primaryScreen()
        if primary is None:
            return
        ag = primary.availableGeometry()
        logical_rect = (float(ag.x()), float(ag.y()), float(ag.width()), float(ag.height()))

        lx, ly, lw, lh = logical_rect
        scale = compute_overlay_scale(lw, lh, self._scale_multiplier)
        rect_changed = (
            self._last_logical_rect is None
            or any(abs(a - b) > 0.5 for a, b in zip(logical_rect, self._last_logical_rect))
            or abs(scale - self._scale) > 0.001
        )

        if force_reposition or rect_changed or not self.isVisible():
            self._last_logical_rect = logical_rect
            self._scale = scale
            m = self._compute_metrics(scale)
            x, y = compute_overlay_position(
                lx, ly, lw, lh,
                m["box_w"], m["box_h"],
                self.edge, self.align, m["margin"],
            )
            self.setGeometry(x, y, m["box_w"], m["box_h"])

            if not self.isVisible():
                self.show()
                self._apply_win32_clickthrough()
            else:
                self._ensure_topmost()
            self.update()
