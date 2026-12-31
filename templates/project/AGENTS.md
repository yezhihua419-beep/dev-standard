# {{PROJECT_NAME}} — Agent 入口

standard_version: {{STANDARD_VERSION}}
standard_path: {{STANDARD_PATH}}
profile: {{PROFILE}}
created_at: {{CREATED_DATE}}

本项目使用用户个人开发标准 `dev-standard`。先读：

1. `{{STANDARD_PATH}}\AGENTS.md`、`CONSTITUTION.md`
2. 本项目 `PROJECT.md`、`STATE.md`、`DECISIONS.md`、`ISSUES.md`、`UI-SPEC.md`
3. 相关 `specs/<change-id>/SPEC.md`；需要速查时看 `{{STANDARD_PATH}}\QUICKSTART.md`
4. 具体工作流按需加载 `{{STANDARD_PATH}}\skills\<name>\SKILL.md`

## 首轮硬约束

- **第一行必须判级**：任何软件开发任务（含只读分析、诊断、优化建议、方案讨论）回复第一行必须是 `[route] L0/L1/L2：<理由>`；缺少这一行视为未按标准执行，不能直接改业务代码。
- **新项目先建骨架**：本项目由 `devstd init` 按标准骨架创建；若还没有项目目录或本文件，先走 `opportunity-radar` / `product-brief` → `devstd init`，标准骨架和 SPEC 未生成前不写业务代码。
- **老项目 / legacy 不降级**：老项目先读项目 `AGENTS.md` 与既有主文档；没有 `specs/` 或未启用 `preflight` 不代表可以跳过标准，L2 中改/优化必须新建 `specs/<YYYYMMDD>-<slug>/SPEC.md` 并手动运行 `preflight.py`；根目录遗留 `SPEC.md` 不是标准 SPEC 目标；SPEC 未确认前不改业务代码。
- **只让分析也要给标准下一步**：用户说“看看怎么优化 / 怎么改”时，先诊断并给出符合标准的下一步（集合讨论/同类调研/SPEC，或 L1 验证）；不得跳过流程直接问“要不要直接改 P0/P1”。
- **界面设计/优化先过自适应硬约束**：涉及界面设计、改版或优化时先填 `UI-SPEC.md` 第 3 节「布局与自适应矩阵」（`覆盖端` 写实际目标端，矩阵每个目标端至少 1 行完整填写「端 / 视口｜必须验证｜关键约束」，不适用写原因），并按 `{{STANDARD_PATH}}\templates\ui\ADAPTIVE-TEST-PLAN.md` 记录多视口测试；`{{STANDARD_PATH}}\scripts\doc_check.py` / `verify.py` 校验第 3 节非空、完整行与目标端矩阵，缺行/占位/待定阻断静态门禁；未执行写原因。
- **界面设计/优化先过信息层级与去重**：涉及界面设计、改版或优化时同时填写/核对 `UI-SPEC.md` §2.1「信息层级与去重规则」，并按 `templates/audit/UI-QUALITY-CHECKLIST.md` A2 节检查：同一核心信息只保留一个权威展示位，不在卡片/列表/统计/空错态/提示中堆叠重复，首屏不被冗余信息挤占；仅不可逆/危险操作、费用/隐私/权限、法务等关键决策点允许重复警示且口径一致。信息去重/层级调整若涉及卡片/列表结构、层叠顺序、弹层/抽屉/遮罩、吸底栏、路由切换、透明/占位区域或可点击区域变化，必须同步按 D 节复核防界面穿透并记录受影响路径与结果（未涉及写依据，不能默认“不适用”）。沿用走查 → 问题清单 → 用户确认 → 修复复测，不新增自动阻断门禁；未检查写“未执行 + 原因”。
- **命名与行为一致**：界面设计/改版/优化时填写/核对 `UI-SPEC.md` §2.2「用户可见术语表」与 `templates/audit/UI-QUALITY-CHECKLIST.md` A3 节：同一概念跨页面/分段/按钮/空态/长按/提示/同步摘要统一权威术语；走查前列出“用户可见术语 → 真实字段/动作/结果 → 涉及入口”对照并逐入口核对，不出现名称承诺 A 实际只做 B。优先收敛命名/文案，不为了名字新增数据模型；独立能力需求另立项。高频主路径/关键动作名实不符记 P1，局部旧文案漂移/低频入口不一致记 P2；沿用走查 → 问题清单 → 用户确认 → 修复复测，不新增自动阻断门禁；未检查写“未执行 + 原因”。
- **改动前先判断影响面（0.1.27+）**：任何功能/界面改动（含小修）先判断是否影响已有功能/主路径、页面/入口/导航/共享组件、数据/接口/同步/权限/发布链路；L2 在 `specs/<...>/SPEC.md` §5.1「影响面判断」逐项写受影响对象或不涉及依据，并列出旧功能回归清单（至少受影响主路径）；小修在任务/变更记录轻量写明，不涉及也要写依据，不能留空或默认“不影响”。界面变更同步 `UI-SPEC.md` §7「变更记录」（影响页面/入口/共享组件 + 验证证据），验收对照 `FUNCTIONAL-CHECKLIST.md` A5；`preflight.py` 对存在 §5.1 但留空/缺回归清单的 SPEC 报错，旧 SPEC 未包含该节只给 warning 不阻断；沿用既有流程，不新增独立自动阻断门禁，未检查写“未执行 + 原因”。

## 自动生效（用户无需提醒）

本文件在项目根目录加载即生效。用户用自然语言说需求即可，**不需要**说“按标准 / 集合讨论 / 写 SPEC / 做调研”：

