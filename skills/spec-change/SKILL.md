---
name: spec-change
description: 规格驱动的功能开发流程。用于新功能、中等以上改动、跨端改动或任何需要先想清楚再写代码的任务；新增功能/中改必须先做同类项目调研、多角色集合讨论与功能/操作体验优化建议，再写 SPEC、实施、按功能性清单验证、更新状态和检查点。
---

# Spec Change（规格驱动改动）

## 何时使用

- 新功能、跨模块改动、跨端改动、数据结构/同步/发布链路改动。
- **方案设计 / 初版 / MVP / 原型也先做设计前置**：用户说“先出个方案 / 初版 / MVP / 原型 / 先做出来看看 / 别搞太重”时，先完成 P 节最小可行的同类参考对标（GitHub 开源 + 抖音/其他平台；至少 1 条可核查来源或如实写未执行原因）与功能/操作体验建议，把纳入/不采纳结论连同方案交给用户确认，再写初版代码；不得先出初版、等用户说“请优化”才补对比。只有已明确的 L1 单点小修/单一 bug 可豁免 P 节，但仍须判级并记录豁免原因。
- **老项目 / legacy 不降级**：即使项目没有 `specs/` 目录或 `.devstandard.json` 未启用 `preflight`，L2 优化/中改也必须新建 `specs/<YYYYMMDD>-<short-name>/SPEC.md` 并手动运行 `preflight.py`；根目录遗留 `SPEC.md` 不是标准 SPEC 目标。用户只说“看看怎么优化 / 怎么改”时，先诊断并给出 P 节调研/集合讨论/SPEC 的下一步，不得跳过流程直接改代码或直接问“要不要直接改 P0/P1”。
- 已有应用根据最终目标新增/扩展应用场景：先读 `skills/scenario-expansion/SKILL.md` 并填 `templates/change/SCENARIO-EXPANSION.md`；A 档（仅文案/说明）不走完整 SPEC，B/C 档拆成本流程的 SPEC，D 档（目标用户/核心任务/商业模式变化）先回 `product-brief` 重评估；不得跳过场景目标匹配直接按普通功能加。
- 预计改动超过 2 个文件，或涉及用户可见行为变化。
- 小修/单点明确 bug 可直接修复，但仍要验证；小修可只核对受影响的功能验收条目，但须先做轻量影响面判断（是否影响已有功能/页面/共享组件，不涉及写依据），不强制跑完整 P 节。任何开发任务回复第一行仍必须先写 `[route] L0/L1/L2：<理由>` 判级（含只读分析与优化建议）。
- 改动涉及权限、信任边界、敏感数据、发布物、依赖或网络/同步安全时，联动 `skills/security-audit/SKILL.md` 与 `templates/audit/SECURITY-AUDIT.md`；只读审查默认不改代码，仅现有硬红线或已配置门禁失败可直接阻断，P1/P2 默认建议不阻断。

## 流程

### 1. 建立 change（新增功能/中改先做前置调研与集合讨论）

在项目 `specs/<YYYYMMDD>-<short-name>/SPEC.md` 写规格，模板：`templates/change/SPEC.md`。

**P 节前置（新增功能/中改必填，小修写“不适用 + 原因”）**：按 `templates/audit/FUNCTIONAL-CHECKLIST.md` 的 P 节执行。P 节是**方案设计/初版的输入**，不是初版后的优化附件——写原型/MVP 代码前完成，不等用户说“请优化”。用户只说“增加新功能”或直接描述功能目标，**不需要**自己说出标准名或下面这句固定提示词；接入项目的 `AGENTS.md` 自动生效后，Agent 必须自动按本句要求执行：

> 集合讨论，并结合目前 GitHub 上开源和抖音/其他平台相关类似项目，给出功能性和操作体验角度的优化建议。

