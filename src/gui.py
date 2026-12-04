"""
gui.py - PyQt6 기반 모던 다크 테마 설정 및 상태 제어 GUI 모듈
Windows 디스플레이 배율(DPI 125%~200%) 완벽 대응
"""

import os
from PyQt6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QPushButton,
    QLineEdit,
    QDoubleSpinBox,
    QSpinBox,
    QSlider,
    QCheckBox,
    QRadioButton,
    QButtonGroup,
    QFileDialog,
    QColorDialog,
    QProgressBar,
    QGroupBox,
    QTabWidget,
    QFrame,
    QMessageBox,
    QSystemTrayIcon,
    QMenu,
    QScrollArea,
)
from PyQt6.QtCore import Qt, pyqtSlot, QRectF
from PyQt6.QtGui import QColor, QFont, QIcon, QPixmap, QPainter, QAction, QPen, QLinearGradient

from overlay import compute_overlay_position

DARK_STYLESHEET = """
QMainWindow, QWidget {
    background-color: #1a1c23;
    color: #e2e8f0;
    font-family: 'Malgun Gothic', 'Segoe UI', 'Apple SD Gothic Neo', sans-serif;
    font-size: 13px;
}

QScrollArea {
    border: none;
    background-color: transparent;
}

QTabWidget::pane {
    border: 1px solid #2d3748;
    background-color: #1a1c23;
    border-radius: 8px;
    top: -1px;
}

QTabBar::tab {
    background-color: #232834;
    color: #94a3b8;
    padding: 9px 14px;
    margin-right: 4px;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    font-weight: 600;
    min-height: 24px;
}

QTabBar::tab:selected {
    background-color: #2d3748;
    color: #38bdf8;
    border-bottom: 2px solid #38bdf8;
}

QTabBar::tab:hover:!selected {
    background-color: #2a303f;
    color: #cbd5e1;
}

QGroupBox {
    border: 1px solid #2d3748;
    border-radius: 8px;
    margin-top: 14px;
    padding-top: 18px;
    padding-bottom: 14px;
    padding-left: 14px;
    padding-right: 14px;
    font-weight: 600;
    color: #38bdf8;
}

QGroupBox::title {
    subcontrol-origin: margin;
    left: 14px;
    padding: 0 6px;
    background-color: #1a1c23;
}

QPushButton {
    background-color: #2b3245;
    border: 1px solid #3b4259;
    border-radius: 6px;
    color: #f1f5f9;
    padding: 6px 14px;
    min-height: 32px;
    font-weight: 600;
    font-size: 13px;
}

QPushButton:hover {
    background-color: #3b4562;
    border-color: #38bdf8;
}

QPushButton:pressed {
    background-color: #202636;
}

QPushButton#accentBtn {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0ea5e9, stop:1 #2563eb);
    border: none;
    color: #ffffff;
    font-weight: bold;
    padding: 10px 18px;
    min-height: 38px;
    font-size: 14px;
}

QPushButton#accentBtn:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #38bdf8, stop:1 #3b82f6);
}

QPushButton#recordBtn {
    background-color: #334155;
    border: 1px solid #475569;
    color: #f8fafc;
    min-height: 32px;
}

QPushButton#recordBtn:hover {
    background-color: #475569;
    border-color: #f59e0b;
}

QPushButton#presetBtn {
    background-color: #232838;
    border: 1px solid #3b4259;
    border-radius: 5px;
    padding: 5px 10px;
    min-height: 28px;
    font-weight: 600;
    font-size: 12px;
}

QPushButton#presetBtn:hover {
    background-color: #38bdf8;
    color: #0f172a;
    border-color: #38bdf8;
}

QLineEdit, QDoubleSpinBox, QSpinBox {
    background-color: #12141a;
    border: 1px solid #2e364a;
    border-radius: 6px;
    padding: 4px 10px;
    min-height: 32px;
    color: #f8fafc;
    font-size: 13px;
    font-weight: 500;
}

QLineEdit:focus, QDoubleSpinBox:focus, QSpinBox:focus {
    border-color: #38bdf8;
}

QSlider::groove:horizontal {
    height: 6px;
    background: #283044;
    border-radius: 3px;
}

QSlider::sub-page:horizontal {
    background: #0ea5e9;
    border-radius: 3px;
}

QSlider::handle:horizontal {
    background: #ffffff;
    border: 2px solid #0ea5e9;
    width: 16px;
    margin-top: -5px;
    margin-bottom: -5px;
    border-radius: 8px;
}

QProgressBar {
    background-color: #141720;
    border: 1px solid #2e364a;
    border-radius: 6px;
    text-align: center;
    color: #ffffff;
    font-weight: bold;
    min-height: 18px;
}

QProgressBar::chunk {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #10b981, stop:1 #06b6d4);
    border-radius: 5px;
}

QCheckBox, QRadioButton {
    spacing: 8px;
    font-weight: 500;
    min-height: 24px;
}

QCheckBox::indicator, QRadioButton::indicator {
    width: 18px;
    height: 18px;
}

QCheckBox::indicator:unchecked, QRadioButton::indicator:unchecked {
    border: 1px solid #475569;
    background: #141720;
    border-radius: 4px;
}

QRadioButton::indicator:unchecked {
    border-radius: 9px;
}

QCheckBox::indicator:checked {
    background: #0ea5e9;
    border: 1px solid #0ea5e9;
    border-radius: 4px;
}

QRadioButton::indicator:checked {
    background: #0ea5e9;
    border: 1px solid #0ea5e9;
    border-radius: 9px;
}
"""


def create_color_icon(color_hex: str, size: int = 20) -> QIcon:
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(QColor(color_hex))
    painter.setPen(QColor("#ffffff"))
    painter.drawRoundedRect(1, 1, size - 2, size - 2, 4, 4)
    painter.end()
    return QIcon(pixmap)