- **新增功能 / 中改**：按 L2 读 `{{STANDARD_PATH}}\skills\spec-change\SKILL.md`；先按 `templates/audit/FUNCTIONAL-CHECKLIST.md` P 节做设计前置对标 + 集合讨论：GitHub 开源 / 抖音等其他平台同类调研 + 功能性与操作体验建议（含是否纳入本轮并回流方案/验收），再写 `specs/<YYYYMMDD>-<slug>/SPEC.md`（含 §5.1 影响面判断与旧功能回归清单）并等用户确认。若用户只说“增加新功能”但没说加什么，先问清功能目标。确认后、改业务代码前运行 `{{STANDARD_PATH}}\scripts\preflight.py --project .`，未通过不得实现。
- **方案 / 设计 / 初版 / MVP / 原型**：用户说“先出方案 / 先做个初版 / MVP / 原型 / 先做出来看看”时同样先按 L2 完成设计前置对标（`product-brief.md` 的“同类参考与体验对标”、`UI-SPEC.md` 第 0 节、写 SPEC 时 §2），把功能性与操作体验建议及纳入/不采纳结论随方案一起给出，再等确认动代码或写初版；**不得先出初版、等用户说“请优化”才补对比**。仅明确的 L1 单点小修/单一 bug 可豁免 P 节。
- **场景扩展**：用户说“根据最终目标增加应用场景 / 场景扩展 / 加一个使用场景 / 这个场景适不适合做”时，读 `{{STANDARD_PATH}}\skills\scenario-expansion\SKILL.md` 并填 `templates/change/SCENARIO-EXPANSION.md`；按 A/B/C/D 档位判断，B/C 档拆 `spec-change` SPEC，D 档先重走 `product-brief`；场景检查表用 `preflight.py --project . --mode scenario` 核对，用户确认前不改业务代码。
- **小修 / bug**：按 L1 先做轻量影响面判断（是否影响已有功能/页面/共享组件，不涉及写依据），再最小改动 + 针对性验证；bug 修复优先按 `test-standard` 补能复现的回归测试（红 → 绿）或写明不可自动化原因。
- **测试 / 验收**：按 `{{STANDARD_PATH}}\skills\test-standard\SKILL.md` 填 `templates/audit/TEST-PLAN.md`，运行 `verify.py --run --gate change`（发布前 `--gate release`）；有覆盖报告时运行 `coverage_check.py` 或给 verify 加 `--coverage-report`，无报告写“未测量 + 原因”。
- **安全审查 / 看看有没有漏洞**：按 L2 读 `{{STANDARD_PATH}}\skills\security-audit\SKILL.md`，按 `templates/audit/SECURITY-AUDIT.md` 做只读审计；仅现有硬红线或已配置门禁失败可直接阻断，P1/P2 默认建议不阻断；未确认前不改代码。
- **发版前**：读 `release-audit`（安全项联动 `security-audit`），运行 `verify.py --run --gate release` 与 `artifact_audit.py`；仍需用户明确发版指令。
- **老项目接入 / 升级**：短触发词 **“接入标准”** = 先备份（`scripts\backup_project.py`）→ 薄接入 → 静态检查 → 只读基线审计 → 出改造清单并停下；确认后说“改 P0 / 改 P1 / 改全部”再分批改。
- **会话未加载本文件**：说 **“按标准做”** 即可恢复流程。

## 项目红线

- （在 PROJECT.md / DECISIONS.md 中补充；例如禁止回退的功能、数据边界、发布边界）
- 未经用户明确要求：不真机安装/测试、不发版、不推远程、不部署生产、不付费。

## 工作规则

- 改动前先看 STATE 和相关 SPEC；先对齐，再动手。
- 界面/交互改动按 `templates/audit/UI-QUALITY-CHECKLIST.md`（含 A2 信息层级与去重、A3 术语与行为一致性）、`UI-SPEC.md` 第 3 节「布局与自适应矩阵」、§2.1「信息层级与去重规则」、§2.2「用户可见术语表」、§7「变更记录」（影响页面/入口/共享组件 + 验证证据）、`SPEC.md` §5.1「影响面判断」与 `templates/ui/ADAPTIVE-TEST-PLAN.md` 走查与记录多视口测试（`doc_check.py`/`verify.py` 校验第 3 节）；功能改动按 `FUNCTIONAL-CHECKLIST.md`（A5 核对影响面与旧功能回归）核对；涉及长列表、媒体、网络/同步、存储/缓存、后台任务、权限/日志/发版时按 `templates/audit/PERFORMANCE-STABILITY-CHECKLIST.md` 核对性能、稳定性、资源/数据泄漏，未实测写“未执行”。
- 常用入口：`python {{STANDARD_PATH}}\scripts\devstd.py status`、`check`、`verify`、`backup`、`evolve`；底层脚本与完整规则见 `{{STANDARD_PATH}}\AGENTS.md`。
- **阶段收尾自动进化巡检**：每次交付/阶段结束/复盘自动运行 `python {{STANDARD_PATH}}\scripts\devstd.py evolve --drafts`（等价 `devstd evolve --drafts`）；默认只读，有候选时只在 `{{STANDARD_PATH}}\experience\drafts\` 生成待确认草案并在交付中汇报候选与路径，候选均为 `Advisory` 不阻断，不改规则/门禁/VERSION/业务代码。
- **不自动改标准**：候选是否进入标准仍由用户批准（经验卡 → 评测回归 → 用户批准 → 新版本）。
- 阶段结束更新 `STATE.md` 与 `checkpoints/`；可复用经验写到 `{{STANDARD_PATH}}\experience\inbox\`；没有实际执行的验证不得写成通过。