#!/usr/bin/env python3
"""prepare_output.py — 预创建输出目录结构。

在被文档化项目根目录下创建 project-docs/ 及相关目录和文件，
为后续文档生成做好准备。

用法:
    python prepare_output.py --root <项目根>

退出码:
    0  正常
    1  参数错误
    2  IO 错误
"""
import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

DOCS_DIR = "project-docs"


def configure_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass


def prepare_output(root: str) -> int:
    """预创建输出目录结构。"""
    root = os.path.abspath(root)
    if not os.path.isdir(root):
        print(f"[错误] --root 不是目录: {root}", file=sys.stderr)
        return 1

    docs_dir = os.path.join(root, DOCS_DIR)

    # 创建目录
    os.makedirs(docs_dir, exist_ok=True)
    print(f"创建目录: {docs_dir}")

    # 创建 README.md
    readme_path = os.path.join(docs_dir, "README.md")
    if not os.path.exists(readme_path):
        with open(readme_path, "w", encoding="utf-8") as f:
            f.write("# 项目开发文档\n\n")
            f.write(f"> 创建于 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            f.write("## 文档结构\n\n")
            f.write("- [frontend.md](frontend.md) — 前端开发文档\n")
            f.write("- [backend.md](backend.md) — 后端开发文档\n")
            f.write("- [shared.md](shared.md) — 公共/工具/配置文档\n\n")
            f.write("## 更新说明\n\n")
            f.write("运行以下命令生成/更新文档：\n\n")
            f.write("```bash\n")
            f.write("python <SKILL_ROOT>/skills/project-dev-doc-generator/scripts/generate_docs.py --root <项目根>\n")
            f.write("```\n")
        print(f"创建文件: {readme_path}")
    else:
        print(f"文件已存在: {readme_path}")

    # 创建 .doc_state.json（如果不存在）
    state_path = os.path.join(docs_dir, ".doc_state.json")
    if not os.path.exists(state_path):
        state = {
            "version": 1,
            "tool": "project-dev-doc-generator/prepare_output.py",
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "files": {},
        }
        with open(state_path, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
        print(f"创建文件: {state_path}")
    else:
        print(f"文件已存在: {state_path}")

    # 创建空的文档文件（如果不存在）
    for doc_name in ["frontend.md", "backend.md", "shared.md"]:
        doc_path = os.path.join(docs_dir, doc_name)
        if not os.path.exists(doc_path):
            with open(doc_path, "w", encoding="utf-8") as f:
                title = doc_name.replace(".md", "").capitalize()
                f.write(f"# {title} 开发文档\n\n")
                f.write(f"> 创建于 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
                f.write("待生成...\n")
            print(f"创建文件: {doc_path}")
        else:
            print(f"文件已存在: {doc_path}")

    print(f"\n输出目录已准备就绪: {docs_dir}")
    return 0


def main(argv=None):
    configure_utf8_stdio()
    parser = argparse.ArgumentParser(description="预创建输出目录结构")
    parser.add_argument("--root", required=True, help="被文档化项目的根目录")
    args = parser.parse_args(argv)

    return prepare_output(args.root)


if __name__ == "__main__":
    sys.exit(main())
