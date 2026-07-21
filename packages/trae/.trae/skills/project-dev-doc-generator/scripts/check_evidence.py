#!/usr/bin/env python3
"""check_evidence.py — 验证代码引用块中的行号是否与实际文件匹配。

扫描 project-docs/ 下的文档文件，提取所有代码引用块中的 file:line，
验证：
- 引用的文件是否存在
- 引用的行号范围是否在文件有效范围内
- 引用的代码内容是否与实际文件内容一致（可选）

用法:
    python check_evidence.py --root <项目根> [--strict]

    --strict  启用严格模式，检查引用代码内容是否与实际一致

退出码:
    0  所有引用有效
    1  参数错误
    2  IO 错误
    10 存在无效引用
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


def extract_code_references(file_path: str) -> list[dict]:
    """从文档文件提取代码引用块。"""
    refs = []

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
    except (OSError, IOError):
        return refs

    lines = content.split("\n")
    in_code_block = False
    code_block_start = 0
    code_block_content = []
    current_ref = None

    for i, line in enumerate(lines, 1):
        if line.startswith("```") and not in_code_block:
            in_code_block = True
            code_block_start = i
            code_block_content = []

            # 检查是否有 file:line 格式
            # 格式：```path/to/file:start-end
            match = re.match(r"^```(.+):(\d+)-(\d+)$", line)
            if match:
                current_ref = {
                    "doc_file": file_path,
                    "doc_line": i,
                    "ref_file": match.group(1),
                    "start_line": int(match.group(2)),
                    "end_line": int(match.group(3)),
                }
            else:
                current_ref = None

        elif line.startswith("```") and in_code_block:
            in_code_block = False

            if current_ref:
                current_ref["code_content"] = "\n".join(code_block_content)
                refs.append(current_ref)
                current_ref = None

        elif in_code_block:
            code_block_content.append(line)

    return refs


def check_reference(ref: dict, project_root: str, strict: bool = False) -> list[str]:
    """检查单个代码引用是否有效。"""
    issues = []
    ref_file = ref["ref_file"]

    # 构建完整路径
    full_path = os.path.join(project_root, ref_file)

    # 检查文件是否存在
    if not os.path.isfile(full_path):
        issues.append(f"文件不存在: {ref_file}")
        return issues

    # 读取文件内容
    try:
        with open(full_path, "r", encoding="utf-8") as f:
            file_lines = f.readlines()
    except (OSError, IOError, UnicodeDecodeError):
        issues.append(f"无法读取文件: {ref_file}")
        return issues

    total_lines = len(file_lines)

    # 检查行号范围
    start = ref["start_line"]
    end = ref["end_line"]

    if start < 1:
        issues.append(f"起始行号无效: {start}（最小为 1）")
    if end > total_lines:
        issues.append(f"结束行号超出范围: {end}（文件共 {total_lines} 行）")
    if start > end:
        issues.append(f"行号范围无效: {start}-{end}")

    # 严格模式：检查引用代码内容是否与实际一致
    if strict and start >= 1 and end <= total_lines:
        expected_lines = file_lines[start-1:end]
        expected_content = "".join(expected_lines).strip()
        actual_content = ref.get("code_content", "").strip()

        if expected_content and actual_content:
            # 简单比较：去除首尾空格后是否一致
            if expected_content != actual_content:
                issues.append(f"引用代码内容与实际不一致（行 {start}-{end}）")

    return issues


def check_evidence(root: str, strict: bool = False) -> dict:
    """检查所有文档文件的代码引用。"""
    root = os.path.abspath(root)
    if not os.path.isdir(root):
        return {"error": f"不是目录: {root}"}

    md_files = find_doc_files(root)
    if not md_files:
        return {"error": f"未找到文档文件: {os.path.join(root, DOCS_DIR)}"}

    all_refs = []
    all_issues = []
    files_checked = 0
    refs_checked = 0
    refs_valid = 0
    refs_invalid = 0

    for file_path in md_files:
        files_checked += 1
        refs = extract_code_references(file_path)

        for ref in refs:
            refs_checked += 1
            issues = check_reference(ref, root, strict)

            if issues:
                refs_invalid += 1
                for issue in issues:
                    all_issues.append({
                        "doc_file": os.path.basename(file_path),
                        "doc_line": ref["doc_line"],
                        "ref_file": ref["ref_file"],
                        "ref_line": f"{ref['start_line']}-{ref['end_line']}",
                        "message": issue,
                    })
            else:
                refs_valid += 1

            all_refs.append(ref)

    return {
        "files_checked": files_checked,
        "refs_checked": refs_checked,
        "refs_valid": refs_valid,
        "refs_invalid": refs_invalid,
        "issues": all_issues,
    }


def print_report(result: dict) -> None:
    """打印检查报告。"""
    if "error" in result:
        print(f"[错误] {result['error']}", file=sys.stderr)
        return

    print("=== 代码引用验证 ===")
    print(f"检查文件数: {result['files_checked']}")
    print(f"检查引用数: {result['refs_checked']}")
    print(f"有效引用: {result['refs_valid']}")
    print(f"无效引用: {result['refs_invalid']}")

    if result["issues"]:
        print(f"\n无效引用详情 ({len(result['issues'])}):")
        for issue in result["issues"][:50]:
            print(f"  ❌ {issue['doc_file']}:{issue['doc_line']} → {issue['ref_file']}:{issue['ref_line']}")
            print(f"     {issue['message']}")
        if len(result["issues"]) > 50:
            print(f"  ... 还有 {len(result['issues']) - 50} 个问题")


def write_report_json(root: str, result: dict) -> None:
    """写入 JSON 报告。"""
    report_path = os.path.join(root, "project-docs", "evidence_report.json")
    os.makedirs(os.path.dirname(report_path), exist_ok=True)
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(f"\n报告已写入: {report_path}")


def main(argv=None):
    configure_utf8_stdio()
    parser = argparse.ArgumentParser(description="验证代码引用块中的行号是否与实际文件匹配")
    parser.add_argument("--root", required=True, help="被文档化项目的根目录")
    parser.add_argument("--strict", action="store_true", help="启用严格模式，检查引用代码内容是否与实际一致")
    parser.add_argument("--json", action="store_true", help="输出 JSON 报告")
    args = parser.parse_args(argv)

    result = check_evidence(args.root, args.strict)

    if args.json:
        write_report_json(args.root, result)
    else:
        print_report(result)

    # 返回码
    if "error" in result:
        return 1
    if result["refs_invalid"] > 0:
        return 10
    return 0


if __name__ == "__main__":
    sys.exit(main())