- **同类项目调研**：GitHub 开源 + 抖音/其他平台类似项目，记录名称、来源链接或可核查来源、检索日期、版本/范围、功能做法、操作体验做法、可借鉴/不采用及原因。核实不了或网络不可用写“未执行/未核实”，不编造来源、数据或评论；不照搬许可不兼容代码。已有 `product-brief.md` / `UI-SPEC.md` 设计前置对标时引用其路径，并把关键行/结论补入 §2.1。
- **集合讨论**：至少从产品/功能、架构/数据、体验/操作、QA/发布等视角讨论，记录共识、分歧、取舍、本轮不采纳/非目标/冻结项。
- **功能性与操作体验建议**：分别给功能性和操作体验两类建议；每条含理由/证据、优先级 P0/P1/P2、可观察验收标准、是否纳入本轮（preflight 会检查纳入结论）。
- **结论回流**：采纳项进入 SPEC 的目标/非目标/验收标准/方案；未采纳项保留原因，不写成目标；若全部不纳入，在 §2.2 写明本轮不采纳/非目标/冻结项及理由。

SPEC 必须包含：

- 背景与证据（来自 product brief、issue 或用户原话；若属于场景扩展，写明 `SCENARIO-EXPANSION.md` 路径、档位判断与目标匹配结论）
- 前置调研与集体讨论（P 节结论）
- 目标与非目标
- 用户故事与可观察验收标准（含边界、数据/恢复、跨端差异）
- 功能性验收对照（`FUNCTIONAL-CHECKLIST.md`，写明按影响范围核对 A–F）
- 影响面判断（0.1.27+，使用 §5.1 影响面判断表）：已有功能/主路径、页面/入口/导航/共享组件、数据/接口/同步/权限/发布链路是否受影响；不涉及写依据，不能留空；列出受影响对象与旧功能回归清单（至少受影响主路径）；小修在任务/变更记录轻量写明
- 风险与回滚
- 验证计划（命令/手动步骤，未执行的写明“未执行”；按 `skills/test-standard/SKILL.md` 写明测试矩阵：层级/对象/用例/命令/期望/证据级别，覆盖率目标，bug 修复须有回归测试；测试计划/报告模板：`templates/audit/TEST-PLAN.md`）
- 性能、稳定性与泄漏验收（适用时：按 `templates/audit/PERFORMANCE-STABILITY-CHECKLIST.md` 写清性能目标/基线、稳定性、内存/资源泄漏、敏感数据泄漏的验收项与测量方法；不适用写“不适用 + 原因”）
- 任务拆分（每步可独立验证）

### 2. 对齐

- 涉及产品方向、不可逆改动、发布、真机：等用户确认。
- 需求存在冲突时先问，不自行扩大范围。
- 先交 SPEC/调研与建议清单，用户确认后再改代码。

### 3. 实施

- **改业务代码前运行防跳过 preflight**：`python $HOME\\dev\\dev-standard\\scripts\\preflight.py --project <dir>`（核对已确认 SPEC 与 P 节调研/集合讨论/功能与操作体验建议是否真实填写；场景扩展先 `--mode scenario`）。未通过先补齐/确认，不得直接改代码；新项目 `.devstandard.json` 启用 `preflight` 时 `verify --gate change|release` 也会自动拦截（显式 `--allow-no-preflight` 需写明理由并记录）。
- 已有项目升级改造/中改或高风险跨文件改动前，先确认有可回滚备份/检查点（没有则运行 `scripts/backup_project.py --project <dir>`；备份失败中止），再开始修改。
- 只改 SPEC 范围内的内容；发现需要扩大范围，先更新 SPEC 并说明。
- 遵守项目红线与 profile 检查表。
- 大文件拆分只做纯重构，不混逻辑改动。
- 改动过程中发现的新问题记录到 `ISSUES.md` 或 deferred 列表，不静默扩大任务。

### 4. 验证

