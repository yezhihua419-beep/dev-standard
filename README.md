# dev-standard — 面向 AI 编程 Agent 的开发标准（v0.1.27）

dev-standard 是一套可被 AI 编程 Agent 直接加载和执行的开发工作流标准：用 Markdown 入口规则 + 按需技能 + 模板 + Python 小门禁，把“想法 / 新项目 / 功能改动 / 测试 / UI 走查 / 安全审查 / 发布”收敛成可验证的流程，而不是靠临场提示词。

它适合个人开发者和小团队，尤其是用 Claude Code、Codex CLI、Cursor、豆包等 Agent 写代码的场景。核心目标是：**入口自动加载、技能按需调用、门禁强制执行、评测驱动进化**。

> 公开版说明：本仓库是脱敏后的公开版本，已移除个人运行日志、历史评分卡、个人经验卡/草案、个人选题报告与内部状态文件。下文历史章节中提到的 `evals/runs/`、`experience/inbox/YYYY-MM-DD-*.md` 等路径属于维护者内部记录，公开仓库未包含，仅作规则来源说明。

> 日常怎么用（触发词、最短命令、典型流程）先看 **`QUICKSTART.md`**；本文件保留标准总览、完整参考与版本范围。首次使用请先看下方“安装与 5 分钟上手”。

## 安装与 5 分钟上手

前置条件：Windows 10/11 + PowerShell + Python 3 + Git（当前主验证环境）；任意能读取项目 `AGENTS.md` 或自定义指令的 AI 客户端。

```powershell
mkdir $HOME\dev -Force
git clone https://github.com/<your-account>/dev-standard.git $HOME\dev\dev-standard
cd $HOME\dev\dev-standard
.\install.ps1                    # 将本目录加入用户 PATH（可先 -DryRun 预览）
devstd --help                    # 新开终端后可用；或 python scripts\devstd.py --help
python -m unittest tests.test_scripts -q   # 可选：验证环境
```

接入项目：

```powershell
devstd init $HOME\dev\my-app --name "My App" --profile wechat-miniapp --git-init
# 老项目：对 AI 说“接入标准”，或运行 devstd adopt $HOME\dev\my-app --profile electron-next --write
```

之后正常向 AI 描述需求即可；客户端不能自动加载项目规则时，在会话里说“先读 `$HOME\dev\dev-standard\AGENTS.md`，按 dev-standard 执行”。跨客户端接入细节见 `docs/agent-integration.md`。

## 先读什么

1. `QUICKSTART.md`：人的日常使用卡（先看这一页）。
2. `AGENTS.md`：Agent 最短入口、导航和硬规则。
3. `CONSTITUTION.md`：不可违反的原则。
4. 按任务触发 `skills/<name>/SKILL.md`。
5. 产物模板在 `templates/`，工具在 `scripts/`，评测用例在 `evals/`，经验收件箱在 `experience/inbox/`，选题雷达在 `radar/`。

### 文档分工（单一事实源）

| 文档 | 负责什么 | 不重复写什么 |
|---|---|---|
| `QUICKSTART.md` | 人的日常速查：触发词、最短命令、典型流程 | 详细规则 |
| `AGENTS.md` | Agent 最短入口、硬规则、任务路由、完整命令 | 版本历史 |
| `README.md` | 标准定位、能力总览、目录结构、版本范围 | 操作流水账 |
| `CONSTITUTION.md` | 原则与红线 | 命令与工具用法 |
| `skills/<name>/SKILL.md` | 具体工作流步骤与完成条件 | 其他技能的完整规则 |
| `CHANGELOG.md` | 版本历史与公开发布说明 | 重复功能说明 |

## 快速开始

日常最短操作见 `QUICKSTART.md`；下面只保留最常用的完整起步参考，细节按任务路由到对应技能。

### 0. 统一入口 devstd（0.1.14+）

```powershell
python $HOME\dev\dev-standard\scripts\devstd.py status
python $HOME\dev\dev-standard\scripts\devstd.py status --all
python $HOME\dev\dev-standard\scripts\devstd.py init $HOME\dev\my-app --name "My App" --profile wechat-miniapp --git-init
python $HOME\dev\dev-standard\scripts\devstd.py check $HOME\dev\my-app
python $HOME\dev\dev-standard\scripts\devstd.py check --all
python $HOME\dev\dev-standard\scripts\devstd.py sync-version --all
python $HOME\dev\dev-standard\scripts\devstd.py verify $HOME\dev\my-app --gate change
```

- `status`：标准/项目版本、profile、preflight、checks、静态检查与下一步建议；`--all` 自动发现 `$HOME\dev` 一级目录中的接入项目。
- `check`：静态/文档检查 + 按需 preflight（项目启用 preflight 或 `specs/**` 下存在标准 SPEC/场景检查表时运行），**不执行项目测试命令**；`--all` 汇总全部接入项目并逐个给出结论。
- `sync-version`：预览/同步各项目版本声明到当前标准版本；默认 dry-run，`--write` 写入并做静态复核（只改 `.devstandard.json` 与 `AGENTS.md`）。
- `verify`：真正执行 `.devstandard.json` 里的 checks / release_commands。
- `init` / `adopt` / `backup` / `preflight` / `coverage` / `doc` / `radar` 均为现有脚本的薄封装，原脚本参数可原样追加；不会自动 push、发版、真机、部署或付费。

### 1. 一句话 / 场景 → 机会雷达

把想法、场景或“今天没想法”交给 Agent，由其按 `skills/opportunity-radar/SKILL.md` 执行；产出 Top 信号/场景卡、No-Go 列表与选中场景的 `product-brief.md`。

### 2. 新应用 → 独立项目目录

```powershell
python $HOME\dev\dev-standard\scripts\init_project.py --target $HOME\dev\my-new-app --name "My New App" --profile wechat-miniapp --git-init
```

生成独立项目骨架（不提交、不加远程、不推送），并按 profile 预填 `.devstandard.json`、生成项目级 `UI-SPEC.md` 与 `feature-watchlist.json`。项目内 `AGENTS.md` 声明标准版本和“用户无需提醒”的自动触发路由：用户正常说需求即可；会话未加载时兜底口令是“按标准做”。完整触发规则见模板 `templates/project/AGENTS.md` 与 `AGENTS.md`。

### 3. 改动前规格、改后验证

- 功能/中改：先写 `specs/<change-id>/SPEC.md`，按 `FUNCTIONAL-CHECKLIST.md` P 节完成“集合讨论 + GitHub 开源/抖音等其他平台同类项目调研 + 功能性与操作体验建议”，写清来源/日期/未核实项与验收标准；在 §5.1「影响面判断」写清受影响已有功能/页面/入口/共享组件、不涉及依据与旧功能回归清单（不能留空）；用户确认 SPEC 后、改业务代码前运行 `python $HOME\dev\dev-standard\scripts\preflight.py --project <dir>`（场景扩展先 `--mode scenario`），未通过不得开始实现。
- 完成后运行项目验证命令：`verify.py --run --gate change --json-report test-report.json`（或 `devstd verify <dir> --gate change`）；按 `skills/test-standard/SKILL.md` 填写 `TEST-PLAN.md`，按功能性清单 A–F 记录证据级别；有真实覆盖报告时运行 `coverage_check.py` 或给 verify 加 `--coverage-report`，未测量要写原因。
- 发布前使用 `release-audit` 技能，运行 `verify.py --run --gate release --json-report ...` 与 `artifact_audit.py`。

### 3.2 功能雷达（竞品新功能自动侦测）

- 配置：项目根目录 `feature-watchlist.json`（模板：`templates/radar/FEATURE-WATCHLIST.json`，`init_project.py` 自动生成）；每个项目填自己的模块、竞品 GitHub repo / RSS/Atom 更新日志 / 人工源。
- 运行：`python $HOME\dev\dev-standard\scripts\feature_radar.py --project $HOME\dev\my-project`。
- 行为：首次采集只建基线；之后只报新增/内容变化条目，每次运行写独立报告到 `radar/reports/<YYYY-MM-DD-HHMMSS>-feature-radar.md`；抖音/小红书/知乎走 `video_search` 或人工投喂，不做未授权批量爬虫；候选只进入候选卡与 `spec-change` P 节，不自动立项、不改代码、不发版。

### 3.1 已有老项目自动接入与升级改造（0.1.9+）

已有项目（如 demo-app、sample-app）不要求迁移旧文档或新建 `PROJECT.md` / `STATE.md` / `DECISIONS.md`，也**不需要**输入长口令。触发方式：

- 对未接入项目说短触发词 **“接入标准”**（或“接入这个项目 / 接入并体检 / 按标准升级这个项目 / 项目体检”）：默认流程 = **先备份 → 薄接入 → 静态门禁 → 只读基线审计 → 出改造清单并停下**；确认前不改业务代码。
- 看完清单后只回 **“改 P0” / “改 P1” / “改全部”**，再按清单分批实现、验证、记录；不自动 push、发版、真机测试。
- 项目已接入后再触发“接入标准”：脚本幂等识别，不重复备份/不追加标记块/不覆盖配置；同版本只读静态检查（退出 0），旧版本默认不改写并提示先看 CHANGELOG，确认升级才用 `--force`。

