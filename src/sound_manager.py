"""
sound_manager.py - 사운드 알림 및 볼륨 관리 모듈
"""

import os
import io
import wave
import struct
import math
import threading

try:
    import pygame
    PYGAME_AVAILABLE = True
except ImportError:
    PYGAME_AVAILABLE = False

try:
    import winsound
    WINSOUND_AVAILABLE = True
except ImportError:
    WINSOUND_AVAILABLE = False


def create_in_memory_chime() -> bytes:
    sample_rate = 44100
    duration = 0.55
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        n_frames = int(sample_rate * duration)
        raw_data = bytearray()

        for i in range(n_frames):
            t = i / sample_rate
            decay = max(0.0, 1.0 - t / duration) ** 1.8
            s1 = math.sin(2.0 * math.pi * 1046.5 * t) * 0.55
            s2 = math.sin(2.0 * math.pi * 1567.98 * t) * 0.45
            sample_val = int((s1 + s2) * decay * 32767.0 * 0.85)
            clamped = max(-32767, min(32767, sample_val))
            raw_data += struct.pack("<h", clamped)

        wf.writeframes(raw_data)
    buf.seek(0)
    return buf.read()


class SoundManager:
    """오디오 재생 및 볼륨 컨트롤 매니저"""

    def __init__(self):
        self._pygame_ready = False
        self._default_sound = None
        self._cached_custom_path = None
        self._cached_custom_sound = None

        if PYGAME_AVAILABLE:
            try:
                pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
                self._pygame_ready = True
                chime_bytes = create_in_memory_chime()
                self._default_sound = pygame.mixer.Sound(io.BytesIO(chime_bytes))
            except Exception as e:
                print(f"[SoundManager] pygame.mixer 초기화 실패: {e}")
                self._pygame_ready = False

    def play(self, sound_type="default", custom_path="", volume=80):
        threading.Thread(
            target=self._play_worker,
            args=(sound_type, custom_path, volume),
            daemon=True,
        ).start()

    def _play_worker(self, sound_type, custom_path, volume):
        vol_ratio = max(0.0, min(1.0, volume / 100.0))

        if not self._pygame_ready:
            if WINSOUND_AVAILABLE:
                try:
                    winsound.Beep(1200, 300)
                except Exception:
                    pass
            return

        try:
            sound_obj = None

            if sound_type == "custom" and custom_path and os.path.exists(custom_path):
                if self._cached_custom_path != custom_path:
                    try:
                        self._cached_custom_sound = pygame.mixer.Sound(custom_path)
                        self._cached_custom_path = custom_path
                    except Exception as e:
                        print(f"[SoundManager] 커스텀 파일 로드 실패 ({e}), 기본 사운드로 대체")
                        self._cached_custom_sound = None
                sound_obj = self._cached_custom_sound

            if sound_obj is None:
                sound_obj = self._default_sound

            if sound_obj:
                sound_obj.set_volume(vol_ratio)
                sound_obj.play()
            elif WINSOUND_AVAILABLE:
                winsound.Beep(1200, 300)
        except Exception as e:
            print(f"[SoundManager] 사운드 재생 오류: {e}")
            if WINSOUND_AVAILABLE:
                try:
                    winsound.Beep(1200, 300)
                except Exception:
                    pass
