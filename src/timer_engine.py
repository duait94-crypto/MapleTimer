"""
timer_engine.py - 고정밀 쿨타임 카운트다운 타이머 엔진 모듈
"""

import time
from PyQt6.QtCore import QObject, QTimer, pyqtSignal


class TimerEngine(QObject):
    """
    time.monotonic() 기반 고정밀 카운트다운 타이머.
    시스템 부하나 절전 모드에서도 타이머 드리프트 없이 정확한 시간 계산 및 이벤트를 발행합니다.
    """

    tick = pyqtSignal(float, float)
    finished = pyqtSignal()
    started = pyqtSignal()
    stopped = pyqtSignal()

    def __init__(self, duration_seconds=15.0, overlap_action="restart"):
        super().__init__()
        self.duration = float(duration_seconds)
        self.overlap_action = overlap_action

        self.is_running = False
        self._start_time = 0.0
        self._end_time = 0.0

        self._qtimer = QTimer(self)
        self._qtimer.setInterval(50)
        self._qtimer.timeout.connect(self._on_tick)

    def set_duration(self, seconds: float):
        self.duration = max(0.1, float(seconds))

    def set_overlap_action(self, action: str):
        self.overlap_action = action

    def handle_hotkey_trigger(self):
        if not self.is_running:
            self.start()
            return
        if self.overlap_action == "restart":
            self.start()
            return
        elif self.overlap_action == "ignore":
            return

    def start(self):
        now = time.monotonic()
        self._start_time = now
        self._end_time = now + self.duration
        self.is_running = True

        if not self._qtimer.isActive():
            self._qtimer.start()

        self.started.emit()
        self.tick.emit(self.duration, 0.0)

    def stop(self):
        if self.is_running:
            self.is_running = False
            self._qtimer.stop()
            self.stopped.emit()
            self.tick.emit(0.0, 0.0)

    def _on_tick(self):
        if not self.is_running:
            return

        now = time.monotonic()
        remaining = self._end_time - now

        if remaining <= 0.0:
            self.is_running = False
            self._qtimer.stop()
            self.tick.emit(0.0, 1.0)
            self.finished.emit()
            return

        elapsed = self.duration - remaining
        progress = max(0.0, min(1.0, elapsed / self.duration))
        self.tick.emit(remaining, progress)
