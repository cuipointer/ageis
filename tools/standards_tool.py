#!/usr/bin/env python3
"""standards-advisor 的命令行查询入口。

子命令:
    lookup   检索标准 / 按 cert+test 查 / 按制式查
    diff     对比不同认证体系下的差异
    version  校验用户版本号是否现行
    audit    列出所有"废止"或"需核实"标准的引用

用法示例:
    python3 tools/standards_tool.py lookup --standard EN301489-1
    python3 tools/standards_tool.py lookup --cert CE --test RSE
    python3 tools/standards_tool.py lookup --test RS
    python3 tools/standards_tool.py lookup --applies-to LTE
    python3 tools/standards_tool.py diff --test RS
    python3 tools/standards_tool.py version --standard EN301489-17 --used v3.1.0
    python3 tools/standards_tool.py audit
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

try:
    import yaml  # type: ignore
except ImportError:
    print("需安装 PyYAML: pip install pyyaml", file=sys.stderr)
    sys.exit(2)

ROOT = Path(__file__).parent.parent
STD_DIR = ROOT / "knowledge" / "standards"


def _load(name: str) -> dict:
    path = STD_DIR / f"{name}.yaml"
    if not path.exists():
        print(f"❌ 缺少文件: {path}", file=sys.stderr)
        sys.exit(1)
    return yaml.safe_load(path.read_text()) or {}


def _std_md_path(cert: str, standard_id: str) -> Path | None:
    cert_dir = STD_DIR / cert.lower()
    if not cert_dir.exists():
        return None
    # 简单模糊匹配文件名
    slug = re.sub(r"[^a-z0-9]+", "-", standard_id.lower()).strip("-")
    for p in cert_dir.rglob("*.md"):
        if slug in p.stem or standard_id.replace("/", "-").lower() in p.stem:
            return p.relative_to(ROOT)
    return None


# ────────────────────── lookup ──────────────────────


def cmd_lookup(args: argparse.Namespace) -> int:
    idx = _load("index")
    mat = _load("matrix")
    standards = idx.get("standards", {})

    if args.standard:
        # 按标准号精确或模糊查
        hits = {k: v for k, v in standards.items() if args.standard.lower() in k.lower()}
        if not hits:
            print(f"未找到 {args.standard}", file=sys.stderr)
            return 1
        for sid, meta in hits.items():
            _print_standard(sid, meta)
        return 0

    if args.cert and args.test:
        # 按 (认证, 测试项) 查
        test_node = mat.get(args.test, {})
        cert_node = test_node.get(args.cert, {})
        print(f"== {args.cert} × {args.test} ==")
        for kind, val in cert_node.items():
            if isinstance(val, list):
                print(f"  [{kind}]")
                for item in val:
                    if isinstance(item, dict):
                        sid = item.get("standard")
                        applies = item.get("applies_to", [])
                        note = item.get("note", "")
                        meta = standards.get(sid, {})
                        status = meta.get("status", "?")
                        print(
                            f"    - {sid} (status={status}, applies={applies})"
                            + (f"  ⚠ {note}" if note else "")
                        )
                    else:
                        meta = standards.get(item, {})
                        print(f"    - {item} (status={meta.get('status','?')})")
        return 0

    if args.test:
        # 所有认证下该测试项
        test_node = mat.get(args.test, {})
        print(f"== {args.test} ==")
        print(f"  description: {test_node.get('description','')}")
        print(f"  freq_range_mhz: {test_node.get('freq_range_mhz','')}")
        print(f"  unit: {test_node.get('unit','')}")
        for cert in ["CE", "FCC", "CCC"]:
            if cert in test_node:
                print(f"  {cert}:")
                for kind, val in test_node[cert].items():
                    print(f"    {kind}: {val}")
        return 0

    if args.applies_to:
        # 按制式查
        keyword = args.applies_to
        hits = {k: v for k, v in standards.items() if keyword in v.get("applies_to", [])}
        if not hits:
            print(f"未找到覆盖 {keyword} 的标准", file=sys.stderr)
            return 1
        print(f"覆盖 {keyword} 的标准（{len(hits)} 条）：")
        for sid, meta in hits.items():
            print(
                f"  - {sid} @ {meta.get('version','?')} [{meta.get('cert','?')}] ({meta.get('status','?')})"
            )
        return 0

    print("至少指定 --standard / --cert+--test / --test / --applies-to 之一", file=sys.stderr)
    return 2


def _print_standard(sid: str, meta: dict) -> None:
    print(f"== {sid} ==")
    print(f"  认证: {meta.get('cert','')}")
    print(f"  版本: {meta.get('version','(未知)')}")
    print(f"  状态: {meta.get('status','')}")
    print(f"  分类: {meta.get('category','')}")
    print(f"  适用: {', '.join(meta.get('applies_to', []))}")
    if meta.get("url"):
        print(f"  URL:  {meta['url']}")
    cert_key = (
        meta.get("cert") if isinstance(meta.get("cert"), str) else (meta.get("cert") or [""])[0]
    )
    md = _std_md_path(cert_key, sid) if cert_key else None
    if md:
        print(f"  摘要: {md}")


# ────────────────────── diff ──────────────────────


def cmd_diff(args: argparse.Namespace) -> int:
    disc = _load("discrepancies")
    items = disc.get("discrepancies", [])

    filtered = items
    if args.test:
        filtered = [
            i for i in filtered if args.test == i.get("test") or args.test in (i.get("test") or [])
        ]
    if args.dimension:
        filtered = [i for i in filtered if i.get("dimension") == args.dimension]
    if args.standard:
        filtered = [i for i in filtered if args.standard in json.dumps(i, ensure_ascii=False)]

    print(f"差异条目: {len(filtered)}")
    for d in filtered:
        print(f"\n--- {d.get('id','?')} --- [{d.get('test','?')}] {d.get('dimension','?')}")
        if d.get("china"):
            print("  中国 CCC:")
            for k, v in d["china"].items():
                print(f"    {k}: {v}")
        if d.get("eu"):
            print("  欧盟 CE:")
            for k, v in d["eu"].items():
                print(f"    {k}: {v}")
        if d.get("fcc"):
            print("  美国 FCC:")
            for k, v in d["fcc"].items():
                print(f"    {k}: {v}")
        if d.get("impact"):
            print(f"  影响: {d['impact']}")
        if d.get("source_doc_section"):
            print(f"  原文: docx §{d['source_doc_section']}")
    return 0


# ────────────────────── version ──────────────────────


def cmd_version(args: argparse.Namespace) -> int:
    idx = _load("index")
    standards = idx.get("standards", {})
    meta = standards.get(args.standard)
    if not meta:
        # 模糊匹配
        candidates = [k for k in standards if args.standard.lower() in k.lower()]
        if len(candidates) == 1:
            meta = standards[candidates[0]]
            args.standard = candidates[0]
        else:
            print(f"未找到 {args.standard}；候选: {candidates}", file=sys.stderr)
            return 1

    current_ver = meta.get("version") or "(未知)"
    status = meta.get("status", "?")

    print(f"标准: {args.standard}")
    print(f"  现行版本: {current_ver}")
    print(f"  状态: {status}")

    if args.used:
        print(f"  用户版本: {args.used}")
        if status == "superseded":
            print("  ⚠️  该标准已废止，不建议引用")
            return 1
        if args.used.strip() == current_ver.strip():
            print("  ✅ 版本一致")
            return 0
        else:
            print(f"  ⚠️  版本不一致，建议升级到 {current_ver}")
            return 1
    return 0


# ────────────────────── audit ──────────────────────


def cmd_audit(args: argparse.Namespace) -> int:
    idx = _load("index")
    standards = idx.get("standards", {})
    needs_check = []
    superseded = []
    unknown = []

    for sid, meta in standards.items():
        status = meta.get("status")
        if status == "superseded":
            superseded.append(sid)
        elif status == "unknown":
            unknown.append(sid)
        elif meta.get("needs_verification"):
            needs_check.append(sid)

    print(f"== 废止标准 ({len(superseded)}) ==")
    for sid in superseded:
        print(f"  - {sid}")
    print(f"\n== 版本未知 ({len(unknown)}) ==")
    for sid in unknown:
        print(f"  - {sid}")
    if needs_check:
        print(f"\n== 显式需核实 ({len(needs_check)}) ==")
        for sid in needs_check:
            print(f"  - {sid}")

    # 交叉：matrix 引用的标准是否都在 index 中
    mat = _load("matrix")
    missing = []

    # 加载 extras.yaml 的非标准别名清单
    extras_path = STD_DIR / "extras.yaml"
    non_standard_refs = set()
    if extras_path.exists():
        extras = yaml.safe_load(extras_path.read_text()) or {}
        non_standard_refs = set(extras.get("aliases", {}).get("non_standard_refs") or [])

    # 忽略的 matrix 路径前缀（分类伪名而非标准号）
    SKIP_PATHS = ("mandatory_matrix", "product_classes")

    def _collect(node, path=""):
        if any(path.startswith(p) for p in SKIP_PATHS):
            return
        if isinstance(node, dict):
            for k, v in node.items():
                _collect(v, f"{path}.{k}" if path else k)
        elif isinstance(node, list):
            for item in node:
                if isinstance(item, dict) and "standard" in item:
                    if item["standard"] not in standards:
                        missing.append((item["standard"], path))
                elif isinstance(item, str) and re.match(r"[A-Z]", item):
                    if (
                        item in standards
                        or item in non_standard_refs
                        or item.startswith("(")
                        or "_class" in item
                    ):
                        continue
                    missing.append((item, path))

    _collect(mat)

    # 只保留看起来像标准号的
    missing = [
        m
        for m in missing
        if re.match(r"(EN\d|GB|YD|IEC|CISPR|FCC|ANSI|ISO|3GPP|ITU)", m[0]) and m[0] not in standards
    ]
    if missing:
        print(f"\n⚠️  matrix.yaml 中引用但 index.yaml 缺失 ({len(set(m[0] for m in missing))} 个):")
        seen = set()
        for sid, path in missing:
            if sid in seen:
                continue
            seen.add(sid)
            print(f"  - {sid}  @ {path}")

    return 0 if not (unknown or missing) else 1


# ────────────────────── main ──────────────────────


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    p_l = sub.add_parser("lookup", help="检索标准")
    p_l.add_argument("--standard")
    p_l.add_argument("--cert", choices=["CE", "FCC", "CCC"])
    p_l.add_argument(
        "--test", choices=["RE", "RSE", "CE", "RS", "CS", "ESD", "EFT", "Dips", "Surges"]
    )
    p_l.add_argument("--applies-to")
    p_l.set_defaults(func=cmd_lookup)

    p_d = sub.add_parser("diff", help="对比差异")
    p_d.add_argument("--test")
    p_d.add_argument("--dimension")
    p_d.add_argument("--standard")
    p_d.add_argument("--from", dest="from_cert")
    p_d.add_argument("--to", dest="to_cert")
    p_d.set_defaults(func=cmd_diff)

    p_v = sub.add_parser("version", help="检查版本")
    p_v.add_argument("--standard", required=True)
    p_v.add_argument("--used")
    p_v.set_defaults(func=cmd_version)

    p_a = sub.add_parser("audit", help="审计废止/未知/引用缺失")
    p_a.set_defaults(func=cmd_audit)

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
