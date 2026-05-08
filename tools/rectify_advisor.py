#!/usr/bin/env python3
"""整改建议与效果验证（Sprint 3）。

子命令：
    recommend  按诊断结论 / 问题单号推荐整改措施，排序 + 预估 dB
    verify     前后数据对比，判断是否达标
    backfill   整改完成后回写问题单 + 生成 case 草稿

数据源：
    - knowledge/cases/*.yaml     历史案例库（含 rectification.measures）
    - data/feishu-tables.yaml    问题单字段映射
    - tools/case_vector_index.py 向量检索

典型调用：
    # 从问题单出发
    python3 tools/rectify_advisor.py recommend EMC-2026-00002

    # 从特征包文本出发
    python3 tools/rectify_advisor.py recommend --query "W24 rc 后摄 6dB"

    # 前后对比
    python3 tools/rectify_advisor.py verify EMC-2026-00002 --before 6.0 --after 1.2

    # 触发案例入库
    python3 tools/rectify_advisor.py backfill EMC-2026-00002 --case-id CASE-2026-05-004
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

try:
    import yaml  # type: ignore
except ImportError:
    print("需安装 PyYAML: pip install pyyaml", file=sys.stderr)
    sys.exit(2)

ROOT = Path(__file__).parent.parent
CASES_DIR = ROOT / "knowledge" / "cases"
TABLES_YAML = ROOT / "data" / "feishu-tables.yaml"


# ────────────────────── 工具 ──────────────────────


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


def _load_issue(issue_id: str) -> tuple[dict, str] | None:
    """按问题单号查飞书并返回 (fields, record_id)。"""
    cfg = yaml.safe_load(TABLES_YAML.read_text())
    app = cfg["app_token"]
    tid = cfg["tables"]["issue"]["table_id"]
    r = _feishu_run(
        ["bitable", "search", app, tid, "--filter", f"问题单号={issue_id}", "--page-size", "1"]
    )
    recs = r.get("records", [])
    if not recs:
        return None
    return recs[0].get("fields", {}), recs[0]["record_id"]


def _issue_to_query(fields: dict) -> str:
    """问题单字段合成检索文本。"""
    parts = [
        _field_text(fields.get("问题频段")),
        _field_text(fields.get("现象描述")),
        _field_text(fields.get("测试条件")),
        str(fields.get("优先级") or ""),
    ]
    return " ".join(p for p in parts if p)


# ────────────────────── recommend ──────────────────────


def cmd_recommend(args: argparse.Namespace) -> int:
    # 构造 query + filter
    query = args.query or ""
    band = args.band
    scenario = args.scenario

    if args.issue_id:
        hit = _load_issue(args.issue_id)
        if not hit:
            print(f"未找到 {args.issue_id}", file=sys.stderr)
            return 1
        fields, _ = hit
        query = query or _issue_to_query(fields)
        # 启发式提取 band（简化版）
        freq_txt = _field_text(fields.get("问题频段", ""))
        if not band:
            for b_map, codes in [
                (("2400", "2412", "2.4G"), "W24"),
                (("5150", "5180", "5850"), "W5"),
                (("703", "720", "900"), "LLB"),
                (("1800", "2100"), "LMB"),
                (("2300", "2600", "3500"), "LHB"),
                (("1561", "1575", "GPS"), "GL1"),
                (("1176", "L5"), "GL5"),
            ]:
                if any(k in freq_txt for k in b_map):
                    band = codes
                    break

    if not query:
        print("需提供 --issue-id、--query 或 --band/--scenario", file=sys.stderr)
        return 2

    # 调用向量检索
    cmd = [
        "python3",
        str(ROOT / "tools/case_vector_index.py"),
        "search",
        query,
        "--top-k",
        str(args.top_k),
    ]
    if band:
        cmd.extend(["--band", band])
    if scenario:
        cmd.extend(["--scenario", scenario])
    r = subprocess.run(cmd, capture_output=True, text=True)
    sim_lines = r.stdout
    # 解析 similar ids
    similar_ids = re.findall(r"CASE-\d{4}-\d{2}-\d{3}", sim_lines)
    similar_ids = list(dict.fromkeys(similar_ids))[: args.top_k]

    if not similar_ids:
        print("❌ 未命中任何历史案例；回退到通用建议：")
        print("  1. [软件] 确认 Normal 基线 ≤ 1 dB，再排查场景")
        print("  2. [软件] 按三要素逐步验证（关闭干扰源 → 观察改善 → 屏蔽耦合路径）")
        print("  3. [硬件] 若软件无解，按 SOP 引导做屏蔽/滤波/接地整改")
        return 0

    # 聚合 top-k 案例的 measures
    print(f"查询: {query[:80]}")
    print(f"过滤: band={band or '*'} scenario={scenario or '*'}")
    print(f"参考案例 top-{len(similar_ids)}: {', '.join(similar_ids)}\n")

    measures_acc = defaultdict(list)  # (layer, description) → [actual_db]
    for cid in similar_ids:
        files = list(CASES_DIR.glob(f"{cid}-*.yaml"))
        if not files:
            continue
        doc = yaml.safe_load(files[0].read_text(encoding="utf-8"))
        for m in doc.get("rectification", {}).get("measures", []) or []:
            key = (m.get("layer", "?"), m.get("description", ""))
            if m.get("actual_db") is not None:
                measures_acc[key].append(m["actual_db"])
            elif m.get("estimated_db") is not None:
                measures_acc[key].append(m["estimated_db"])

    # 按层级排序输出
    layer_order = {"软件": 0, "硬件整改": 1, "设计级": 2, "?": 3}
    sorted_measures = sorted(
        measures_acc.items(),
        key=lambda kv: (layer_order.get(kv[0][0], 9), -sum(kv[1]) / max(len(kv[1]), 1)),
    )

    print("## 推荐整改措施（按成本 → 预估改善）\n")
    for (layer, desc), dbs in sorted_measures:
        avg_db = sum(dbs) / len(dbs)
        print(f"- [{layer}] {desc}")
        print(
            f"    预估改善: {avg_db:.1f} dB  (基于 {len(dbs)} 条历史数据，范围 {min(dbs):.1f}-{max(dbs):.1f})"
        )

    print("\n## 建议验证顺序")
    print("1. 先试软件措施（零成本，可逆）")
    print("2. 若软件改善不足 → 硬件整改（拆机，不可逆）")
    print("3. 若硬件无效 → 设计级 review（改版，高成本）")

    return 0


# ────────────────────── verify ──────────────────────


def cmd_verify(args: argparse.Namespace) -> int:
    improvement = args.before - args.after
    # 判定：以当初超标量为基准，改善 ≥ 超标量则通过
    threshold = args.threshold if args.threshold is not None else args.before - 1.0

    print(f"问题单: {args.issue_id}")
    print(f"  整改前: {args.before:.1f} dB")
    print(f"  整改后: {args.after:.1f} dB")
    print(f"  改善量: {improvement:.1f} dB")
    print(f"  阈值:   ≥ {threshold:.1f} dB (达到此值即视为通过)")

    if improvement >= threshold:
        print("  结论:   ✅ 达标，可关单")
        if args.issue_id and args.write_back:
            cfg = yaml.safe_load(TABLES_YAML.read_text())
            app = cfg["app_token"]
            tid = cfg["tables"]["issue"]["table_id"]
            hit = _load_issue(args.issue_id)
            if hit:
                _, rid = hit
                _feishu_run(
                    [
                        "bitable",
                        "update-record",
                        app,
                        tid,
                        rid,
                        "--fields",
                        json.dumps(
                            {
                                "状态": "已关单",
                                "整改措施": f"改善 {improvement:.1f} dB（{args.before}→{args.after}），验证通过",
                            },
                            ensure_ascii=False,
                        ),
                    ]
                )
                print("  回写:   ✅ 问题单状态已更新为'已关单'")
        return 0
    else:
        gap = threshold - improvement
        print(f"  结论:   ❌ 未达标，缺口 {gap:.1f} dB")
        print("  建议:   追加整改措施，重新执行 recommend 获取补充方案")
        return 1


# ────────────────────── backfill ──────────────────────


def cmd_backfill(args: argparse.Namespace) -> int:
    """简化包装：调用 case_keeper ingest。"""
    cmd = ["python3", str(ROOT / "tools/case_keeper.py"), "ingest", args.issue_id]
    if args.case_id:
        cmd.extend(["--case-id", args.case_id])
    if args.slug:
        cmd.extend(["--slug", args.slug])
    if args.platform:
        cmd.extend(["--platform", args.platform])
    if args.scenario:
        cmd.extend(["--scenario", args.scenario])
    if args.source:
        cmd.extend(["--source", args.source])
    if args.coupling:
        cmd.extend(["--coupling", args.coupling])
    if args.sop_refs:
        cmd.extend(["--sop-refs", args.sop_refs])
    if args.improvement_db is not None:
        cmd.extend(["--improvement-db", str(args.improvement_db)])
    if args.force:
        cmd.append("--force")

    r = subprocess.run(cmd)
    if r.returncode == 0:
        # 同步重建向量索引
        subprocess.run(
            ["python3", str(ROOT / "tools/case_vector_index.py"), "build"], capture_output=True
        )
        print("✅ 案例入库完成；向量索引已重建")
    return r.returncode


# ────────────────────── main ──────────────────────


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    p_r = sub.add_parser("recommend", help="推荐整改措施")
    p_r.add_argument("issue_id", nargs="?", help="问题单号；缺省用 --query")
    p_r.add_argument("--query", help="自由文本查询")
    p_r.add_argument("--band")
    p_r.add_argument("--scenario")
    p_r.add_argument("--top-k", type=int, default=3)
    p_r.set_defaults(func=cmd_recommend)

    p_v = sub.add_parser("verify", help="整改前后对比")
    p_v.add_argument("issue_id")
    p_v.add_argument("--before", type=float, required=True)
    p_v.add_argument("--after", type=float, required=True)
    p_v.add_argument("--threshold", type=float)
    p_v.add_argument("--write-back", action="store_true", help="验证通过时回写飞书问题单")
    p_v.set_defaults(func=cmd_verify)

    p_b = sub.add_parser("backfill", help="整改完成 → 入库案例")
    p_b.add_argument("issue_id")
    p_b.add_argument("--case-id")
    p_b.add_argument("--slug", help="文件名后缀标识（如 'e2e'）")
    p_b.add_argument("--platform")
    p_b.add_argument("--scenario")
    p_b.add_argument("--source")
    p_b.add_argument("--coupling")
    p_b.add_argument("--sop-refs")
    p_b.add_argument("--improvement-db", type=float)
    p_b.add_argument("--force", action="store_true")
    p_b.set_defaults(func=cmd_backfill)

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