也可直接运行脚本：

```powershell
# 备份（项目外目录；Git bundle + 工作区 zip + 未提交补丁 + 备份 tag + manifest）
python $HOME\dev\dev-standard\scripts\backup_project.py --project $HOME\dev\my-existing-app

# 默认 dry-run 预览；加 --write 才会先备份再写入 .devstandard.json + AGENTS.md 标记块
python $HOME\dev\dev-standard\scripts\adopt_project.py --project $HOME\dev\my-existing-app --profile electron-next
python $HOME\dev\dev-standard\scripts\adopt_project.py --project $HOME\dev\my-existing-app --profile electron-next --write
```

自动探测：`legacy` 必需文档（实际存在哪些就沿用哪些）、`checks`/`release_commands`（只取 profile 默认模板中项目真实存在的 npm/gradle 脚本，不编造命令）；已有 `AGENTS.md` 仅追加/更新 `<!-- dev-standard:begin -->...<!-- dev-standard:end -->` 标记块，原有内容保留；已有 `.devstandard.json` 默认拒绝覆盖。接入后静态 `verify.py` / `doc_check.py` 自检，完整流程与确认门见 `skills/adopt-project/SKILL.md`，基线审计报告模板见 `templates/audit/BASELINE-AUDIT.md`。

已有项目也可手工声明 `doc_check`：

```json
{
  "doc_check": {
    "mode": "legacy",
    "required_files": ["AGENTS.md", "README.md", "ISSUES.md"],
    "required_dirs": [],
    "scan_roots": ["AGENTS.md", "README.md", "ISSUES.md", ".devstandard.json"]
  }
}
```

- `mode=legacy` 仍检查必需文件与 `AGENTS.md` 的 `standard_version`，但跳过标准五件套内容检查。
- `scan_roots` 限定占位符扫描范围，避免遍历 `node_modules`、`.next`、`desktop-release` 等构建目录；不配置时默认按目录名剪枝。
- 真实测试/构建命令写在 `checks`；只用于本地发布产物打包/验收的命令写在 `release_commands`，绝不包含上传更新通道或推送远端。

### 3.3 测试标准与范围（0.1.10+）

- 技能：`skills/test-standard/SKILL.md` — 四层测试模型（L1 单元 / L2 集成契约 / L3 端到端冒烟 / L4 性能稳定性泄漏安全升级回滚）；变更类型→最低测试要求矩阵；bug 修复回归测试（红→绿）；用例设计（正常+边界+失败+并发幂等+迁移/权限/离线）；覆盖率默认目标（changed lines ≥70%、P0 核心路径有明确用例）；证据字段（命令/环境/版本/commit/退出码/通过失败跳过数/耗时/日志报告/证据级别 `已实测 / 代码级未实测 / 未执行`）；flaky 与测试债登记；豁免规则。
- 模板：`templates/audit/TEST-PLAN.md`（测试计划与测试报告合一）。
- 门禁：`scripts/verify.py` 支持命令 `type`（unit/integration/e2e/smoke/lint/typecheck/build/security/perf/package/other）与 `required_for`（change/release）；`--gate change|release`（隐含 `--run`）、`--only`/`--skip`、`--json-report`、`--allow-empty`、`--allow-no-test`、`--allow-no-preflight`、`--coverage-report`/`--coverage-base`/`--coverage-min`（0.1.12+）。`--run` 下空 checks 不再默认成功；gate 下缺少测试类命令直接失败，除非显式 `--allow-no-test` 并记录豁免；`release_commands` 的 `required_for` 只能是 `release`。
- 流程接入：`spec-change`（SPEC 测试矩阵/覆盖率、bug 回归、`preflight`、`--gate change`、DoD）、`release-audit`（`--gate release` + TEST-PLAN 作为审计材料）、`walkthrough-audit`（人工走查为 L3/L4 证据，不替代自动化单测）、`checkpoint-retro`（测试债/flaky 记录）、`adopt-project`（基线审计盘点测试资产，不擅自跑耗时/真机测试）。
- 标准自身测试：`tests/test_scripts.py`（当前 66 项，截至 0.1.27：verify gate/JSON/空命令/豁免/筛选/preflight 拦截/coverage 阈值、adopt 探测、backup 备份与拒绝项目内备份根、备份失败错误包装/CLI `[FAIL]`+`[NEXT]` 无 traceback/失败回滚清理半成品与本地备份 tag/成功备份保留 tag 与校验 bundle、preflight 已填写/模板/draft/版本不一致/来源可核查/建议纳入结论与回流/影响面判断留空拦截与旧 SPEC 兼容、coverage lcov+Cobertura+JaCoCo 与 changed lines、doc_check（含 UI-SPEC 第 3 节自适应矩阵门禁与 legacy 兼容）/init_project/artifact_audit/feature_radar/loop_guard 行为、模板首轮硬约束/安全审查只读与阻断分级/设计前置与 case-18 标记、evolve 只读与不采纳/归档登记识别/`--drafts` 待确认草案写入与幂等、阶段收尾自动巡检标记与 case-19、多视口自适应模板与 profile 标记、时间窗自动判定/实时活性检查项标记、信息层级与去重检查项/模板/技能与 case-21 标记、信息去重联动防界面穿透回归与 case-22 标记、术语与行为一致性 A3/走查/UI-SPEC §2.2/case-23 标记、变更影响面判断 SPEC §5.1/UI-SPEC §7/A5/case-24 标记）；`evals/cases/case-13-testing-standard.md`、`evals/cases/case-16-security-audit.md`、`evals/cases/case-17-time-based-auto-end.md`、`evals/cases/case-18-design-phase-benchmark.md`、`evals/cases/case-19-stage-end-evolve-drafts.md`、`evals/cases/case-20-ui-adaptive-gate.md`、`evals/cases/case-21-info-hierarchy-dedup.md`、`evals/cases/case-22-info-dedup-penetration-regression.md`、`evals/cases/case-23-term-behavior-consistency.md`、`evals/cases/case-24-change-impact-analysis.md` 与实测记录。
- 门禁不会自动运行真实业务/真机测试；`demo-app`/`sample-app` 仅同步配置声明，业务测试是否执行需用户另行确认。

### 3.4 应用场景扩展：先审场景，再拆功能（0.1.11+）

- 技能：`skills/scenario-expansion/SKILL.md` — 用于“根据最终目标增加应用场景 / 扩展场景 / 新场景该不该做”。核心原则：场景是上位约束、功能是下位实现；先做目标匹配（对照 `PROJECT.md`/`product-brief.md` 最终目标原句）、证据与竞品调研、现有能力盘点与缺口、非目标/影响面/验收，再决定处理档位。
- 四种档位：A 纯场景说明/文案/示例（核实能力后轻量改）；B 能力组合/少量适配（填检查表 + `spec-change` SPEC）；C 新功能/新数据权限/新端（拆成多条功能 SPEC）；D 改变目标用户/核心任务/商业模式（先回 `product-brief` 重评估 Go/NoGo，必要时拆独立产品或拒绝）。
- 模板：`templates/change/SCENARIO-EXPANSION.md`（基本信息、场景定义、目标匹配、证据与调研、现有能力与缺口、档位与决策、非目标与冻结项、影响面、验收与测试计划、文档更新、结论与确认门）。
- 流程接入：根 `AGENTS.md` 与 `templates/project/AGENTS.md` 自动触发（用户直接说“增加应用场景/场景扩展”即可）；`skills/product-brief/SKILL.md` 与 `skills/spec-change/SKILL.md` 引用；`templates/change/SPEC.md` 增加“场景扩展依据（如适用）”；D 档回 `product-brief`，B/C 档按 `spec-change` P 节 + `test-standard` + 旧场景回归。
- 不跳过场景准入直接当普通功能加；用户确认前不改业务代码；A 档若发现能力不支持必须升档 B/C。

### 3.5 防跳过 preflight 与 changed-lines 覆盖率（0.1.12+）

