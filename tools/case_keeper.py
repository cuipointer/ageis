#!/usr/bin/env python3
"""案例入库 + 检索工具（Sprint 1 基础版）

能力:
    validate  校验 yaml 文件是否符合 case schema
    ingest    从问题单号拉取诊断结论 → 生成 case.yaml → 写入 knowledge/cases/
    search    按特征粗筛（频段 / 平台 / 场景 / 幅度 ±3 dB 窗）
    list      列出所有案例（显示基础信息）

用法:
    python3 tools/case_keeper.py validate knowledge/cases/CASE-2026-05-001-*.yaml
    python3 tools/case_keeper.py ingest EMC-2026-00001 --case-id CASE-2026-05-001
    python3 tools/case_keeper.py search --band W24 --scenario rc --degradation 5
    python3 tools/case_keeper.py list
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

try:
    import yaml  # type: ignore
except ImportError:
    print("需安装 PyYAML: pip install pyyaml", file=sys.stderr)
    sys.exit(2)

ROOT = Path(__file__).parent.parent
CASES_DIR = ROOT / "knowledge" / "cases"
SCHEMA_FILE = ROOT / "knowledge" / "schemas" / "case.yaml"
TABLES_YAML = ROOT / "data" / "feishu-tables.yaml"

VALID_BANDS = {"W24", "W5", "LLB", "LMB", "LHB", "GL1", "GL5", "NORMAL"}
VALID_PATHS = {"传导", "辐射", "串扰", "地弹", "结构性"}
VALID_LAYERS = {"软件", "硬件整改", "设计级"}


def _field_text(v: Any) -> str:
    if isinstance(v, list):
        return "".join(x.get("text", "") if isinstance(x, dict) else str(x) for x in v)
    return str(v or "")


def cmd_validate(args: argparse.Namespace) -> int:
    errors = []
    for path in args.files:
        p = Path(path)
        if not p.exists():
            errors.append(f"{path}: 文件不存在")
            continue
        try:
            doc = yaml.safe_load(p.read_text(encoding="utf-8"))
        except yaml.YAMLError as e:
            errors.append(f"{path}: YAML 解析失败 {e}")
            continue

        # 必填字段
        for key in ["case_id", "summary", "feature_pack", "diagnosis", "rectification", "closure"]:
            if key not in doc:
                errors.append(f"{path}: 缺少必填字段 '{key}'")

        # case_id 格式
        cid = doc.get("case_id", "")
        if not re.match(r"^CASE-\d{4}-\d{2}-\d{3}$", cid):
            errors.append(f"{path}: case_id '{cid}' 格式错误（应为 CASE-YYYY-MM-NNN）")

        # feature_pack.victim.band
        fp = doc.get("feature_pack", {})
        band = fp.get("victim", {}).get("band")
        if band and band not in VALID_BANDS:
            errors.append(f"{path}: victim.band '{band}' 不在合法枚举内")

        # diagnosis.path
        path_v = doc.get("diagnosis", {}).get("path")
        if path_v and path_v not in VALID_PATHS:
            errors.append(f"{path}: diagnosis.path '{path_v}' 不在合法枚举内")

        # rectification.measures[].layer
        for m in doc.get("rectification", {}).get("measures", []):
            lay = m.get("layer")
            if lay and lay not in VALID_LAYERS:
                errors.append(f"{path}: measures.layer '{lay}' 不在合法枚举内")

    if errors:
        for e in errors:
            print(f"❌ {e}")
        return 1
    print(f"✅ 校验通过：{len(args.files)} 个文件")
    return 0


def feishu_run(args: list[str]) -> dict:
    r = subprocess.run(["feishu", *args], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"feishu CLI 失败: {r.stderr}")
    out = r.stdout.strip()
    start = out.find("{")
    if start == -1:
        raise RuntimeError(f"无法解析输出: {out}")
    end = out.rfind("}")
    return json.loads(out[start : end + 1])


def _load_config() -> dict:
    with TABLES_YAML.open() as fh:
        return yaml.safe_load(fh)


def _next_case_id() -> str:
    """扫描 knowledge/cases/ 得到下一个 CASE-YYYY-MM-NNN。"""
    now = datetime.now()
    prefix = f"CASE-{now.year}-{now.month:02d}-"
    existing_nums = []
    if CASES_DIR.exists():
        for p in CASES_DIR.glob(f"{prefix}*.yaml"):
            m = re.match(rf"{re.escape(prefix)}(\d{{3}})", p.name)
            if m:
                existing_nums.append(int(m.group(1)))
    nxt = (max(existing_nums) if existing_nums else 0) + 1
    return f"{prefix}{nxt:03d}"


def cmd_ingest(args: argparse.Namespace) -> int:
    cfg = _load_config()
    app = cfg["app_token"]
    tid = cfg["tables"]["issue"]["table_id"]
    r = feishu_run(
        [
            "bitable",
            "search",
            app,
            tid,
            "--filter",
            f"问题单号={args.issue_id}",
            "--page-size",
            "1",
        ]
    )
    records = r.get("records", [])
    if not records:
        print(f"未找到问题单 {args.issue_id}", file=sys.stderr)
        return 1
    f = records[0].get("fields", {})
    status = f.get("状态", "")
    if status != "已关单":
        print(f"⚠️  状态为 '{status}'，建议关单后再入库 (--force 跳过)")
        if not args.force:
            return 1

    case_id = args.case_id or _next_case_id()
    # 映射飞书字段到 case schema
    band = _field_text(f.get("问题频段", "")).split()[0] if f.get("问题频段") else ""
    # 尝试从频段文本提取带代码 (粗糙的启发式)
    band_code = ""
    lo = band.lower()
    if "2400" in band or "2412" in band or "2484" in band:
        band_code = "W24"
    elif "5150" in band or "5180" in band or "5850" in band:
        band_code = "W5"
    elif "1561" in band or "1575" in band or "gps" in lo:
        band_code = "GL1"

    case_doc = {
        "case_id": case_id,
        "summary": _field_text(f.get("现象描述", ""))[:100],
        "related_issue": args.issue_id,
        "platform": args.platform or "",
        "tags": [],
        "feature_pack": {
            "issue_id": args.issue_id,
            "victim": {
                "band": band_code,
                "scenario": args.scenario or "",
                "degradation_db": f.get("超标幅度_dB", 0),
            },
            "spectrum": {},
            "platform": {"model": args.platform or ""},
            "environment": {},
            "certification": f.get("认证体系", ""),
        },
        "diagnosis": {
            "source": args.source or "（从诊断结论提取，待人工修订）",
            "path": args.coupling or "辐射",
            "victim": band_code,
            "sop_refs": args.sop_refs.split(",") if args.sop_refs else [],
            "rationale": _field_text(f.get("诊断结论", "")),
        },
        "rectification": {
            "measures": [],
            "improvement_db": args.improvement_db or 0,
            "description": _field_text(f.get("整改措施", "")),
        },
        "closure": {
            "closed_at": datetime.now().isoformat(),
            "verifier": _field_text(f.get("责任人", "")) or "",
            "pass": True,
        },
        "confidence": "medium",
        "version": "1.0",
    }

    slug = args.slug or re.sub(r"[^a-zA-Z0-9]+", "-", case_doc["summary"])[:40].strip("-")
    fname = f"{case_id}-{slug}.yaml" if slug else f"{case_id}.yaml"
    out_path = CASES_DIR / fname
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        yaml.safe_dump(case_doc, allow_unicode=True, sort_keys=False, width=120),
        encoding="utf-8",
    )
    print(f"✅ 写入 {out_path}")
    print("   ⚠️  建议人工 review 后再 commit：diagnosis.source 和整改措施需要补充")
    return 0


def cmd_search(args: argparse.Namespace) -> int:
    hits = []
    for p in sorted(CASES_DIR.glob("CASE-*.yaml")):
        try:
            doc = yaml.safe_load(p.read_text(encoding="utf-8"))
        except yaml.YAMLError:
            continue
        fp = doc.get("feature_pack", {})
        v = fp.get("victim", {})
        score = 0
        if args.band and v.get("band") == args.band:
            score += 3
        if args.scenario and v.get("scenario") == args.scenario:
            score += 2
        if args.degradation is not None:
            diff = abs((v.get("degradation_db") or 0) - args.degradation)
            if diff <= 3:
                score += max(0, 3 - int(diff))
        if args.platform and doc.get("platform") == args.platform:
            score += 1
        if args.keyword and args.keyword in (doc.get("summary") or ""):
            score += 2
        if score > 0:
            hits.append((score, doc, p))
    hits.sort(key=lambda x: -x[0])
    print(f"命中 {len(hits)} 条（按相关度排序）：")
    for score, doc, p in hits[: args.top_k]:
        v = doc.get("feature_pack", {}).get("victim", {})
        print(
            f"  [{score}] {doc['case_id']} · {v.get('band','?')}/{v.get('scenario','?')}"
            f" · {v.get('degradation_db','?')} dB · {doc.get('summary','')}"
        )
        print(f"       {p.relative_to(ROOT)}")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    files = sorted(CASES_DIR.glob("CASE-*.yaml"))
    print(f"案例总数: {len(files)}")
    for p in files:
        try:
            doc = yaml.safe_load(p.read_text(encoding="utf-8"))
        except yaml.YAMLError:
            print(f"  ❌ {p.name} (YAML 错误)")
            continue
        v = doc.get("feature_pack", {}).get("victim", {})
        print(
            f"  {doc.get('case_id','?')} · {v.get('band','?')}/{v.get('scenario','?')}"
            f" · {v.get('degradation_db','?')} dB · {doc.get('summary','')[:50]}"
        )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_val = sub.add_parser("validate", help="校验 yaml")
    p_val.add_argument("files", nargs="+")
    p_val.set_defaults(func=cmd_validate)

    p_ing = sub.add_parser("ingest", help="从问题单合成案例")
    p_ing.add_argument("issue_id")
    p_ing.add_argument("--case-id")
    p_ing.add_argument("--slug")
    p_ing.add_argument("--platform")
    p_ing.add_argument("--scenario")
    p_ing.add_argument("--source", help="干扰源（如 OSC 19.2 MHz）")
    p_ing.add_argument("--coupling", help="耦合路径（传导/辐射/...）")
    p_ing.add_argument("--sop-refs", help="逗号分隔 SOP 编号")
    p_ing.add_argument("--improvement-db", type=float)
    p_ing.add_argument("--force", action="store_true")
    p_ing.set_defaults(func=cmd_ingest)

    p_srch = sub.add_parser("search", help="粗筛检索")
    p_srch.add_argument("--band")
    p_srch.add_argument("--scenario")
    p_srch.add_argument("--platform")
    p_srch.add_argument("--degradation", type=float)
    p_srch.add_argument("--keyword")
    p_srch.add_argument("--top-k", type=int, default=5)
    p_srch.set_defaults(func=cmd_search)

    p_list = sub.add_parser("list", help="列出所有案例")
    p_list.set_defaults(func=cmd_list)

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
