---
name: "project-dev-doc-generator"
description: "把任意代码项目整理成统一格式、代码引用式讲解的开发文档。触发词：开发文档、生成文档、整理项目、项目文档、document、codebase doc。当用户要生成/补充项目开发文档、梳理代码逻辑或要一份带真实代码引用的讲解时调用。"
---

# 项目开发文档生成器 (Project Dev Doc Generator)

## 目标

把任意代码项目整理成**统一格式、代码引用式讲解**的开发文档：

- 每个要说明的点，先放"带 `file:line` 的代码引用块"引用真实代码片段，再在下方用文字讲解思路 / 逻辑 / 函数作用，不遗漏细节。
- 标题最多三级，不要碎成很多小标题，全篇风格统一。
- 支持整项目一次生成；代码更新后可继续增量补充，不整篇重写、不另起格式，避免文档越补越乱。

## 文档风格规范

所有文档、所有补充必须复用统一风格与模板。完整规范与正/反例见 `references/doc-style-guide.md`，撰写前先读取它。

核心要点（摘要）：

- **先引用，后讲解**：每个说明点先放真实代码引用块，再用段落讲解。引用块与讲解一一对应，不许只堆代码不讲解，也不许只讲不引。
- **真实 file:line**：代码引用必须带 `相对路径:起始行-结束行`，且指向真实存在的代码，不得臆造。
- **段落式描述**：用完整的段落说明代码逻辑，段落开头有 4 个空格缩进。避免过多圆点列表，必要时使用表格。
- **不常见函数需讲解**：自定义函数、非标准库函数必须详细讲解其作用和实现逻辑。
- **标题三级封顶**：`# 分层` → `## 文件` → `### 关键单元`，不要进一步细分。

固定模板（所有文档、所有补充复用，保证格式统一）：

```markdown
## 相对路径 — 一句话职责

### 单元名

```相对路径:起始行-结束行
真实代码片段
```

    这段代码的完整工作逻辑。用段落描述它做了什么、怎么做的、输入是什么、输出是什么。对于不常见的函数或自定义方法，需要详细讲解其实现原理。段落开头需要有 4 个空格缩进。

    如果涉及多个关键步骤或分支逻辑，继续用段落说明。每个段落都应该有缩进，保持格式一致。

| 参数 | 类型 | 说明 |
|------|------|------|
| `param1` | string | 参数说明 |

    调用关系：谁调用它、它调用谁。关键的依赖和边界条件也在这里说明。
```

## 输出位置

输出到**被文档化项目根**的 `project-docs/`：

```
<项目根>/
└── project-docs/
    ├── README.md        # 文档导航/总览
    ├── frontend.md      # 前端开发文档（代码引用式讲解）
    ├── backend.md       # 后端开发文档
    ├── shared.md        # 公共/工具/配置/无法分层部分
    └── .doc_state.json  # 已文档文件清单+哈希+归属，支撑增量补充
```

- 纯后端 / 纯算法项目（无前端代码）只生成 `shared.md`，省略 `frontend.md` / `backend.md`。
- `project-docs/README.md` 作为导航，列出各 md 的覆盖范围与关键入口。

## 分层拆分规则

扫描项目后，按文件特征归类到三个 md：

- **frontend.md**（前端）：含 UI / 视图 / 组件 / 路由 / 样式 / 前端构建配置的文件。
  - 信号：`*.tsx` `*.jsx` `*.vue` `*.svelte`、前端框架目录（`src/components` `src/views` `src/pages` `src/router` `pages/` `app/`）、样式文件（`*.css` `*.scss` `*.less`）、前端入口（`index.html` `main.tsx` `main.js` App.vue）。
- **backend.md**（后端）：含服务 / 接口 / 数据访问 / 业务逻辑 / 后端配置的文件。
  - 信号：后端框架目录（`src/controllers` `src/services` `src/models` `src/routes` `api/` `app/` 服务端）、数据库迁移 / ORM、`server.*` `app.*` `main.*`（非前端入口）、后端配置（`nginx.conf` `docker-compose.yml` 服务端部分）。
- **shared.md**（公共）：配置、工具函数、类型定义、常量、脚本、CI、README、无法明确归类的文件。
  - 信号：`*.config.*` `tsconfig.json` `package.json` `utils/` `helpers/` `types/` `constants/`、构建脚本、跨端共享组件与逻辑。
