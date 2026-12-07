"""
overlay.py - 모니터 화면 테두리 점등(Flash/Blink) 및 윈도우 모니터 타이머 오버레이 모듈
- 게임 프로세스/메모리/창 핸들에 일절 접근하지 않는 순수 Windows OS 모니터 기반 클릭 스루 오버레이
- High DPI, 멀티 모니터 및 해상도 변경 자동 비율 조정 완벽 대응
"""

import math
import win32gui
import win32con
from PyQt6.QtWidgets import QWidget, QApplication
from PyQt6.QtCore import Qt, QRectF, QVariantAnimation, QTimer
from PyQt6.QtGui import QPainter, QColor, QPen, QFont, QFontMetrics, QLinearGradient


SIZE_SCALE_MAP = {
    "mini": 0.62,
    "normal": 1.0,
}


def select_target_screens(screens, primary_screen, target_mode: str):
    """
    모니터 선택 모드('all', 'primary', 'secondary', 'screen:<idx>')에 따라
    오버레이를 표시할 대상 스크린 목록을 반환합니다.
    """
    screens = list(screens or [])
    if not screens:
        return []

    mode = (target_mode or "primary").strip().lower()
    if mode == "all":
        return screens
    if mode == "secondary":
        return [s for s in screens if s != primary_screen]
    if mode.startswith("screen:"):
        try:
            idx = int(mode.split(":", 1)[1])
            if 0 <= idx < len(screens):
                return [screens[idx]]
        except Exception:
            pass
    # 기본값: 주 모니터
    if primary_screen in screens:
        return [primary_screen]
    return [screens[0]]


