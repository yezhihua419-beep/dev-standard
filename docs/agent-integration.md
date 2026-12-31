# 跨 AI 客户端接入 dev-standard

dev-standard 默认通过项目根目录的 `AGENTS.md` 生效。不同客户端支持程度不同，下面给出通用接入方式。

## 1. 新项目 / 老项目（推荐，项目级生效）

- 新项目：运行 `devstd init <项目目录> --name "<名称>" --profile <profile> --git-init`，会生成项目级 `AGENTS.md` 与 `.devstandard.json`。
- 老项目：对 AI 说“接入标准”，或运行 `devstd adopt <项目目录> --profile <profile> --write`。
- 项目根 `AGENTS.md` 声明 `standard_version` 与规则入口；支持 `AGENTS.md` 的客户端（如 Claude Code、Codex CLI、Cursor、豆包等）会在项目内自动读取。

## 2. 全局接入（客户端支持全局指令时）

把下面这段写入客户端的全局 instructions / rules，并把 `<standard-dir>` 替换成实际克隆路径（例如 `$HOME\dev\dev-standard`）：

```text
所有软件开发任务默认按 dev-standard 执行。开始前先读取 <standard-dir>/AGENTS.md 与 <standard-dir>/CONSTITUTION.md，并按其中的任务路由与阶段门禁执行。
用户没有明确说“按标准”时也同样适用；纯闲聊、知识问答和非软件开发任务除外。
未经用户明确指令，不真机测试、不发版、不推送远程、不部署生产、不做付费操作。
```

## 3. 会话兜底（任何客户端都可用）

如果客户端不会自动读取项目规则，在首次对话里说：

```text
先读 <standard-dir>/AGENTS.md，按 dev-standard 执行。
```

之后正常描述需求即可；项目路径不明确时，Agent 会运行 `devstd` 或询问一次。

## 4. 环境变量

- `DEV_STANDARD_BACKUP_ROOT`：备份根目录（默认 `~/Backups/dev-standard`）。
- `devstd check --all` 等会自动发现标准仓库父目录下的一级接入项目；建议把标准与项目放在同一父目录（如 `$HOME\dev\dev-standard` 与 `$HOME\dev\my-app`）。

## 5. 边界说明

- 各客户端对 `AGENTS.md` / 全局 Skill 的加载机制不同；无法自动加载时，用第 2/3 节的全局指令或会话提示词兜底，不承诺未实测的自动加载行为。
- 规则文件是给 Agent 的工作流约束，不替代人工审查、真实设备测试和发布确认。
