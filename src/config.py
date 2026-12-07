"""
config.py - 설정 관리 모듈 (%APPDATA% 숨김 저장 및 코드 내장 기본값 지원)
프로그램 옆에 config.json이 노출되지 않고 단일 .exe 파일만 깔끔하게 유지됩니다.
"""

import os
import json

DEFAULT_CONFIG = {
    # 단축키 & 타이머
    "hotkey": "right",
    "timer_seconds": 15.0,
    "overlap_action": "restart",

    # 테두리 점등 효과
    "border_enabled": True,
    "border_color": "#00FF66",
    "border_width": 14,
    "flash_duration": 1.5,
    "blink_count": 3,
    "target_monitors": "all",

    # 사운드 알림
    "sound_enabled": True,
    "sound_type": "default",
    "custom_sound_path": "",
    "volume": 80,

    # 윈도우 모니터 화면 타이머 오버레이 (순수 OS 화면 기준, 게임 프로세스/창 미접근)
    "desktop_overlay_enabled": True,
    "desktop_overlay_edge": "top",
    "desktop_overlay_align": "center",
    "desktop_overlay_size": "mini",
    "desktop_overlay_only_running": False,
    "desktop_overlay_monitors": "primary",
}


def get_appdata_config_path() -> str:
    """%APPDATA%\\MapleTimer\\config.json 경로 반환 및 디렉터리 자동 생성"""
    appdata = os.environ.get("APPDATA")
    if not appdata:
        appdata = os.path.expanduser("~")
    target_dir = os.path.join(appdata, "MapleTimer")
    try:
        os.makedirs(target_dir, exist_ok=True)
    except Exception:
        pass
    return os.path.join(target_dir, "config.json")


CONFIG_FILE = get_appdata_config_path()


class ConfigManager:
    """
    설정 데이터를 관리하는 클래스.
    외부 파일이 없어도 코드 내장 DEFAULT_CONFIG로 즉시 구동되며,
    사용자가 설정을 변경하면 %APPDATA%\\MapleTimer\\config.json에 저장됩니다.
    """

    def __init__(self, filepath=None):
        self.filepath = filepath or CONFIG_FILE
        self.data = dict(DEFAULT_CONFIG)
        self.load()

    def load(self):
        if os.path.exists(self.filepath):
            try:
                with open(self.filepath, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                for k, v in DEFAULT_CONFIG.items():
                    self.data[k] = loaded.get(k, v)
            except Exception:
                self.data = dict(DEFAULT_CONFIG)
        else:
            self.data = dict(DEFAULT_CONFIG)

    def save(self):
        try:
            target_dir = os.path.dirname(self.filepath)
            os.makedirs(target_dir, exist_ok=True)
            with open(self.filepath, "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False, indent=2)
            return True
        except Exception:
            return False

    def get(self, key, default=None):
        return self.data.get(key, default)

    def set(self, key, value):
        self.data[key] = value

    def update(self, new_data):
        self.data.update(new_data)
        self.save()