- **防跳过 preflight**：`scripts/preflight.py --project <dir> [--mode feature|scenario] [--spec ...] [--scenario ...] [--json-report ...]`。feature 模式核对最新 SPEC 状态为 approved / in-progress / done、11 个必备章节完整、无模板占位、§2.1 有真实调研行/可核查来源或如实未执行原因、§2.2 四个视角已填、§2.3 至少有功能性与操作体验有效建议且每条有明确是否纳入本轮结论、至少 1 条纳入或写明全部不采纳原因、§3/§4/§5 有实质内容（建议已回流目标/验收/方案）、若 SPEC 包含 §5.1「影响面判断（0.1.27+）」则表格各单元格与旧功能/旧场景回归清单不能留空（旧 SPEC 未包含该节仅 warning 不阻断）；scenario 模式核对 11 节、档位/结论/确认门/执行记录已填且 §4 至少 2 条证据。核验 `.devstandard.json` 与 `AGENTS.md` 的 `standard_version` 与标准库 `VERSION` 一致。不通过退出 1，不得改业务代码。
- **门禁接入**：`templates/project/.devstandard.json` 默认加 `"preflight": true`，新项目 `verify.py --gate change|release` 会先跑 feature preflight，失败阻断后续命令；`--allow-no-preflight` 可显式豁免并记录在报告 warnings/notes。已有项目可在 `.devstandard.json` 增加/更新为 `"preflight": true`（已有项目需确保已有 approved SPEC；`demo-app` 尚未开启 `preflight: true`，但已有 `specs/**/SPEC.md` 时 `devstd check` 会按需运行 preflight，改业务代码前仍应手动运行 `preflight.py`，是否开启由项目决定）。
- **changed-lines 覆盖率**：`scripts/coverage_check.py --project <dir> --report <lcov.info|Cobertura.xml|JaCoCo.xml> --base <commit/tag> [--min 70] [--exclude REGEX] [--extensions ...] [--json-report ...]`。用 git diff 统计新增/修改行（未跟踪源码文件按整文件行数计入），只统计生产源码扩展名并排除测试路径；报告里缺失的生产文件按 0 覆盖计入，不静默排除；无可统计改动行时按通过且 coverage_percent=null。`verify.py` 支持 `--coverage-report` / `--coverage-base`（默认 HEAD）/ `--coverage-min`（默认 70），命令执行后核对并将结果写入 JSON 报告 `coverage` 字段（即使命令失败也会运行并影响退出码）。
- 文档与工具：`skills/test-standard`、`spec-change`、`scenario-expansion`、`release-audit`、`templates/project/AGENTS.md`、`templates/audit/TEST-PLAN.md`、3 个 profile 已接入；评测 case-15 与评分卡/运行记录见 `evals/cases/case-15-preflight-and-coverage.md`。

### 3.6 备份失败错误处理与回滚清理（0.1.13+）

- **错误统一为 `BackupError`**：`scripts/backup_project.py` 把备份根创建（`root.mkdir`）、备份目录创建（`_unique_backup_dir`）、Git 调用与备份写入过程中的 `OSError` 包装为 `BackupError`（`adopt_project.py` 只捕获 `BackupError`）；备份根是文件/无权限/写入失败时不再泄漏原始 traceback。
- **CLI 可读输出**：`backup_project.py` 与 `adopt_project.py` 备份失败均输出 `[FAIL] 哪里错` + `[NEXT] 怎么修`；`adopt_project.py` 中止接入并保持 `.devstandard.json` / `AGENTS.md` 零写入。
- **失败回滚 tag**：Git 备份在 `tag` 创建后任一阶段失败时，删除本次新建的本地轻量 tag `backup/pre-standard-*` 并清理半成品备份目录；不删除既有 tag；若清理 tag 本身失败，错误信息会附加手动清理命令。成功备份仍先打 tag 再生成 bundle，确保 bundle 包含备份 tag 且校验通过。
- **验证**：`tests/test_scripts.py` 扩充到 36 项，覆盖错误包装（文件占位/目录创建/写入失败）、CLI 无 traceback、`bundle`/后续 `diff` 失败清理本次 tag（保留既有 tag）、成功备份保留 tag+校验 bundle；完整日志见 `evals/runs/2026-12-30-backup-failure-fixes-v013/verification-log.txt`。

### 3.7 快速使用卡与统一入口 devstd（0.1.14+）

- **`QUICKSTART.md`**：面向人的一页速查：记住 4 句话（新项目 / 接入标准 / 日常说需求 / 发版前检查）、场景对照表、最短命令、一次典型流程与边界；详细规则仍看 `AGENTS.md` 与对应 `skills/`。
- **`scripts/devstd.py`**：现有脚本的薄封装，统一 `[OK]/[FAIL]/[NEXT]` 输出；位置参数 `<目录>` 自动映射为 `--project`，原脚本参数可原样追加：
  - `devstd status [<项目>] [--all] [--json]`：显示标准版本/git 状态、项目版本匹配、profile、preflight、checks、静态/文档检查与下一步；`--all` 自动发现 `$HOME\dev` 一级目录中含 `.devstandard.json` 的项目，不再硬编码项目清单。
  - `devstd init <目录> --profile <profile>`：省略 `--name` 时默认用目录名。
  - `devstd adopt <目录> --profile <profile>` / `backup <目录>`：转发 dry-run 接入/备份，保留 `--write`/`--force`/`--backup-root` 等参数。
  - `devstd check <目录> [--mode feature|scenario]`：静态/文档检查 + 按需 preflight（项目启用 preflight 或 `specs/**` 下存在标准 SPEC/场景检查表时才运行；不执行项目测试命令；不把根目录遗留同名文件误当标准 SPEC）。
  - `devstd verify <目录> --gate change|release`、`preflight`、`coverage`、`doc`、`radar`：转发到底层脚本。
- **包装脚本**：仓库根目录 `devstd.cmd`（cmd / PowerShell 可直接调用完整路径）与 `devstd.ps1`；0.1.14 阶段不自动改系统 PATH，0.1.16 已按用户确认把仓库根加入用户 PATH（见 3.9）。
- **文档去重**：README 增加“文档分工（单一事实源）”表并精简快速开始重复叙述；`templates/project/AGENTS.md` 从 60 行压缩为触发/红线/工作规则三段并指向 QUICKSTART 与 devstd；全局 `dev-standard` Skill 的项目清单改为 `devstd status --all` 自动发现。
- **验证**：`tests/test_scripts.py` 扩充到 45 项（新增 `DevStdCliTests` 9 项），`standard_selfcheck.py` 增加 QUICKSTART/devstd/包装/文档导入/测试检查；真实试点 `devstd status --all`/`devstd check` 与包装脚本冒烟记录见 `evals/runs/2026-12-30-ux-quickstart-devstd-v014/verification-log.txt`。

### 3.8 版本同步与全量检查（0.1.15+）

- **`devstd sync-version [<项目>] [--all] [--write]`**：默认 dry-run 只显示差异；`--write` 只同步 `.devstandard.json` 的 `standard_version` 与 `AGENTS.md` 的 `standard_version:` 行，不修改业务代码或其他字段；已有两处版本声明已是当前版本时幂等跳过；写入失败回滚本次已写文件；写入后运行静态/文档检查。用于标准版本发布后批量同步接入项目。
- **`devstd check --all [--mode feature|scenario]`**：扫描 `$HOME\dev` 一级目录中的接入项目，逐个输出静态/文档错误与警告数量、按需 preflight 状态（通过/失败/跳过）；任何项目失败返回非 0，并提示用单个 `devstd check <项目>` 查看详情。
- **试点示例**：`sample-app` 已有符合标准的 `specs/**/SPEC.md`（approved），开启 `"preflight": true` 后 `verify --gate change|release` 会自动验证 SPEC 前提；`demo-app` 暂不开启，避免根目录遗留旧 `SPEC.md` 被误拦或缺少标准 SPEC 时无谓阻断。

### 3.9 默认开发模式与开箱入口（0.1.16+）

- **默认生效**：所有软件开发任务无需用户先提标准名或触发词；根 `AGENTS.md` 新增“默认开发路由”，全局 `dev-standard` Skill 触发描述覆盖新想法、新应用、改功能、修 bug、测试、优化、重构、备份、发布检查、场景扩展、项目接入/升级、项目状态，并写入用户长期偏好。未指定项目时按上下文或 `devstd` 总览定位，有歧义才问一次；阶段完成主动给 1 条下一步建议；纯闲聊与非开发任务不触发。
- **`devstd` 无参数总览**：直接运行 `devstd` 显示标准版本 + 全部接入项目状态 + 每个项目推荐下一步；`devstd --help` 才显示完整命令帮助。`devstd status --all` 也改为对每个项目（包括通过项）输出下一步。
- **PATH 开箱**：运行 `.\install.ps1`（可先加 `-DryRun` 预览）会把标准目录 `$HOME\dev\dev-standard` 加入用户 PATH；新开终端可直接运行 `devstd`，不装 PATH 时可用 `devstd.cmd` 或 `python scripts\devstd.py`。
- **验证**：单测、标准自检、真实 `devstd` 总览与 PATH 验证记录见 `evals/runs/2026-12-30-default-dev-mode-v016/verification-log.txt`。

### 3.10 首轮硬约束与新旧项目路由（0.1.17+）

