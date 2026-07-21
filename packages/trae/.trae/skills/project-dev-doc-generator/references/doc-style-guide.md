# 文档风格规范 (Doc Style Guide)

本文件是 `project-dev-doc-generator` 的**唯一风格来源**。所有生成与补充的文档都必须严格遵循这里的模板与正 / 反例，保证格式统一、可读、可增量维护。

---

## 1. 核心风格

每个要说明的代码点，采用「**先引用，后讲解**」：

1. 先放一个带 `相对路径:起始行-结束行` 的代码引用块，引用**真实存在**的代码片段。
2. 再在下方用文字讲解：思路 / 逻辑 / 函数作用 / 入参出参 / 关键分支 / 调用关系。

必须讲清每个细节，不遗漏；但语言要精炼，不堆砌废话。

---

## 2. 标题分级（最多三级）

```
# 分层（前端 / 后端 / 公共）
## 文件（相对路径 + 一句话职责）
### 关键单元（函数 / 类 / 配置段）
```

- 不要进一步细分到 `####`，避免标题碎成很多小标题。
- 一个文件通常对应一个 `##`，其下若干 `###` 关键单元。
- 若文件很小、只有一个关注点，可直接在 `##` 下用模板，不必强行加 `###`。

---

## 3. 固定模板（强制复用）

所有文档、所有补充必须复用以下模板，逐字段填写：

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

字段说明：

- `相对路径 — 一句话职责`：`##` 标题，前半是相对仓库根的路径，后半用一句话说明该文件职责。
- `单元名`：`###` 标题，写函数名 / 类名 / 配置段名。
- 代码引用块：开头写 `相对路径:起始行-结束行`（行号取自真实文件），块内是真实代码片段。只引用说明所需的最小片段，不要整文件粘贴。
- 四个讲解项必须齐全，但可合并简写，禁止整段留空。

---

## 4. 正面示例（推荐写法）

```markdown
## src/services/auth.service.ts — 处理登录、签发与校验 JWT
### login(username, password)
```src/services/auth.service.ts:12-34
async login(username: string, password: string): Promise<string> {
  const user = await this.userRepo.findByUsername(username);
  if (!user) throw new UnauthorizedException('用户不存在');
  const ok = await bcrypt.compare(password, user.passwordHash);
  if (!ok) throw new UnauthorizedException('密码错误');
  return this.jwtService.sign({ sub: user.id, role: user.role });
}
```
- 作用：校验用户名密码，成功则返回 JWT，失败抛 401。
- 逻辑：查用户 → 比对密码 → 用 jwtService 签发带 sub/role 的 token。
- 细节：用户不存在与密码错误都返回同一类 401，避免暴露账号是否存在；密码用 bcrypt 单向比对，不落明文。
- 调用关系：被 `auth.controller.ts` 的 POST /login 调用；调用 `userRepo.findByUsername` 与 `jwtService.sign`。
```

---

## 5. 反面示例（禁止写法）

**❌ 只堆代码不讲解**

```markdown
## src/services/auth.service.ts
```src/services/auth.service.ts:12-34
async login(...) { ... }
```
```

（没有作用 / 逻辑 / 细节 / 调用关系，读者不知道这段代码在干什么、为何这么写。）

**❌ 只讲解不引用**

```markdown
## 登录逻辑
login 函数负责校验用户名密码并签发 JWT，密码用 bcrypt 比对。
```

（缺少 `file:line` 引用，读者无法定位真实代码，也违背"代码引用式"要求。）

**❌ 编造行号 / 臆造代码**

```markdown
```src/services/auth.service.ts:999-1020
async login() { /* 伪代码 */ }
```
```

（行号与代码必须真实存在，不得凭印象编造。）

**❌ 标题碎成很多级**

```markdown
#### 输入参数
#### 输出结果
#### 异常处理
```

（最多三级，上述应并入 `### login` 下的模板四个字段。）

**❌ 补充时另起格式**

后续补充时若在 `frontend.md` 里改用"表格罗列 + 截图"而非常规模板，会导致文档越补越乱。补充必须沿用同一模板。

---

## 6. 适用边界

- 引用块只放说明所需的最小片段；过长的函数可只引用关键分支，并在讲解里说明其余部分。
- 配置类文件（`*.config.*` `package.json` `tsconfig.json`）以"配置段"为单元，讲解每项的关键含义与影响。
- 无法归类的文件统一进 `shared.md`，仍用同一模板。
- 纯后端 / 纯算法项目只生成 `shared.md`，不需要 `frontend.md` / `backend.md`。
