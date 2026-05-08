#!/usr/bin/env python3
"""多项目排程与冲突检测（Sprint 4 雏形）。

职责（L1 阶段）：
    - 从飞书"测试计划表"拉取计划
    - 按资源（暗室、设备、测试员）分组扫冲突
    - 输出冲突清单 + 按优先级排序的缓解建议
    - L2 蒙特卡洛推演延后到孪生样本量足够时

子命令：
    conflicts  扫描指定周期的资源冲突
    today      当日排程检查（供 /schedule-today 调用）
    dry-plan   输入一组计划条目，干跑冲突检测

用法:
    python3 tools/schedule_planner.py today
    python3 tools/schedule_planner.py conflicts --period 2026-05-08,2026-05-15
    python3 tools/schedule_planner.py dry-plan -f draft-plan.yaml
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:
    import yaml  # type: ignore
except ImportError:
    print("需安装 PyYAML: pip install pyyaml", file=sys.stderr)
    sys.exit(2)

ROOT = Path(__file__).parent.parent
TABLES_YAML = ROOT / "data" / "feishu-tables.yaml"


def _feishu_run(args: list[str]) -> dict:
    r = subprocess.run(["feishu", *args], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"feishu 失败: {r.stderr}")
    out = r.stdout.strip()
    s, e = out.find("{"), out.rfind("}")
    return json.loads(out[s : e + 1])


def _field_text(v):
    if isinstance(v, list):
        return "".join(x.get("text", "") if isinstance(x, dict) else str(x) for x in v)
    return str(v or "")


def _parse_ts(v):
    if v is None or v == "":
        return None
    if isinstance(v, (int, float)):
        return datetime.fromtimestamp(v / 1000, tz=timezone.utc)
    if isinstance(v, str):
        try:
            return datetime.fromisoformat(v.replace("Z", "+00:00"))
        except ValueError:
            return None
    return None


def _fetch_plans() -> list[dict]:
    cfg = yaml.safe_load(TABLES_YAML.read_text())
    app = cfg["app_token"]
    tid = cfg["tables"]["plan"]["table_id"]
    r = _feishu_run(["bitable", "search", app, tid, "--page-size", "500"])
    out = []
    for rec in r.get("records", []):
        f = rec.get("fields", {})
        start = _parse_ts(f.get("预计开始"))
        end = _parse_ts(f.get("预计结束"))
        if not start or not end:
            continue
        out.append(
            {
                "record_id": rec["record_id"],
                "plan_id": _field_text(f.get("计划ID")),
                "project": f.get("项目", ""),
                "test_item": f.get("测试项", ""),
                "start": start,
                "end": end,
                "chamber": f.get("暗室", ""),
                "testers": f.get("测试员") or [],  # 人员字段为数组
                "sample_qty": f.get("样机数量", 1),
                "status": f.get("状态", ""),
                "note": _field_text(f.get("备注", "")),
            }
        )
    return out


def _overlap(a_start: datetime, a_end: datetime, b_start: datetime, b_end: datetime) -> bool:
    return a_start < b_end and b_start < a_end


def _detect_conflicts(plans: list[dict]) -> list[dict]:
    """按 chamber / tester 双路径扫冲突。"""
    conflicts = []

    # ─── 暗室冲突 ───
    by_chamber: dict[str, list[dict]] = defaultdict(list)
    for p in plans:
        if p["chamber"] and p["status"] not in ("已取消",):
            by_chamber[p["chamber"]].append(p)

    for chamber, items in by_chamber.items():
        items.sort(key=lambda x: x["start"])
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                if _overlap(items[i]["start"], items[i]["end"], items[j]["start"], items[j]["end"]):
                    conflicts.append(
                        {
                            "resource_type": "暗室",
                            "resource": chamber,
                            "items": [items[i]["plan_id"], items[j]["plan_id"]],
                            "projects": [items[i]["project"], items[j]["project"]],
                            "overlap_start": max(items[i]["start"], items[j]["start"]),
                            "overlap_end": min(items[i]["end"], items[j]["end"]),
                        }
                    )

    # ─── 测试员冲突 ───
    by_tester: dict[str, list[dict]] = defaultdict(list)
    for p in plans:
        if p["status"] in ("已取消",):
            continue
        for t in p["testers"] or []:
            tid = t.get("id", "") if isinstance(t, dict) else str(t)
            if tid:
                by_tester[tid].append(p)

    for tester_id, items in by_tester.items():
        items.sort(key=lambda x: x["start"])
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                if _overlap(items[i]["start"], items[i]["end"], items[j]["start"], items[j]["end"]):
                    conflicts.append(
                        {
                            "resource_type": "测试员",
                            "resource": tester_id,
                            "items": [items[i]["plan_id"], items[j]["plan_id"]],
                            "projects": [items[i]["project"], items[j]["project"]],
                            "overlap_start": max(items[i]["start"], items[j]["start"]),
                            "overlap_end": min(items[i]["end"], items[j]["end"]),
                        }
                    )

    return conflicts


def _filter_period(plans: list[dict], start: datetime, end: datetime) -> list[dict]:
    return [p for p in plans if _overlap(p["start"], p["end"], start, end)]


def _parse_period_arg(period: str | None, default_days: int = 7) -> tuple[datetime, datetime]:
    tz = timezone(timedelta(hours=8))
    if not period:
        now = datetime.now(tz=tz).replace(hour=0, minute=0, second=0, microsecond=0)
        return now, now + timedelta(days=default_days)
    if "," in period:
        a, b = period.split(",", 1)
        return (
            datetime.strptime(a.strip(), "%Y-%m-%d").replace(tzinfo=tz),
            datetime.strptime(b.strip(), "%Y-%m-%d").replace(tzinfo=tz) + timedelta(days=1),
        )
    # 单日
    d = datetime.strptime(period, "%Y-%m-%d").replace(tzinfo=tz)
    return d, d + timedelta(days=1)


def _print_report(
    plans: list[dict], conflicts: list[dict], period_start: datetime, period_end: datetime
) -> None:
    print(f"== 排程检查 {period_start.date()} → {(period_end - timedelta(days=1)).date()} ==")
    print(f"  计划条目: {len(plans)}  冲突: {len(conflicts)}")
    if not plans:
        print("  （本期无计划，请在飞书'测试计划表'录入）")
        return
    print("\n-- 本期计划 --")
    for p in sorted(plans, key=lambda x: x["start"]):
        print(
            f"  [{p['project'] or '?'}] {p['test_item'] or '?'} "
            f"{p['start'].strftime('%m-%d %H:%M')} ~ {p['end'].strftime('%m-%d %H:%M')} "
            f"暗室={p['chamber'] or '-'} 状态={p['status'] or '-'}"
        )
    if not conflicts:
        print("\n✅ 无冲突")
        return
    print("\n⚠️  冲突清单:")
    for c in conflicts:
        print(f"  - [{c['resource_type']}] {c['resource']}: " f"{c['items']} 项目 {c['projects']}")
        print(
            f"    重叠: {c['overlap_start'].strftime('%m-%d %H:%M')}"
            f" → {c['overlap_end'].strftime('%m-%d %H:%M')}"
        )


def cmd_conflicts(args: argparse.Namespace) -> int:
    plans_all = _fetch_plans()
    start, end = _parse_period_arg(args.period, default_days=args.window)
    plans = _filter_period(plans_all, start, end)
    conflicts = _detect_conflicts(plans)
    _print_report(plans, conflicts, start, end)
    return 1 if conflicts else 0


def cmd_today(args: argparse.Namespace) -> int:
    plans_all = _fetch_plans()
    tz = timezone(timedelta(hours=8))
    today = datetime.now(tz=tz).replace(hour=0, minute=0, second=0, microsecond=0)
    end = today + timedelta(days=args.window)
    plans = _filter_period(plans_all, today, end)
    conflicts = _detect_conflicts(plans)
    _print_report(plans, conflicts, today, end)
    return 1 if conflicts else 0


def cmd_dry_plan(args: argparse.Namespace) -> int:
    """从 yaml 草稿文件读一批计划条目，叠加已有数据做冲突检测。"""
    draft_path = Path(args.file)
    draft = yaml.safe_load(draft_path.read_text(encoding="utf-8")) or {}
    draft_items = []
    for item in draft.get("plans") or []:
        draft_items.append(
            {
                "plan_id": item.get("plan_id", "DRAFT"),
                "project": item.get("project", ""),
                "test_item": item.get("test_item", ""),
                "start": datetime.fromisoformat(item["start"]),
                "end": datetime.fromisoformat(item["end"]),
                "chamber": item.get("chamber", ""),
                "testers": [{"id": t} for t in (item.get("testers") or [])],
                "sample_qty": item.get("sample_qty", 1),
                "status": item.get("status", "已排期"),
                "note": "draft",
            }
        )
    existing = _fetch_plans()
    all_plans = existing + draft_items
    print(f"[dry-plan] 已有 {len(existing)} 条 + 草稿 {len(draft_items)} 条 = {len(all_plans)} 条")
    conflicts = _detect_conflicts(all_plans)
    if not all_plans:
        return 0
    start = min(p["start"] for p in all_plans)
    end = max(p["end"] for p in all_plans)
    _print_report(all_plans, conflicts, start, end)
    return 1 if conflicts else 0


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    p_c = sub.add_parser("conflicts", help="周期性冲突检测")
    p_c.add_argument("--period", help="YYYY-MM-DD,YYYY-MM-DD 或 YYYY-MM-DD")
    p_c.add_argument("--window", type=int, default=7)
    p_c.set_defaults(func=cmd_conflicts)

    p_t = sub.add_parser("today", help="当日 + 未来 N 日冲突（供 /schedule-today）")
    p_t.add_argument("--window", type=int, default=3)
    p_t.set_defaults(func=cmd_today)

    p_d = sub.add_parser("dry-plan", help="草稿计划 vs 现有数据冲突检测")
    p_d.add_argument("-f", "--file", required=True)
    p_d.set_defaults(func=cmd_dry_plan)

    args = p.parse_args()
    return args.func(args)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
    except Exception as e:
        print(f"错误: {e}", file=sys.stderr)
        sys.exit(1)