class OverlayPositionPreviewWidget(QWidget):
    """화면 내 오버레이 위치를 실시간 시각화하는 미니 프리뷰 위젯"""

    def __init__(self, screen_label: str = "MapleStory 화면", compact: bool = False, parent=None):
        super().__init__(parent)
        self._edge = "top"
        self._align = "center"
        self._sample_text = "15.0s"
        self._screen_label = screen_label
        self._compact = compact
        self.setMinimumHeight(105)
        self.setMaximumHeight(120)

    def set_position(self, edge: str, align: str):
        self._edge = edge
        self._align = align
        self.update()

    def set_sample_text(self, text: str):
        self._sample_text = text
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)

        w, h = self.width(), self.height()
        aspect = 16.0 / 9.0
        screen_h = max(56, h - 10)
        screen_w = min(w - 16, int(screen_h * aspect))
        screen_h = int(screen_w / aspect)
        sx = (w - screen_w) / 2.0
        sy = (h - screen_h) / 2.0

        screen_rect = QRectF(sx, sy, screen_w, screen_h)
        painter.setBrush(QColor("#0f131b"))
        painter.setPen(QPen(QColor("#334155"), 1.5))
        painter.drawRoundedRect(screen_rect, 8, 8)

        wm_font = QFont("Malgun Gothic", 8)
        painter.setFont(wm_font)
        painter.setPen(QColor("#475569"))
        painter.drawText(screen_rect, Qt.AlignmentFlag.AlignCenter, self._screen_label)

        ratio = 0.65 if self._compact else 1.0
        pill_w = max(36, int(screen_w * 0.24 * ratio))
        pill_h = max(17, int(screen_h * 0.24 * ratio))
        margin = max(4, int(screen_h * 0.06))
        px, py = compute_overlay_position(
            sx, sy, screen_w, screen_h,
            pill_w, pill_h,
            self._edge, self._align, margin,
        )
        pill_rect = QRectF(px, py, pill_w, pill_h)

        painter.setBrush(QColor(18, 20, 28, 235))
        painter.setPen(QPen(QColor("#38bdf8"), 1.1))
        painter.drawRoundedRect(pill_rect, 4, 4)

        pill_font = QFont("Consolas")
        pill_font.setPixelSize(max(8, int(pill_h * 0.48)))
        pill_font.setWeight(QFont.Weight.ExtraBold)
        painter.setFont(pill_font)
        painter.setPen(QColor("#38bdf8"))
        text_rect = QRectF(px, py, pill_w, pill_h - 3)
        painter.drawText(text_rect, Qt.AlignmentFlag.AlignCenter, self._sample_text)

        bar_rect = QRectF(px + 4, py + pill_h - 3.5, max(6, pill_w - 8), 1.8)
        grad = QLinearGradient(bar_rect.left(), bar_rect.top(), bar_rect.right(), bar_rect.top())
        grad.setColorAt(0.0, QColor("#10b981"))
        grad.setColorAt(1.0, QColor("#06b6d4"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(grad)
        painter.drawRoundedRect(bar_rect, 1, 1)


class MainWindow(QMainWindow):
    """메인 설정 및 HUD GUI 윈도우"""

    def __init__(
        self,
        config_manager,
        hotkey_manager,
        timer_engine,
        sound_manager,
        overlay_manager,
        timer_overlay=None,
        desktop_overlay=None,
    ):
        super().__init__()
        self.cfg = config_manager
        self.hk = hotkey_manager
        self.timer = timer_engine
        self.sound = sound_manager
        self.overlay = overlay_manager
        self.timer_overlay = timer_overlay
        self.desktop_overlay = desktop_overlay

        self.setWindowTitle("MapleTimer - 글로벌 단축키 화면 테두리 & 사운드 타이머")
        self.setMinimumSize(600, 740)
        self.resize(620, 770)
        self.setStyleSheet(DARK_STYLESHEET)

        self._build_ui()
        self._load_config_to_ui()
        self._setup_connections()
        self._init_tray_icon()

    def _build_ui(self):
        scroll_area = QScrollArea(self)
        scroll_area.setWidgetResizable(True)
        self.setCentralWidget(scroll_area)

        content_widget = QWidget()
        scroll_area.setWidget(content_widget)

        main_layout = QVBoxLayout(content_widget)
        main_layout.setContentsMargins(18, 16, 18, 16)
        main_layout.setSpacing(14)

        hud_frame = QFrame()
        hud_frame.setStyleSheet(
            """
            QFrame {
                background-color: #12141c;
                border: 1px solid #283044;
                border-radius: 10px;
                padding: 12px;
            }
        """
        )
        hud_layout = QVBoxLayout(hud_frame)
        hud_layout.setContentsMargins(14, 12, 14, 12)
        hud_layout.setSpacing(10)

        hud_top_row = QHBoxLayout()
        self.lbl_status_badge = QLabel("● 대기 중 (IDLE)")
        self.lbl_status_badge.setStyleSheet("color: #94a3b8; font-weight: bold; font-size: 14px;")

        self.lbl_countdown = QLabel("00.0s")
        self.lbl_countdown.setStyleSheet(
            "color: #38bdf8; font-weight: 800; font-size: 28px; font-family: 'Consolas', monospace;"
        )

        hud_top_row.addWidget(self.lbl_status_badge)
        hud_top_row.addStretch()
        hud_top_row.addWidget(self.lbl_countdown)
        hud_layout.addLayout(hud_top_row)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 1000)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        hud_layout.addWidget(self.progress_bar)

        hud_btn_row = QHBoxLayout()
        self.btn_manual_start = QPushButton("▶ 타이머 수동 시작")
        self.btn_manual_stop = QPushButton("⏹ 타이머 중지")
        hud_btn_row.addWidget(self.btn_manual_start)
        hud_btn_row.addWidget(self.btn_manual_stop)
        hud_layout.addLayout(hud_btn_row)

        main_layout.addWidget(hud_frame)

        tabs = QTabWidget()
        tabs.addTab(self._build_tab_hotkey_timer(), "⏱️ 단축키 & 타이머")
        tabs.addTab(self._build_tab_timer_overlay(), "🖥️ 오버레이 설정")
        tabs.addTab(self._build_tab_border(), "✨ 테두리 점등")
        tabs.addTab(self._build_tab_sound(), "🔊 사운드 알림")
        main_layout.addWidget(tabs)

        bottom_layout = QHBoxLayout()
        self.btn_test_all = QPushButton("⚡ 알림 효과 즉시 테스트 (소리 + 테두리)")
        self.btn_test_all.setObjectName("accentBtn")
        self.btn_save_config = QPushButton("💾 설정 저장")
        self.btn_save_config.setStyleSheet("padding: 10px 16px; font-weight: bold; min-height: 38px;")
        bottom_layout.addWidget(self.btn_test_all, 7)
        bottom_layout.addWidget(self.btn_save_config, 3)
        main_layout.addLayout(bottom_layout)

    def _build_tab_hotkey_timer(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)

        grp_hotkey = QGroupBox("글로벌 단축키 설정 (100% 무간섭 Read-Only)")
        grp_hk_layout = QVBoxLayout(grp_hotkey)
        grp_hk_layout.setSpacing(10)

        hk_input_row = QHBoxLayout()
        lbl_hk = QLabel("트리거 단축키:")
        lbl_hk.setStyleSheet("font-weight: 600;")
        self.edit_hotkey = QLineEdit()
        self.edit_hotkey.setPlaceholderText("예: right, f1, 0, space, ctrl+q")
        self.btn_record_hotkey = QPushButton("⌨️ 키 감지 등록")
        self.btn_record_hotkey.setObjectName("recordBtn")
        hk_input_row.addWidget(lbl_hk)
        hk_input_row.addWidget(self.edit_hotkey, 1)
        hk_input_row.addWidget(self.btn_record_hotkey)
        grp_hk_layout.addLayout(hk_input_row)

        lbl_desc = QLabel(
            "※ 키보드 입력을 가로채거나 차단하지 않는 순수 '읽기(Read-Only)' 방식입니다.<br>"
            "   (게임 플레이 중 창이 백그라운드 상태여도 감지되며, 게임 조작에 1ms의 간섭도 주지 않습니다)"
        )
        lbl_desc.setWordWrap(True)
        lbl_desc.setStyleSheet("color: #94a3b8; font-size: 12px; line-height: 1.4;")
        grp_hk_layout.addWidget(lbl_desc)

        layout.addWidget(grp_hotkey)

        grp_time = QGroupBox("타이머 시간 (초 단위)")
        grp_time_layout = QVBoxLayout(grp_time)
        grp_time_layout.setSpacing(12)

        time_row = QHBoxLayout()
        lbl_t = QLabel("쿨타임 시간:")
        lbl_t.setStyleSheet("font-weight: 600;")
        self.spin_timer_seconds = QDoubleSpinBox()
        self.spin_timer_seconds.setRange(0.5, 3600.0)
        self.spin_timer_seconds.setSingleStep(1.0)
        self.spin_timer_seconds.setDecimals(1)
        self.spin_timer_seconds.setSuffix(" 초")
        time_row.addWidget(lbl_t)
        time_row.addWidget(self.spin_timer_seconds, 1)
        grp_time_layout.addLayout(time_row)

        lbl_preset_title = QLabel("빠른 프리셋 선택:")
        lbl_preset_title.setStyleSheet("color: #94a3b8; font-size: 12px;")
        grp_time_layout.addWidget(lbl_preset_title)

        grid_preset = QGridLayout()
        grid_preset.setSpacing(8)
        preset_values = [10, 15, 30, 60, 120, 180]
        for idx, sec in enumerate(preset_values):
            btn = QPushButton(f"{sec}초 ({sec}s)")
            btn.setObjectName("presetBtn")
            btn.clicked.connect(lambda checked, s=sec: self.spin_timer_seconds.setValue(s))
            grid_preset.addWidget(btn, idx // 3, idx % 3)
        grp_time_layout.addLayout(grid_preset)

        layout.addWidget(grp_time)

        grp_overlap = QGroupBox("타이머 작동 중 단축키 재입력 시 동작 방식")
        grp_overlap_layout = QVBoxLayout(grp_overlap)
        grp_overlap_layout.setSpacing(10)

        self.radio_overlap_restart = QRadioButton("옵션 A: 기존 타이머 리셋 후 재시작 (기본값 - 권장)")
        self.radio_overlap_ignore = QRadioButton("옵션 B: 기존 타이머가 끝날 때까지 추가 입력 무시")

        self.overlap_group = QButtonGroup(self)
        self.overlap_group.addButton(self.radio_overlap_restart)
        self.overlap_group.addButton(self.radio_overlap_ignore)

        grp_overlap_layout.addWidget(self.radio_overlap_restart)
        grp_overlap_layout.addWidget(self.radio_overlap_ignore)

        layout.addWidget(grp_overlap)
        layout.addStretch()
        return widget

    def _build_tab_timer_overlay(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(12)

        # ── 1. 메이플스토리 화면 내 오버레이 ──
        grp_game = QGroupBox("1. 메이플스토리 화면 내 오버레이 (다른 창에 가려지면 자동 숨김)")
        grp_game_layout = QVBoxLayout(grp_game)
        grp_game_layout.setSpacing(10)

        self.chk_timer_overlay_enabled = QCheckBox("메이플스토리 화면 내 남은 시간 오버레이 표시")
        self.chk_timer_overlay_enabled.setStyleSheet("font-size: 13px; font-weight: bold; color: #38bdf8;")
        grp_game_layout.addWidget(self.chk_timer_overlay_enabled)

        self.chk_timer_overlay_only_running = QCheckBox("타이머 작동 중일 때만 표시 (대기 시 숨김)")
        grp_game_layout.addWidget(self.chk_timer_overlay_only_running)

        edge_row = QHBoxLayout()
        lbl_edge = QLabel("화면 변:")
        lbl_edge.setFixedWidth(68)
        lbl_edge.setStyleSheet("font-weight: 600;")
        edge_row.addWidget(lbl_edge)

        self.radio_edge_top = QRadioButton("상단")
        self.radio_edge_bottom = QRadioButton("하단")
        self.radio_edge_left = QRadioButton("좌측")
        self.radio_edge_right = QRadioButton("우측")

        self.overlay_edge_group = QButtonGroup(self)
        for rb in (self.radio_edge_top, self.radio_edge_bottom, self.radio_edge_left, self.radio_edge_right):
            self.overlay_edge_group.addButton(rb)
            edge_row.addWidget(rb)
        edge_row.addStretch()
        grp_game_layout.addLayout(edge_row)

        align_row = QHBoxLayout()
        lbl_align = QLabel("세부 정렬:")
        lbl_align.setFixedWidth(68)
        lbl_align.setStyleSheet("font-weight: 600;")
        align_row.addWidget(lbl_align)

        self.radio_align_left = QRadioButton("좌측")
        self.radio_align_center = QRadioButton("중앙")
        self.radio_align_right = QRadioButton("우측")

        self.overlay_align_group = QButtonGroup(self)
        for rb in (self.radio_align_left, self.radio_align_center, self.radio_align_right):
            self.overlay_align_group.addButton(rb)
            align_row.addWidget(rb)
        align_row.addStretch()
        grp_game_layout.addLayout(align_row)

        self.overlay_pos_preview = OverlayPositionPreviewWidget("MapleStory 화면", compact=False)
        grp_game_layout.addWidget(self.overlay_pos_preview)

        game_footer_row = QHBoxLayout()
        self.lbl_game_status = QLabel("● 메이플스토리 미실행 (게임 실행 시 자동 표시)")
        self.lbl_game_status.setStyleSheet("color: #94a3b8; font-size: 12px; font-weight: 600;")
        self.btn_preview_timer_overlay = QPushButton("👁️ 인게임 미리보기 (3초)")
        game_footer_row.addWidget(self.lbl_game_status, 1)
        game_footer_row.addWidget(self.btn_preview_timer_overlay)
        grp_game_layout.addLayout(game_footer_row)

        layout.addWidget(grp_game)

        # ── 2. 윈도우 화면 미니 오버레이 ──
        grp_desktop = QGroupBox("2. 윈도우 화면 미니 오버레이 (작은 크기 · 기본: 상단 중앙)")
        grp_desktop_layout = QVBoxLayout(grp_desktop)
        grp_desktop_layout.setSpacing(10)

        self.chk_desktop_overlay_enabled = QCheckBox("윈도우 화면 구석/변에 미니 타이머 오버레이 표시 (항시 동시 작동)")
        self.chk_desktop_overlay_enabled.setStyleSheet("font-size: 13px; font-weight: bold; color: #38bdf8;")
        grp_desktop_layout.addWidget(self.chk_desktop_overlay_enabled)

        self.chk_desktop_only_running = QCheckBox("타이머 작동 중일 때만 표시 (대기 시 숨김)")
        grp_desktop_layout.addWidget(self.chk_desktop_only_running)

        d_edge_row = QHBoxLayout()
        lbl_d_edge = QLabel("화면 변:")
        lbl_d_edge.setFixedWidth(68)
        lbl_d_edge.setStyleSheet("font-weight: 600;")
        d_edge_row.addWidget(lbl_d_edge)

        self.radio_desktop_edge_top = QRadioButton("상단")
        self.radio_desktop_edge_bottom = QRadioButton("하단")
        self.radio_desktop_edge_left = QRadioButton("좌측")
        self.radio_desktop_edge_right = QRadioButton("우측")

        self.desktop_edge_group = QButtonGroup(self)
        for rb in (
            self.radio_desktop_edge_top,
            self.radio_desktop_edge_bottom,
            self.radio_desktop_edge_left,
            self.radio_desktop_edge_right,
        ):
            self.desktop_edge_group.addButton(rb)
            d_edge_row.addWidget(rb)
        d_edge_row.addStretch()
        grp_desktop_layout.addLayout(d_edge_row)

        d_align_row = QHBoxLayout()
        lbl_d_align = QLabel("세부 정렬:")
        lbl_d_align.setFixedWidth(68)
        lbl_d_align.setStyleSheet("font-weight: 600;")
        d_align_row.addWidget(lbl_d_align)

        self.radio_desktop_align_left = QRadioButton("좌측")
        self.radio_desktop_align_center = QRadioButton("중앙")
        self.radio_desktop_align_right = QRadioButton("우측")

        self.desktop_align_group = QButtonGroup(self)
        for rb in (
            self.radio_desktop_align_left,
            self.radio_desktop_align_center,
            self.radio_desktop_align_right,
        ):
            self.desktop_align_group.addButton(rb)
            d_align_row.addWidget(rb)
        d_align_row.addStretch()
        grp_desktop_layout.addLayout(d_align_row)

        self.desktop_pos_preview = OverlayPositionPreviewWidget("Windows 화면 (미니)", compact=True)
        grp_desktop_layout.addWidget(self.desktop_pos_preview)

        self.btn_preview_desktop_overlay = QPushButton("👁️ 윈도우 미니 오버레이 미리보기 (3초)")
        grp_desktop_layout.addWidget(self.btn_preview_desktop_overlay)

        layout.addWidget(grp_desktop)

        lbl_hint = QLabel(
            "※ 두 오버레이 모두 기본 위치는 '상단 중앙'이며 해상도 변경에 맞춰 비율이 자동 조정됩니다.<br>"
            "   좌측/우측 변 선택 시 좌측=상단, 우측=하단으로 배치됩니다."
        )
        lbl_hint.setWordWrap(True)
        lbl_hint.setStyleSheet("color: #94a3b8; font-size: 12px; line-height: 1.4;")
        layout.addWidget(lbl_hint)

        layout.addStretch()
        return widget

    def _build_tab_border(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)

        self.chk_border_enabled = QCheckBox("모니터 전체화면 테두리 점등(Flash) 효과 사용")
        self.chk_border_enabled.setStyleSheet("font-size: 14px; font-weight: bold; color: #38bdf8;")
        layout.addWidget(self.chk_border_enabled)

        grp_border = QGroupBox("테두리 스타일 및 애니메이션 설정")
        grp_b_layout = QVBoxLayout(grp_border)
        grp_b_layout.setSpacing(12)

        color_row = QHBoxLayout()
        color_row.addWidget(QLabel("테두리 색상:"))
        self.btn_pick_color = QPushButton(" 색상 변경...")
        self.btn_pick_color.setStyleSheet("text-align: left; padding: 6px 12px;")
        color_row.addWidget(self.btn_pick_color, 1)
        grp_b_layout.addLayout(color_row)

        preset_color_row = QHBoxLayout()
        preset_color_row.addWidget(QLabel("추천 네온 컬러:"))
        neon_colors = [
            ("#00FF66", "네온 그린"),
            ("#FF0055", "네온 레드"),
            ("#00E5FF", "네온 시안"),
            ("#FFE600", "네온 옐로우"),
            ("#BD00FF", "네온 퍼플"),
        ]
        for c_hex, c_name in neon_colors:
            btn_chip = QPushButton()
            btn_chip.setIcon(create_color_icon(c_hex, 18))
            btn_chip.setToolTip(c_name)
            btn_chip.setStyleSheet("padding: 4px; min-width: 32px;")
            btn_chip.clicked.connect(lambda ch, h=c_hex: self._set_border_color(h))
            preset_color_row.addWidget(btn_chip)
        grp_b_layout.addLayout(preset_color_row)

        width_row = QHBoxLayout()
        width_row.addWidget(QLabel("테두리 두께:"))
        self.slider_border_width = QSlider(Qt.Orientation.Horizontal)
        self.slider_border_width.setRange(2, 40)
        self.lbl_border_width_val = QLabel("14 px")
        self.lbl_border_width_val.setFixedWidth(50)
        width_row.addWidget(self.slider_border_width, 1)
        width_row.addWidget(self.lbl_border_width_val)
        grp_b_layout.addLayout(width_row)

        dur_row = QHBoxLayout()
        dur_row.addWidget(QLabel("점등 지속 시간:"))
        self.spin_flash_duration = QDoubleSpinBox()
        self.spin_flash_duration.setRange(0.3, 5.0)
        self.spin_flash_duration.setSingleStep(0.2)
        self.spin_flash_duration.setSuffix(" 초")
        dur_row.addWidget(self.spin_flash_duration, 1)
        grp_b_layout.addLayout(dur_row)

        blink_row = QHBoxLayout()
        blink_row.addWidget(QLabel("깜빡임 횟수:"))
        self.spin_blink_count = QSpinBox()
        self.spin_blink_count.setRange(1, 10)
        self.spin_blink_count.setSuffix(" 회")
        blink_row.addWidget(self.spin_blink_count, 1)
        grp_b_layout.addLayout(blink_row)

        mon_row = QHBoxLayout()
        mon_row.addWidget(QLabel("적용 모니터:"))
        self.radio_mon_all = QRadioButton("모든 모니터")
        self.radio_mon_primary = QRadioButton("주 모니터만")
        self.mon_group = QButtonGroup(self)
        self.mon_group.addButton(self.radio_mon_all)
        self.mon_group.addButton(self.radio_mon_primary)
        mon_row.addWidget(self.radio_mon_all)
        mon_row.addWidget(self.radio_mon_primary)
        mon_row.addStretch()
        grp_b_layout.addLayout(mon_row)

        layout.addWidget(grp_border)

        self.btn_test_border = QPushButton("👁️ 테두리 점등 효과만 테스트")
        layout.addWidget(self.btn_test_border)
        layout.addStretch()
        return widget

    def _build_tab_sound(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)

        self.chk_sound_enabled = QCheckBox("타이머 종료 시 사운드 알림 사용")
        self.chk_sound_enabled.setStyleSheet("font-size: 14px; font-weight: bold; color: #38bdf8;")
        layout.addWidget(self.chk_sound_enabled)

        grp_sound = QGroupBox("알림음 종류 및 볼륨 설정")
        grp_s_layout = QVBoxLayout(grp_sound)
        grp_s_layout.setSpacing(12)

        vol_row = QHBoxLayout()
        vol_row.addWidget(QLabel("볼륨 조절:"))
        self.slider_volume = QSlider(Qt.Orientation.Horizontal)
        self.slider_volume.setRange(0, 100)
        self.lbl_volume_val = QLabel("80%")
        self.lbl_volume_val.setFixedWidth(50)
        vol_row.addWidget(self.slider_volume, 1)
        vol_row.addWidget(self.lbl_volume_val)
        grp_s_layout.addLayout(vol_row)

        self.radio_sound_default = QRadioButton("기본 맑은 챠임벨 (내장 무설치 사운드)")
        self.radio_sound_custom = QRadioButton("커스텀 오디오 파일 (.mp3, .wav)")
        self.sound_group = QButtonGroup(self)
        self.sound_group.addButton(self.radio_sound_default)
        self.sound_group.addButton(self.radio_sound_custom)

        grp_s_layout.addWidget(self.radio_sound_default)
        grp_s_layout.addWidget(self.radio_sound_custom)

        file_row = QHBoxLayout()
        self.edit_sound_path = QLineEdit()
        self.edit_sound_path.setPlaceholderText("커스텀 오디오 파일 경로 (.mp3, .wav)")
        self.btn_browse_sound = QPushButton("찾아보기...")
        file_row.addWidget(self.edit_sound_path, 1)
        file_row.addWidget(self.btn_browse_sound)
        grp_s_layout.addLayout(file_row)

        layout.addWidget(grp_sound)

        self.btn_test_sound = QPushButton("🎵 사운드만 재생 테스트")
        layout.addWidget(self.btn_test_sound)
        layout.addStretch()
        return widget

    def _init_tray_icon(self):
        self.tray_icon = QSystemTrayIcon(self)
        pix = QPixmap(32, 32)
        pix.fill(Qt.GlobalColor.transparent)
        p = QPainter(pix)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setBrush(QColor("#0ea5e9"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(2, 2, 28, 28)
        p.end()
        self.tray_icon.setIcon(QIcon(pix))
        self.tray_icon.setToolTip("MapleTimer - 글로벌 단축키 타이머")

        menu = QMenu()
        act_show = QAction("열기 (Open)", self)
        act_show.triggered.connect(self.showNormal)
        act_start = QAction("타이머 시작", self)
        act_start.triggered.connect(self.timer.start)
        act_stop = QAction("타이머 중지", self)
        act_stop.triggered.connect(self.timer.stop)
        act_quit = QAction("종료 (Exit)", self)
        act_quit.triggered.connect(self._quit_app)

        menu.addAction(act_show)
        menu.addSeparator()
        menu.addAction(act_start)
        menu.addAction(act_stop)
        menu.addSeparator()
        menu.addAction(act_quit)

        self.tray_icon.setContextMenu(menu)
        self.tray_icon.activated.connect(self._on_tray_activated)
        self.tray_icon.show()

    def _on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.showNormal()
            self.activateWindow()

    def _quit_app(self):
        self.hk.stop_hook()
        self.overlay.stop_all()
        if self.timer_overlay:
            self.timer_overlay.stop()
        if self.desktop_overlay:
            self.desktop_overlay.stop()
        self.tray_icon.hide()
        self.close()

    def _setup_connections(self):
        self.hk.timer_triggered.connect(self.timer.handle_hotkey_trigger)
        self.hk.key_captured.connect(self._on_key_captured)
        self.btn_record_hotkey.clicked.connect(self._on_record_clicked)
        self.edit_hotkey.textChanged.connect(self._on_hotkey_text_changed)

        self.timer.tick.connect(self._on_timer_tick)
        self.timer.started.connect(self._on_timer_started)
        self.timer.stopped.connect(self._on_timer_stopped)
        self.timer.finished.connect(self._on_timer_finished)

        self.btn_manual_start.clicked.connect(self.timer.start)
        self.btn_manual_stop.clicked.connect(self.timer.stop)

        self.spin_timer_seconds.valueChanged.connect(self._on_time_changed)
        self.radio_overlap_restart.toggled.connect(self._on_overlap_changed)
        self.radio_overlap_ignore.toggled.connect(self._on_overlap_changed)

        # 인게임 타이머 오버레이 연결
        self.chk_timer_overlay_enabled.toggled.connect(self._on_timer_overlay_setting_changed)
        self.chk_timer_overlay_only_running.toggled.connect(self._on_timer_overlay_setting_changed)
        for rb in (
            self.radio_edge_top,
            self.radio_edge_bottom,
            self.radio_edge_left,
            self.radio_edge_right,
            self.radio_align_left,
            self.radio_align_center,
            self.radio_align_right,
        ):
            rb.toggled.connect(self._on_timer_overlay_setting_changed)
        self.btn_preview_timer_overlay.clicked.connect(self._preview_timer_overlay)
        if self.timer_overlay:
            self.timer_overlay.game_status_changed.connect(self._on_game_status_changed)
            if self.timer_overlay._last_game_detected is not None:
                self._on_game_status_changed(
                    bool(self.timer_overlay._last_game_detected),
                    self.timer_overlay._last_game_res[0],
                    self.timer_overlay._last_game_res[1],
                )

        # 윈도우 화면 미니 오버레이 연결
        self.chk_desktop_overlay_enabled.toggled.connect(self._on_desktop_overlay_setting_changed)
        self.chk_desktop_only_running.toggled.connect(self._on_desktop_overlay_setting_changed)
        for rb in (
            self.radio_desktop_edge_top,
            self.radio_desktop_edge_bottom,
            self.radio_desktop_edge_left,
            self.radio_desktop_edge_right,
            self.radio_desktop_align_left,
            self.radio_desktop_align_center,
            self.radio_desktop_align_right,
        ):
            rb.toggled.connect(self._on_desktop_overlay_setting_changed)
        self.btn_preview_desktop_overlay.clicked.connect(self._preview_desktop_overlay)

        self.btn_pick_color.clicked.connect(self._open_color_dialog)
        self.slider_border_width.valueChanged.connect(self._on_border_width_changed)
        self.btn_test_border.clicked.connect(self._test_border_effect)

        self.slider_volume.valueChanged.connect(self._on_volume_changed)
        self.btn_browse_sound.clicked.connect(self._browse_custom_sound)
        self.btn_test_sound.clicked.connect(self._test_sound_effect)

        self.btn_test_all.clicked.connect(self._test_all_effects)
        self.btn_save_config.clicked.connect(self._save_config_from_ui)

    def _get_selected_overlay_edge(self) -> str:
        if self.radio_edge_bottom.isChecked():
            return "bottom"
        if self.radio_edge_left.isChecked():
            return "left"
        if self.radio_edge_right.isChecked():
            return "right"
        return "top"

    def _get_selected_overlay_align(self) -> str:
        if self.radio_align_left.isChecked():
            return "left"
        if self.radio_align_right.isChecked():
            return "right"
        return "center"

    def _get_selected_desktop_edge(self) -> str:
        if self.radio_desktop_edge_bottom.isChecked():
            return "bottom"
        if self.radio_desktop_edge_left.isChecked():
            return "left"
        if self.radio_desktop_edge_right.isChecked():
            return "right"
        return "top"

    def _get_selected_desktop_align(self) -> str:
        if self.radio_desktop_align_left.isChecked():
            return "left"
        if self.radio_desktop_align_right.isChecked():
            return "right"
        return "center"

    def _update_align_labels(self, edge: str, rb_left, rb_center, rb_right):
        if edge in ("left", "right"):
            rb_left.setText("좌측 (상단)")
            rb_center.setText("중앙")
            rb_right.setText("우측 (하단)")
        else:
            rb_left.setText("좌측")
            rb_center.setText("중앙")
            rb_right.setText("우측")

    def _apply_timer_overlay_settings(self, save: bool = False):
        enabled = self.chk_timer_overlay_enabled.isChecked()
        only_running = self.chk_timer_overlay_only_running.isChecked()
        edge = self._get_selected_overlay_edge()
        align = self._get_selected_overlay_align()

        self._update_align_labels(edge, self.radio_align_left, self.radio_align_center, self.radio_align_right)
        self.overlay_pos_preview.set_position(edge, align)

        if self.timer_overlay:
            self.timer_overlay.configure(enabled, edge, align, only_running)

        if save:
            self.cfg.set("timer_overlay_enabled", enabled)
            self.cfg.set("timer_overlay_edge", edge)
            self.cfg.set("timer_overlay_align", align)
            self.cfg.set("timer_overlay_only_running", only_running)
            self.cfg.save()

    def _apply_desktop_overlay_settings(self, save: bool = False):
        enabled = self.chk_desktop_overlay_enabled.isChecked()
        only_running = self.chk_desktop_only_running.isChecked()
        edge = self._get_selected_desktop_edge()
        align = self._get_selected_desktop_align()

        self._update_align_labels(
            edge,
            self.radio_desktop_align_left,
            self.radio_desktop_align_center,
            self.radio_desktop_align_right,
        )
        self.desktop_pos_preview.set_position(edge, align)

        if self.desktop_overlay:
            self.desktop_overlay.configure(enabled, edge, align, only_running)

        if save:
            self.cfg.set("desktop_overlay_enabled", enabled)
            self.cfg.set("desktop_overlay_edge", edge)
            self.cfg.set("desktop_overlay_align", align)
            self.cfg.set("desktop_overlay_only_running", only_running)
            self.cfg.save()

    def _sync_overlays_timer_state(self, remaining: float, progress: float, state: str):
        if self.timer_overlay:
            self.timer_overlay.set_timer_state(remaining, progress, state)
        if self.desktop_overlay:
            self.desktop_overlay.set_timer_state(remaining, progress, state)

    def _load_config_to_ui(self):
        hk = self.cfg.get("hotkey", "right")
        self.edit_hotkey.setText(hk)
        self.hk.set_target_hotkey(hk)

        sec = float(self.cfg.get("timer_seconds", 15.0))
        self.spin_timer_seconds.setValue(sec)
        self.timer.set_duration(sec)

        overlap = self.cfg.get("overlap_action", "restart")
        if overlap == "ignore":
            self.radio_overlap_ignore.setChecked(True)
        else:
            self.radio_overlap_restart.setChecked(True)
        self.timer.set_overlap_action(overlap)

        # 인게임 타이머 오버레이 설정 로드 (기본: 활성화, 상단 중앙)
        self.chk_timer_overlay_enabled.setChecked(bool(self.cfg.get("timer_overlay_enabled", True)))
        self.chk_timer_overlay_only_running.setChecked(bool(self.cfg.get("timer_overlay_only_running", False)))

        edge = self.cfg.get("timer_overlay_edge", "top")
        if edge == "bottom":
            self.radio_edge_bottom.setChecked(True)
        elif edge == "left":
            self.radio_edge_left.setChecked(True)
        elif edge == "right":
            self.radio_edge_right.setChecked(True)
        else:
            self.radio_edge_top.setChecked(True)

        align = self.cfg.get("timer_overlay_align", "center")
        if align == "left":
            self.radio_align_left.setChecked(True)
        elif align == "right":
            self.radio_align_right.setChecked(True)
        else:
            self.radio_align_center.setChecked(True)

        self._apply_timer_overlay_settings(save=False)

        # 윈도우 화면 미니 오버레이 설정 로드 (기본: 활성화, 상단 중앙, 인게임과 항시 동시 작동)
        self.chk_desktop_overlay_enabled.setChecked(bool(self.cfg.get("desktop_overlay_enabled", True)))
        self.chk_desktop_only_running.setChecked(bool(self.cfg.get("desktop_overlay_only_running", False)))

        d_edge = self.cfg.get("desktop_overlay_edge", "top")
        if d_edge == "bottom":
            self.radio_desktop_edge_bottom.setChecked(True)
        elif d_edge == "left":
            self.radio_desktop_edge_left.setChecked(True)
        elif d_edge == "right":
            self.radio_desktop_edge_right.setChecked(True)
        else:
            self.radio_desktop_edge_top.setChecked(True)

        d_align = self.cfg.get("desktop_overlay_align", "center")
        if d_align == "left":
            self.radio_desktop_align_left.setChecked(True)
        elif d_align == "right":
            self.radio_desktop_align_right.setChecked(True)
        else:
            self.radio_desktop_align_center.setChecked(True)

        self._apply_desktop_overlay_settings(save=False)

        self.chk_border_enabled.setChecked(self.cfg.get("border_enabled", True))
        self._set_border_color(self.cfg.get("border_color", "#00FF66"))
        self.slider_border_width.setValue(int(self.cfg.get("border_width", 14)))
        self.lbl_border_width_val.setText(f"{self.slider_border_width.value()} px")
        self.spin_flash_duration.setValue(float(self.cfg.get("flash_duration", 1.5)))
        self.spin_blink_count.setValue(int(self.cfg.get("blink_count", 3)))
        if self.cfg.get("target_monitors", "all") == "primary":
            self.radio_mon_primary.setChecked(True)
        else:
            self.radio_mon_all.setChecked(True)

        self.chk_sound_enabled.setChecked(self.cfg.get("sound_enabled", True))
        self.slider_volume.setValue(int(self.cfg.get("volume", 80)))
        self.lbl_volume_val.setText(f"{self.slider_volume.value()}%")
        if self.cfg.get("sound_type", "default") == "custom":
            self.radio_sound_custom.setChecked(True)
        else:
            self.radio_sound_default.setChecked(True)
        self.edit_sound_path.setText(self.cfg.get("custom_sound_path", ""))

        initial_text = f"{sec:04.1f}s"
        self.lbl_countdown.setText(initial_text)
        self.overlay_pos_preview.set_sample_text(initial_text)
        self.desktop_pos_preview.set_sample_text(initial_text)
        self._sync_overlays_timer_state(sec, 0.0, "idle")

    def _save_config_from_ui(self):
        self.cfg.set("hotkey", self.edit_hotkey.text().strip().lower())
        self.cfg.set("timer_seconds", self.spin_timer_seconds.value())
        self.cfg.set("overlap_action", "ignore" if self.radio_overlap_ignore.isChecked() else "restart")

        self.cfg.set("timer_overlay_enabled", self.chk_timer_overlay_enabled.isChecked())
        self.cfg.set("timer_overlay_edge", self._get_selected_overlay_edge())
        self.cfg.set("timer_overlay_align", self._get_selected_overlay_align())
        self.cfg.set("timer_overlay_only_running", self.chk_timer_overlay_only_running.isChecked())

        self.cfg.set("desktop_overlay_enabled", self.chk_desktop_overlay_enabled.isChecked())
        self.cfg.set("desktop_overlay_edge", self._get_selected_desktop_edge())
        self.cfg.set("desktop_overlay_align", self._get_selected_desktop_align())
        self.cfg.set("desktop_overlay_only_running", self.chk_desktop_only_running.isChecked())

        self.cfg.set("border_enabled", self.chk_border_enabled.isChecked())
        self.cfg.set("border_color", self._current_color_hex)
        self.cfg.set("border_width", self.slider_border_width.value())
        self.cfg.set("flash_duration", self.spin_flash_duration.value())
        self.cfg.set("blink_count", self.spin_blink_count.value())
        self.cfg.set("target_monitors", "primary" if self.radio_mon_primary.isChecked() else "all")

        self.cfg.set("sound_enabled", self.chk_sound_enabled.isChecked())
        self.cfg.set("sound_type", "custom" if self.radio_sound_custom.isChecked() else "default")
        self.cfg.set("custom_sound_path", self.edit_sound_path.text().strip())
        self.cfg.set("volume", self.slider_volume.value())

        if self.cfg.save():
            QMessageBox.information(
                self,
                "저장 완료",
                "설정이 성공적으로 저장되었습니다.\n(프로그램을 재실행해도 유지됩니다)",
            )

    @pyqtSlot()
    def _on_record_clicked(self):
        self.btn_record_hotkey.setText("⌨️ 원하는 키를 누르세요...")
        self.btn_record_hotkey.setStyleSheet("background-color: #b45309; border-color: #f59e0b; color: white;")
        self.hk.start_recording()

    @pyqtSlot(str)
    def _on_key_captured(self, key_str: str):
        self.edit_hotkey.setText(key_str)
        self.btn_record_hotkey.setText("⌨️ 키 감지 등록")
        self.btn_record_hotkey.setStyleSheet("")
        self._on_hotkey_text_changed(key_str)

    def _on_hotkey_text_changed(self, text: str):
        cleaned = text.strip().lower()
        self.hk.set_target_hotkey(cleaned)
        self.cfg.set("hotkey", cleaned)
        self.cfg.save()

    def _on_time_changed(self, val: float):
        self.timer.set_duration(val)
        if not self.timer.is_running:
            text = f"{val:04.1f}s"
            self.lbl_countdown.setText(text)
            self.overlay_pos_preview.set_sample_text(text)
            self.desktop_pos_preview.set_sample_text(text)
            self._sync_overlays_timer_state(val, 0.0, "idle")
        self.cfg.set("timer_seconds", val)
        self.cfg.save()

    def _on_overlap_changed(self):
        action = "ignore" if self.radio_overlap_ignore.isChecked() else "restart"
        self.timer.set_overlap_action(action)
        self.cfg.set("overlap_action", action)
        self.cfg.save()

    def _on_timer_overlay_setting_changed(self):
        self._apply_timer_overlay_settings(save=True)

    def _on_desktop_overlay_setting_changed(self):
        self._apply_desktop_overlay_settings(save=True)

    @pyqtSlot(bool, int, int)
    def _on_game_status_changed(self, detected: bool, width: int, height: int):
        if detected:
            self.lbl_game_status.setText(f"● 메이플스토리 창 감지됨 ({width}×{height} - 자동 비율 적용 중)")
            self.lbl_game_status.setStyleSheet("color: #10b981; font-size: 12px; font-weight: 600;")
        else:
            self.lbl_game_status.setText("● 메이플스토리 미실행 (게임 실행 시 화면 내 자동 표시)")
            self.lbl_game_status.setStyleSheet("color: #94a3b8; font-size: 12px; font-weight: 600;")

    def _preview_timer_overlay(self):
        if self.timer_overlay:
            self.timer_overlay.start_preview(3000)

    def _preview_desktop_overlay(self):
        if self.desktop_overlay:
            self.desktop_overlay.start_preview(3000)

    def _set_border_color(self, hex_code: str):
        self._current_color_hex = hex_code
        self.btn_pick_color.setIcon(create_color_icon(hex_code, 18))
        self.btn_pick_color.setText(f" {hex_code.upper()} (클릭하여 변경)")
        self.cfg.set("border_color", hex_code)
        self.cfg.save()

    def _open_color_dialog(self):
        col = QColorDialog.getColor(QColor(self._current_color_hex), self, "테두리 점등 색상 선택")
        if col.isValid():
            self._set_border_color(col.name().upper())

    def _on_border_width_changed(self, val: int):
        self.lbl_border_width_val.setText(f"{val} px")
        self.cfg.set("border_width", val)
        self.cfg.save()

    def _on_volume_changed(self, val: int):
        self.lbl_volume_val.setText(f"{val}%")
        self.cfg.set("volume", val)
        self.cfg.save()

    def _browse_custom_sound(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "오디오 파일 선택",
            "",
            "오디오 파일 (*.mp3 *.wav);;모든 파일 (*.*)",
        )
        if path:
            self.edit_sound_path.setText(path)
            self.radio_sound_custom.setChecked(True)
            self.cfg.set("custom_sound_path", path)
            self.cfg.set("sound_type", "custom")
            self.cfg.save()

    @pyqtSlot()
    def _on_timer_started(self):
        self.lbl_status_badge.setText("● 쿨타임 작동 중 (RUNNING)")
        self.lbl_status_badge.setStyleSheet("color: #10b981; font-weight: bold; font-size: 14px;")
        self._sync_overlays_timer_state(self.timer.duration, 0.0, "running")

    @pyqtSlot()
    def _on_timer_stopped(self):
        self.lbl_status_badge.setText("● 중지됨 (STOPPED)")
        self.lbl_status_badge.setStyleSheet("color: #ef4444; font-weight: bold; font-size: 14px;")
        self.progress_bar.setValue(0)
        self.lbl_countdown.setText(f"{self.timer.duration:04.1f}s")
        self._sync_overlays_timer_state(self.timer.duration, 0.0, "stopped")

    @pyqtSlot(float, float)
    def _on_timer_tick(self, remaining: float, progress: float):
        self.lbl_countdown.setText(f"{remaining:04.1f}s")
        self.progress_bar.setValue(int(progress * 1000))
        if self.timer.is_running:
            self._sync_overlays_timer_state(remaining, progress, "running")

    @pyqtSlot()
    def _on_timer_finished(self):
        self.lbl_status_badge.setText("● 타이머 완료! (ALERT)")
        self.lbl_status_badge.setStyleSheet("color: #f59e0b; font-weight: bold; font-size: 14px;")
        self.progress_bar.setValue(1000)
        self.lbl_countdown.setText("00.0s")
        self._sync_overlays_timer_state(0.0, 1.0, "finished")
        self._trigger_alert_effects()

    def _trigger_alert_effects(self):
        if self.chk_sound_enabled.isChecked():
            snd_type = "custom" if self.radio_sound_custom.isChecked() else "default"
            custom_path = self.edit_sound_path.text().strip()
            vol = self.slider_volume.value()
            self.sound.play(snd_type, custom_path, vol)

        if self.chk_border_enabled.isChecked():
            target = "primary" if self.radio_mon_primary.isChecked() else "all"
            self.overlay.flash(
                color_hex=self._current_color_hex,
                width=self.slider_border_width.value(),
                duration=self.spin_flash_duration.value(),
                blink_count=self.spin_blink_count.value(),
                target=target,
            )

    def _test_sound_effect(self):
        snd_type = "custom" if self.radio_sound_custom.isChecked() else "default"
        custom_path = self.edit_sound_path.text().strip()
        vol = self.slider_volume.value()
        self.sound.play(snd_type, custom_path, vol)

    def _test_border_effect(self):
        target = "primary" if self.radio_mon_primary.isChecked() else "all"
        self.overlay.flash(
            color_hex=self._current_color_hex,
            width=self.slider_border_width.value(),
            duration=self.spin_flash_duration.value(),
            blink_count=self.spin_blink_count.value(),
            target=target,
        )

    def _test_all_effects(self):
        self._trigger_alert_effects()
