#!/usr/bin/env python3
"""从飞书电子表格生成 knowledge/standards/index.yaml。

数据源:
    - EMC sheet (Area=EMC)
    - RSE sheet (Area=RSE)

输入（JSON 文件或实时 feishu CLI）→ 输出 index.yaml 单一真相源。

用法:
    # 使用缓存文件（离线）
    python3 tools/build_standards_index.py \
        --emc /tmp/emc-sheet.json \
        --rse /tmp/rse-sheet.json

    # 实时拉取飞书
    python3 tools/build_standards_index.py --live

    # 同步到源 sheet 后检查 diff（Loop 用）
    python3 tools/build_standards_index.py --live --diff

数据字段映射（sheet → yaml）：
    Area          → area (EMC / RSE)
    Certification → cert (CE / FCC / CCC)
    Standard Type → category (Limit_Performance / Measuring_Apparatus / Method / ...)
    Standard      → standard_id
    现行版本       → version
    Comments      → applies_to
    标准链接       → url
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

try:
    import yaml  # type: ignore
except ImportError:
    print("需安装 PyYAML: pip install pyyaml", file=sys.stderr)
    sys.exit(2)

ROOT = Path(__file__).parent.parent
OUT = ROOT / "knowledge" / "standards" / "index.yaml"
SHEET_TOKEN = "TzRlsqLL8hG4I2t7DDFc968QnPg"


def _cell(v: Any) -> str:
    if v is None:
        return ""
    if isinstance(v, list):
        return " ".join(x.get("text", "") if isinstance(x, dict) else str(x) for x in v)
    return str(v).strip()


def _url(v: Any) -> str:
    if isinstance(v, list):
        for x in v:
            if isinstance(x, dict) and x.get("type") == "url":
                return x.get("link", "")
    return ""


def parse_sheet(path: Path, area: str) -> list[dict]:
    """解析一张 sheet 返回扁平的标准列表。"""
    raw = path.read_text()
    start = raw.find("{")
    end = raw.rfind("}")
    data = json.loads(raw[start : end + 1])
    rows = data.get("values", [])

    # 前向填充合并单元格
    last = [""] * 12
    out = []
    for row in rows:
        r = row + [None] * (12 - len(row))
        cells = [_cell(c) for c in r[:12]]
        for j in range(len(cells)):
            if cells[j]:
                last[j] = cells[j]
            else:
                cells[j] = last[j]

        # 第 5 列（index 5）是 Standard；没有就跳过
        std_id = cells[5]
        if not std_id or std_id == "Standard":
            continue

        # 跳过表头行
        if cells[0] == "Area":
            continue

        cert_raw = cells[1]  # "CE（欧洲）" / "FCC（美国）" / "CCC（中国）"
        cert = ""
        if cert_raw.startswith("CE"):
            cert = "CE"
        elif cert_raw.startswith("FCC"):
            cert = "FCC"
        elif cert_raw.startswith("CCC"):
            cert = "CCC"

        category = _normalize_category(cells[2])
        version = cells[6]
        status = "current"
        if version == "废止":
            status = "superseded"
            version = ""
        elif not version:
            # sheet 中版本列留空的多为现行标准，标为 current_no_version 而非 unknown
            status = "current_no_version"

        out.append(
            {
                "area": area,
                "cert": cert,
                "category": category,
                "standard_id": std_id,
                "version": version,
                "status": status,
                "applies_to": _split_applies(cells[8]),
                "url": _url(row[9]) if len(row) > 9 else "",
            }
        )
    return out


def _normalize_category(raw: str) -> str:
    raw = raw or ""
    if "Limit" in raw and "Performance" in raw:
        return "Limit_Performance"
    if "Limit" in raw:
        return "Limit"
    if "Performance" in raw:
        return "Performance"
    if "Measuring Apparatus" in raw or "仪器" in raw:
        return "Measuring_Apparatus"
    if "Method" in raw:
        return "Method"
    return raw


def _split_applies(raw: str) -> list[str]:
    if not raw:
        return []
    # 常见分隔符 / , 、
    parts = re.split(r"[/,、\s]+", raw)
    return [p.strip() for p in parts if p.strip()]


def build_index(emc: list[dict], rse: list[dict]) -> dict:
    from datetime import datetime

    # 合并扁平列表，按 standard_id 聚合
    by_id: dict[str, dict] = {}
    for entry in emc + rse:
        sid = entry["standard_id"]
        if sid not in by_id:
            by_id[sid] = {
                "cert": set(),
                "area": set(),
                "category": set(),
                "version": entry["version"],
                "status": entry["status"],
                "applies_to": set(),
                "url": entry["url"],
            }
        rec = by_id[sid]
        rec["cert"].add(entry["cert"])
        rec["area"].add(entry["area"])
        rec["category"].add(entry["category"])
        for x in entry["applies_to"]:
            rec["applies_to"].add(x)
        if entry["url"] and not rec["url"]:
            rec["url"] = entry["url"]

    standards = {}
    for sid, rec in by_id.items():
        standards[sid] = {
            "cert": sorted(rec["cert"])
            if len(rec["cert"]) > 1
            else (list(rec["cert"])[0] if rec["cert"] else ""),
            "area": sorted(rec["area"]),
            "category": sorted(rec["category"])[0] if rec["category"] else "",
            "version": rec["version"],
            "status": rec["status"],
            "applies_to": sorted(rec["applies_to"]),
            "url": rec["url"] or None,
        }

    # 合并 extras.yaml
    extras_path = ROOT / "knowledge" / "standards" / "extras.yaml"
    if extras_path.exists():
        extras = yaml.safe_load(extras_path.read_text()) or {}
        for sid, rec in (extras.get("standards") or {}).items():
            if sid in standards:
                # 已从 sheet 拿到，保留 sheet 版本但用 extras 补缺
                for k, v in rec.items():
                    standards[sid].setdefault(k, v)
            else:
                standards[sid] = rec

    return {
        "version": "1.0",
        "last_updated": datetime.now().strftime("%Y-%m-%d"),
        "source_sheet": SHEET_TOKEN,
        "source_doc": "DrLedxhd2oUdTexqnpkcpIo4nVd",
        "certifications": {
            "CE": {"region": "欧洲", "mandatory_for": ["欧盟市场"]},
            "FCC": {"region": "美国", "mandatory_for": ["美国市场"]},
            "CCC": {"region": "中国", "mandatory_for": ["中国市场"]},
        },
        "stats": {
            "total": len(standards),
            "current": sum(1 for s in standards.values() if s.get("status") == "current"),
            "current_no_version": sum(
                1 for s in standards.values() if s.get("status") == "current_no_version"
            ),
            "superseded": sum(1 for s in standards.values() if s.get("status") == "superseded"),
            "needs_verification": sum(1 for s in standards.values() if s.get("needs_verification")),
        },
        "standards": standards,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--emc", type=Path, default=Path("/tmp/emc-sheet.json"))
    parser.add_argument("--rse", type=Path, default=Path("/tmp/rse-sheet.json"))
    parser.add_argument("--live", action="store_true", help="从飞书实时拉取")
    parser.add_argument("--diff", action="store_true", help="与现有 index.yaml 对比")
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()

    if args.live:
        for sheet_name, out_path in [("EMC", args.emc), ("RSE", args.rse)]:
            r = subprocess.run(
                ["feishu", "sheet", "read", SHEET_TOKEN, f"{sheet_name}!A1:J100"],
                capture_output=True,
                text=True,
            )
            out_path.write_text(r.stdout)

    emc = parse_sheet(args.emc, "EMC")
    rse = parse_sheet(args.rse, "RSE")
    new_idx = build_index(emc, rse)

    if args.diff and args.out.exists():
        old_idx = yaml.safe_load(args.out.read_text())
        old_ids = set(old_idx.get("standards", {}).keys())
        new_ids = set(new_idx["standards"].keys())
        added = new_ids - old_ids
        removed = old_ids - new_ids
        version_changed = []
        for sid in old_ids & new_ids:
            if old_idx["standards"][sid].get("version") != new_idx["standards"][sid].get("version"):
                version_changed.append(sid)
        print(
            f"[diff] added={len(added)} removed={len(removed)} version_changed={len(version_changed)}"
        )
        if added:
            print(f"  added: {sorted(added)}")
        if removed:
            print(f"  removed: {sorted(removed)}")
        if version_changed:
            print(f"  version_changed: {version_changed}")
        return 1 if (added or removed or version_changed) else 0

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        yaml.safe_dump(new_idx, allow_unicode=True, sort_keys=False, width=120),
        encoding="utf-8",
    )
    s = new_idx["stats"]
    print(f"✅ {args.out} 写入完成")
    print(
        f"   总数: {s['total']}  现行: {s['current']}  无版本: {s.get('current_no_version',0)}  废止: {s['superseded']}  待核实: {s.get('needs_verification',0)}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