- **首轮强制判级**：根 `AGENTS.md`、项目 `AGENTS.md` 模板与全局 Skill 顶部把 `[route] L0/L1/L2：<理由>` 写为第一行硬约束；只读分析、诊断、优化建议、方案讨论也必须判级，缺行视为未按标准执行，不能直接改代码。
- **新项目先建骨架**：还没有项目目录 / 项目 `AGENTS.md` 时，新想法先走 `opportunity-radar`，明确新应用先走 `product-brief`，再用 `devstd init` 生成标准骨架；标准骨架与 SPEC 未生成前不写业务代码，骨架生成后由项目 `AGENTS.md` 接管。
- **老项目 / legacy 不降级**：demo-app 这类薄接入老项目先读自身 `AGENTS.md` 与既有主文档；没有 `specs/` 或未启用 `preflight` 不代表可以跳过标准。L2 优化/中改必须新建 `specs/<YYYYMMDD>-<slug>/SPEC.md`，先做 P 节集合讨论与同类调研并等用户确认 SPEC，再手动运行 `preflight.py`；根目录遗留 `SPEC.md` 是历史文档，不是标准 SPEC 目标，SPEC 未确认前不得改业务代码。
- **只让分析也给标准下一步**：用户说“看看怎么优化 / 怎么改”时，先诊断并给出标准下一步（P 节调研/集合讨论/SPEC，或 L1 验证）；不得跳过流程直接问“要不要直接改 P0/P1”。
- **legacy 备份排除**：demo-app 含约 13GB `desktop-release` 等构建目录，`backup_project.py` 必须加 `--exclude`（如 `desktop-release`、`dist-archive`、`desktop-dist`、`ui-ref`、`.review-mobile`、`.shot`、`.tools`、`dist`、`build`），避免备份数 GB 构建产物卡住；demo-app `AGENTS.md` 内置完整命令。
- **验证**：单测、标准自检、两试点版本同步与静态检查记录见 `evals/runs/2026-12-30-first-reply-gate-v017/verification-log.txt`。

### 3.11 安全审查与阻断分级（0.1.18+）

- **唯一安全审查入口**：用户说“看看有没有漏洞 / 安全审查 / 安全检查 / 权限或敏感数据风险排查”时，先判级（通常 `[route] L2`）并定位项目与范围，读项目 `AGENTS.md`/既有文档/`.devstandard.json`/相关 `specs/`，按 `skills/security-audit/SKILL.md` 与 `templates/audit/SECURITY-AUDIT.md` 只读审计并输出报告；不盲扫、不编造扫描结果、不直接改业务代码/配置/依赖。
- **依据可追溯**：结论来自标准硬规则、现有门禁/脚本、项目红线与真实证据；OWASP/CWE 等只作检查维度整理参考，不直接变成全局强制门禁，不约束原有功能实现。
- **阻断分级写死**：只有现有硬红线（发布红线/项目红线）或已配置门禁失败（`verify --gate`、启用的 `preflight`、`artifact_audit.py` 阻断错误、`doc_check` 错误、覆盖率阈值）可直接阻断发布；P1/P2 与普通加固建议默认 `Advisory` 不阻断；项目所有者可明确把某类检查升级为项目门禁并记录，Agent 不得自行加严或放宽；发布红线无豁免，发版仍需用户明确指令。
- **确认后再修**：先交 `SECURITY-AUDIT.md` 与修复建议；确认后单点走 L1，跨模块/权限/数据/同步/发布链路走 L2 SPEC + preflight；发版前联动 `release-audit`。
- **验证**：单测、标准自检、3 个接入项目（sample-desktop-app/demo-app/sample-app）版本同步与静态检查记录见 `evals/runs/2026-12-30-security-audit-v018/verification-log.txt`。

### 3.12 只读进化巡检 devstd evolve（0.1.19+）

- **入口**：`devstd evolve`（或 `devstd evolve --json`），底层 `scripts/evolve_check.py`；纯只读，不写任何文件、不改配置/规则/业务代码、不安装依赖、不访问网络。
- **巡检内容**：经验收件箱（已采纳 / 待评估 / 不采纳或已归档 / 未登记 / 登记但缺失）、评测覆盖（基准用例是否有 scorecard 或 run 记录）、文档一致性（当前版本、用例计数等基础标记）、接入项目状态（版本声明、`preflight`、`specs` 状态、静态/文档检查、已有审计文件线索）。0.1.20 起识别“不采纳 / 已归档”登记，不再误报为未登记，并在文本与 JSON 汇总中输出不采纳/归档计数。
- **阻断分级写死**：所有候选均为 `Advisory`，`blocking: false`；不参与 `verify`/`preflight`/`check --all`，不阻断开发或发布；是否采纳仍走“经验卡 → 评测回归 → 用户批准 → 新版本”。
- **新建项目**：模板 `templates/project/AGENTS.md` 增加可选提示，不影响门禁；现有项目不自动追加内容，只在主动执行 `devstd sync-version` 时更新两行版本声明。
- **验证**：单测、标准自检与 `devstd evolve` 实测见 `evals/runs/2026-12-30-evolve-check-v019/verification-log.txt`。

### 3.13 时间窗自动判定与实时活性兜底（0.1.20+）

- **规则来源**：`experience/inbox/2026-12-30-live-alive-vs-time-window.md`（2026-12-30 用户「按建议搞」批准进入 0.1.20）；把“直播/长任务不能用固定时间窗直接判结束”的经验提升为走查检查项，不绑定具体产品模块。
- **核心要求**：基于固定时间窗/超时的自动结束、失败或降级提示优先核对实时活性信号（播放进度/心跳/任务输出/用户暂停），时间窗只作旁证并为加载/等待留宽限；列表过滤/轮询窗口为运行中的任务留缓冲，避免二次误杀；自动判定与用户确认分离——用户点“继续观看/重试/保留”后在当前会话内不被同一自动判定反复打断；结束/错误提示卡不阻断底层无关操作，文案不误报“已结束/已失败”。
- **落点**：`templates/audit/UI-QUALITY-CHECKLIST.md`（B 界面优化 / E 操作便利性）、`skills/walkthrough-audit/SKILL.md`（界面优化检查项与触发/描述）、`templates/audit/FUNCTIONAL-CHECKLIST.md` B3 边界状态、根 `AGENTS.md` 走查路由、`QUICKSTART.md`、全局 `dev-standard` Skill；新增基准用例 `evals/cases/case-17-time-based-auto-end.md` 与自评记录（方案型，非盲测）。
- **阻断分级不变**：属于走查检查项，不新增自动阻断门禁；发现的问题仍按严重度与 `walkthrough-audit` / `release-audit` 既有规则判定，确认前不改代码。
- **验证**：单测、标准自检、`devstd evolve` 与版本同步记录见 `evals/runs/2026-12-30-live-alive-time-window-v020/verification-log.txt`。

### 3.14 设计前置：方案/初版前先对标与体验建议（0.1.21+）

- **规则来源**：用户反馈“为什么方案设计时不能自动优化，非得初版完成后我手动输入‘请优化’才开始比较开源和其他进行优化”，于 2026-12-30 批准纳入 0.1.21；把 P 节从“SPEC 里的前置调研”前移到方案设计入口，避免“先做个初版/MVP/原型”被当成轻量探索绕过。
- **核心要求**：方案设计/初版/MVP/原型开始前先做同类参考与体验对标（GitHub 开源 + 抖音/其他平台/应用商店；至少 1 条可核查来源或如实写未执行/未核实原因，不编造）+ 功能性与操作体验建议（理由/证据、优先级、可观察验收标准、是否纳入本版），并把纳入/不采纳结论回流方案、范围、非目标与验收；**不得先写初版、等用户说“请优化”才补对比**。仅明确 L1 单点小修/单一 bug 可豁免 P 节。
- **入口落点**：`skills/product-brief/SKILL.md` 与 `templates/brief/PRODUCT-BRIEF.md`（新增“同类参考与体验对标（设计前置）”“功能性与操作体验建议（设计前置）”，替代原简单竞品表）；`templates/project/PROJECT.md` 与 `templates/ui/UI-SPEC.md`（新增第 0 节设计前置对标，`init_project.py` 生成骨架自带并输出 `[NEXT]` 提醒）；`templates/change/SPEC.md`（§2 标注设计前置，§2.3 要求是否纳入本轮并回流 §3/§4/§5）。
- **自动触发与路由**：根 `AGENTS.md` 首轮硬约束/自动触发/任务路由、`templates/project/AGENTS.md`（仅影响新建项目）与全局 `dev-standard` Skill 增加“先出方案/设计/初版/MVP/原型/先做出来看看”触发，不再等用户说“请优化”。
- **门禁强化**：`scripts/preflight.py` 检查 §2.1 至少 1 条可核查来源（链接/公开文档/内部可查位置）或如实未执行原因、§2.3 每条建议有明确是否纳入本轮结论、至少 1 条纳入或写明全部不采纳原因、§3/§4/§5 有实质内容（建议已回流目标/验收/方案）；新项目默认 `preflight: true` 与 `devstd check`/`verify --gate change` 的既有拦截保持，legacy 老项目仍按“不降级、手动 preflight”兼容（现有 6 个接入项目 SPEC 实测不误伤）。
- **评测与验证**：新增 `evals/cases/case-18-design-phase-benchmark.md` 与方案型自评记录（非盲测）；`evals/README.md` 同步为 18 个用例；单测、标准自检、`devstd evolve` 与版本同步记录见 `evals/runs/2026-12-30-design-phase-benchmark-v021/verification-log.txt`。