- 同一文件若同时含前后端（如全栈单文件），按其主要职责归类；确实无法判断的放 `shared.md`。

归类判定可借助文件扩展名、目录名与少量内容抽样，不必逐行分析全部文件。

## 增量补充机制

用 `project-docs/.doc_state.json` 记录每个已文档文件的 SHA-256、归属 md 与章节锚点。

- **首次运行**：全量扫描 → 按分层规则撰写 `frontend.md` / `backend.md` / `shared.md` → 生成 `.doc_state.json`。
- **代码更新后补充**：用户说「继续补充 / 同步文档 / 代码更新了」时：
  1. 运行 `doc_state.py --mode diff` 得到新增文件列表 / 内容变更文件列表 / 未变文件数。
  2. 仅对**新增或变更**的文件补充或更新对应章节；未变文件跳过，绝不整篇重写。
  3. 补充完成运行 `doc_state.py --mode update` 刷新哈希。
- 补充必须沿用同一模板与三级标题，禁止另起格式。

> 脚本路径中的 `<SKILL_ROOT>`：在 Trae 为 `.trae`，在 CodeBuddy 为 `.codebuddy`，因此双平台包可逐字节相同。本 skill 所在脚本为 `<SKILL_ROOT>/skills/project-dev-doc-generator/scripts/doc_state.py`。

## 工作流程（推荐顺序）

### 首次生成（完整流程）

1. **确定项目根**：被文档化项目根目录（含源码的那一层）。
2. **预创建输出目录**（可选）：
   ```bash
   python <SKILL_ROOT>/skills/project-dev-doc-generator/scripts/prepare_output.py --root <项目根>
   ```
   创建 `project-docs/` 目录和初始文件。
3. **自动生成文档骨架**：
   ```bash
   python <SKILL_ROOT>/skills/project-dev-doc-generator/scripts/generate_docs.py --root <项目根>
   ```
   脚本会自动扫描、分层归类、生成文档骨架到 `project-docs/`。
4. **检查覆盖完整性**：
   ```bash
   python <SKILL_ROOT>/skills/project-dev-doc-generator/scripts/check_completeness.py --root <项目根>
   ```
   确认所有文件已文档，覆盖率 100%。
5. **检查格式规范**：
   ```bash
   python <SKILL_ROOT>/skills/project-dev-doc-generator/scripts/check_format.py --root <项目根>
   ```
   修复所有格式错误（标题层级、代码引用、讲解字段等）。
6. **验证代码引用**：
   ```bash
   python <SKILL_ROOT>/skills/project-dev-doc-generator/scripts/check_evidence.py --root <项目根> [--strict]
   ```
   验证所有代码引用块中的 file:line 是否与实际文件匹配。`--strict` 模式会检查引用代码内容是否一致。
7. **Agent 补充讲解**：读取生成的骨架文档，为每个代码引用块补充作用/逻辑/细节/调用关系讲解。
8. **更新状态**：
   ```bash
   python <SKILL_ROOT>/skills/project-dev-doc-generator/scripts/doc_state.py --mode update --root <项目根>
   ```

### 增量补充（代码更新后）

1. **检查差异**：
   ```bash
   python <SKILL_ROOT>/skills/project-dev-doc-generator/scripts/doc_state.py --mode diff --root <项目根>
   ```
   或使用完整性检查：
   ```bash
   python <SKILL_ROOT>/skills/project-dev-doc-generator/scripts/check_completeness.py --root <项目根>
   ```
2. **重新生成骨架**（仅新增/变更文件）：
   ```bash
   python <SKILL_ROOT>/skills/project-dev-doc-generator/scripts/generate_docs.py --root <项目根>
   ```
3. **检查格式**：
   ```bash
   python <SKILL_ROOT>/skills/project-dev-doc-generator/scripts/check_format.py --root <项目根>
   ```
4. **Agent 补充讲解**：为新增/变更文件补充讲解内容。
5. **更新状态**：
   ```bash
   python <SKILL_ROOT>/skills/project-dev-doc-generator/scripts/doc_state.py --mode update --root <项目根>
   ```

### 强制重新生成（忽略历史）

```bash
python <SKILL_ROOT>/skills/project-dev-doc-generator/scripts/generate_docs.py --root <项目根> --force
```

## 脚本清单