- 按 `skills/test-standard/SKILL.md` 设计并执行测试：至少运行 `scripts/verify.py --project <dir> --run --gate change --json-report <path>`（纯文档/配置类改动才可用 `--allow-no-test` 并记录豁免）；bug 修复先写能复现的回归测试（红）再修复通过（绿）；新增功能/中改填写 `templates/audit/TEST-PLAN.md`（测试矩阵、通过/失败/跳过、覆盖率、flaky/测试债、证据级别）。原 `scripts/verify.py --project <dir> --run` 仍可手动执行，但不替代 gate。若有真实覆盖报告（lcov / Cobertura XML / JaCoCo XML），运行 `scripts/coverage_check.py --project <dir> --report <file> --base <ref> --min 70` 或给 verify 加 `--coverage-report <file> --coverage-base <ref> --coverage-min 70`，把 changed lines 结果写入 TEST-PLAN；没有报告写“未测量 + 原因”，不得伪造覆盖率。
- 按 SPEC §5.1 影响面判断和验收标准逐条核对；新增功能/中改对照 `templates/audit/FUNCTIONAL-CHECKLIST.md` 的 A–F（A5 先核对受影响已有功能/旧功能回归清单）按影响范围逐项核对，标注证据级别（已实测 / 代码级未实测 / 未执行）。涉及界面/导航/文案改动时继续走 `walkthrough-audit`（人工走查作为 L3/L4 证据，不能替代可自动化的 L1/L2）；涉及界面设计或优化时同步填写项目 `UI-SPEC.md` 第 3 节「布局与自适应矩阵」、§7「变更记录」（引用 SPEC §5.1 的影响页面/入口/共享组件与回归项）与 `templates/ui/ADAPTIVE-TEST-PLAN.md`（`doc_check.py` / `verify.py` 会校验 UI-SPEC 覆盖端与矩阵行，缺项/占位阻断静态门禁）；涉及长列表、媒体、网络/同步、存储/缓存、后台任务、数据库、权限/日志/埋点或发版时，按 `templates/audit/PERFORMANCE-STABILITY-CHECKLIST.md` 核对性能目标/基线、稳定性、内存/资源泄漏与敏感数据泄漏，未实测写“未执行”，不编造指标。
- 失败时先诊断：日志、进程、依赖、端口、锁、假设；同一错误 2 次修复无效就停下汇报。
- 在 `SPEC.md` 末尾填写“验证记录”：实际运行的命令、真实结果、功能验收清单结论、未验证项。

### 5. 收尾

- 更新 `STATE.md`（完成/进行中/下一步/阻塞）。
- 需要时写 `checkpoints/<YYYY-MM-DD>-<name>.md`（模板 `templates/checkpoints/CHECKPOINT.md`）。
- 更新 `DECISIONS.md`（做了新的架构/产品取舍时）。
- 需要时把通用经验写入 `$HOME\dev\dev-standard\experience\inbox\`。
- 未经用户明确要求：不提交推送远程、不发版、不真机安装、不部署生产。

## 完成定义（DoD）

- [ ] 已有项目升级改造/高风险改动前已完成备份或有可回退检查点（备份失败未写入）
- [ ] 改业务代码前已通过 `preflight.py`（默认 feature；场景扩展先 `--mode scenario`）；未通过未开始实现，豁免已记录理由
- [ ] 若属于应用场景扩展：已填 `SCENARIO-EXPANSION.md`，目标匹配/证据/能力缺口/档位/非目标/影响面明确；A 档不写完整 SPEC，B/C 档缺口已拆入 SPEC，D 档已重走 `product-brief`
- [ ] 新增功能/中改：SPEC 已在方案设计/初版前包含同类项目调研（含可核查来源或如实未执行原因）、集合讨论、功能/操作体验建议与是否纳入本轮结论，并回流目标/验收/方案（不是初版后或用户说“请优化”才补）
- [ ] SPEC §5.1 影响面判断已填写（不涉及写依据、不能留空）；受影响已有功能/页面/入口/共享组件已列旧功能回归清单并按影响范围验证
- [ ] SPEC 中验收标准全部满足或有明确未完成说明
- [ ] 按影响范围核对功能性验收清单，缺陷与边界清楚，证据级别标注完整
- [ ] 适用范围内已按 `PERFORMANCE-STABILITY-CHECKLIST.md` 核对性能目标/回归、稳定性、内存/资源泄漏与敏感数据泄漏；未执行/不适用有明确原因
- [ ] 已按 `skills/test-standard/SKILL.md` 执行最低测试要求：`verify.py --run --gate change` 真实运行（或记录 `--allow-no-test` 豁免）；bug 修复有回归测试；`TEST-PLAN.md`/轻量记录已填，失败/跳过/未执行与 flaky/测试债如实记录
- [ ] 验证命令有真实结果记录
- [ ] 无新增敏感信息/密钥进入仓库或产物
- [ ] 升级改造/跨模块大改已有可回退检查点或备份记录（备份失败未开始写入）
- [ ] 项目状态文档已刷新
- [ ] 未验证项和遗留风险已写给用户
