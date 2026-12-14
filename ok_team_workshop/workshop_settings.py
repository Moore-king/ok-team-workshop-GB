"""工坊功能开关（v1.2.3）：插件目录 settings.json 的 workshop_enabled 字段。

关闭时：兼容层（TeamCodeCompat.install）不挂载、页签只渲染开关卡片，
队伍代码注入与工坊数据访问全部跳过——宿主文件依旧零改动。
开启需重启软件生效。
"""
import json
from pathlib import Path

SETTINGS_FILE = Path(__file__).resolve().parent / "settings.json"


def is_enabled() -> bool:
    try:
        return json.loads(SETTINGS_FILE.read_text(encoding="utf-8")).get("workshop_enabled") is True
    except Exception:
        return True   # 无配置文件 = 默认开启（保持 1.2.2 及以前行为）


def set_enabled(enabled: bool) -> None:
    SETTINGS_FILE.write_text(
        json.dumps({"workshop_enabled": bool(enabled)}, ensure_ascii=False),
        encoding="utf-8")
