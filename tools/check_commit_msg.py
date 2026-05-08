#!/usr/bin/env python3
"""commit message 前缀规范校验（CLAUDE.md §七）。

规则：首行必须匹配 `<type>(<scope>): <subject>`
  type  : feat|fix|docs|chore|refactor|test|perf|style|ci
  scope : sprintN | 模块名（case-keeper / issue-tracker / linter / ...）
  subject: 非空

由 pre-commit 的 commit-msg 阶段调用。参数是临时 commit message 文件路径。
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

PATTERN = re.compile(
    r"^(feat|fix|docs|chore|refactor|test|perf|style|ci)" r"\(([a-z0-9][\w\-./]*)\):\s+.+"
)

ALLOWED_MERGE_PREFIX = ("Merge ", "Revert ", "Bump ")


def main() -> int:
    if len(sys.argv) < 2:
        print("check_commit_msg.py: 缺少 commit-msg 文件参数", file=sys.stderr)
        return 2

    msg_path = Path(sys.argv[1])
    first_line = msg_path.read_text(encoding="utf-8").splitlines()[0].strip()

    if not first_line:
        print("✗ commit message 为空", file=sys.stderr)
        return 1

    if first_line.startswith(ALLOWED_MERGE_PREFIX):
        return 0

    if PATTERN.match(first_line):
        return 0

    print(
        f"✗ commit message 不符合规范：\n  '{first_line}'\n\n"
        "  要求：<type>(<scope>): <subject>\n"
        "  type : feat|fix|docs|chore|refactor|test|perf|style|ci\n"
        "  scope: sprintN 或 模块名（如 case-keeper / linter）\n"
        "  示例 : feat(sprint5): 引入 pre-commit lint 基建",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
