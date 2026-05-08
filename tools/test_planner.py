#!/usr/bin/env python3
"""测试方案与报告生成（Sprint 3）。

子命令：
    plan      按 (产品形态, 认证, 测试项) 生成方案 Markdown
    report    按 (项目, 周期) 合成报告初稿
    weekly    调用 report 专门生成周报（本周一到周五）

数据源：
    - knowledge/standards/matrix.yaml           认证 × 测试项
    - knowledge/standards/shared/test-cases.yaml 结构化用例
    - knowledge/standards/shared/test-limits.yaml 限值
    - knowledge/standards/discrepancies.yaml     中欧美差异
    - 飞书问题单                                   报告数据源
    - knowledge/cases/                            本周沉淀的案例

典型调用：
    python3 tools/test_planner.py plan --product 手机 --cert CE --test RE
    python3 tools/test_planner.py plan --product 手机 --cert CCC --test RSE -o docs/plans/foo.md
    python3 tools/test_planner.py report --project AS2 --week 2026-W19
    python3 tools/test_planner.py weekly
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:
    import yaml  # type: ignore
except ImportError:
    print("需安装 PyYAML: pip install pyyaml", file=sys.stderr)
    sys.exit(2)

ROOT = Path(__file__).parent.parent
STD_DIR = ROOT / "knowledge" / "standards"
TABLES_YAML = ROOT / "data" / "feishu-tables.yaml"
TPL_DIR = ROOT / "knowledge" / "standards" / "templates"


def _load_yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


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


# ────────────────────── plan ──────────────────────


def cmd_plan(args: argparse.Namespace) -> int:
    matrix = _load_yaml(STD_DIR / "matrix.yaml")
    cases = _load_yaml(STD_DIR / "shared" / "test-cases.yaml")
    limits = _load_yaml(STD_DIR / "shared" / "test-limits.yaml")
    discr = _load_yaml(STD_DIR / "discrepancies.yaml")

    test = args.test
    cert = args.cert
    product = args.product

    # 模板驱动模式（Sprint 4+）
    if args.template:
        tpl_path = TPL_DIR / f"plan-{cert.lower()}.md"
        if tpl_path.exists():
            raw = tpl_path.read_text(encoding="utf-8")
            text = raw.format(
                product=product,
                test=test,
                date=datetime.now().strftime("%Y-%m-%d"),
                cert=cert,
            )
            if args.output:
                args.output.parent.mkdir(parents=True, exist_ok=True)
                args.output.write_text(text, encoding="utf-8")
                print(f"✅ 方案（{cert} 模板）写入 {args.output}")
            else:
                print(text)
            return 0
        print(f"⚠️  模板 {tpl_path} 不存在，回落到自动生成", file=sys.stderr)

    test_node = matrix.get(test, {})
    if not test_node:
        print(f"未知测试项: {test}", file=sys.stderr)
        return 1

    # 方案头
    out = [
        f"# {product} {cert} 认证 · {test} 测试方案",
        "",
        f"**生成**：`tools/test_planner.py plan --product {product} --cert {cert} --test {test}`  ",
        f"**日期**：{datetime.now().strftime('%Y-%m-%d')}  ",
        "**状态**：初稿，待评审",
        "",
        "---",
        "",
        "## 一、测试概要",
        "",
        f"- 测试项：**{test}** — {test_node.get('description','')}",
        f"- 频段：{test_node.get('freq_range_mhz','')} MHz",
        f"- 单位：{test_node.get('unit','')}",
    ]
    if test_node.get("detection"):
        out.append(f"- 检波：{test_node['detection']}")
    if test_node.get("environment"):
        out.append(f"- 环境：{test_node['environment']}")
    if test_node.get("measurement_distance_m"):
        out.append(f"- 测量距离：{test_node['measurement_distance_m']} m")
    if test_node.get("interference_signal"):
        out.append(f"- 干扰信号：{test_node['interference_signal']}")
    out.append("")

    # 适用标准
    out.append("## 二、适用标准")
    out.append("")
    cert_node = test_node.get(cert) or test_node.get(f"{cert}_cert") or {}
    if not cert_node:
        out.append(f"> ⚠ 未找到 {cert} 对应配置，请核实")
    else:
        for kind, val in cert_node.items():
            out.append(f"### {kind}")
            out.append("")
            if isinstance(val, list):
                for item in val:
                    if isinstance(item, dict):
                        applies = ", ".join(item.get("applies_to") or [])
                        note = item.get("note", "")
                        out.append(
                            f"- `{item.get('standard')}` {f'({applies})' if applies else ''}"
                            + (f"  ⚠ {note}" if note else "")
                        )
                    else:
                        out.append(f"- `{item}`")
            else:
                out.append(f"- {val}")
            out.append("")

    # 限值
    limit_node = limits.get(test, {})
    if limit_node:
        out.append("## 三、限值要点")
        out.append("")
        out.append("```yaml")
        out.append(yaml.safe_dump(limit_node, allow_unicode=True, sort_keys=False, width=80))
        out.append("```")
        out.append("")

    # 测试用例
    case_node = cases.get(test, {})
    out.append("## 四、测试用例")
    out.append("")
    if isinstance(case_node, dict) and case_node.get("cases"):
        out.append("| 用例编号 | 制式 | 场景 | 天线 |")
        out.append("|-|-|-|-|")
        for c in case_node["cases"]:
            out.append(
                f"| `{c.get('case_id','?')}` | {c.get('modulation','')} | "
                f"{c.get('scenario','')[:60]} | {c.get('antenna','')} |"
            )
    elif case_node.get("notes"):
        out.append(case_node["notes"])
    out.append("")

    # 中欧美差异（如适用）
    relevant_diffs = [
        d
        for d in discr.get("discrepancies", [])
        if test == d.get("test") or test in (d.get("test") or [])
    ]
    if relevant_diffs:
        out.append("## 五、认证差异提示")
        out.append("")
        for d in relevant_diffs:
            out.append(f"### {d.get('id')} · {d.get('dimension','')}")
            if d.get("china"):
                out.append(f"- **中国 CCC**: {list(d['china'].values())[-1]}")
            if d.get("eu"):
                out.append(f"- **欧盟 CE**: {list(d['eu'].values())[-1]}")
            if d.get("fcc"):
                out.append(f"- **美国 FCC**: {list(d['fcc'].values())[-1]}")
            if d.get("impact"):
                out.append(f"- **影响**: {d['impact']}")
            out.append("")

    # 布置提示
    out.append("## 六、测试布置")
    out.append("")
    out.append("详见 [shared/test-setup.yaml](../../knowledge/standards/shared/test-setup.yaml)：")
    out.append("- 间距表 D.2")
    out.append("- RGP 要求")
    out.append("- 测试桌材料")
    out.append("")

    # 验收条件
    out.append("## 七、验收条件")
    out.append("")
    out.append("- [ ] 环境基线偏移 ≤ 1 dB（暗室指纹）")
    out.append("- [ ] 所有用例完成主分集测试")
    out.append("- [ ] 超标频点全部开问题单（`EMC-YYYY-NNNNN`）")
    out.append("- [ ] 报告初稿通过 `/report` 生成")
    out.append("")

    text = "\n".join(out)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8")
        print(f"✅ 方案写入 {args.output}")
    else:
        print(text)
    return 0


# ────────────────────── report ──────────────────────


def _parse_period(period: str | None) -> tuple[str, str]:
    """YYYY-WN → (start_iso, end_iso) 或 YYYY-MM-DD,YYYY-MM-DD。"""
    if not period:
        today = datetime.now()
        monday = today - timedelta(days=today.weekday())
        friday = monday + timedelta(days=4)
        return monday.strftime("%Y-%m-%d"), friday.strftime("%Y-%m-%d")
    if "," in period:
        a, b = period.split(",", 1)
        return a.strip(), b.strip()
    if period.startswith("W") or "W" in period:
        # YYYY-WN format
        year, wn = period.split("-W") if "-W" in period else (datetime.now().year, period[1:])
        year = int(year)
        wn = int(wn)
        monday = datetime.fromisocalendar(year, wn, 1)
        friday = monday + timedelta(days=4)
        return monday.strftime("%Y-%m-%d"), friday.strftime("%Y-%m-%d")
    # 单日
    return period, period


def cmd_report(args: argparse.Namespace) -> int:
    start, end = _parse_period(args.period or args.week)
    cfg = yaml.safe_load(TABLES_YAML.read_text())
    app = cfg["app_token"]
    tid = cfg["tables"]["issue"]["table_id"]

    # 拉问题单
    filters = []
    if args.project:
        filters.append(f"项目={args.project}")
    # 时间过滤简化：取全量后 Python 端筛（飞书对 datetime 筛选复杂）
    cmd = ["bitable", "search", app, tid, "--page-size", "200"]
    for f in filters:
        cmd.extend(["--filter", f])
    r = _feishu_run(cmd)

    records = []
    # 用东八区做日期比较（国内业务通常按北京时间分周）
    tz_cn = timezone(timedelta(hours=8))
    start_dt = datetime.strptime(start, "%Y-%m-%d").replace(tzinfo=tz_cn)
    end_dt = datetime.strptime(end, "%Y-%m-%d").replace(tzinfo=tz_cn) + timedelta(days=1)

    def _parse_ts(v):
        if v is None or v == "":
            return None
        if isinstance(v, (int, float)):
            # 飞书返回毫秒时间戳
            return datetime.fromtimestamp(v / 1000, tz=timezone.utc)
        if isinstance(v, str):
            try:
                return datetime.fromisoformat(v.replace("Z", "+00:00"))
            except ValueError:
                return None
        return None

    for rec in r.get("records", []):
        f = rec.get("fields", {})
        iid = _field_text(f.get("问题单号"))
        if not iid:
            continue
        # 候选时间：last_modified_time（顶层）优先，发现时间字段次之
        candidates = [rec.get("last_modified_time"), f.get("发现时间")]
        hit = False
        for raw in candidates:
            dt = _parse_ts(raw)
            if dt and start_dt <= dt < end_dt:
                hit = True
                break
        if hit:
            records.append((iid, f, rec))

    # 汇总
    total = len(records)
    by_status = {}
    by_prio = {}
    by_test = {}
    closed_cases = []
    for iid, f, rec in records:
        s = f.get("状态", "?")
        p = f.get("优先级", "?")
        t = f.get("测试项", "?")
        by_status[s] = by_status.get(s, 0) + 1
        by_prio[p] = by_prio.get(p, 0) + 1
        by_test[t] = by_test.get(t, 0) + 1
        if s == "已关单":
            closed_cases.append((iid, f))

    out = [
        f"# {args.project or '全项目'} EMC 测试周报 · {start} → {end}",
        "",
        f"**生成**：`tools/test_planner.py report --period {start},{end}"
        + (f" --project {args.project}" if args.project else "")
        + "`  ",
        f"**日期**：{datetime.now().strftime('%Y-%m-%d')}  ",
        "",
        "---",
        "",
        "## 一、问题单汇总",
        "",
        f"- 本期变更总数：**{total}**",
        "",
    ]
    if by_status:
        out.append("### 状态分布")
        out.append("")
        out.append("| 状态 | 数量 |")
        out.append("|-|-|")
        for s, n in sorted(by_status.items(), key=lambda x: -x[1]):
            out.append(f"| {s} | {n} |")
        out.append("")
    if by_prio:
        out.append("### 优先级分布")
        out.append("")
        for p, n in sorted(by_prio.items()):
            out.append(f"- {p}: {n}")
        out.append("")
    if by_test:
        out.append("### 按测试项")
        out.append("")
        for t, n in sorted(by_test.items(), key=lambda x: -x[1]):
            out.append(f"- {t}: {n}")
        out.append("")

    if closed_cases:
        out.append("## 二、本期关单问题单")
        out.append("")
        out.append("| 问题单 | 频段 | 超标 dB | 优先级 |")
        out.append("|-|-|-|-|")
        for iid, f in closed_cases:
            freq = _field_text(f.get("问题频段"))
            dbv = f.get("超标幅度_dB", "")
            out.append(f"| `{iid}` | {freq} | {dbv} | {f.get('优先级','')} |")
        out.append("")

    # 附：本期新入库案例
    cases_dir = ROOT / "knowledge" / "cases"
    recent_cases = []
    for p in sorted(cases_dir.glob("CASE-*.yaml")):
        try:
            doc = yaml.safe_load(p.read_text(encoding="utf-8"))
            bk = doc.get("source", {})
            # source 字段是 str 或 dict；后者可能含 backfilled_at
            if isinstance(bk, dict):
                ts = bk.get("backfilled_at") or doc.get("closure", {}).get("closed_at", "")
            else:
                ts = doc.get("closure", {}).get("closed_at", "")
            ts = str(ts)[:10]
            if ts >= start and ts <= end:
                recent_cases.append(
                    (doc.get("case_id", "?"), doc.get("summary", ""), p.relative_to(ROOT))
                )
        except Exception:
            continue
    if recent_cases:
        out.append("## 三、本期新入库案例")
        out.append("")
        for cid, summary, path in recent_cases:
            out.append(f"- **{cid}** {summary[:60]}  [{path}]({path})")
        out.append("")

    # 标准引用命中率（简化占位）
    out.append("## 四、标准引用命中率")
    out.append("")
    out.append("本期问题单中引用 SOP / 标准的占比将在下版实装。")
    out.append("")

    out.append("## 五、观察与建议")
    out.append("")
    out.append("- （自动汇总 + 人工补充）")
    out.append("")

    text = "\n".join(out)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8")
        print(f"✅ 报告写入 {args.output}")
    else:
        print(text)
    return 0


# ────────────────────── weekly ──────────────────────


def cmd_weekly(args: argparse.Namespace) -> int:
    today = datetime.now()
    year = today.year
    week = today.isocalendar()[1]
    week_tag = f"{year}-W{week:02d}"
    out_path = ROOT / "docs" / "reports" / f"weekly-{week_tag}.md"
    args.period = None  # 自动本周
    args.project = args.project
    args.week = None
    args.output = out_path
    return cmd_report(args)


# ────────────────────── main ──────────────────────


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    p_plan = sub.add_parser("plan", help="生成测试方案")
    p_plan.add_argument("--product", required=True, choices=["手机", "平板", "其他"])
    p_plan.add_argument("--cert", required=True, choices=["CE", "FCC", "CCC"])
    p_plan.add_argument(
        "--test",
        required=True,
        choices=["RE", "RSE", "CE", "RS", "CS", "ESD", "EFT", "Dips", "Surges"],
    )
    p_plan.add_argument("-o", "--output", type=Path)
    p_plan.add_argument(
        "--template",
        action="store_true",
        help="用模板 knowledge/standards/templates/plan-<cert>.md",
    )
    p_plan.set_defaults(func=cmd_plan)

    p_rep = sub.add_parser("report", help="生成测试报告初稿")
    p_rep.add_argument("--project")
    p_rep.add_argument("--period", help="YYYY-MM-DD,YYYY-MM-DD 或 YYYY-WN")
    p_rep.add_argument("--week", help="等价于 --period YYYY-WN")
    p_rep.add_argument("-o", "--output", type=Path)
    p_rep.set_defaults(func=cmd_report)

    p_w = sub.add_parser("weekly", help="生成本周周报")
    p_w.add_argument("--project")
    p_w.set_defaults(func=cmd_weekly)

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
