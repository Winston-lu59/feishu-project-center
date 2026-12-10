"""检查阶段一使用的飞书 CLI 是否能在本机运行。"""
import shutil
import subprocess
import sys


def check(find=shutil.which, run=subprocess.run):
    cli = find("lark-cli")
    if not cli:
        return 1, "未在 PATH 找到 lark-cli。"
    try:
        result = run([cli, "--version"], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return 1, "CLI 版本检查未能执行。"
    if result.returncode:
        return 1, "CLI 版本检查失败。"
    return 0, f"CLI 可运行：{result.stdout.strip()}"


if __name__ == "__main__":
    code, message = check()
    print(message)
    sys.exit(code)
