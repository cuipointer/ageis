#!/usr/bin/env python3
"""案例库轻量向量检索（TF-IDF + 字符二元组，无外部依赖）。

设计取舍：
    - Sprint 2 案例 <100 条，不引入 sqlite-vec / chroma / sentence-transformers
    - 用 Python 标准库实现 TF-IDF（字符 bigram）+ 余弦相似度
    - 后续案例量上来再切到真正的 embedding 模型

用法:
    # 重建索引（读 knowledge/cases/*.yaml）
    python3 tools/case_vector_index.py build

    # 语义检索
    python3 tools/case_vector_index.py search "后摄 WiFi 2.4G 恶化" --top-k 3

    # 混合（关键字粗筛 + 向量精排）
    python3 tools/case_vector_index.py search "GPS 屏蔽" --band GL1 --top-k 3
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter
from pathlib import Path

try:
    import yaml  # type: ignore
except ImportError:
    print("需安装 PyYAML: pip install pyyaml", file=sys.stderr)
    sys.exit(2)

ROOT = Path(__file__).parent.parent
CASES_DIR = ROOT / "knowledge" / "cases"
INDEX_FILE = ROOT / "knowledge" / ".index" / "cases-tfidf.json"


def _tokenize(text: str) -> list[str]:
    """字符 bigram 分词（对中文友好）+ 保留英文单词。"""
    text = (text or "").lower()
    tokens = []
    # 英文单词
    import re

    for w in re.findall(r"[a-z0-9]+", text):
        if len(w) >= 2:
            tokens.append(w)
    # 中文字符 bigram
    # 去掉非中英文字符后做 bigram
    clean = re.sub(r"[^一-龥]", "", text)
    for i in range(len(clean) - 1):
        tokens.append(clean[i : i + 2])
    return tokens


def _doc_text(doc: dict) -> str:
    parts = [
        doc.get("summary", ""),
        doc.get("diagnosis", {}).get("source", ""),
        doc.get("diagnosis", {}).get("rationale", ""),
        doc.get("rectification", {}).get("description", ""),
        " ".join(doc.get("tags", []) or []),
        doc.get("platform", ""),
    ]
    fp = doc.get("feature_pack", {})
    v = fp.get("victim", {})
    parts.append(v.get("band", ""))
    parts.append(v.get("scenario", ""))
    return " ".join(str(p) for p in parts if p)


def cmd_build(args: argparse.Namespace) -> int:
    docs = {}
    for p in CASES_DIR.glob("CASE-*.yaml"):
        try:
            doc = yaml.safe_load(p.read_text(encoding="utf-8"))
        except yaml.YAMLError:
            continue
        if not doc or "case_id" not in doc:
            continue
        docs[doc["case_id"]] = {
            "path": str(p.relative_to(ROOT)),
            "text": _doc_text(doc),
            "summary": doc.get("summary", ""),
            "victim": doc.get("feature_pack", {}).get("victim", {}),
        }

    # 计算 DF 和 IDF
    N = len(docs)
    df: Counter = Counter()
    tokenized = {}
    for cid, d in docs.items():
        toks = _tokenize(d["text"])
        tokenized[cid] = toks
        seen = set(toks)
        for t in seen:
            df[t] += 1
    idf = {t: math.log((N + 1) / (c + 1)) + 1 for t, c in df.items()}

    # TF-IDF 向量（稀疏字典）
    vectors = {}
    for cid, toks in tokenized.items():
        tf = Counter(toks)
        vec = {t: (tf[t] / len(toks)) * idf[t] for t in tf}
        # L2 正则化
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        vec = {t: v / norm for t, v in vec.items()}
        vectors[cid] = vec

    INDEX_FILE.parent.mkdir(parents=True, exist_ok=True)
    INDEX_FILE.write_text(
        json.dumps(
            {
                "version": 1,
                "N": N,
                "idf": idf,
                "vectors": vectors,
                "meta": {
                    cid: {"path": d["path"], "summary": d["summary"], "victim": d["victim"]}
                    for cid, d in docs.items()
                },
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    print(f"✅ 索引已重建 {INDEX_FILE.relative_to(ROOT)}")
    print(f"   案例数: {N}  词项数: {len(idf)}")
    return 0


def _query_vec(query: str, idf: dict) -> dict:
    toks = _tokenize(query)
    if not toks:
        return {}
    tf = Counter(toks)
    vec = {t: (tf[t] / len(toks)) * idf.get(t, 0) for t in tf if t in idf}
    norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
    return {t: v / norm for t, v in vec.items()}


def _cosine(a: dict, b: dict) -> float:
    # 稀疏点积（已 L2 归一化）
    if len(a) > len(b):
        a, b = b, a
    return sum(v * b.get(k, 0) for k, v in a.items())


def cmd_search(args: argparse.Namespace) -> int:
    if not INDEX_FILE.exists():
        print(f"❌ 索引不存在，先运行 build：{INDEX_FILE.relative_to(ROOT)}", file=sys.stderr)
        return 1
    idx = json.loads(INDEX_FILE.read_text(encoding="utf-8"))
    qvec = _query_vec(args.query, idx["idf"])
    if not qvec:
        print("查询文本无有效 token", file=sys.stderr)
        return 1

    scored = []
    for cid, dvec in idx["vectors"].items():
        meta = idx["meta"][cid]
        # 粗筛
        if args.band:
            if meta["victim"].get("band") != args.band:
                continue
        if args.scenario:
            if meta["victim"].get("scenario") != args.scenario:
                continue
        sim = _cosine(qvec, dvec)
        scored.append((sim, cid, meta))

    scored.sort(key=lambda x: -x[0])
    print(f"查询: {args.query}")
    if args.band or args.scenario:
        print(f"过滤: band={args.band} scenario={args.scenario}")
    print(f"结果 (top-{args.top_k})：")
    for sim, cid, meta in scored[: args.top_k]:
        v = meta["victim"]
        print(
            f"  [{sim:.3f}] {cid} · {v.get('band','?')}/{v.get('scenario','?')} ·"
            f" {v.get('degradation_db','?')} dB"
        )
        print(f"           {meta['summary'][:70]}")
        print(f"           {meta['path']}")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    p_b = sub.add_parser("build", help="重建索引")
    p_b.set_defaults(func=cmd_build)

    p_s = sub.add_parser("search", help="检索")
    p_s.add_argument("query")
    p_s.add_argument("--band")
    p_s.add_argument("--scenario")
    p_s.add_argument("--top-k", type=int, default=5)
    p_s.set_defaults(func=cmd_search)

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
