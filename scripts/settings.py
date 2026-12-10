"""读取安装生成的本机配置。"""
import json
from pathlib import Path

CONFIG = Path(__file__).resolve().parents[1] / ".feishu-center.json"


def settings():
    try:
        return json.loads(CONFIG.read_text())
    except FileNotFoundError:
        raise ValueError("尚未配置项目中心，请先运行 bash setup.sh。") from None
