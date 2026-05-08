#!/usr/bin/env python3
"""创建 / 更新飞书多维表数据底座（三张表）。

用法:
    python3 tools/setup_feishu_tables.py --check     # 仅检查，不创建
    python3 tools/setup_feishu_tables.py --create    # 首次创建（需审核通过后执行）
    python3 tools/setup_feishu_tables.py --verify    # 读取 feishu-tables.yaml 后验证表可访问

依赖: feishu CLI (@mi/feishu)

三张表：
    1. EMC 问题单（schema: knowledge/schemas/issue.yaml）
    2. 异常事件登记
    3. 测试计划表
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

try:
    import yaml  # type: ignore
except ImportError:
    print("需安装 PyYAML: pip install pyyaml", file=sys.stderr)
    sys.exit(2)

ROOT = Path(__file__).parent.parent
TABLES_YAML = ROOT / "data" / "feishu-tables.yaml"
ISSUE_SCHEMA = ROOT / "knowledge" / "schemas" / "issue.yaml"


def load_tables_config() -> dict:
    with TABLES_YAML.open() as fh:
        return yaml.safe_load(fh)


def check_cli() -> bool:
    try:
        r = subprocess.run(["feishu", "--version"], capture_output=True, text=True)
        return r.returncode == 0
    except FileNotFoundError:
        return False


def cmd_check() -> int:
    cfg = load_tables_config()
    print(f"[check] app_token: {cfg.get('app_token') or '(未填)'}")
    for key, meta in cfg.get("tables", {}).items():
        print(
            f"[check] {key:10s} name={meta['name']!r} table_id={meta.get('table_id') or '(未填)'}"
        )
    print("\nSprint 0 提示：审核通过后运行 --create")
    return 0


def cmd_create() -> int:
    print("[create] Sprint 0 stub — 实际创建将由 agent 在审核通过后用 feishu CLI 调用")
    print("  预期步骤：")
    print("  1. feishu bitable create-app 'EMC-Agent 数据底座' --wiki-space <SPACE_ID>")
    print("  2. feishu bitable create-table <APP_TOKEN> --name 'EMC 问题单' -f <fields.json>")
    print("  3. 同上创建 '异常事件登记' 和 '测试计划表'")
    print("  4. 回填 data/feishu-tables.yaml 的 app_token 和 table_id")
    return 0


def cmd_verify() -> int:
    cfg = load_tables_config()
    app = cfg.get("app_token")
    if not app:
        print("[verify] app_token 未填，请先运行 --create 或手动填写", file=sys.stderr)
        return 1
    r = subprocess.run(
        ["feishu", "bitable", "meta", app],
        capture_output=True,
        text=True,
    )
    if r.returncode != 0:
        print(f"[verify] 访问失败: {r.stderr}", file=sys.stderr)
        return 1
    print(r.stdout)
    return 0


def main() -> int:
    if not check_cli():
        print("未找到 feishu CLI。安装: npm install -g @mi/feishu@latest", file=sys.stderr)
        return 2

    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true")
    group.add_argument("--create", action="store_true")
    group.add_argument("--verify", action="store_true")
    args = parser.parse_args()

    if args.check:
        return cmd_check()
    if args.create:
        return cmd_create()
    if args.verify:
        return cmd_verify()
    return 0


if __name__ == "__main__":
    sys.exit(main())
