#!/usr/bin/env python3
"""虚拟孪生 L1 数据孪生（Sprint 4 启动版）。

职责：
    - 从飞书"EMC 问题单"、"异常事件登记"聚合历史数据
    - 输出可用于 L2 行为孪生 / schedule-planner 的结构化统计
    - 样本量不足时回落到 data/stats/priors.yaml（专家先验）
    - 产出自带置信度标注（source=observed/prior, sample_size=N）

子命令：
    aggregate   生成当前快照 data/twins/l1-YYYY-MM.yaml
    show        显示最近一次快照
    replace     将快照数据合并入 data/stats/observed.yaml（正式启用）

用法:
    python3 tools/twin_l1.py aggregate
    python3 tools/twin_l1.py show --latest
    python3 tools/twin_l1.py replace --min-samples 30
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:
    import yaml  # type: ignore
except ImportError:
    print("需安装 PyYAML: pip install pyyaml", file=sys.stderr)
    sys.exit(2)

ROOT = Path(__file__).parent.parent
TABLES_YAML = ROOT / "data" / "feishu-tables.yaml"
TWINS_DIR = ROOT / "data" / "twins"
STATS_DIR = ROOT / "data" / "stats"
PRIORS = STATS_DIR / "priors.yaml"
OBSERVED = STATS_DIR / "observed.yaml"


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


def cmd_aggregate(args: argparse.Namespace) -> int:
    cfg = yaml.safe_load(TABLES_YAML.read_text())
    app = cfg["app_token"]
    issue_tid = cfg["tables"]["issue"]["table_id"]
    anomaly_tid = cfg["tables"]["anomaly"]["table_id"]

    # ─── 拉全量问题单 ───
    r = _feishu_run(["bitable", "search", app, issue_tid, "--page-size", "500"])
    issues = [
        rec for rec in r.get("records", []) if _field_text(rec.get("fields", {}).get("问题单号"))
    ]
    # ─── 拉全量异常事件 ───
    r2 = _feishu_run(["bitable", "search", app, anomaly_tid, "--page-size", "500"])
    anomalies = r2.get("records", [])

    # ─── 分析 ───
    stats = {
        "meta": {
            "generated_at": datetime.now(tz=timezone(timedelta(hours=8))).isoformat(),
            "source": "observed",
            "issue_total": len(issues),
            "anomaly_total": len(anomalies),
        },
        "by_certification": {},
        "by_test_item": {},
        "by_priority": {},
        "by_platform": {},
        "close_cycle_days": {},  # 状态 → 平均天数
        "retest_rate": {},
    }

    # ─── 按认证体系 / 测试项 / 优先级 / 平台分布 ───
    by_cert = Counter()
    by_test = Counter()
    by_prio = Counter()
    by_platform = Counter()
    status_counter = Counter()
    close_cycles = []  # [(优先级, 天数)]
    total_closed = 0

    for rec in issues:
        f = rec.get("fields", {})
        by_cert[f.get("认证体系", "未填")] += 1
        by_test[f.get("测试项", "未填")] += 1
        by_prio[f.get("优先级", "未填")] += 1
        platform = _field_text(f.get("测试条件", ""))[:30] or "未填"
        by_platform[platform] += 1
        status = f.get("状态", "未填")
        status_counter[status] += 1
        if status == "已关单":
            total_closed += 1
            # 发现时间 vs last_modified_time 作为关单时间的近似
            found = f.get("发现时间")
            last = rec.get("last_modified_time")
            if found and last:
                try:
                    f_dt = datetime.fromtimestamp(float(found) / 1000, tz=timezone.utc)
                    l_dt = (
                        datetime.fromisoformat(last.replace("Z", "+00:00"))
                        if isinstance(last, str)
                        else datetime.fromtimestamp(float(last) / 1000, tz=timezone.utc)
                    )
                    days = (l_dt - f_dt).total_seconds() / 86400
                    if days >= 0:
                        close_cycles.append((f.get("优先级", "P?"), days))
                except (ValueError, TypeError):
                    pass

    # 闭环周期按优先级聚合
    by_prio_cycle = defaultdict(list)
    for p, d in close_cycles:
        by_prio_cycle[p].append(d)
    close_cycle_stats = {}
    for p, ds in by_prio_cycle.items():
        if ds:
            ds_sorted = sorted(ds)
            close_cycle_stats[p] = {
                "sample_size": len(ds),
                "mean_days": round(sum(ds) / len(ds), 2),
                "p50_days": round(ds_sorted[len(ds) // 2], 2),
                "p90_days": round(ds_sorted[int(len(ds) * 0.9)], 2) if len(ds) >= 10 else None,
                "min_days": round(min(ds), 2),
                "max_days": round(max(ds), 2),
            }

    stats["by_certification"] = dict(by_cert)
    stats["by_test_item"] = dict(by_test)
    stats["by_priority"] = dict(by_prio)
    stats["by_platform"] = dict(by_platform)
    stats["status_distribution"] = dict(status_counter)
    stats["close_cycle_days"] = close_cycle_stats

    # ─── 异常事件 ───
    anomaly_by_type = Counter()
    anomaly_by_band = Counter()
    for rec in anomalies:
        f = rec.get("fields", {})
        anomaly_by_type[f.get("类型", "未填")] += 1
        anomaly_by_band[f.get("频段", "未填")] += 1
    stats["anomaly_by_type"] = dict(anomaly_by_type)
    stats["anomaly_by_band"] = dict(anomaly_by_band)

    # ─── 置信度标注 ───
    stats["confidence"] = {
        "issue_sample_size": len(issues),
        "anomaly_sample_size": len(anomalies),
        "close_cycle_sample_size": len(close_cycles),
        "recommendation": "充足（样本≥200）"
        if len(issues) >= 200
        else (
            "中等（样本≥30，可用于粗略排程）"
            if len(issues) >= 30
            else "不足，建议回落到专家先验 priors.yaml"
        ),
    }

    # ─── 写入 ───
    TWINS_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m")
    out_path = TWINS_DIR / f"l1-{stamp}.yaml"
    out_path.write_text(
        yaml.safe_dump(stats, allow_unicode=True, sort_keys=False, width=120),
        encoding="utf-8",
    )

    print(f"✅ L1 孪生快照 {out_path.relative_to(ROOT)}")
    print(f"   问题单样本: {stats['confidence']['issue_sample_size']}")
    print(f"   异常事件样本: {stats['confidence']['anomaly_sample_size']}")
    print(f"   闭环周期样本: {stats['confidence']['close_cycle_sample_size']}")
    print(f"   评估: {stats['confidence']['recommendation']}")
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    if args.latest or not args.file:
        files = sorted(TWINS_DIR.glob("l1-*.yaml"))
        if not files:
            print("无快照，先运行 aggregate", file=sys.stderr)
            return 1
        path = files[-1]
    else:
        path = Path(args.file)
    print(path.read_text(encoding="utf-8"))
    return 0


def cmd_replace(args: argparse.Namespace) -> int:
    files = sorted(TWINS_DIR.glob("l1-*.yaml"))
    if not files:
        print("无快照", file=sys.stderr)
        return 1
    snap = yaml.safe_load(files[-1].read_text(encoding="utf-8"))
    sample = snap.get("confidence", {}).get("issue_sample_size", 0)
    if sample < args.min_samples:
        print(
            f"样本量 {sample} < --min-samples {args.min_samples}，拒绝替换；仍建议用 priors.yaml",
            file=sys.stderr,
        )
        return 1
    OBSERVED.write_text(
        yaml.safe_dump(
            {
                "version": "1.0",
                "last_updated": datetime.now().strftime("%Y-%m-%d"),
                "source": "L1_aggregate",
                "source_file": str(files[-1].relative_to(ROOT)),
                **snap,
            },
            allow_unicode=True,
            sort_keys=False,
            width=120,
        ),
        encoding="utf-8",
    )
    print(f"✅ 已写入 {OBSERVED.relative_to(ROOT)}")
    print("   下游 monte-carlo 可读取 observed.yaml 替代 priors.yaml")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    p_a = sub.add_parser("aggregate", help="从飞书拉数据生成 L1 快照")
    p_a.set_defaults(func=cmd_aggregate)

    p_s = sub.add_parser("show", help="显示快照")
    p_s.add_argument("--latest", action="store_true")
    p_s.add_argument("--file")
    p_s.set_defaults(func=cmd_show)

    p_r = sub.add_parser("replace", help="当样本≥N 时替换 observed.yaml")
    p_r.add_argument("--min-samples", type=int, default=30)
    p_r.set_defaults(func=cmd_replace)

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
