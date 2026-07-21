#!/usr/bin/env python3
"""check_completeness.py — 检查文档覆盖完整性。

扫描项目源码文件，对比 .doc_state.json 记录，输出：
- 已文档文件数
- 未文档文件列表
- 内容已变更但未更新的文件列表
- 文档覆盖率

用法:
    python check_completeness.py --root <项目根>

退出码:
    0  所有文件已文档且无变更
    1  参数错误
    2  IO 错误
    10 存在未文档文件或内容变更文件
"""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

# 排除的目录（依赖/构建/版本控制等，不计入文档范围）
EXCLUDE_DIRS = {
    "node_modules", ".git", "dist", "build", "venv", ".venv", "env",
    "__pycache__", ".idea", ".vscode", "target", "out", "bin", "obj",
    ".next", ".nuxt", ".cache", "coverage", ".pytest_cache", ".mypy_cache",
    ".tox", "site-packages", "vendor", "project-docs",
}

# 纳入文档的源码/配置扩展名
INCLUDE_EXTS = {
    ".py", ".js", ".ts", ".tsx", ".jsx", ".vue", ".svelte", ".go", ".java",
    ".rb", ".php", ".cs", ".c", ".cc", ".cpp", ".h", ".hpp", ".rs", ".kt",
    ".swift", ".scala", ".sh", ".bash", ".zsh", ".ps1", ".sql", ".r", ".m",
    ".lua", ".groovy", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".conf",
    ".json", ".html", ".css", ".scss", ".less", ".gradle", ".mk",
}

# 单文件（无扩展名）也纳入
INCLUDE_BASENAMES = {
    "dockerfile", "makefile", "gemfile", "rakefile", "procfile",
    ".gitignore", ".env", ".npmrc", ".dockerignore",
}

STATE_FILE = os.path.join("project-docs", ".doc_state.json")


def configure_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass


def iter_source_files(root: str):
    """递归收集项目根下的源码文件，跳过排除目录与二进制。"""
    root = os.path.abspath(root)
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in EXCLUDE_DIRS]
        for fn in filenames:
            ext = os.path.splitext(fn)[1].lower()
            base = fn.lower()
            if ext in INCLUDE_EXTS or base in INCLUDE_BASENAMES:
                full = os.path.join(dirpath, fn)
                yield full


def file_sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_state(root: str) -> dict:
    """加载 .doc_state.json。"""
    path = os.path.join(root, STATE_FILE)
    if not os.path.isfile(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, IOError, ValueError):
        return {}


def check_completeness(root: str) -> dict:
    """检查文档覆盖完整性。"""
    root = os.path.abspath(root)
    if not os.path.isdir(root):
        return {"error": f"不是目录: {root}"}

    # 加载状态
    state = load_state(root)
    documented_files = state.get("files", {})

    # 扫描文件
    all_files = []
    for full_path in iter_source_files(root):
        rel_path = os.path.relpath(full_path, root).replace(os.sep, "/")
        # 跳过状态文件
        if rel_path == STATE_FILE.replace(os.sep, "/"):
            continue
        all_files.append(rel_path)

    # 分类
    undocumented = []
    changed = []
    up_to_date = []

    for rel_path in all_files:
        full_path = os.path.join(root, rel_path)
        current_sha = file_sha256(full_path)

        if rel_path not in documented_files:
            undocumented.append(rel_path)
        else:
            recorded_sha = documented_files[rel_path].get("sha256", "")
            if recorded_sha != current_sha:
                changed.append(rel_path)
            else:
                up_to_date.append(rel_path)

    # 已记录但文件不存在的情况
    orphaned = [rel for rel in documented_files if rel not in all_files]

    total = len(all_files)
    documented = len(up_to_date) + len(changed)  # changed 已文档但需更新
    coverage = (documented / total * 100) if total > 0 else 0

    return {
        "total_files": total,
        "documented": documented,
        "undocumented": len(undocumented),
        "changed": len(changed),
        "up_to_date": len(up_to_date),
        "orphaned": len(orphaned),
        "coverage": round(coverage, 2),
        "undocumented_files": sorted(undocumented),
        "changed_files": sorted(changed),
        "orphaned_files": sorted(orphaned),
    }


def print_report(result: dict) -> None:
    """打印检查报告。"""
    if "error" in result:
        print(f"[错误] {result['error']}", file=sys.stderr)
        return

    print("=== 文档覆盖完整性检查 ===")
    print(f"总文件数: {result['total_files']}")
    print(f"已文档: {result['documented']}")
    print(f"未文档: {result['undocumented']}")
    print(f"内容变更: {result['changed']}")
    print(f"已过期(文件已删): {result['orphaned']}")
    print(f"覆盖率: {result['coverage']}%")

    if result["undocumented_files"]:
        print(f"\n未文档文件 ({len(result['undocumented_files'])}):")
        for f in result["undocumented_files"][:20]:
            print(f"  + {f}")
        if len(result["undocumented_files"]) > 20:
            print(f"  ... 还有 {len(result['undocumented_files']) - 20} 个")

    if result["changed_files"]:
        print(f"\n内容变更文件 ({len(result['changed_files'])}):")
        for f in result["changed_files"][:20]:
            print(f"  ~ {f}")
        if len(result["changed_files"]) > 20:
            print(f"  ... 还有 {len(result['changed_files']) - 20} 个")

    if result["orphaned_files"]:
        print(f"\n已删除文件 ({len(result['orphaned_files'])}):")
        for f in result["orphaned_files"][:20]:
            print(f"  - {f}")
        if len(result["orphaned_files"]) > 20:
            print(f"  ... 还有 {len(result['orphaned_files']) - 20} 个")


def write_report_json(root: str, result: dict) -> None:
    """写入 JSON 报告。"""
    report_path = os.path.join(root, "project-docs", "completeness_report.json")
    os.makedirs(os.path.dirname(report_path), exist_ok=True)
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(f"\n报告已写入: {report_path}")


def main(argv=None):
    configure_utf8_stdio()
    parser = argparse.ArgumentParser(description="检查文档覆盖完整性")
    parser.add_argument("--root", required=True, help="被文档化项目的根目录")
    parser.add_argument("--json", action="store_true", help="输出 JSON 报告")
    args = parser.parse_args(argv)

    result = check_completeness(args.root)

    if args.json:
        write_report_json(args.root, result)
    else:
        print_report(result)

    # 返回码
    if "error" in result:
        return 1
    if result["undocumented"] > 0 or result["changed"] > 0:
        return 10
    return 0


if __name__ == "__main__":
    sys.exit(main())
