"""创建项目文档并将其链接写回飞书项目记录。"""
import fcntl
from html import escape
import json
import os
from pathlib import Path
import subprocess
from urllib.parse import urlsplit

from settings import settings

FIELD = "项目名称"


def cli(*args, content=None):
    result = subprocess.run([settings().get("cli", "lark-cli"), *args, "--as", "user"], input=content,
                            capture_output=True, text=True, timeout=60)
    if result.returncode:
        raise ValueError("飞书文档步骤失败，请检查文档库授权和目录权限。")
    response = json.loads(result.stdout)
    if response.get("ok") is False or response.get("code", 0):
        raise ValueError("飞书未确认文档操作成功。")
    return response["data"]


def link_project(record_id, record_url, fields, recovery_url=None):
    config = settings()
    base, table = config["base"], config["projects"]
    record_path = f"/open-apis/bitable/v1/apps/{base}/tables/{table}/records/{record_id}"
    state = Path.home() / ".local" / "state" / "feishu-project-center" / base
    state.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (state / (record_id + ".lock")).open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        record = cli("api", "GET", record_path)["record"]
        title = record["fields"].get(FIELD)
        if isinstance(title, list):
            for segment in title:
                if segment.get("type") == "url" and segment.get("link"):
                    return segment["link"]
            title = "".join(segment.get("text", "") for segment in title)
        title = title or fields[FIELD]
        receipt = state / (record_id + ".json")
        if recovery_url:
            if urlsplit(recovery_url).hostname != urlsplit(config["origin"]).hostname:
                raise ValueError("请提供目标飞书文档的链接。")
            url = recovery_url
        elif receipt.exists():
            url = json.loads(receipt.read_text())["url"]
            if not url:
                raise ValueError("文档创建的回执不确定，请在项目复盘目录核对。若已创建，用 --document-url 提供链接以补写关联。")
        else:
            receipt.write_text('{"url": null}')
            content = (
                f'<p><a href="{escape(record_url, quote=True)}">返回飞书项目记录</a></p>'
                f'<h2>项目描述</h2><p>{escape(fields["项目描述"])}</p>'
            )
            document = cli("docs", "+create", "--parent-token", config["parent"], "--title",
                           title, "--content", "-", content=content)
            url = document.get("document", document)["url"]
        temp = receipt.with_suffix(".tmp")
        temp.write_text(json.dumps({"url": url}))
        os.replace(temp, receipt)
        cli("api", "PUT", record_path, "--data", json.dumps(
            {"fields": {FIELD: [{"type": "url", "text": title, "link": url}]}}))
        return url