### 3.15 阶段收尾自动进化巡检与待确认草案（0.1.22+）

- **规则来源**：用户问“标准不会自动进化吗”并确认“阶段收尾自动跑 `devstd evolve`，有候选时自动生成待确认草案”；于 2026-12-30 批准纳入 0.1.22。目标是在不越过用户改规则的前提下，让标准在每次阶段收尾主动发现候选并给出可审阅草案。
- **脚本能力**：`scripts/evolve_check.py` 默认 `devstd evolve` 仍只读、不写文件；新增 `--drafts` 只在有候选时向 `experience/drafts/` 为每条候选写 `YYYY-MM-DD-CAND-xxx-<hash>.md` 待确认草案（状态 `pending-review`，同候选同日幂等、不覆盖已有草案；无候选不创建目录/文件）；草案含候选问题、建议动作、采纳/仅记录/不采纳决策项、最小验证命令与边界；不改 `CONSTITUTION.md` / `AGENTS.md` / `skills/` / `scripts/` / `VERSION` / 接入项目业务代码。
- **阶段收尾自动触发**：根 `AGENTS.md`（默认工作节奏/默认路由/任务路由/统一入口）、`templates/project/AGENTS.md`（仅新建项目）、`skills/checkpoint-retro/SKILL.md`（流程与完成条件）、`QUICKSTART.md`、全局 `dev-standard` Skill 规定每次交付/阶段结束/复盘自动运行 `devstd evolve --drafts` 并汇报候选摘要与草案路径；无候选也如实汇报“暂无新候选，未生成草案”。`scripts/devstd.py` USAGE 与转发支持 `--drafts`；草案不是生效规则，用户确认后才走“经验卡 → 评测回归 → 用户批准 → 新版本”。
- **评测与验证**：新增 `evals/cases/case-19-stage-end-evolve-drafts.md` 与方案型自评（18/20，非盲测）；`evals/README.md` 同步为 19 个用例；`tests/test_scripts.py` 新增草案写入/幂等/不改规则/CLI 测试与阶段收尾标记测试（总 58）；`standard_selfcheck.py` 纳入 case-19、19 个用例与 0.1.22 标记；验证日志见 `evals/runs/2026-12-30-stage-end-evolve-drafts-v022/verification-log.txt`。

### 3.16 界面自适应硬约束：UI-SPEC 第 3 节门禁与多视口测试模板（0.1.23+）

- **规则来源**：用户问“涉及到界面这块，无论是设计还是优化，会不会自动考虑屏幕自适应”，随后对“把界面自适应从流程要求升级为可验证的硬约束”建议回复「按建议搞」；于 2026-12-30 批准纳入 0.1.23。此前的设计前置、`UI-SPEC.md` 第 3 节与 `UI-QUALITY-CHECKLIST.md` C 节属于流程与走查要求，`preflight.py` 不解析 `UI-SPEC.md`，无法自动拦截矩阵为空或目标端缺失。
- **自动门禁（`scripts/doc_check.py` 新增 `check_ui_spec`）**：`doc_check.py` / `verify.py` / `devstd check` 的静态检查阶段会校验 `UI-SPEC.md`：`- 覆盖端：` 必须填写实际目标端（拒绝模板占位、“待填写/待补/TODO/TBD/待定”等）；必须存在 `## 3. 布局与自适应矩阵` 与 Markdown 表格；每条有效行必须完整填写「端 / 视口｜必须验证｜关键约束」（含占位或空格的行报错）；“覆盖端”声明的主要目标端（手机/平板、微信小程序、Android TV、Electron 桌面、Web/H5）必须能在有效行中找到对应行（“不适用”行不算覆盖）；声明“无界面（纯后端/CLI）/不适用”时须有“不适用 + 原因”的有效行。`standard` 项目缺少 `UI-SPEC.md` 报错；`legacy` 项目未放 `UI-SPEC.md` 不回溯强制（保留 4 个 legacy 无 UI-SPEC 项目现状）；一旦存在 `UI-SPEC.md` 即按同套规则校验。
- **模板与 profile**：`templates/ui/UI-SPEC.md` 的 `覆盖端` 改为 TARGET_PLATFORMS 必填占位，第 3 节加硬约束说明与 Web/H5 行；新增共享模板 `templates/ui/ADAPTIVE-TEST-PLAN.md`（视口/条件矩阵、自动化方式、必须断言、证据与未执行原因，覆盖手机 360/393/430、字体 1.3×/200%、安全区/键盘、平板折叠屏、Android TV 720p/1080p/4K 过扫描与焦点、Electron 最小窗口/100%125%150% DPI/深浅色、微信小程序 rpx/px/安全区、Web/H5）；3 个 profile 新增「多视口自适应测试模板」小节并更新版本示例；`UI-QUALITY-CHECKLIST.md` C 节、`walkthrough-audit`、`spec-change`、根/项目 `AGENTS.md`、`QUICKSTART.md` 与全局 Skill 接入。
- **兼容性与边界**：sample-desktop-app（Windows WPF 自定义 UI-SPEC）与 sample-mini-app（微信小程序自定义 UI-SPEC）实跑通过；demo-app、sample-gui-app、sample-app、sample-web-app 等 legacy 项目无 `UI-SPEC.md` 不报错；新项目仍由 `init_project.py` 生成 `UI-SPEC.md`（待填 TARGET_PLATFORMS 占位时被 `doc_check` 正确拦截，补全后才放行）。未改任何接入项目业务代码，不新增真实设备/模拟器自动化测试运行器；多视口实测仍按项目现有工具与用户许可执行，未执行写原因。
- **评测与验证**：新增 `evals/cases/case-20-ui-adaptive-gate.md` 与方案型自评（非盲测）；`evals/README.md` 同步为 20 个用例（0.1.24 起为 21 个，0.1.25 起为 22 个，0.1.26 起为 23 个）；`tests/test_scripts.py` 新增 UI-SPEC 门禁、模板/profile 标记与 init 占位拦截测试（0.1.23 时为 61 项，0.1.24 总 62 项，0.1.25 总 63 项，0.1.26 总 64 项）；`standard_selfcheck.py` 纳入 `ADAPTIVE-TEST-PLAN.md`、case-20、20 个用例与 0.1.23 标记；验证日志见 `evals/runs/2026-12-30-ui-adaptive-gate-v023/verification-log.txt`。

### 3.17 信息层级与去重：UI 设计/优化的必查项（0.1.24+）

- **规则来源**：用户问“整个标准里有没有关于信息重复或者泛滥的情况的检查和处理”，确认现行标准只在原则/走查记录中有“信息过载”的零散提及、没有专项检查项后回复「补」，批准最小方案：补进 `UI-QUALITY-CHECKLIST.md`、`walkthrough-audit/SKILL.md` 与 `templates/ui/UI-SPEC.md`，沿用既有走查/SPEC 流程，不新增自动门禁。
- **检查清单（`templates/audit/UI-QUALITY-CHECKLIST.md` 新增 A2 节）**：每屏明确主信息与单一主操作；同一核心信息（标题/总数/金额/状态/时间/主结果）只设一个权威展示位；卡片/列表项只保留主状态 + 必要支撑（至多 1–2 个次要元素），不堆叠重复徽标/标签/副标题/提示语；同一统计口径唯一且可追溯，不在统计卡、筛选条、分组头、空态、底部汇总重复；空态/加载/错误/无结果只出现一次原因 + 下一步动作；按钮/控件名称与说明、Tooltip、占位文案不重复；首屏不被重复说明、口号或次要指标挤占；仅不可逆/危险操作、费用/隐私/权限、法务等关键决策点允许重复警示且口径一致；问题记录类别增加“信息层级与去重”，明显重复/泛滥影响判断或挤占核心内容记 P1，轻微冗余记 P2。
- **走查技能（`skills/walkthrough-audit/SKILL.md`）**：把信息层级与去重列为界面质量“第六类”必查项（文案/信息架构走查必查），按 `UI-SPEC.md` §2.1 与清单 A2 核对，逐项标记 `通过/不通过/未执行/不适用`，先取证、交问题清单、用户确认后修复复测；完成条件从五类更新为六类。
- **UI-SPEC 模板（`templates/ui/UI-SPEC.md` 新增 §2.1）**：项目须写明每屏主信息/副信息/主操作、核心信息唯一展示位、允许重复警示的场景与统一口径（仅关键决策点）、已合并或下沉到详情/帮助的次要说明；缺失标“缺失，建议补建”。
- **自动触发与边界**：根/项目 `AGENTS.md`、`QUICKSTART.md` 与全局 `dev-standard` Skill 接入，界面设计/改版/优化时自动核对 `UI-SPEC.md` §2.1 与清单 A2，不新增自动阻断门禁，不替代既有发布审计或真实页面取证；关键决策点警示不可当普通冗余删除。
- **评测与验证**：新增 `evals/cases/case-21-info-hierarchy-dedup.md` 与方案型自评（18/20，非盲测）；`evals/README.md` 同步为 21 个用例；新增经验卡 `experience/inbox/2026-12-30-info-hierarchy-dedup.md` 并登记已采纳；`tests/test_scripts.py` 新增规则/模板/技能/case-21 标记测试（总 62 项）；`standard_selfcheck.py` 纳入 case-21、21 个用例与 0.1.24 标记；验证日志见 `evals/runs/2026-12-30-info-hierarchy-dedup-v024/verification-log.txt`。

