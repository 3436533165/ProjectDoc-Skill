#!/usr/bin/env python3
"""generate_docs.py — 自动扫描项目并生成文档骨架。

扫描项目源码文件，按分层规则归类（frontend/backend/shared），
为每个文件生成文档骨架，写入 project-docs/ 目录。

用法:
    python generate_docs.py --root <项目根> [--force]

    --root  被文档化项目的根目录（含源码的那一层）
    --force 强制重新生成所有文档（忽略 .doc_state.json）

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
from datetime import datetime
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
DOCS_DIR = "project-docs"

# 前端文件信号
FRONTEND_SIGNALS = {
    "exts": {".tsx", ".jsx", ".vue", ".svelte", ".scss", ".less", ".css"},
    "dirs": ["/components/", "/views/", "/pages/", "/router/", "/app/"],
    "files": ["index.html", "main.tsx", "main.js", "app.vue"],
}

# 后端文件信号
BACKEND_SIGNALS = {
    "dirs": ["/controllers/", "/services/", "/models/", "/routes/", "/api/", "/dao/"],
    "files": ["server.py", "server.js", "app.py", "app.go", "main.py", "main.go"],
}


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


def classify_file(rel_path: str) -> str:
    """根据路径归类 frontend / backend / shared。"""
    low = rel_path.lower().replace("\\", "/")

    # 检查前端信号
    is_frontend = False
    if any(low.endswith(ext) for ext in FRONTEND_SIGNALS["exts"]):
        is_frontend = True
    if any(sig in low for sig in FRONTEND_SIGNALS["dirs"]):
        is_frontend = True
    if any(low.endswith(f) for f in FRONTEND_SIGNALS["files"]):
        is_frontend = True

    # 检查后端信号
    is_backend = False
    if any(sig in low for sig in BACKEND_SIGNALS["dirs"]):
        is_backend = True
    if any(low.endswith(f) for f in BACKEND_SIGNALS["files"]):
        is_backend = True

    if is_frontend and not is_backend:
        return "frontend"
    if is_backend and not is_frontend:
        return "backend"
    return "shared"


def get_file_description(rel_path: str) -> str:
    """根据文件路径生成一句话职责描述。"""
    low = rel_path.lower().replace("\\", "/")
    basename = os.path.basename(rel_path).lower()

    # 常见文件描述
    descriptions = {
        "package.json": "项目依赖与脚本配置",
        "tsconfig.json": "TypeScript 编译配置",
        "vite.config.ts": "Vite 构建配置",
        "webpack.config.js": "Webpack 构建配置",
        "dockerfile": "Docker 容器配置",
        "docker-compose.yml": "Docker Compose 服务编排",
        "nginx.conf": "Nginx 服务器配置",
        "tailwind.config.js": "Tailwind CSS 样式配置",
        "postcss.config.js": "PostCSS 插件配置",
        ".env": "环境变量配置",
        ".gitignore": "Git 忽略规则",
        "requirements.txt": "Python 依赖清单",
        "setup.py": "Python 包配置",
        "pyproject.toml": "Python 项目配置",
        "go.mod": "Go 模块依赖",
        "Cargo.tom": "Rust 项目配置",
    }

    if basename in descriptions:
        return descriptions[basename]

    # 根据目录推断
    if "/components/" in low:
        return "UI 组件"
    if "/views/" in low or "/pages/" in low:
        return "页面视图"
    if "/controllers/" in low:
        return "控制器/路由处理"
    if "/services/" in low:
        return "业务服务层"
    if "/models/" in low:
        return "数据模型定义"
    if "/routes/" in low:
        return "路由定义"
    if "/api/" in low:
        return "API 接口"
    if "/utils/" in low or "/helpers/" in low:
        return "工具函数"
    if "/types/" in low:
        return "类型定义"
    if "/config/" in low:
        return "配置模块"
    if "/middleware/" in low:
        return "中间件"
    if "/hooks/" in low:
        return "自定义 Hook"
    if "/store/" in low or "/state/" in low:
        return "状态管理"
    if "/tests/" in low or "/test/" in low or "/__tests__/" in low:
        return "测试文件"

    # 默认描述
    return "源码文件"


def extract_key_units(content: str, rel_path: str) -> list[dict]:
    """从文件内容提取关键单元（函数、类、配置段等）。"""
    units = []
    lines = content.split("\n")
    ext = os.path.splitext(rel_path)[1].lower()

    # Python 函数和类
    if ext == ".py":
        for i, line in enumerate(lines, 1):
            stripped = line.strip()
            if stripped.startswith("def ") and "(" in stripped:
                name = stripped[4:stripped.index("(")].strip()
                units.append({
                    "name": name,
                    "line": i,
                    "type": "function",
                })
            elif stripped.startswith("class ") and ":" in stripped:
                name = stripped[6:stripped.index(":")].strip()
                units.append({
                    "name": name,
                    "line": i,
                    "type": "class",
                })

    # JavaScript/TypeScript 函数和类
    elif ext in {".js", ".ts", ".tsx", ".jsx"}:
        for i, line in enumerate(lines, 1):
            stripped = line.strip()
            if "function " in stripped and "(" in stripped:
                # 提取函数名
                idx = stripped.index("function ") + 9
                rest = stripped[idx:]
                if "(" in rest:
                    name = rest[:rest.index("(")].strip()
                    if name and not name.startswith("("):
                        units.append({
                            "name": name,
                            "line": i,
                            "type": "function",
                        })
            elif stripped.startswith("class ") and "{" in stripped:
                name = stripped[6:stripped.index("{")].strip()
                units.append({
                    "name": name,
                    "line": i,
                    "type": "class",
                })
            elif stripped.startswith("export ") and "function " in stripped:
                idx = stripped.index("function ") + 9
                rest = stripped[idx:]
                if "(" in rest:
                    name = rest[:rest.index("(")].strip()
                    units.append({
                        "name": name,
                        "line": i,
                        "type": "function",
                    })

    # 配置文件
    elif ext in {".json", ".yaml", ".yml", ".toml", ".ini", ".cfg"}:
        # 对于配置文件，整个文件作为一个单元
        units.append({
            "name": os.path.basename(rel_path),
            "line": 1,
            "type": "config",
        })

    # 如果没有找到单元，添加一个默认的
    if not units:
        units.append({
            "name": os.path.basename(rel_path),
            "line": 1,
            "type": "file",
        })

    return units


def generate_doc_for_file(rel_path: str, content: str, category: str) -> str:
    """为单个文件生成文档内容。"""
    description = get_file_description(rel_path)
    units = extract_key_units(content, rel_path)

    doc = f"## {rel_path} — {description}\n\n"

    for unit in units:
        name = unit["name"]
        line = unit["line"]
        unit_type = unit["type"]

        # 计算结束行（取下一个单元的行号或文件末尾）
        lines = content.split("\n")
        end_line = min(line + 20, len(lines))  # 最多取20行

        # 提取代码片段
        code_lines = lines[line-1:end_line]
        code_snippet = "\n".join(code_lines)

        # 限制代码片段长度
        if len(code_snippet) > 500:
            code_snippet = code_snippet[:500] + "\n  # ... (truncated)"

        doc += f"### {name}\n"
        doc += f"```{rel_path}:{line}-{end_line}\n"
        doc += code_snippet + "\n"
        doc += "```\n"
        doc += "- 作用：\n"
        doc += "- 逻辑：\n"
        doc += "- 细节：\n"
        doc += "- 调用关系：\n\n"

    return doc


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


def save_state(root: str, state: dict) -> None:
    """保存 .doc_state.json。"""
    path = os.path.join(root, STATE_FILE)
    out_dir = os.path.dirname(path)
    os.makedirs(out_dir, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def generate_docs(root: str, force: bool = False) -> int:
    """主函数：扫描项目并生成文档。"""
    root = os.path.abspath(root)
    if not os.path.isdir(root):
        print(f"[错误] --root 不是目录: {root}", file=sys.stderr)
        return 1

    # 创建输出目录
    docs_dir = os.path.join(root, DOCS_DIR)
    os.makedirs(docs_dir, exist_ok=True)

    # 加载状态
    state = load_state(root) if not force else {}
    existing_files = state.get("files", {})

    # 扫描文件
    print(f"扫描项目: {root}")
    files_by_category = {"frontend": [], "backend": [], "shared": []}
    file_contents = {}

    for full_path in iter_source_files(root):
        rel_path = os.path.relpath(full_path, root).replace(os.sep, "/")

        # 跳过状态文件
        if rel_path == STATE_FILE.replace(os.sep, "/"):
            continue

        # 检查是否需要更新
        current_sha = file_sha256(full_path)
        if rel_path in existing_files and not force:
            if existing_files[rel_path].get("sha256") == current_sha:
                continue  # 文件未变化，跳过

        # 读取文件内容
        try:
            with open(full_path, "r", encoding="utf-8") as f:
                content = f.read()
        except (OSError, IOError, UnicodeDecodeError):
            continue

        category = classify_file(rel_path)
        files_by_category[category].append(rel_path)
        file_contents[rel_path] = content

    # 统计
    total_new = sum(len(files) for files in files_by_category.values())
    print(f"发现 {total_new} 个文件需要生成文档")
    print(f"  - frontend: {len(files_by_category['frontend'])}")
    print(f"  - backend: {len(files_by_category['backend'])}")
    print(f"  - shared: {len(files_by_category['shared'])}")

    if total_new == 0:
        print("没有新文件需要生成文档")
        return 0

    # 生成文档
    for category, files in files_by_category.items():
        if not files:
            continue

        doc_path = os.path.join(docs_dir, f"{category}.md")
        print(f"生成 {category}.md ({len(files)} 个文件)")

        with open(doc_path, "w", encoding="utf-8") as f:
            f.write(f"# {category.capitalize()} 开发文档\n\n")
            f.write(f"> 自动生成于 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")

            for rel_path in sorted(files):
                content = file_contents[rel_path]
                doc = generate_doc_for_file(rel_path, content, category)
                f.write(doc)
                f.write("\n")

    # 更新状态
    new_state = {
        "version": 1,
        "tool": "project-dev-doc-generator/generate_docs.py",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "files": {},
    }

    # 保留已有文件的状态
    for rel_path, info in existing_files.items():
        if rel_path not in file_contents:
            new_state["files"][rel_path] = info

    # 添加新生成的文件状态
    for rel_path, content in file_contents.items():
        full_path = os.path.join(root, rel_path)
        new_state["files"][rel_path] = {
            "sha256": file_sha256(full_path),
            "category": classify_file(rel_path),
            "doc_generated": True,
        }

    save_state(root, new_state)

    # 生成 README.md
    readme_path = os.path.join(docs_dir, "README.md")
    with open(readme_path, "w", encoding="utf-8") as f:
        f.write("# 项目开发文档\n\n")
        f.write(f"> 自动生成于 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        f.write("## 文档结构\n\n")

        for category in ["frontend", "backend", "shared"]:
            if files_by_category[category]:
                f.write(f"- [{category.capitalize()}]({category}.md) - ")
                f.write(f"{len(files_by_category[category])} 个文件\n")

        f.write("\n## 使用说明\n\n")
        f.write("本文档由 `project-dev-doc-generator` 自动生成。\n")
        f.write("每个文件的文档结构如下：\n\n")
        f.write("```markdown\n")
        f.write("## 相对路径 — 一句话职责\n")
        f.write("### 单元名\n")
        f.write("```相对路径:起始行-结束行\n")
        f.write("真实代码片段\n")
        f.write("```\n")
        f.write("- 作用：它解决什么问题、做什么。\n")
        f.write("- 逻辑：输入 → 关键步骤 → 输出。\n")
        f.write("- 细节：关键分支、边界、依赖、坑点。\n")
        f.write("- 调用关系：谁调用它、它调用谁。\n")
        f.write("```\n\n")
        f.write("## 更新文档\n\n")
        f.write("运行以下命令更新文档：\n\n")
        f.write("```bash\n")
        f.write("python .trae/skills/project-dev-doc-generator/scripts/generate_docs.py --root <项目根>\n")
        f.write("```\n")

    print(f"文档已生成到 {docs_dir}")
    return 0


def main(argv=None):
    configure_utf8_stdio()
    parser = argparse.ArgumentParser(description="自动扫描项目并生成文档骨架")
    parser.add_argument("--root", required=True, help="被文档化项目的根目录")
    parser.add_argument("--force", action="store_true", help="强制重新生成所有文档")
    args = parser.parse_args(argv)

    return generate_docs(args.root, args.force)


if __name__ == "__main__":
    sys.exit(main())