- `scripts/prepare_output.py`：预创建输出目录结构。
  - **何时用**：首次生成文档前；需要初始化输出目录时。
  - **做什么**：在被文档化项目根目录下创建 `project-docs/` 及相关目录和初始文件（README.md、.doc_state.json、空的文档文件）。
  - **用法**：`python <SKILL_ROOT>/skills/project-dev-doc-generator/scripts/prepare_output.py --root <项目根>`
  - 退出码 0 正常，非 0 表示参数或 IO 错误。

- `scripts/generate_docs.py`：自动扫描项目并生成文档骨架。
  - **何时用**：首次生成文档时；需要强制重新生成所有文档时加 `--force`。
  - **做什么**：递归收集项目源码文件，按分层规则归类（frontend/backend/shared），为每个文件生成文档骨架，写入 `project-docs/` 目录。
  - **用法**：`python <SKILL_ROOT>/skills/project-dev-doc-generator/scripts/generate_docs.py --root <项目根> [--force]`
  - 退出码 0 正常，非 0 表示参数或 IO 错误。

- `scripts/check_completeness.py`：检查文档覆盖完整性。
  - **何时用**：生成文档后检查覆盖率；补充文档前确认哪些文件需要补充。
  - **做什么**：扫描项目源码文件，对比 `.doc_state.json` 记录，输出已文档/未文档/内容变更文件列表和覆盖率。
  - **用法**：`python <SKILL_ROOT>/skills/project-dev-doc-generator/scripts/check_completeness.py --root <项目根> [--json]`
  - 退出码 0 全部覆盖，10 存在未文档或变更文件。

- `scripts/check_format.py`：验证文档格式是否符合规范。
  - **何时用**：生成文档后检查格式；补充文档后验证格式一致性。
  - **做什么**：检查 `project-docs/` 下的文档文件是否符合 `doc-style-guide.md` 定义的格式规范（标题层级、代码引用块、讲解字段等）。
  - **用法**：`python <SKILL_ROOT>/skills/project-dev-doc-generator/scripts/check_format.py --root <项目根> [--json]`
  - 退出码 0 格式通过，10 格式检查失败。

- `scripts/check_evidence.py`：验证代码引用块中的行号是否与实际文件匹配。
  - **何时用**：生成文档后验证代码引用；补充讲解前确保引用有效。
  - **做什么**：扫描 `project-docs/` 下的文档文件，提取所有代码引用块中的 `file:line`，验证文件是否存在、行号是否在有效范围内。`--strict` 模式会检查引用代码内容是否与实际一致。
  - **用法**：`python <SKILL_ROOT>/skills/project-dev-doc-generator/scripts/check_evidence.py --root <项目根> [--strict] [--json]`
  - 退出码 0 所有引用有效，10 存在无效引用。

- `scripts/doc_state.py`：扫描 / 哈希 / 差异，支撑增量补充。
  - **何时用**：每次生成或补充文档前跑 `--mode diff` 看有哪些文件要补；每次撰写完成后跑 `--mode update` 刷新哈希。
  - **做什么**：递归收集项目源码文件（排除依赖 / 构建目录），计算 SHA-256；读取 `project-docs/.doc_state.json`（不存在视为空）；
    - `--mode diff`：输出新增文件列表、内容变更文件列表、未变文件数；
    - `--mode update`：把当前新增 + 未变 + 变更文件的哈希写回 `.doc_state.json`，记录每个文件归属 md（frontend / backend / shared）与章节锚点。
  - 退出码 0 正常，非 0 表示参数或 IO 错误。

## 约束（必须遵守）

- 代码引用必须来自**真实文件与真实行号**，不得凭印象编造；引用块与讲解必须一一对应。
- 标题最多三级，全篇风格统一；补充文档必须沿用同一模板，禁止另起格式。
- 必须输出到 `project-docs/`，不改动被文档化项目的源码。
- 增量补充时只处理新增 / 变更文件，不整篇重写；`.doc_state.json` 是状态记录，不可删除或手工编造哈希。
- 撰写前先读取 `references/doc-style-guide.md` 并严格遵循其模板与正 / 反例。

## 常见问题

- 文档跑到哪了：在被文档化项目的 `project-docs/` 下；导航看 `project-docs/README.md`。
- 代码改了怎么更新文档：告诉 AI「同步文档 / 继续补充」，它会只补变更文件。
- 跑脚本报错：检查 `--root` 指向的项目根是否正确、是否含源码；非 0 退出码表示参数或 IO 错误。
- 只有后端没有前端：只生成 `shared.md`，无需 `frontend.md` / `backend.md`。