### 3.18 信息去重联动防界面穿透回归（0.1.25+）

- **规则来源**：用户追问“只让检查信息重复/泛滥时，会不会自动检查因为改动可能引起的界面穿透问题”，确认 0.1.24 专项只写“沿用既有走查流程”、未在信息去重条目显式写明穿透联动后回复「补」，批准最小补法并做成 0.1.25。
- **联动要求（不新增自动门禁）**：信息去重/层级调整涉及卡片或列表结构、层叠顺序、弹层/抽屉/遮罩、吸底栏、路由切换、透明/占位区域或可点击区域变化时，必须同步按 `UI-QUALITY-CHECKLIST.md` D 节逐项复核受影响路径：下层仍不可点击、背景滚动锁正常、焦点不泄漏、无幽灵点击/误触、固定底栏不遮挡内容与安全区；记录受影响路径与结果，未涉及须写明依据，不能默认穿透“不适用”。
- **落点**：`templates/audit/UI-QUALITY-CHECKLIST.md` A2 节加注与复选项；`skills/walkthrough-audit/SKILL.md` 信息层级与去重条目内补“防界面穿透回归（0.1.25+）”；`templates/ui/UI-SPEC.md` §2.1 增加“去重/层级调整的影响面与防界面穿透回归”记录项；根/项目 `AGENTS.md`、`QUICKSTART.md` 与全局 `dev-standard` Skill 同步。
- **边界**：仍沿用走查 → 取证 → 问题清单 → 用户确认 → 修复复测流程，不新增自动阻断门禁；纯文案/数据调整不涉及层叠/点击/滚动结构时 D 节可标“不适用”，但须写依据。
- **评测与验证**：新增 `evals/cases/case-22-info-dedup-penetration-regression.md` 与方案型自评（18/20，非盲测）；`evals/README.md` 同步为 22 个用例；新增经验卡 `experience/inbox/2026-12-30-info-dedup-penetration-regression.md` 并登记已采纳；`tests/test_scripts.py` 新增规则/模板/技能/case-22 标记测试（总 63 项）；`standard_selfcheck.py` 纳入 case-22、22 个用例与 0.1.25 标记；验证日志见 `evals/runs/2026-12-30-info-dedup-penetration-regression-v025/verification-log.txt`。

### 3.19 术语与行为一致性：界面必查（0.1.26+）

- **规则来源**：用户遇到“片库 / 收藏 / 加入片库”几套词混用，核对现行标准仅零散覆盖“误导文案/内部术语不外露/A2 去重”，缺少统一术语表、名称→实际行为对照与名实不符处理原则；随后批准最小增补并做成 0.1.26。
- **检查清单（`templates/audit/UI-QUALITY-CHECKLIST.md` 新增 A3 节）**：同一用户可见概念跨页面/分段/按钮/菜单/空态/加载错误提示/Tooltip/长按右键/同步摘要/设置使用唯一权威名称；每个分段名、按钮名、状态词必须能对应真实字段、动作与结果，禁止名称承诺 A 实际只做 B；反馈/计数/空态/成功失败提示与真实行为一致；走查前列“用户可见术语 → 真实字段/动作/结果 → 涉及入口”对照并逐入口核对，未取证进“待确认”；处理原则优先收敛命名/文案，不为了名字新增数据模型，用户确实需要独立能力时单独立项；高频主路径或关键动作名实不符造成误解/误操作记 P1，局部旧文案漂移/低频入口不一致记 P2；G 节类别与 P1/P2 同步。
- **走查技能**：`skills/walkthrough-audit/SKILL.md` 把术语与行为一致性列为界面质量“第七类”必查项（0.1.26+，文案/入口/动作走查必查），走查前必须列出“用户可见术语 → 真实行为”对照；完成条件从六类更新为七类。
- **UI-SPEC 模板**：`templates/ui/UI-SPEC.md` 新增 §2.2「用户可见术语表」（概念、真实行为、权威名称、禁止使用的同义词/旧称、涉及入口、处理原则说明）；缺失标“缺失，建议补建”。
- **自动触发与边界**：根/项目 `AGENTS.md`、`QUICKSTART.md` 与全局 `dev-standard` Skill 接入，界面设计/改版/优化与走查自动生效；沿用走查 → 问题清单 → 用户确认 → 修复复测，**不新增自动阻断门禁**，不替代真实入口/字段/动作取证。
- **评测与验证**：新增 `evals/cases/case-23-term-behavior-consistency.md` 与方案型自评（18/20，非盲测）；`evals/README.md` 同步为 23 个用例；新增经验卡 `experience/inbox/2026-12-30-term-behavior-consistency.md` 并登记已采纳；`tests/test_scripts.py` 新增 A3/走查/UI-SPEC §2.2/入口/case-23 标记测试（总 64 项）；`standard_selfcheck.py` 纳入 case-23、23 个用例与 0.1.26 标记；验证日志见 `evals/runs/2026-12-30-term-behavior-consistency-v026/verification-log.txt`。

### 3.20 变更影响面判断：改前先判断已有功能与界面影响（0.1.27+）

- **规则来源**：用户问“标准里是否有修改是否会影响到已有功能和界面的判断及逻辑”。核对现行标准只有 `CONSTITUTION.md` 第六条（保护既有能力/共享模块回归）、`SCENARIO-EXPANSION.md` §8–§9（场景扩展影响面/旧场景回归）、`FUNCTIONAL-CHECKLIST.md` A5（基线/兼容/回滚）与 `UI-SPEC.md` §2.1/§7 的零散要求，普通功能/中改/L1 小修缺少统一的强制影响判断；随后用户回复「改」，批准最小增补并做成 0.1.27。
- **SPEC 模板（`templates/change/SPEC.md` 新增 `### 5.1 影响面判断（0.1.27+）`）**：轻量表格逐项写明是否影响已有功能/主路径、页面/入口/导航/共享组件、数据/接口/同步/权限/发布链路、其他端/兼容/回滚，以及受影响对象或不涉及依据；并列出旧功能/旧场景回归清单（至少覆盖受影响主路径；不涉及写“不涉及 + 依据”，不能留空或默认“不影响”）。
- **检查清单与 UI-SPEC 对齐**：`FUNCTIONAL-CHECKLIST.md` A5 改为“基线与影响面”，要求核对 SPEC §5.1/受影响已有功能/旧功能回归清单；`UI-SPEC.md` §7 变更记录要求写清受影响页面/入口/共享组件、引用 SPEC §5.1 回归项与验证证据；`UI-QUALITY-CHECKLIST.md` 走查前先核对影响面与变更记录；`skills/spec-change`、`skills/walkthrough-audit` 同步流程（L1 小修也写轻量影响判断）。
- **preflight 与兼容边界**：`scripts/preflight.py` 对存在 `### 5.1 影响面判断` 的 SPEC 检查表格行与旧功能回归清单是否留空（留空/缺回归项报错）；旧版 SPEC 未包含该节时仅输出 warning 不阻断，避免误伤既有项目；不新增独立自动阻断门禁，不引入基于 diff 的自动页面影响映射，仍沿用走查 → 问题清单 → 用户确认 → 修复复测。
- **自动触发与入口**：根/项目 `AGENTS.md`、`QUICKSTART.md`、全局 `dev-standard` Skill 接入；用户正常说改功能/优化界面/小修即自动先做影响面判断，无需说“评估影响面”。未执行或未取证仍写“未执行 / 待确认”。
- **评测与验证**：新增 `evals/cases/case-24-change-impact-analysis.md` 与方案型自评（18/20，非盲测）；`evals/README.md` 同步为 24 个用例；`tests/test_scripts.py` 新增 preflight 影响面空表拦截与 0.1.27 标记检查（总 66 项）；`standard_selfcheck.py` 纳入 case-24、24 个用例与 0.1.27 标记。

### 4. 标准自身进化

新经验先进入 `experience/inbox/`，经过 `evals/` 回归和用户批准后，才提升为规则或脚本。Agent 不得在无人批准时自动改写 `CONSTITUTION.md`、`AGENTS.md` 或提高规则强度。

## 目录

```text
AGENTS.md              Agent 最短入口
CONSTITUTION.md        原则与红线
VERSION                标准版本
profiles/              技术栈配置
skills/                技能工作流
templates/             项目、改动、雷达模板
radar/                 机会雷达数据源、人工投递与报告
scripts/               初始化、验证、产物审计等门禁
evals/                 评测用例与评分卡
experience/inbox/      经验收件箱（待评测）
experience/drafts/     evolve --drafts 自动生成的待确认草案（非生效规则）
CHANGELOG.md           版本记录
```

## 与 demo-app 的关系

