"""创建个人飞书项目中心并注册 Codex Skill。"""
import json
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

from settings import CONFIG, settings

CLI = shutil.which("lark-cli")


def run(*args):
    return subprocess.run([CLI, *args], check=True, capture_output=True, text=True).stdout


def data(*args):
    try:
        answer = json.loads(run(*args, "--as", "user"))
        return answer["data"]
    except subprocess.CalledProcessError as error:
        raise SystemExit(error.stdout or error.stderr) from None


def write(config):
    tmp = CONFIG.with_suffix(".tmp")
    tmp.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n")
    tmp.replace(CONFIG)


def select(name, options, default):
    return {"name": name, "type": "select", "options": [{"name": x} for x in options],
            "default_value": [default]}


def provision(config):
    def base(*args):
        return data("base", *args, "--base-token", config["base"])

    if "parent" not in config:
        nodes = json.loads(run("wiki", "+node-list", "--space-id", "my_library", "--page-all",
                               "--as", "user", "--jq",
                               '[.. | objects | select(.title=="项目复盘") | .node_token]'))
        if len(nodes) > 1:
            raise SystemExit("我的文档库中有多个同名「项目复盘」节点。请保留唯一目标后重新运行。")
        if not nodes:
            result = data("wiki", "+node-create", "--space-id", "my_library", "--title", "项目复盘")
            node = result.get("node", result)
            nodes = [node["node_token"]]
        config["parent"] = nodes[0]
        write(config)
    if "base" not in config:
        fields = [{"name": "项目名称", "type": "text"}, {"name": "项目描述", "type": "text"},
                  select("状态", ["待完善", "待做", "进行中", "待复盘", "已完成"], "待完善"),
                  select("优先级", ["紧急", "一般", "不急"], "不急")]
        created = data("base", "+base-create", "--name", "飞书项目管理中心", "--table-name", "项目",
                       "--fields", json.dumps(fields))
        url = urlsplit(created["base"]["url"])
        config.update(base=created["base"]["base_token"], projects=created["table"]["id"],
                      origin=f"{url.scheme}://{url.netloc}", grid=created["table"]["views"][0]["id"])
        write(config)
    if "tasks" not in config:
        fields = [{"name": "需求描述", "type": "text"},
                  {"name": "所属项目", "type": "link", "link_table": "项目",
                   "bidirectional": True, "bidirectional_link_field_name": "迭代需求"},
                  select("需求状态", ["待完成", "已上线"], "待完成")]
        result = base("+table-create", "--name", "迭代需求", "--fields", json.dumps(fields))
        config["tasks"] = result["table"]["id"]
        write(config)
    project = ("--table-id", config["projects"])
    if "pending" not in config:
        lookup = {"name": "待完成迭代需求", "type": "lookup", "from": "迭代需求", "select": "需求描述",
                  "where": {"logic": "and", "conditions": [
                      ["所属项目", "intersects", {"type": "field_ref", "field": "项目名称"}],
                      ["需求状态", "==", {"type": "constant", "value": "待完成"}]]}}
        base("+field-create", *project, "--i-have-read-guide", "--json", json.dumps(lookup))
        config["pending"] = True
        write(config)
    if "gallery" not in config:
        result = base("+view-create", *project, "--json", '{"name":"项目卡片","type":"gallery"}')
        config["gallery"] = result["views"][0]["id"]
        write(config)
    fields = json.dumps({"visible_fields": ["项目名称", "项目描述", "状态", "优先级", "待完成迭代需求"]})
    for view in (config["grid"], config["gallery"]):
        base("+view-set-visible-fields", *project, "--view-id", view, "--json", fields)


def register():
    root = CONFIG.parent
    skill = Path.home() / ".agents" / "skills" / "feishu-capture" / "SKILL.md"
    source = root / "skills" / "feishu-capture" / "SKILL.md"
    skill.parent.mkdir(parents=True, exist_ok=True)
    contents = source.read_text() + f"\n## 本机安装路径\n\n归档脚本 `{root / 'scripts/capture.py'}`。\n"
    if skill.exists() and skill.resolve() == source.resolve():
        skill.parent.unlink()
        skill.parent.mkdir()
    skill.write_text(contents)


def main():
    config = settings() if CONFIG.exists() else {}
    if not config.get("complete"):
        try:
            status = json.loads(run("auth", "status"))
        except subprocess.CalledProcessError:
            subprocess.run([CLI, "config", "init", "--new"], check=True)
            status = {}
        if not status.get("identities", {}).get("user", {}).get("available"):
            subprocess.run([CLI, "auth", "login", "--domain", "base,docs,wiki"], check=True)
        try:
            provision(config)
        except subprocess.CalledProcessError as error:
            raise SystemExit(error.stdout or error.stderr) from None
    config.update(cli=CLI, complete=True)
    write(config)
    register()
    print(f'{config["origin"]}/base/{config["base"]}?table={config["projects"]}')


if __name__ == "__main__":
    main()
