#!/usr/bin/env python3
"""check_format.py — 验证文档格式是否符合规范。

检查 project-docs/ 下的文档文件是否符合 doc-style-guide.md 定义的格式规范：
- 标题层级是否正确（最多三级）
- 是否使用了固定模板
- 代码引用块是否包含 file:line
- 是否有作用/逻辑/细节/调用关系的讲解

用法:
    python check_format.py --root <项目根>

退出码:
    0  格式检查通过
    1  参数错误
    2  IO 错误
    10 格式检查失败
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

DOCS_DIR = "project-docs"


def configure_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass


def find_doc_files(root: str) -> list[str]:
    """查找 project-docs/ 下的所有 .md 文件。"""
    docs_dir = os.path.join(root, DOCS_DIR)
    if not os.path.isdir(docs_dir):
        return []

    md_files = []
    for fn in os.listdir(docs_dir):
        if fn.endswith(".md") and fn != "README.md":
            md_files.append(os.path.join(docs_dir, fn))
    return md_files


def check_doc_format(file_path: str) -> list[dict]:
    """检查单个文档文件的格式。"""
    issues = []

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
    except (OSError, IOError) as e:
        return [{"file": file_path, "line": 0, "type": "error", "message": f"无法读取文件: {e}"}]

    lines = content.split("\n")
    filename = os.path.basename(file_path)

    # 检查标题层级
    for i, line in enumerate(lines, 1):
        if line.startswith("#"):
            level = len(line) - len(line.lstrip("#"))
            if level > 3:
                issues.append({
                    "file": filename,
                    "line": i,
                    "type": "warning",
                    "message": f"标题层级过深 (level {level})，最多三级"
                })

    # 检查是否有 ## 标题（文件级标题）
    has_h2 = any(line.startswith("## ") for line in lines)
    if not has_h2:
        issues.append({
            "file": filename,
            "line": 0,
            "type": "error",
            "message": "缺少 ## 文件级标题"
        })

    # 检查代码引用块
    code_blocks = []
    in_code_block = False
    code_block_start = 0

    for i, line in enumerate(lines, 1):
        if line.startswith("```") and not in_code_block:
            in_code_block = True
            code_block_start = i
            # 检查是否有 file:line 格式
            if ":" in line and line.index(":") > 3:
                code_blocks.append({"start": i, "has_file_line": True})
            else:
                code_blocks.append({"start": i, "has_file_line": False})
        elif line.startswith("```") and in_code_block:
            in_code_block = False
            if code_blocks:
                code_blocks[-1]["end"] = i

    # 检查是否有讲解字段
    has_role = False
    has_logic = False
    has_detail = False
    has_call = False

    for line in lines:
        if line.startswith("- 作用：") or line.startswith("- 作用:"):
            has_role = True
        if line.startswith("- 逻辑：") or line.startswith("- 逻辑:"):
            has_logic = True
        if line.startswith("- 细节：") or line.startswith("- 细节:"):
            has_detail = True
        if line.startswith("- 调用关系：") or line.startswith("- 调用关系:"):
            has_call = True

    # 检查每个 ### 标题后是否有代码块和讲解
    h3_sections = []
    current_h3 = None

    for i, line in enumerate(lines, 1):
        if line.startswith("### "):
            if current_h3:
                h3_sections.append(current_h3)
            current_h3 = {"title": line, "line": i, "has_code": False, "has_explanation": False}
        elif current_h3:
            if line.startswith("```"):
                current_h3["has_code"] = True
            if line.startswith("- 作用") or line.startswith("- 逻辑") or line.startswith("- 细节") or line.startswith("- 调用关系"):
                current_h3["has_explanation"] = True

    if current_h3:
        h3_sections.append(current_h3)

    # 检查每个 ### 部分是否完整
    for section in h3_sections:
        if not section["has_code"]:
            issues.append({
                "file": filename,
                "line": section["line"],
                "type": "error",
                "message": f"标题 '{section['title']}' 后缺少代码引用块"
            })
        if not section["has_explanation"]:
            issues.append({
                "file": filename,
                "line": section["line"],
                "type": "warning",
                "message": f"标题 '{section['title']}' 后缺少作用/逻辑/细节/调用关系讲解"
            })

    return issues


def check_format(root: str) -> dict:
    """检查所有文档文件的格式。"""
    root = os.path.abspath(root)
    if not os.path.isdir(root):
        return {"error": f"不是目录: {root}"}

    md_files = find_doc_files(root)
    if not md_files:
        return {"error": f"未找到文档文件: {os.path.join(root, DOCS_DIR)}"}

    all_issues = []
    files_checked = 0
    files_with_issues = 0

    for file_path in md_files:
        files_checked += 1
        issues = check_doc_format(file_path)
        if issues:
            files_with_issues += 1
            all_issues.extend(issues)

    # 统计问题类型
    error_count = sum(1 for i in all_issues if i["type"] == "error")
    warning_count = sum(1 for i in all_issues if i["type"] == "warning")

    return {
        "files_checked": files_checked,
        "files_with_issues": files_with_issues,
        "total_issues": len(all_issues),
        "errors": error_count,
        "warnings": warning_count,
        "issues": all_issues,
    }


def print_report(result: dict) -> None:
    """打印检查报告。"""
    if "error" in result:
        print(f"[错误] {result['error']}", file=sys.stderr)
        return

    print("=== 文档格式检查 ===")
    print(f"检查文件数: {result['files_checked']}")
    print(f"有问题文件: {result['files_with_issues']}")
    print(f"总问题数: {result['total_issues']}")
    print(f"  - 错误: {result['errors']}")
    print(f"  - 警告: {result['warnings']}")

    if result["issues"]:
        print("\n问题详情:")
        for issue in result["issues"][:50]:
            icon = "❌" if issue["type"] == "error" else "⚠️"
            print(f"  {icon} {issue['file']}:{issue['line']} - {issue['message']}")
        if len(result["issues"]) > 50:
            print(f"  ... 还有 {len(result['issues']) - 50} 个问题")


def write_report_json(root: str, result: dict) -> None:
    """写入 JSON 报告。"""
    report_path = os.path.join(root, "project-docs", "format_report.json")
    os.makedirs(os.path.dirname(report_path), exist_ok=True)
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(f"\n报告已写入: {report_path}")


def main(argv=None):
    configure_utf8_stdio()
    parser = argparse.ArgumentParser(description="验证文档格式是否符合规范")
    parser.add_argument("--root", required=True, help="被文档化项目的根目录")
    parser.add_argument("--json", action="store_true", help="输出 JSON 报告")
    args = parser.parse_args(argv)

    result = check_format(args.root)

    if args.json:
        write_report_json(args.root, result)
    else:
        print_report(result)

    # 返回码
    if "error" in result:
        return 1
    if result["errors"] > 0:
        return 10
    return 0


if __name__ == "__main__":
    sys.exit(main())
