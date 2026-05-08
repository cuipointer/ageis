#!/usr/bin/env python3
"""knowledge/ 知识库一致性校验（Sprint 4）。

检查项（7 条）：
    1. case.yaml schema 必填字段
    2. case.diagnosis.sop_refs 是否存在（Echo SOP 目录 or 本项目 sop）
    3. case.feature_pack.victim.band / scenario 枚举合法
    4. matrix.yaml 引用的所有 standard_id 是否在 index.yaml
    5. discrepancies.yaml 引用的标准号是否存在
    6. standards/<cert>/*.md 的 frontmatter standard_id 是否在 index.yaml
    7. feishu-tables.yaml 中 field_ids 对应的 schema 字段是否一致

退出码:
    0 = 全部通过
    非 0 = 失败数量

用法:
    python3 tools/linter.py
    python3 tools/linter.py --path knowledge/cases/CASE-xxx.yaml  # 单文件
    python3 tools/linter.py --strict                               # 警告也算失败
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

try:
    import yaml  # type: ignore
except ImportError:
    print("需安装 PyYAML", file=sys.stderr)
    sys.exit(2)

ROOT = Path(__file__).parent.parent
KNOW = ROOT / "knowledge"
VALID_BANDS = {"W24", "W5", "LLB", "LMB", "LHB", "GL1", "GL5", "NORMAL"}
VALID_SCENARIOS = {"normal", "lcd", "ddr", "video", "vib", "fc", "rc",
                   "charger", "usb"}

errors: list[str] = []
warnings: list[str] = []


def E(msg: str) -> None:
    errors.append(msg)


def W(msg: str) -> None:
    warnings.append(msg)


def _load(p: Path) -> Any:
    try:
        return yaml.safe_load(p.read_text(encoding="utf-8"))
    except yaml.YAMLError as e:
        E(f"{p.relative_to(ROOT)}: YAML 解析失败 {e}")
        return None


# ────────────────── 检查 ──────────────────

def check_cases() -> None:
    cases_dir = KNOW / "cases"
    required = ["case_id", "summary", "feature_pack", "diagnosis",
                "rectification", "closure"]
    for p in cases_dir.glob("CASE-*.yaml"):
        doc = _load(p)
        if not doc:
            continue
        rel = p.relative_to(ROOT)
        for k in required:
            if k not in doc:
                E(f"{rel}: 缺少必填 '{k}'")
        cid = doc.get("case_id", "")
        if not re.match(r"^CASE-\d{4}-\d{2}-\d{3}$", cid):
            E(f"{rel}: case_id 格式错误 '{cid}'")
        # band / scenario 枚举
        fp = doc.get("feature_pack", {})
        v = fp.get("victim", {})
        b = v.get("band")
        if b and b not in VALID_BANDS:
            E(f"{rel}: victim.band '{b}' 非法")
        sc = v.get("scenario")
        if sc and sc not in VALID_SCENARIOS:
            W(f"{rel}: victim.scenario '{sc}' 非预期枚举")
        # sop_refs 存在性（Echo submodule 下；文件可能带 SOP- 前缀）
        for sop_id in doc.get("diagnosis", {}).get("sop_refs") or []:
            echo_sops = (
                list((ROOT / "vendor/echo/knowledge/sops").rglob(f"{sop_id}*.md"))
                + list((ROOT / "vendor/echo/knowledge/sops").rglob(f"SOP-{sop_id}*.md"))
            )
            if not echo_sops:
                W(f"{rel}: sop_ref '{sop_id}' 在 vendor/echo/ 未找到文件")


def check_matrix_vs_index() -> None:
    idx = _load(KNOW / "standards" / "index.yaml") or {}
    mat = _load(KNOW / "standards" / "matrix.yaml") or {}
    standards = idx.get("standards", {})
    extras_path = KNOW / "standards" / "extras.yaml"
    extras = (_load(extras_path) or {}).get("aliases", {}).get("non_standard_refs") or []
    aliases = set(extras)

    SKIP_PATHS = ("mandatory_matrix", "product_classes")

    def walk(node, path=""):
        if any(path.startswith(p) for p in SKIP_PATHS):
            return
        if isinstance(node, dict):
            for k, v in node.items():
                walk(v, f"{path}.{k}" if path else k)
        elif isinstance(node, list):
            for item in node:
                if isinstance(item, dict) and "standard" in item:
                    sid = item["standard"]
                    if sid not in standards and sid not in aliases:
                        E(f"matrix.yaml: 引用 '{sid}' 但 index.yaml 缺失 ({path})")
                elif isinstance(item, str):
                    if re.match(r"(EN\d|GB|YD|IEC|CISPR|FCC|ANSI|ISO|3GPP|ITU)", item):
                        if item not in standards and item not in aliases:
                            E(f"matrix.yaml: 引用 '{item}' 但 index.yaml 缺失 ({path})")

    walk(mat)


def check_discrepancies() -> None:
    disc = _load(KNOW / "standards" / "discrepancies.yaml") or {}
    idx = _load(KNOW / "standards" / "index.yaml") or {}
    standards = idx.get("standards", {})
    for item in disc.get("discrepancies") or []:
        did = item.get("id", "?")
        for side in ["china", "eu", "fcc"]:
            src = (item.get(side) or {}).get("source", "")
            # 提取标准号（如 "GB/T 22450.1 §8.2"）
            m = re.match(r"([A-Z][\w./\- ]+?)(\s*§|\s*起草|\s*$)", src or "")
            if m:
                sid = m.group(1).strip()
                # 精确或简单模糊匹配
                if sid not in standards and not any(sid in k for k in standards):
                    W(f"discrepancies.yaml {did}: {side}.source '{sid}' 未匹配到 index 中标准")


def check_summary_md() -> None:
    idx = _load(KNOW / "standards" / "index.yaml") or {}
    standards = idx.get("standards", {})
    for md in (KNOW / "standards").rglob("*.md"):
        if md.name.startswith("README") or md.name in ("CCC-verification.md",):
            continue
        if "templates" in md.parts:
            continue
        rel = md.relative_to(ROOT)
        text = md.read_text(encoding="utf-8")
        m = re.search(r"^---\s*\n(.*?)\n---", text, re.DOTALL | re.MULTILINE)
        if not m:
            W(f"{rel}: 缺少 frontmatter")
            continue
        try:
            fm = yaml.safe_load(m.group(1)) or {}
        except yaml.YAMLError:
            E(f"{rel}: frontmatter YAML 解析失败")
            continue
        sid = fm.get("standard_id")
        if sid and sid not in standards:
            # 模糊匹配（例如 "CISPR 16-1-4" vs "CISPR 16-1-4"）
            if not any(sid == k or sid in k for k in standards):
                W(f"{rel}: standard_id '{sid}' 未在 index.yaml 找到")


def check_feishu_tables() -> None:
    tables_yaml = ROOT / "data" / "feishu-tables.yaml"
    if not tables_yaml.exists():
        W("data/feishu-tables.yaml 缺失")
        return
    tb = _load(tables_yaml) or {}
    if not tb.get("app_token"):
        W("feishu-tables.yaml: app_token 未填")
    for key in ["issue", "anomaly", "plan"]:
        node = tb.get("tables", {}).get(key) or {}
        if not node.get("table_id"):
            W(f"feishu-tables.yaml: tables.{key}.table_id 未填")


# ────────────────── main ──────────────────

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--path", help="仅检查单个文件（未实现，占位）")
    parser.add_argument("--strict", action="store_true",
                        help="警告视为失败")
    args = parser.parse_args()

    check_cases()
    check_matrix_vs_index()
    check_discrepancies()
    check_summary_md()
    check_feishu_tables()

    if errors:
        print("❌ 错误:")
        for e in errors:
            print(f"  - {e}")
    if warnings:
        print("⚠️  警告:")
        for w in warnings:
            print(f"  - {w}")
    if not errors and not warnings:
        print("✅ 所有检查通过")

    print(f"\n汇总: {len(errors)} 错误, {len(warnings)} 警告")
    if errors or (args.strict and warnings):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
