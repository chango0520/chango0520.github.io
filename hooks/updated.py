"""给每篇笔记底部追加「最近更新」时间。

取值顺序：
1. 文件 front matter 里的 updated: YYYY-MM-DD（手动覆盖）
2. 该文件最后一次 git 提交的日期

不依赖第三方插件，只用 git 命令；迁移到别的构建器时删掉本文件即可。
"""

from __future__ import annotations

import subprocess
from pathlib import Path

SKIP = {"404.md", "index.md"}


def _git_date(path: Path) -> str:
    try:
        result = subprocess.run(
            ["git", "log", "-1", "--format=%cs", "--", str(path)],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return result.stdout.strip()


def _front_matter_date(markdown: str) -> str:
    if not markdown.startswith("---"):
        return ""
    end = markdown.find("\n---", 3)
    if end == -1:
        return ""
    for line in markdown[3:end].splitlines():
        key, _, value = line.partition(":")
        if key.strip() == "updated":
            return value.strip().strip("'\"")
    return ""


def on_page_markdown(markdown, page, config, files, **kwargs) -> str:
    if page.file.src_path in SKIP or page.is_homepage:
        return markdown

    stamp = str((page.meta or {}).get("updated") or _front_matter_date(markdown)).strip()
    if not stamp:
        stamp = _git_date(Path(page.file.abs_src_path))
    if not stamp:
        return markdown

    block = (
        "\n\n<p class=\"note-updated\">"
        "<span class=\"note-updated__dot\"></span>"
        f"最近更新 · {stamp}"
        "</p>\n"
    )
    return markdown.rstrip() + block