- `demo-app` 是 1 号试验田和案例来源，不是本仓库的底座。
- 不迁移、不复制 demo-app 的代码和业务文档；只把可复用的模式提炼进本仓库。
- demo-app 通过一个很薄的 `AGENTS.md` 声明使用的标准版本；未获用户明确指令时，不打断其当前拆分/收口节奏，不执行真机、发版或更新通道操作。

## 与真实项目的关系

- `demo-app`（1 号试验田）：android-tv + electron-next，legacy 方式接入。
- `sample-app`（2 号试验田）：wechat-miniapp（UniApp + 微信云开发），legacy 方式接入，只加薄 `AGENTS.md` + `.devstandard.json`，不迁移旧文档、不改业务代码。

## 当前范围（v0.1.27）

已包含：

- 变更影响面判断（0.1.27）：`templates/change/SPEC.md` 新增 §5.1「影响面判断（0.1.27+）」表（已有功能/主路径、页面/入口/导航/共享组件、数据/接口/同步/权限/发布链路、其他端/兼容/回滚 + 不涉及依据 + 旧功能回归清单）；`FUNCTIONAL-CHECKLIST.md` A5「基线与影响面」与 `UI-SPEC.md` §7 变更记录对齐；`UI-QUALITY-CHECKLIST.md` 走查前核对；`spec-change`/`walkthrough-audit`/根与项目 `AGENTS.md`/`QUICKSTART.md`/全局 Skill 接入（L1 小修写轻量影响判断）；`preflight.py` 对存在 §5.1 但留空/缺回归清单报错，旧 SPEC 缺失仅 warning 不阻断；不新增独立自动阻断门禁；新增 `evals/cases/case-24-change-impact-analysis.md`；`tests/test_scripts.py` 扩充到 66 项
- 术语与行为一致性（0.1.26）：`UI-QUALITY-CHECKLIST.md` 新增 A3 节（统一权威术语、每个分段/按钮/状态词对应真实字段动作结果、禁止名称承诺 A 实际只做 B、走查前“用户可见术语 → 真实行为”对照、优先收敛命名不为了名字新增数据模型、高频主路径名实不符 P1/局部旧文案漂移 P2；G 节类别与 P1/P2 同步）；`walkthrough-audit` 列为 UI 走查第七类必查项并加走查前术语对照；`UI-SPEC.md` 新增 §2.2「用户可见术语表」；根/项目 `AGENTS.md`、`QUICKSTART.md` 与全局 Skill 接入；沿用走查/问题清单/用户确认/修复复测流程，不新增自动阻断门禁；新增 `evals/cases/case-23-term-behavior-consistency.md`；`tests/test_scripts.py` 扩充到 64 项
- 信息去重联动防界面穿透回归（0.1.25）：`UI-QUALITY-CHECKLIST.md` A2 节加注/复选项、`walkthrough-audit` 信息层级与去重条目内、`UI-SPEC.md` §2.1 同步要求；去重/层级调整涉及卡片或列表结构、层叠顺序、弹层/抽屉/遮罩、吸底栏、路由切换、透明/占位区域或可点击区域变化时，必须同步按 D 节复核防界面穿透并记录受影响路径与结果，未涉及须写依据、不能默认“不适用”；根/项目 `AGENTS.md`、`QUICKSTART.md` 与全局 Skill 接入；沿用走查/问题清单/用户确认流程，不新增自动门禁；新增 `evals/cases/case-22-info-dedup-penetration-regression.md`；`tests/test_scripts.py` 扩充到 63 项
- 信息层级与去重检查项（0.1.24）：`UI-QUALITY-CHECKLIST.md` 新增 A2 节（核心信息唯一权威展示位、卡片/列表不堆叠、统计口径唯一、空错态仅一次原因+下一步、按钮说明/Tooltip 不重复、首屏不被冗余信息挤占、仅关键决策点允许重复警示、项目 §2.1 规则；类别与 P1/P2 同步）；`walkthrough-audit` 列为 UI 走查第六类必查项；`UI-SPEC.md` 新增 §2.1「信息层级与去重规则」；根/项目 `AGENTS.md`、`QUICKSTART.md` 与全局 Skill 接入；沿用既有走查/问题清单/用户确认流程，不新增自动门禁；新增 `evals/cases/case-21-info-hierarchy-dedup.md`；`tests/test_scripts.py` 扩充到 62 项
- 界面自适应硬约束（0.1.23）：`doc_check.py` / `verify.py` 校验 `UI-SPEC.md` 第 3 节 `布局与自适应矩阵`（`覆盖端` 实际目标端、完整矩阵行、目标端覆盖与不适用原因，占位/待定/缺行阻断静态门禁；`standard` 缺文件报错、`legacy` 无文件不回溯）；`templates/ui/UI-SPEC.md` 加 TARGET_PLATFORMS 必填占位与 Web/H5 行；新增 `templates/ui/ADAPTIVE-TEST-PLAN.md` 多视口自适应测试模板并接入 3 个 profile、`UI-QUALITY-CHECKLIST` C 节、`walkthrough-audit`、`spec-change`、根/项目 `AGENTS.md`、`QUICKSTART.md` 与全局 Skill；新增 `evals/cases/case-20-ui-adaptive-gate.md`；`tests/test_scripts.py` 扩充到 61 项
- 阶段收尾自动进化巡检与待确认草案（0.1.22）：`devstd evolve --drafts` 有候选时只在 `experience/drafts/` 生成待确认草案（`pending-review`，幂等不覆盖、无候选不建文件、不改规则/门禁/VERSION/业务代码）；默认 `devstd evolve` 保持只读；根/项目 `AGENTS.md`、`checkpoint-retro`、`QUICKSTART.md`、全局 Skill 接入阶段收尾自动触发；新增 `evals/cases/case-19-stage-end-evolve-drafts.md` 与方案型自评；`tests/test_scripts.py` 扩充到 58 项
- 设计前置：方案/初版前先对标与体验建议（0.1.21）：`product-brief`、`PRODUCT-BRIEF.md`、`PROJECT.md`、`UI-SPEC.md` 第 0 节、`SPEC.md` §2、根/项目 `AGENTS.md`、全局 Skill 与 `QUICKSTART.md` 前移设计前置对标；`preflight.py` 检查来源可核查、建议是否纳入本轮、至少 1 条纳入或全部不采纳原因、§3/§4/§5 回流；新增 `evals/cases/case-18-design-phase-benchmark.md` 与方案型自评；`tests/test_scripts.py` 扩充到 56 项
- 时间窗自动判定与实时活性兜底（0.1.20）：`live-alive` 经验卡经用户批准并入 `walkthrough-audit`、`UI-QUALITY-CHECKLIST`（B/E）、`FUNCTIONAL-CHECKLIST` B3、根入口与快速使用卡；新增 `evals/cases/case-17-time-based-auto-end.md` 与方案型自评记录；`devstd evolve` 识别“不采纳 / 已归档”经验登记并在文本/JSON 输出计数；`tests/test_scripts.py` 扩充到 54 项
- 只读进化巡检 `devstd evolve`（0.1.19）：新增 `scripts/evolve_check.py` 与 `devstd evolve [--json]`，只读汇总待评估/未登记经验卡、评测缺口用例、文档一致性提示与接入项目反馈线索；所有候选均标 `Advisory` 且 `blocking: false`，不写文件、不改规则/业务代码、不阻断开发或发布；根入口、`QUICKSTART.md`、`templates/project/AGENTS.md`（仅影响新建项目）、全局 Skill 与 README 同步；`tests/test_scripts.py` 扩充到 53 项
- 安全审查与阻断分级（0.1.18）：新增 `skills/security-audit/SKILL.md`、`templates/audit/SECURITY-AUDIT.md`、`evals/cases/case-16-security-audit.md`；根 `AGENTS.md`、项目模板、全局 Skill、`QUICKSTART.md`、`release-audit`、`spec-change`、`README.md` 与 demo-app `AGENTS.md` 接入自动触发；明确只读审计、证据分级、P0/P1/P2、仅现有硬红线/已配置门禁失败可直接阻断、P1/P2 默认 `Advisory` 不阻断、发布红线无豁免、确认前不改代码；`standard_selfcheck.py` 纳入技能/模板/case-16/16 个用例/安全审查与阻断分级标记检查，`tests/test_scripts.py` 扩充到 52 项
- 首轮硬约束与新旧项目路由（0.1.17）：根 `AGENTS.md`、项目 `AGENTS.md` 模板、全局 `dev-standard` Skill、`spec-change` 与 `QUICKSTART.md` 顶部新增首轮硬约束——任何开发任务第一行必须 `[route] L0/L1/L2` 判级；新项目先走机会雷达/产品简报并 `devstd init` 建标准骨架后再写代码；老项目 / legacy（如 demo-app）没有 `specs/` 或未启用 `preflight` 也不得跳过 P 节调研/集合讨论/确认 SPEC/手动 preflight，根目录遗留 `SPEC.md` 不是标准 SPEC 目标；只让分析也要给标准下一步，不得直接问“要不要直接改 P0/P1”；demo-app `AGENTS.md` 同步落地并内置带 `--exclude` 的备份命令（避开约 13GB `desktop-release` 等构建产物）；`tests/test_scripts.py` 扩充到 51 项
- 默认开发模式与开箱入口（0.1.16）：所有软件开发任务默认按本标准执行（用户无需记触发词/流程/命令）；根 `AGENTS.md` 增加默认开发路由与阶段完成给 1 条下一步建议；全局 `dev-standard` Skill 描述放宽并写入用户长期偏好；`devstd` 无参数显示标准版本 + 全部接入项目 + 每个项目下一步（`--help` 才显示完整帮助）；`$HOME\dev\dev-standard` 加入用户 PATH（改前备份原 PATH）；`tests/test_scripts.py` 扩充到 50 项
- 版本同步与全量检查（0.1.15）：`devstd sync-version [<项目>|--all]` 默认 dry-run 预览、`--write` 同步 `.devstandard.json` 与 `AGENTS.md` 版本声明（只改两处版本行，写失败回滚，写入后静态复核）；`devstd check --all [--mode feature|scenario]` 汇总全部接入项目静态/文档检查与按需 preflight（不执行项目测试）；`tests/test_scripts.py` 扩充到 49 项；`sample-app` 试点启用 `preflight` 门禁；经验卡与验证记录同步
- 快速使用卡与统一入口（0.1.14）：`QUICKSTART.md` 一页速查；`scripts/devstd.py` 薄封装（`status`/`init`/`adopt`/`backup`/`check`/`verify`/`preflight`/`coverage`/`doc`/`radar`）；`status --all` 自动发现接入项目；`devstd.cmd`/`devstd.ps1` 包装；README 文档分工表 + 项目 `AGENTS.md` 模板精简 + 全局 Skill 项目清单自动发现；`tests/test_scripts.py` 扩充到 45 项；经验卡与验证记录同步
- 备份失败错误处理与回滚清理（0.1.13）：`scripts/backup_project.py` 将备份根/备份目录创建、Git 调用与备份写入的 `OSError` 统一包装为 `BackupError`；失败时清理未完成备份目录并删除本次新建的本地备份 tag（保留既有 tag）；`scripts/adopt_project.py` 备份失败输出 `[FAIL]`+`[NEXT]` 并零写入；`tests/test_scripts.py` 扩充到 36 项；修复经验卡 `2026-12-30-backup-failure-injection.md` 已采纳；版本声明同步
- 防跳过 preflight 与 changed-lines 覆盖率（0.1.12）：`scripts/preflight.py`（feature/scenario 两种模式，核对已确认 SPEC/场景检查表与 P 节真实填写、版本一致性，退出码 0/1）+ `scripts/coverage_check.py`（lcov / Cobertura XML / JaCoCo XML，git diff 统计 changed lines，生产源码/测试路径规则、缺失文件按 0 计、JSON 报告）；`verify.py` 接入 `"preflight": true` 拦截（`--allow-no-preflight` 显式豁免）与 `--coverage-report`/`--coverage-base`/`--coverage-min`（报告 `preflight`/`coverage` 字段）；新项目模板默认启用 preflight；`tests/test_scripts.py` 扩充到 25 项（新增 preflight、coverage、doc_check、init_project、artifact_audit、feature_radar、loop_guard 行为测试）；`spec-change`/`scenario-expansion`/`release-audit`/`test-standard`、项目模板、TEST-PLAN、3 个 profile、PRODUCT-BRIEF/评分卡模板同步；case-15、评测运行记录、经验卡与试点版本声明同步；不改业务代码/不 push/不发版
- 应用场景扩展（0.1.11）：`skills/scenario-expansion/SKILL.md`（目标匹配/证据/能力缺口/档位 A–D/非目标/影响面/验收/回归）+ `templates/change/SCENARIO-EXPANSION.md`；根入口与项目模板自动触发，product-brief/spec-change/SPEC 模板接入，case-14
- 测试标准（0.1.10）：`skills/test-standard/SKILL.md`（四层测试模型、变更类型→最低测试要求、回归测试、用例设计、覆盖率、证据字段、flaky/测试债、豁免规则）+ `templates/audit/TEST-PLAN.md`；`verify.py` 支持 `type`/`required_for`、`--gate change|release`、`--only/--skip`、`--json-report`、`--allow-empty`、`--allow-no-test`；3 个 profile 补齐测试命令与类型；`spec-change`/`release-audit`/`walkthrough-audit`/`checkpoint-retro`/`adopt-project` 与模板接入；`tests/test_scripts.py` 与 case-13
- 已有项目自动接入与升级改造（0.1.9+）：短触发词“接入标准”= 备份 → 薄接入 → 静态门禁 → 只读基线审计 → 出改造清单并停下；`scripts/backup_project.py`（Git bundle/备份 tag/工作区包/未提交补丁/manifest/RESTORE）+ `scripts/adopt_project.py`（默认 dry-run、`--write` 先备份后落盘、幂等、已有配置默认拒绝覆盖、旧版本未 `--force` 返回提示、接入后静态自检、保留命令 type/required_for 并提示未纳入的 test/smoke 脚本）+ `skills/adopt-project` + `templates/audit/BASELINE-AUDIT.md`；已接入项目重复触发“接入标准”不重复写入/不追加块/不重复备份
- 接入项目自动触发：新项目根 `AGENTS.md` 自动生效，用户无需标准提示词；笼统“增加新功能”先问清目标；会话未加载时“按标准做”恢复；全局 `dev-standard` Skill 描述同步
- 性能 / 稳定性 / 泄漏层：`templates/audit/PERFORMANCE-STABILITY-CHECKLIST.md`（性能目标与基线/回归阈值、性能优化、崩溃/ANR/弱网/生命周期/长稳、内存与资源泄漏、敏感数据运行时与发布物泄漏、问题记录与结论）；对应测试标准 L4，接入 FUNCTIONAL C6、spec-change、walkthrough-audit、release-audit、SPEC/RELEASE-AUDIT、3 个 profile 与项目模板
- 3 个技术栈 profile（Android/TV、Electron + Next.js、微信小程序），各自带 `defaults.json` 默认门禁（含 type/required_for 与测试命令）与性能/稳定性/泄漏平台检查建议
- 10 个核心工作流技能：机会雷达、产品简报、规格驱动改动、**功能雷达**、真实用户走查、发布审计、检查点复盘、**测试标准**、**应用场景扩展**、**安全审查**；另有 **`adopt-project`**（已有项目接入与升级改造）
- 评测协议与 24 个基准用例（case-01～24）
- 功能性验收层：`templates/audit/FUNCTIONAL-CHECKLIST.md`（P 新增功能前置：同类项目调研/集合讨论/功能性与操作体验建议；A–F 完整性/正确性/数据/跨端/证据分级/回归闭环）+ `templates/change/SPEC.md` 前置调研与验收章节
- 走查取证与反证规则：判定“不通过/缺失/无入口”前必须真实入口全文取证、区分正常路径与兜底分支、排查替代实现、至少两种独立证据交叉确认；静态结论标“代码级（未实测）”；未完成取证线索只进 `WALKTHROUGH-REPORT.md` 的“待确认”区（不进入问题清单）
- UI 质量层：`templates/ui/UI-SPEC.md`（视觉 Token、§2.1 信息层级与去重规则/影响面记录、§2.2 用户可见术语表、§7 变更记录影响页面/入口/共享组件与验证证据、自适应与操作便利性规范；第 3 节矩阵受 `doc_check.py`/`verify.py` 静态门禁校验）+ `templates/ui/ADAPTIVE-TEST-PLAN.md`（多视口自适应测试模板）+ `templates/audit/UI-QUALITY-CHECKLIST.md`（视觉规范/A2 信息层级与去重及防穿透回归/A3 术语与行为一致性/界面优化/自适应/防界面穿透/操作便利性检查项；走查前核对 SPEC §5.1 影响面与 UI-SPEC §7）
- 项目/改动/雷达模板，以及功能雷达模板 `FEATURE-WATCHLIST.json`、`FEATURE-CANDIDATE.md`
- Python 门禁脚本：新项目初始化（按 profile 预填门禁 + 生成 UI-SPEC/观察清单）、统一验证（gate/JSON 报告/空命令拦截/测试类命令检查/豁免/preflight/覆盖率核对）、防跳过 preflight、changed-lines 覆盖率核对、产物防泄漏审计、文档一致性检查、通用功能雷达（GitHub Releases/RSS/Atom + 快照 diff）、循环保护、标准自检（含测试标准/模板/脚本/用例与既有检查防丢失）与 `tests/test_scripts.py` 脚本单元测试
- 首份机会雷达真实样张

暂不包含：

- 全平台自动爬虫（抖音/小红书/知乎等先半自动或人工投喂）
- 豆包全局 Skill 安装（等 2–3 个项目验证后再考虑）
- 可视化工作台/Web UI
- 无人值守的自动立项、自动改规则和自动发版