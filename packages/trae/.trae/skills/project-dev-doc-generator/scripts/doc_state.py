#!/usr/bin/env python3
"""doc_state.py — 项目开发文档的扫描/哈希/差异工具，支撑增量补充。

纯标准库实现，无第三方依赖。

用法:
    python doc_state.py --mode diff   --root <项目根>
    python doc_state.py --mode update --root <项目根>

--root 指向被文档化项目的根目录（含源码的那一层）。脚本在其中读取/写入
<root>/project-docs/.doc_state.json。

退出码:
    0  正常
    1  参数错误
    2  IO 错误
"""
import argparse
import hashlib
import json
import os
import sys

# 排除的目录（依赖/构建/版本控制等，不计入文档范围）
EXCLUDE_DIRS = {
    "node_modules", ".git", "dist", "build", "venv", ".venv", "env",
    "__pycache__", ".idea", ".vscode", "target", "out", "bin", "obj",
    ".next", ".nuxt", ".cache", "coverage", ".pytest_cache", ".mypy_cache",
    ".tox", "site-packages", "vendor",
}

# 纳入文档的源码/配置扩展名
INCLUDE_EXTS = {
    # 通用
    ".py", ".js", ".ts", ".tsx", ".jsx", ".vue", ".svelte", ".go", ".java",
    ".rb", ".php", ".cs", ".c", ".cc", ".cpp", ".h", ".hpp", ".rs", ".kt",
    ".swift", ".scala", ".sh", ".bash", ".zsh", ".ps1", ".sql", ".r", ".m",
    ".lua", ".groovy", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".conf",
    ".json", ".md", ".html", ".css", ".scss", ".less", ".gradle", ".mk",
    ".dockerfile",
}

# 单文件（无扩展名）也纳入
INCLUDE_BASENAMES = {
    "dockerfile", "makefile", "gemfile", "rakefile", "procfile",
    ".gitignore", ".env", ".npmrc", ".dockerignore",
}

STATE_FILE = os.path.join("project-docs", ".doc_state.json")


def iter_source_files(root):
    """递归收集项目根下的源码文件，跳过排除目录与二进制。"""
    root = os.path.abspath(root)
    for dirpath, dirnames, filenames in os.walk(root):
        # 原地修改 dirnames 以剪枝
        dirnames[:] = [d for d in dirnames if d not in EXCLUDE_DIRS]
        for fn in filenames:
            ext = os.path.splitext(fn)[1].lower()
            base = fn.lower()
            if ext in INCLUDE_EXTS or base in INCLUDE_BASENAMES:
                full = os.path.join(dirpath, fn)
                yield full


def file_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def collect(root):
    """返回 {相对路径: sha256}。"""
    root = os.path.abspath(root)
    result = {}
    for full in iter_source_files(root):
        rel = os.path.relpath(full, root).replace(os.sep, "/")
        # 不把状态文件自身计入
        if rel == STATE_FILE.replace(os.sep, "/"):
            continue
        try:
            result[rel] = file_sha256(full)
        except (OSError, IOError):
            # 读不了的文件跳过，不影响整体
            continue
    return result


def load_state(root):
    path = os.path.join(root, STATE_FILE)
    if not os.path.isfile(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, IOError, ValueError):
        return {}


def classify(rel):
    """根据路径粗略归类 frontend / backend / shared（仅用于状态记录）。"""
    low = rel.lower()
    frontend_hits = (
        low.endswith((".tsx", ".jsx", ".vue", ".svelte", ".scss", ".less", ".css"))
        or "/components/" in low or "/views/" in low or "/pages/" in low
        or "/router/" in low or low.endswith(("index.html", "main.tsx", "main.js", "app.vue"))
    )
    backend_hits = (
        "/controllers/" in low or "/services/" in low or "/models/" in low
        or "/routes/" in low or "/api/" in low or "/dao/" in low
        or low.endswith(("server.py", "server.js", "app.py", "app.go"))
    )
    if frontend_hits and not backend_hits:
        return "frontend"
    if backend_hits and not frontend_hits:
        return "backend"
    return "shared"


def mode_diff(root):
    current = collect(root)
    state = load_state(root).get("files", {})
    added, changed, unchanged = [], [], 0
    for rel, sha in current.items():
        old = state.get(rel, {}).get("sha256")
        if old is None:
            added.append(rel)
        elif old != sha:
            changed.append(rel)
        else:
            unchanged += 1
    removed = [rel for rel in state if rel not in current]
    print("=== doc_state diff ===")
    print(f"新增文件 ({len(added)}):")
    for r in added:
        print(f"  + {r}")
    print(f"内容变更文件 ({len(changed)}):")
    for r in changed:
        print(f"  ~ {r}")
    if removed:
        print(f"已删除文件 ({len(removed)}):")
        for r in removed:
            print(f"  - {r}")
    print(f"未变文件: {unchanged}")
    print(f"待补充文件合计: {len(added) + len(changed)}")
    return 0


def mode_update(root):
    current = collect(root)
    files = {}
    for rel, sha in current.items():
        files[rel] = {
            "sha256": sha,
            "category": classify(rel),
        }
    state = {
        "version": 1,
        "tool": "project-dev-doc-generator/doc_state.py",
        "files": files,
    }
    out_path = os.path.join(root, STATE_FILE)
    out_dir = os.path.dirname(out_path)
    try:
        os.makedirs(out_dir, exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
    except (OSError, IOError) as e:
        sys.stderr.write(f"[IO ERROR] 无法写入 {out_path}: {e}\n")
        return 2
    print(f"已更新 {out_path}（记录 {len(files)} 个文件）")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="项目开发文档 扫描/哈希/差异工具")
    parser.add_argument("--mode", required=True, choices=["diff", "update"],
                        help="diff=列出新增/变更；update=刷新哈希记录")
    parser.add_argument("--root", required=True,
                        help="被文档化项目的根目录")
    args = parser.parse_args(argv)

    root = args.root
    if not os.path.isdir(root):
        sys.stderr.write(f"[参数错误] --root 不是目录: {root}\n")
        return 1

    if args.mode == "diff":
        return mode_diff(root)
    if args.mode == "update":
        return mode_update(root)
    return 1


if __name__ == "__main__":
    sys.exit(main())