def compute_overlay_scale(logical_w: float, logical_h: float, scale_multiplier: float = 1.0) -> float:
    """
    기준 해상도 1920x1080 대비 자동 비율 계산.
    모니터 해상도와 Windows DPI 배율에 맞춰 일관된 시각적 비율을 유지합니다.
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
    모니터 화면 영역 (area_x, area_y, area_w, area_h) 내에서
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
    Win32 WS_EX_TRANSPARENT를 적용하여 다른 프로그램 조작을 전혀 방해하지 않고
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
    """모든 연결된 모니터에 대한 테두리 오버레이 창을 생성하고 통합 제어하는 매니저"""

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


class DesktopTimerOverlayWindow(QWidget):
    """
    윈도우 모니터 화면(작업표시줄 제외 영역)의 원하는 변/구석에 남은 시간(초)을 표시하는
    순수 OS 기반 클릭 스루 타이머 오버레이 윈도우.
    - 어떤 게임 프로세스·메모리·창 핸들에도 접근하지 않습니다.
    - 기본 위치: 상단 중앙 (상/하/좌/우 변 × 좌측/중앙/우측 선택 가능)
    - 모니터 해상도 변경에 맞춰 크기와 여백을 자동 비율 조정합니다.
    """

    def __init__(self, screen=None, parent=None):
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

        self.enabled = True
        self.edge = "top"
        self.align = "center"
        self.size_mode = "mini"
        self.only_running = False

        self._scale_multiplier = SIZE_SCALE_MAP["mini"]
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

        # 모니터 해상도 변경 감지용 타이머 (300ms 간격, OS 화면 영역만 확인)
        self._track_timer = QTimer(self)
        self._track_timer.setInterval(300)
        self._track_timer.timeout.connect(self._sync_to_screen)
        self._track_timer.start()

    def configure(
        self,
        enabled: bool,
        edge: str,
        align: str,
        size_mode: str = "mini",
        only_running: bool = False,
    ):
        self.enabled = bool(enabled)
        self.edge = edge if edge in ("top", "bottom", "left", "right") else "top"
        self.align = align if align in ("left", "center", "right") else "center"
        self.size_mode = size_mode if size_mode in SIZE_SCALE_MAP else "mini"
        self._scale_multiplier = SIZE_SCALE_MAP[self.size_mode]
        self.only_running = bool(only_running)
        self._sync_to_screen(force_reposition=True)

    def set_timer_state(self, remaining: float, progress: float, state: str):
        self._remaining = max(0.0, float(remaining))
        self._progress = max(0.0, min(1.0, float(progress)))
        self._state = state
        new_text = f"{self._remaining:04.1f}s"
        text_len_changed = len(new_text) != len(self._display_text)
        self._display_text = new_text

        self._sync_to_screen(force_reposition=text_len_changed)
        if self.isVisible():
            self.update()

    def start_preview(self, duration_ms: int = 3000):
        self._preview_active = True
        self._preview_timer.start(max(500, int(duration_ms)))
        self._sync_to_screen(force_reposition=True)

    def _on_preview_timeout(self):
        self._preview_active = False
        self._sync_to_screen(force_reposition=True)

    def stop(self):
        self._preview_timer.stop()
        self._track_timer.stop()
        self.hide()

    def showEvent(self, event):
        super().showEvent(event)
        self._apply_win32_clickthrough()

    def _apply_win32_clickthrough(self):
        try:
            hwnd = int(self.winId())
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
            print(f"[DesktopOverlay] Win32 속성 설정 오류: {e}")

    def _ensure_topmost(self):
        try:
            hwnd_self = int(self.winId())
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

    def _sync_to_screen(self, force_reposition: bool = False):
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

        screen = self.target_screen or QApplication.primaryScreen()
        if screen is None:
            return
        ag = screen.availableGeometry()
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


class MultiScreenDesktopOverlayManager:
    """
    모든 연결된 모니터에 대해 독립적으로 해상도 비율이 자동 조정되는
    순수 OS 타이머 오버레이 매니저.
    적용 모니터 모드: 'all'(모든 모니터), 'primary'(주 모니터), 'secondary'(서브 모니터), 'screen:<idx>'(개별 모니터)
    """

    def __init__(self):
        self.overlays = []
        self._enabled = True
        self._edge = "top"
        self._align = "center"
        self._size_mode = "mini"
        self._only_running = False
        self._target_monitors = "primary"
        self._remaining = 0.0
        self._progress = 0.0
        self._state = "idle"
        self._init_overlays()

    def _init_overlays(self):
        for _, ov in self.overlays:
            ov.stop()
            ov.close()
        self.overlays.clear()

        for screen in QApplication.screens():
            ov = DesktopTimerOverlayWindow(screen=screen)
            self.overlays.append((screen, ov))

        self._apply_all()

    def refresh_screens(self):
        self._init_overlays()

    def _get_active_screens(self):
        screens = [scr for scr, _ in self.overlays]
        primary = QApplication.primaryScreen()
        return set(select_target_screens(screens, primary, self._target_monitors))

    def _apply_all(self):
        active_screens = self._get_active_screens()
        for screen, ov in self.overlays:
            ov_enabled = self._enabled and (screen in active_screens)
            ov.configure(
                enabled=ov_enabled,
                edge=self._edge,
                align=self._align,
                size_mode=self._size_mode,
                only_running=self._only_running,
            )
            ov.set_timer_state(self._remaining, self._progress, self._state)

    def configure(
        self,
        enabled: bool,
        edge: str,
        align: str,
        size_mode: str = "mini",
        only_running: bool = False,
        target_monitors: str = "primary",
    ):
        self._enabled = bool(enabled)
        self._edge = edge if edge in ("top", "bottom", "left", "right") else "top"
        self._align = align if align in ("left", "center", "right") else "center"
        self._size_mode = size_mode if size_mode in SIZE_SCALE_MAP else "mini"
        self._only_running = bool(only_running)
        self._target_monitors = (target_monitors or "primary").strip().lower()
        self._apply_all()

    def set_timer_state(self, remaining: float, progress: float, state: str):
        self._remaining = max(0.0, float(remaining))
        self._progress = max(0.0, min(1.0, float(progress)))
        self._state = state
        for _, ov in self.overlays:
            ov.set_timer_state(self._remaining, self._progress, self._state)

    def start_preview(self, duration_ms: int = 3000):
        active_screens = self._get_active_screens()
        for screen, ov in self.overlays:
            if screen in active_screens:
                ov.start_preview(duration_ms)
            else:
                ov.hide()

    def stop(self):
        for _, ov in self.overlays:
            ov.stop()
