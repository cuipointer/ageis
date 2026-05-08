#!/usr/bin/env python3
"""问题单全生命周期工具（Sprint 1 基础版）

提供 CRUD + 超期检查能力，封装 feishu CLI 对 "EMC 问题单" 多维表的操作。

用法:
    python3 tools/issue_tracker.py create --interactive
    python3 tools/issue_tracker.py create --fields '{"问题单号":"EMC-2026-00002", ...}'
    python3 tools/issue_tracker.py get EMC-2026-00001
    python3 tools/issue_tracker.py list [--status 待诊断] [--overdue]
    python3 tools/issue_tracker.py update <issue_id> --status 诊断中 [--field K=V ...]
    python3 tools/issue_tracker.py close <issue_id>
    python3 tools/issue_tracker.py overdue-check

飞书表配置来源: data/feishu-tables.yaml
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    import yaml  # type: ignore
except ImportError:
    print("需安装 PyYAML: pip install pyyaml", file=sys.stderr)
    sys.exit(2)

ROOT = Path(__file__).parent.parent
TABLES_YAML = ROOT / "data" / "feishu-tables.yaml"

# 超期阈值（工作日）
OVERDUE_DAYS = {
    ("P0", "诊断中"): 1,
    ("P0", "整改中"): 2,
    ("P0", "待复测"): 1,
    ("P1", "诊断中"): 3,
    ("P1", "整改中"): 5,
    ("P1", "待复测"): 3,
    ("P2", "诊断中"): 7,
    ("P2", "整改中"): 10,
    ("P2", "待复测"): 5,
    ("P3", "诊断中"): 15,
    ("P3", "整改中"): 20,
    ("P3", "待复测"): 10,
}


def load_config() -> dict:
    with TABLES_YAML.open() as fh:
        return yaml.safe_load(fh)


def feishu_run(args: list[str]) -> dict:
    """执行 feishu CLI 并返回 JSON。"""
    r = subprocess.run(
        ["feishu", *args],
        capture_output=True,
        text=True,
    )
    if r.returncode != 0:
        raise RuntimeError(f"feishu CLI 失败: {r.stderr}")
    # 过滤掉尾部可能的 "Update available" 提示行
    out = r.stdout.strip()
    # 尝试从第一个 "{" 起解析
    start = out.find("{")
    if start == -1:
        raise RuntimeError(f"无法解析输出: {out}")
    try:
        # 找到对应的最后一个 "}" 做容错
        end = out.rfind("}")
        return json.loads(out[start : end + 1])
    except json.JSONDecodeError as e:
        raise RuntimeError(f"JSON 解析失败: {e}\n原始: {out}") from e


def next_issue_number(cfg: dict) -> str:
    """自动分配下一个问题单号 EMC-YYYY-NNNNN。"""
    app = cfg["app_token"]
    tid = cfg["tables"]["issue"]["table_id"]
    year = datetime.now().year
    prefix = f"EMC-{year}-"
    r = feishu_run(
        [
            "bitable",
            "search",
            app,
            tid,
            "--filter",
            f"问题单号~{prefix}",
            "--fields",
            "问题单号",
            "--page-size",
            "500",
        ]
    )
    nums = []
    for rec in r.get("records", []):
        s = rec.get("fields", {}).get("问题单号") or ""
        if isinstance(s, list):
            s = "".join(x.get("text", "") for x in s)
        if s.startswith(prefix):
            try:
                nums.append(int(s[len(prefix) :]))
            except ValueError:
                pass
    nxt = (max(nums) if nums else 0) + 1
    return f"{prefix}{nxt:05d}"


def cmd_create(args: argparse.Namespace) -> int:
    cfg = load_config()
    app = cfg["app_token"]
    tid = cfg["tables"]["issue"]["table_id"]

    if args.fields:
        fields = json.loads(args.fields)
    elif args.interactive:
        fields = {}
        print("进入交互式问题单录入（空行跳过）")
        for k in [
            "产品形态",
            "认证体系",
            "测试项",
            "问题频段",
            "超标幅度_dB",
            "现象描述",
            "测试条件",
            "优先级",
        ]:
            v = input(f"  {k}: ").strip()
            if v:
                fields[k] = float(v) if k == "超标幅度_dB" else v
    else:
        print("需要 --fields 或 --interactive", file=sys.stderr)
        return 2

    # 自动填充必填字段
    if "问题单号" not in fields:
        fields["问题单号"] = next_issue_number(cfg)
    if "状态" not in fields:
        fields["状态"] = "待诊断"
    if "发现时间" not in fields:
        # 飞书 date 字段要求毫秒时间戳
        fields["发现时间"] = int(datetime.now(tz=timezone.utc).timestamp() * 1000)

    r = feishu_run(
        [
            "bitable",
            "create-record",
            app,
            tid,
            "--fields",
            json.dumps(fields, ensure_ascii=False),
        ]
    )
    rec_id = r.get("record", {}).get("record_id", "")
    print(f"✅ 创建成功: {fields['问题单号']} (record_id={rec_id})")
    return 0


def _find_by_issue_id(cfg: dict, issue_id: str) -> dict | None:
    app = cfg["app_token"]
    tid = cfg["tables"]["issue"]["table_id"]
    r = feishu_run(
        [
            "bitable",
            "search",
            app,
            tid,
            "--filter",
            f"问题单号={issue_id}",
            "--page-size",
            "5",
        ]
    )
    records = r.get("records", [])
    return records[0] if records else None


def cmd_get(args: argparse.Namespace) -> int:
    cfg = load_config()
    rec = _find_by_issue_id(cfg, args.issue_id)
    if not rec:
        print(f"未找到 {args.issue_id}", file=sys.stderr)
        return 1
    print(json.dumps(rec, ensure_ascii=False, indent=2))
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    cfg = load_config()
    app = cfg["app_token"]
    tid = cfg["tables"]["issue"]["table_id"]

    filters = []
    if args.status:
        filters.append(f"状态={args.status}")
    if not args.include_closed:
        filters.append("状态!=已关单")

    cmd = ["bitable", "search", app, tid, "--page-size", "100"]
    for f in filters:
        cmd.extend(["--filter", f])

    r = feishu_run(cmd)
    records = r.get("records", [])
    if args.overdue:
        records = [rec for rec in records if _is_overdue(rec)]

    print(f"共 {len(records)} 条")
    for rec in records:
        f = rec.get("fields", {})
        iid = _field_text(f.get("问题单号"))
        state = f.get("状态", "")
        prio = f.get("优先级", "")
        freq = _field_text(f.get("问题频段"))
        print(f"  [{prio:2s}] {iid} {state:6s} {freq}")
    return 0


def _field_text(v: Any) -> str:
    """处理飞书多段文本字段。"""
    if isinstance(v, list):
        return "".join(x.get("text", "") if isinstance(x, dict) else str(x) for x in v)
    return str(v or "")


def _is_overdue(rec: dict) -> bool:
    f = rec.get("fields", {})
    status = f.get("状态", "")
    prio = f.get("优先级", "")
    threshold_days = OVERDUE_DAYS.get((prio, status))
    if threshold_days is None:
        return False
    # 简化：用 last_modified_time 作为状态变更时间的近似
    last = rec.get("last_modified_time")
    if not last:
        return False
    try:
        dt = datetime.fromisoformat(last.replace("Z", "+00:00"))
    except ValueError:
        return False
    age = datetime.now(tz=timezone.utc) - dt
    return age.days >= threshold_days


def cmd_update(args: argparse.Namespace) -> int:
    cfg = load_config()
    app = cfg["app_token"]
    tid = cfg["tables"]["issue"]["table_id"]
    rec = _find_by_issue_id(cfg, args.issue_id)
    if not rec:
        print(f"未找到 {args.issue_id}", file=sys.stderr)
        return 1

    updates: dict[str, Any] = {}
    if args.status:
        updates["状态"] = args.status
    if args.diagnosis:
        updates["诊断结论"] = args.diagnosis
    if args.rectification:
        updates["整改措施"] = args.rectification
    for kv in args.field or []:
        k, _, v = kv.partition("=")
        updates[k.strip()] = v.strip()

    if not updates:
        print("没有更新字段", file=sys.stderr)
        return 2

    feishu_run(
        [
            "bitable",
            "update-record",
            app,
            tid,
            rec["record_id"],
            "--fields",
            json.dumps(updates, ensure_ascii=False),
        ]
    )
    print(f"✅ 已更新 {args.issue_id}: {list(updates.keys())}")
    return 0


def cmd_close(args: argparse.Namespace) -> int:
    # close 是 update --status 已关单 的语法糖
    args.status = "已关单"
    args.diagnosis = None
    args.rectification = None
    args.field = None
    return cmd_update(args)


def cmd_overdue_check(args: argparse.Namespace) -> int:
    cfg = load_config()
    app = cfg["app_token"]
    tid = cfg["tables"]["issue"]["table_id"]
    r = feishu_run(
        [
            "bitable",
            "search",
            app,
            tid,
            "--filter",
            "状态!=已关单",
            "--page-size",
            "500",
        ]
    )
    overdue = [rec for rec in r.get("records", []) if _is_overdue(rec)]
    print(f"超期问题：{len(overdue)} 条")
    for rec in overdue:
        f = rec.get("fields", {})
        iid = _field_text(f.get("问题单号"))
        print(f"  - [{f.get('优先级','')}] {iid} 状态={f.get('状态','')}")
    # 退出码：有超期时非 0，便于 cron 判断
    return 1 if overdue else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_create = sub.add_parser("create", help="创建问题单")
    p_create.add_argument("--fields", type=str, help="JSON 字段对象")
    p_create.add_argument("--interactive", action="store_true")
    p_create.set_defaults(func=cmd_create)

    p_get = sub.add_parser("get", help="读取问题单")
    p_get.add_argument("issue_id")
    p_get.set_defaults(func=cmd_get)

    p_list = sub.add_parser("list", help="列出问题单")
    p_list.add_argument("--status")
    p_list.add_argument("--overdue", action="store_true")
    p_list.add_argument("--include-closed", action="store_true")
    p_list.set_defaults(func=cmd_list)

    p_update = sub.add_parser("update", help="更新问题单")
    p_update.add_argument("issue_id")
    p_update.add_argument("--status")
    p_update.add_argument("--diagnosis")
    p_update.add_argument("--rectification")
    p_update.add_argument("--field", action="append", help="key=value 格式，可重复")
    p_update.set_defaults(func=cmd_update)

    p_close = sub.add_parser("close", help="关单（update 的快捷方式）")
    p_close.add_argument("issue_id")
    p_close.set_defaults(func=cmd_close)

    p_over = sub.add_parser("overdue-check", help="扫超期，供 cron 调用")
    p_over.set_defaults(func=cmd_overdue_check)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
    except Exception as e:
        print(f"错误: {e}", file=sys.stderr)
        sys.exit(1)
