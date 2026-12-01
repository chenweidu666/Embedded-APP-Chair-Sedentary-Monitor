"""运行状态文件：后台服务写、托盘/CLI 读（避免两个进程抢同一个 BLE 链路）。

位置在 XDG_RUNTIME_DIR（登录会话级、注销即清），例如
/run/user/1000/chair-monitor-status.json。
"""

from __future__ import annotations

import json
import os
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, Optional

_RUNTIME = os.environ.get("XDG_RUNTIME_DIR") or tempfile.gettempdir()
STATUS_PATH = Path(_RUNTIME) / "chair-monitor-status.json"


def write(data: Dict[str, Any]) -> None:
    """原子写：先写临时文件再 rename，读端不会读到半个 JSON。"""
    payload = dict(data)
    payload["_updated"] = time.time()
    payload["_pid"] = os.getpid()
    try:
        tmp = STATUS_PATH.with_suffix(".tmp")
        with open(tmp, "w") as fh:
            json.dump(payload, fh, ensure_ascii=False)
        os.replace(tmp, STATUS_PATH)
    except OSError:
        pass


def read(max_age: float = 10.0) -> Optional[Dict[str, Any]]:
    """读取状态；文件不存在或过旧（>max_age 秒）返回 None。"""
    try:
        with open(STATUS_PATH) as fh:
            data = json.load(fh)
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return None
    if time.time() - float(data.get("_updated", 0)) > max_age:
        return None
    return data


def clear() -> None:
    try:
        STATUS_PATH.unlink()
    except OSError:
        pass


def age() -> Optional[float]:
    try:
        return time.time() - STATUS_PATH.stat().st_mtime
    except OSError:
        return None
