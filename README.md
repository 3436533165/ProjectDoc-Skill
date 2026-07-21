# ProjectDoc-Skill

把任意代码项目整理成**统一格式、代码引用式讲解**的开发文档。

每个要说明的点，先放"带 `file:line` 的代码引用块"引用真实代码片段，再在下方用文字讲解思路 / 逻辑 / 函数作用，不遗漏细节。标题最多三级，全篇风格统一，后续代码更新可继续增量补充，避免文档越补越乱。

## 用途

- 扫描整个项目，自动识别前端 / 后端 / 公共（共享）代码。
- 输出到被文档化项目的 `project-docs/`：
  - `frontend.md`：前端开发文档（带代码引用式讲解）。
  - `backend.md`：后端开发文档。
  - `shared.md`：公共 / 工具 / 配置 / 无法分层部分（纯后端或纯算法项目只生成 `shared.md`）。
  - `README.md`：文档导航 / 总览。
  - `.doc_state.json`：已文档文件清单 + 哈希 + 归属，支撑增量补充。
- 代码更新后重跑，只补新增 / 变更文件，绝不整篇重写。

## 安装

本仓库是双平台技能包，按你用的软件复制对应目录到**被文档化项目的根目录**：

| 软件 | 复制内容 | 结果 |
|---|---|---|
| **Trae** | 复制 `packages/trae/.trae/` 到项目根 | 项目根出现 `.trae/skills/project-dev-doc-generator/` |
| **CodeBuddy** | 复制 `packages/codebuddy/.codebuddy/` 到项目根 | 项目根出现 `.codebuddy/skills/project-dev-doc-generator/` |

> 提示：两个平台包内容完全镜像，仅路径前缀（`.trae` / `.codebuddy`）不同。SKILL.md 内用 `<SKILL_ROOT>` 占位，因此两份文件可逐字节相同。

## 触发词

开发文档、生成文档、整理项目、项目文档、document、codebase doc

在 Trae / CodeBuddy 对话框直接说上述任一表述即可唤起本 skill。

## Starter Prompt（直接复制给 AI）

```
请使用 project-dev-doc-generator 技能，整理当前项目的开发文档。
- 输出到当前项目根的 project-docs/。
- 按前端/后端分别生成 frontend.md 与 backend.md，无法归类放 shared.md。
- 每个说明点都用"代码引用块(带 file:line) + 文字讲解"的方式，讲清思路/逻辑/函数作用，不遗漏细节。
- 标题最多三级，全篇风格统一。
- 若 project-docs/.doc_state.json 已存在，只补充新增或变更的文件，不要整篇重写。
```

## 输出位置

```
<被文档化项目根>/
└── project-docs/
    ├── README.md        # 文档导航/总览
    ├── frontend.md      # 前端开发文档（代码引用式讲解）
    ├── backend.md       # 后端开发文档
    ├── shared.md        # 公共/工具/配置/无法分层部分
    └── .doc_state.json  # 已文档文件清单+哈希+归属，支撑增量补充
```

## 增量补充用法

1. 首次运行：全量扫描 → 撰写 `frontend.md` / `backend.md` / `shared.md` → 生成 `.doc_state.json`。
2. 代码更新后，告诉 AI：「继续补充 / 同步文档 / 代码更新了」。它会先跑差异检查，仅对新增 / 变更文件补充或更新对应章节，未变文件跳过。
3. 补充完成后刷新 `.doc_state.json` 哈希，下次重跑依旧只补差异。

底层由 `<SKILL_ROOT>/skills/project-dev-doc-generator/scripts/doc_state.py` 支撑（`<SKILL_ROOT>` 在 Trae 为 `.trae`，在 CodeBuddy 为 `.codebuddy`）：

```bash
# 查看新增/变更文件
python <SKILL_ROOT>/skills/project-dev-doc-generator/scripts/doc_state.py --mode diff --root <项目根>
# 刷新哈希记录
python <SKILL_ROOT>/skills/project-dev-doc-generator/scripts/doc_state.py --mode update --root <项目根>
```

## 目录结构

```
ProjectDoc-Skill/
├── README.md                                    # 本文件：用途/安装/使用/starter prompt
├── packages/
│   ├── trae/
│   │   └── .trae/
│   │       └── skills/
│   │           └── project-dev-doc-generator/
│   │               ├── SKILL.md
│   │               ├── scripts/
│   │               │   └── doc_state.py          # 扫描+哈希+diff，支撑增量补充
│   │               ├── references/
│   │               │   └── doc-style-guide.md    # 文档风格规范(模板/正反例)
│   │               └── assets/
│   └── codebuddy/
│       └── .codebuddy/
│           └── skills/
│               └── project-dev-doc-generator/    # 与 trae 完全镜像
│                   ├── SKILL.md
│                   ├── scripts/
│                   ├── references/
│                   └── assets/
└── docs/                                         # 可选：补充使用说明
```

## 文档风格速览

核心：先引用真实代码，再讲解。固定模板：

```markdown
## 相对路径 — 一句话职责
### 单元名
```相对路径:起始行-结束行
真实代码片段
```
- 作用：它解决什么问题、做什么。
- 逻辑：输入 → 关键步骤 → 输出。
- 细节：关键分支、边界、依赖、坑点。
- 调用关系：谁调用它、它调用谁。
```

完整规范见 `packages/<平台>/<前缀>/skills/project-dev-doc-generator/references/doc-style-guide.md`。
