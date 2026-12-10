"""用同一 UUID 重试同一次飞书灵感归档。"""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import re
from uuid import UUID

from project_document import link_project
from projects import PROJECTS, TASKS, bound
from settings import settings


def capture(args):
    description = args.description.strip()
    if not description:
        raise ValueError("请填写描述。")
    if args.kind == "project":
        if not args.name.strip():
            raise ValueError("请填写项目名称。")
        table = PROJECTS
        fields = {"项目名称": args.name.strip(), "项目描述": description,
                  "状态": args.state, "优先级": args.priority}
    else:
        table = TASKS
        parent = args.project or bound(Path.cwd())
        fields = {"需求描述": description, "需求状态": args.state, "所属项目": [parent]}
    config = settings()
    base, table = config["base"], config[table]
    path = f"/open-apis/bitable/v1/apps/{base}/tables/{table}/records"
    params = json.dumps({"client_token": str(args.request_id)})
    try:
        result = subprocess.run([config.get("cli", "lark-cli"), "api", "POST", path, "--as", "user",
                                 "--params", params, "--data", json.dumps({"fields": fields})],
                                capture_output=True, text=True, timeout=60)
    except subprocess.TimeoutExpired:
        raise ValueError(f"回执超时，请使用原请求 ID {args.request_id} 核对。") from None
    if result.returncode:
        raise ValueError(f"未取得成功回执。请保留请求 ID {args.request_id} 核对后重试。{result.stderr[:300]}")
    payload = json.loads(result.stdout)
    rid = payload["data"]["record"]["record_id"]
    if not isinstance(rid, str) or not re.fullmatch(r"rec[A-Za-z0-9]+", rid):
        raise ValueError(f"记录 ID 无效，请核对请求 {args.request_id}。")
    url = f'{config["origin"]}/base/{base}?table={table}&record={rid}'
    if args.kind == "project":
        try:
            doc = link_project(rid, url, fields, args.document_url)
        except (OSError, ValueError, KeyError, subprocess.TimeoutExpired) as error:
            message = "文档操作超时" if isinstance(error, subprocess.TimeoutExpired) else str(error)
            raise ValueError(f"项目记录已创建 {url}。请求 ID {args.request_id}。{message}") from None
        return f"项目记录 {url}\n项目文档 {doc}"
    return url


def parser():
    cli = argparse.ArgumentParser(description=__doc__)
    kinds = cli.add_subparsers(dest="kind", required=True)
    project = kinds.add_parser("project")
    project.add_argument("--name", required=True)
    project.add_argument("--state", choices=["待完善", "待做", "进行中", "待复盘", "已完成"], default="待完善")
    project.add_argument("--priority", choices=["紧急", "一般", "不急"], default="不急")
    project.add_argument("--document-url", help="恢复关联时使用已确认的项目文档链接")
    task = kinds.add_parser("task")
    task.add_argument("--project", help="明确指定的项目记录 ID；省略时按工作目录绑定")
    task.add_argument("--state", choices=["待完成", "已上线"], default="待完成")
    for command in (project, task):
        command.add_argument("--description", required=True)
        command.add_argument("--request-id", required=True, type=UUID)
    return cli


if __name__ == "__main__":
    try:
        print(capture(parser().parse_args()))
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired) as error:
        sys.exit(f"归档未确认：{error}")
