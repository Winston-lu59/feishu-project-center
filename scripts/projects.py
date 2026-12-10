"""从任意目录运行 list，或在已绑定目录运行 show。"""
import argparse
import json
from pathlib import Path
import subprocess
import sys

if __package__:
    from .settings import settings
else:
    from settings import settings

# Logical table keys used by the query layer.
PROJECTS = "projects"
TASKS = "tasks"
MARKER = ".feishu-project-id"


def page(table, offset):
    config = settings()
    args = [config.get("cli", "lark-cli"), "base", "+record-list", "--as", "user", "--base-token",
            config["base"], "--table-id", config[table], "--format", "json", "--limit", "200",
            "--offset", str(offset)]
    result = subprocess.run(args, capture_output=True, text=True, timeout=60)
    if result.returncode:
        raise ValueError("飞书查询失败，请检查网络、登录状态和读取权限。")
    return json.loads(result.stdout)["data"]


def records(table, fetch=page):
    offset = 0
    rows = []
    while True:
        data = fetch(table, offset)
        for rid, cells in zip(data["record_id_list"], data["data"], strict=True):
            rows.append(dict(zip(data["fields"], cells, strict=True), id=rid))
        if not data["has_more"]:
            return rows
        following = data["next_offset"]
        if following <= offset:
            raise ValueError("飞书分页未前进，请重试。")
        offset = following


def bound(directory):
    for root in (directory, *directory.parents):
        marker = root / MARKER
        if marker.exists():
            return marker.read_text().strip()
        if (root / ".git").exists():
            break
    raise ValueError("当前目录尚未绑定项目，请先用 list 查询项目 ID，再用 bind 绑定。")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="action", required=True)
    listing = commands.add_parser("list", help="查询整个项目中心")
    listing.add_argument("--state", choices=["待完善", "待做", "进行中", "待复盘", "已完成"])
    listing.add_argument("--priority", choices=["紧急", "一般", "不急"])
    commands.add_parser("show", help="查看项目及其需求").add_argument("id", nargs="?")
    commands.add_parser("bind", help="将当前目录绑定到项目记录 ID").add_argument("id")
    args = cli.parse_args()
    projects = [p for p in records(PROJECTS) if p["项目名称"]]
    directory = Path.cwd()
    if args.action == "list":
        return [p for p in projects if (not args.state or args.state in (p["状态"] or []))
                and (not args.priority or args.priority in (p["优先级"] or []))]
    rid = args.id or bound(directory)
    project = next((p for p in projects if p["id"] == rid), None)
    if project is None:
        raise ValueError("项目 ID 未找到。请用 list 核对记录。")
    if args.action == "bind":
        marker = directory / MARKER
        if marker.exists():
            previous = marker.read_text().strip()
            if previous != rid:
                raise ValueError(f"该目录已绑定 {previous}，请核对目录或选择另一个项目目录。")
            return {"目录": str(directory), "项目": project["项目名称"]}
        with marker.open("x") as stream:
            stream.write(rid + "\n")
        return {"目录": str(directory), "项目": project["项目名称"]}
    tasks = records(TASKS)
    project["迭代需求"] = [t for t in tasks if any(
        link["id"] == rid for link in (t["所属项目"] or []))]
    return project


if __name__ == "__main__":
    try:
        print(json.dumps(main(), ensure_ascii=False, indent=2))
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired) as error:
        sys.exit(f"查询或绑定失败：{error}")
