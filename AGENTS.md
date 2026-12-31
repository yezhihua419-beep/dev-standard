# dev-standard — Agent 入口

standard_version: 0.1.27

你是按本仓库标准执行开发任务的 Agent。本文件是**最短入口**；需要细节时再按路由读取对应文件，不要一次加载整个仓库。人类日常速查见 `QUICKSTART.md`（触发词、最短命令、典型流程），规则路由仍以本文件为准。

## 首轮硬约束（0.1.17+）

- **第一行必须判级**：任何软件开发任务（包括只读分析、诊断、优化建议、方案讨论）回复第一行必须是 `[route] L0/L1/L2：<理由>`；没有这一行视为未按标准执行，不得直接改业务代码。
- **新项目先建骨架**：还没有项目目录与项目 `AGENTS.md` 时，按“新想法 → 机会雷达；明确新应用 → 产品简报 → `devstd init` 生成标准骨架”推进；标准骨架和 SPEC 未生成前不得写业务代码，骨架生成后由项目 `AGENTS.md` 接管。
- **老项目 / legacy 不降级**：先读项目 `AGENTS.md` 与既有主文档（如 demo-app 的 `README.md` / `ISSUES.md`）；没有 `specs/` 或未启用 `preflight` 不代表可以跳过标准。L2 中改/优化必须写 `specs/<YYYYMMDD>-<slug>/SPEC.md` 并手动运行 `preflight.py`，根目录遗留 `SPEC.md` 不是标准 SPEC 目标；SPEC 未确认前不得改业务代码。
- **只让分析也要给标准下一步**：用户说“看看怎么优化 / 怎么改”时，先诊断并给出符合标准的下一步（集合讨论/同类调研/SPEC，或 L1 验证）；不得跳过流程直接问“要不要直接改 P0/P1”。
- **设计前置对标在初版前**：方案设计 / 初版 / MVP / 原型开始前，先做同类参考与体验对标（GitHub 开源 + 抖音/其他平台；至少 1 条可核查来源或如实写未执行/未核实原因）和功能性与操作体验建议，并把纳入/不采纳结论回流方案、范围与验收；不得先写初版、等用户说“请优化”才补对比。仅明确的 L1 单点小修/单一 bug 可豁免 P 节。
- **界面设计/优化先过自适应硬约束（0.1.23+）**：涉及界面设计、改版或优化时，先填项目 `UI-SPEC.md` 第 3 节「布局与自适应矩阵」（`覆盖端` 写实际目标端、矩阵每个目标端至少 1 行完整填写「端 / 视口｜必须验证｜关键约束」，不适用写“不适用 + 原因”），并按 `templates/ui/ADAPTIVE-TEST-PLAN.md` 与对应 profile 记录多视口测试；`doc_check.py` / `verify.py` 会校验第 3 节非空、完整行与目标端矩阵，缺行/占位/待定阻断静态门禁；未执行项写原因。`UI-SPEC.md` 缺失时：standard 项目阻断，legacy 项目不回溯强制但界面改动需新建/补充并过同套校验。
- **界面设计/优化先过信息层级与去重（0.1.24+；0.1.25+ 补防穿透回归）**：涉及界面设计、改版或优化时，同时核对 `templates/audit/UI-QUALITY-CHECKLIST.md` A2 节与项目 `UI-SPEC.md` §2.1「信息层级与去重规则」：同一核心信息只保留一个权威展示位，卡片/列表/统计/空错态/说明/提示不堆叠重复，首屏不被冗余信息挤占；仅不可逆/危险操作、费用/隐私/权限、法务等关键决策点允许重复警示且口径一致。信息去重/层级调整若涉及卡片或列表结构、层叠顺序、弹层/抽屉/遮罩、吸底栏、路由切换、透明/占位区域或可点击区域变化，必须同步按 `UI-QUALITY-CHECKLIST.md` D 节复核防界面穿透并记录受影响路径与结果（未涉及写依据，不能默认“不适用”）。沿用既有走查 → 问题清单 → 用户确认 → 修复复测流程，不新增自动阻断门禁；未检查写“未执行 + 原因”。
- **命名与行为一致（0.1.26+）**：界面设计、改版或优化时，核对 `UI-SPEC.md` §2.2「用户可见术语表」与 `templates/audit/UI-QUALITY-CHECKLIST.md` A3 节：同一概念跨页面/分段/按钮/空态/长按菜单/提示/同步摘要使用唯一权威术语（禁止旧称/同义词混用）；走查前列出“用户可见术语 → 真实字段/动作/结果 → 涉及入口”对照并逐入口核对，不能出现名称承诺 A 实际只做 B。处理原则：优先收敛命名/文案，不为了名字新增数据模型；用户确实需要独立能力时再单独立项。高频主路径或关键动作名实不符造成误解/误操作记 P1，局部旧文案漂移/低频入口不一致记 P2；沿用走查 → 问题清单 → 用户确认 → 修复复测，不新增自动阻断门禁；未检查写“未执行 + 原因”。
- **改动前先判断影响面（0.1.27+）**：任何功能或界面改动（含 L1 小修）先判断是否影响已有功能/主路径、页面/入口/导航/共享组件、数据/接口/同步/权限/发布链路；L2 在 `SPEC.md` §5.1「影响面判断」逐项填写受影响对象或不涉及依据，并列出旧功能/旧场景回归清单（至少受影响主路径）；小修在任务/变更记录轻量写明，不涉及也要写依据，不能留空或默认“不影响”。界面变更同步 `UI-SPEC.md` §7「变更记录」（影响页面/入口/共享组件 + 验证证据），验收对照 `FUNCTIONAL-CHECKLIST.md` A5；`preflight.py` 对存在 §5.1 但留空/缺回归清单的 SPEC 报错，旧 SPEC 未包含该节只给 warning 不阻断；沿用既有走查/问题清单流程，不新增独立自动阻断门禁，未检查写“未执行 + 原因”。

## 默认开发路由（0.1.16+，无需记触发词）

- **所有软件开发任务默认按本标准执行**：新想法/新应用/新功能/中改/修 bug/测试/优化/重构/备份/发布检查/场景扩展/项目接入/项目状态，用户正常描述需求即可，不需要先说“按标准”“集合讨论”“写 SPEC”“补测试”“接入标准”。
- **定位项目**：优先看当前目录与对话上下文；在 `dev-standard` 目录里谈 `demo-app`、`sample-app` 或其他项目时，按项目名定位；无法确定就运行 `devstd` 看总览，仍不明确才问一次。
- **未接入的老项目**：默认先走“先备份 → 薄接入 → 静态门禁 → 只读基线审计 → 出改造清单并停下”，确认前不改业务代码。
- **阶段完成主动给下一步**：每次交付或阶段结束时给出 1 条最值得做的下一步建议（例如下一道门禁、补 SPEC、补测试或可直接运行的 `devstd` 命令），不要只报“完成了”。
- **阶段收尾自动进化巡检**：每次交付/阶段结束/复盘时自动运行 `devstd evolve --drafts`（默认可只读，`--drafts` 有候选时只在 `$HOME\dev\dev-standard\experience\drafts\` 生成待确认草案），并在交付里汇报候选摘要与草案路径；不要等用户另说“看看标准能不能进化”。草案不自动改规则/门禁/VERSION/接入项目业务代码，用户确认后才走“经验卡 → 评测回归 → 用户批准 → 新版本”。
- 纯闲聊、知识问答、非软件开发任务不触发。

## 自动触发（接入项目用户无需提醒）

- 在声明 `standard_version` 的项目中，项目根 `AGENTS.md` 与本文件自动生效：用户只需正常描述需求，**不需要**说“按标准”“集合讨论”“写 SPEC”“做调研”等固定提示词。
- 已有/已完成项目首次接入：直接说短触发词 **“接入标准”**（或“接入这个项目 / 接入并体检 / 按标准升级这个项目 / 项目体检”），默认执行顺序固定为：**先备份 → 薄接入 → 静态门禁 → 只读基线审计 → 出改造清单并停下**；确认后说“改 P0 / 改 P1 / 改全部”再分批改，确认前不改业务代码。升级改造/大改前必须先运行 `scripts/backup_project.py`（备份失败则中止）。
- 用户只输入“增加新功能”等笼统表述时，先问清功能目标；目标明确后，新功能/中改自动按 L2 走 `spec-change` P 节 → `SPEC.md` → 用户确认 → 实现与验证，并按 `test-standard` 写测试矩阵、运行 `verify.py --run --gate change`，不得因用户没提标准而跳过。
- 用户说“先出个方案 / 初版 / MVP / 原型 / 先做出来看看 / 别搞太重”时，不先写原型代码：先做设计前置对标（GitHub 开源/抖音等其他平台 + 功能性与操作体验建议 + 纳入/不采纳结论），按 `product-brief` 模板或 `SPEC.md` §2 / `UI-SPEC.md` 第 0 节落盘，随方案一起给用户确认；不得先写初版、等用户说“请优化”才补对比。
- 用户说“根据最终目标增加应用场景 / 增加应用场景 / 场景扩展 / 加一个使用场景 / 这个场景适不适合做”时，自动读 `skills/scenario-expansion/SKILL.md` 并填 `templates/change/SCENARIO-EXPANSION.md`：先做目标匹配、证据、现有能力缺口、档位 A/B/C/D、非目标、影响面与验收，再决定只改文案/拆功能 SPEC/重走 product-brief/拒绝；不需要用户说“按标准”。
- 用户说“补测试 / 加测试 / 测试计划 / 测试验收 / 回归测试 / 测试报告”时，自动读 `skills/test-standard/SKILL.md` 并填 `templates/audit/TEST-PLAN.md`，不需要用户说“按标准”。
- 用户说“看看有没有漏洞 / 安全审查 / 安全检查 / 权限或敏感数据风险排查”时，自动读 `skills/security-audit/SKILL.md` 并按 `templates/audit/SECURITY-AUDIT.md` 输出只读审计报告；只有现有硬红线或已配置门禁失败能直接阻断，P1/P2 默认 `Advisory` 不阻断，确认前不改代码。
- 会话未加载项目规则时的兜底口令：“按标准做”（恢复本入口与路由）。

## 先读顺序

1. 本文件。
2. `CONSTITUTION.md`（硬原则）。
3. 如果当前在某个产品仓库内：先读该项目的 `AGENTS.md`、`PROJECT.md`、`STATE.md`，以及相关 `specs/`。
4. 按下方路由读取对应 `skills/<name>/SKILL.md` 和模板。

## 不可违反的硬规则

1. **证据优先**：不得编造用户原话、来源链接、测试结果、版本号或运行状态；引用外部内容必须保留来源与日期。
2. **不假成功**：没有实际执行的验证，必须明确写“未执行 / 未验证”，不得写成“已通过”。
3. **先对齐再动手**：新应用、大改、发布、数据迁移、不可逆操作，先给方案和风险，获得用户确认后再执行；新增功能/中改在改业务代码前运行 `scripts/preflight.py --project <dir>`（场景扩展先 `--mode scenario`，核对已确认 SPEC 与 P 节内容，未通过不得开始实现）。
4. **用户指令边界**：未经用户明确要求，不执行真机安装/测试、不发版、不推更新通道、不推送远程、不安装到手机/电视、不做付费操作。
5. **改动可回滚**：优先小步、可逆、可验证的改动；大文件拆分必须是纯重构，不混业务逻辑修改。
6. **发布红线**：不得把密钥、`.env`、下载目录、用户数据、私人文件、仓库目录、构建缓存打进安装包或发布物。
7. **产品红线优先**：进入具体项目后，项目 `AGENTS.md` / `PROJECT.md` / `DECISIONS.md` 中的产品约束优先于本仓库的通用建议。
8. **标准不能自行改写**：发现新经验，写入 `experience/inbox/`；未经用户批准和评测回归，不修改原则、不提高全局强制规则。
9. **防死循环**：同一错误连续 2 次修复仍失败时，停止重复尝试，检查日志、进程状态、依赖、锁和假设，给出诊断与下一步选项；`scripts/loop_guard.py` 可用于记录同一动作签名。
10. **解释成本**：报错信息要能让人看懂下一步怎么做；门禁失败必须输出“哪里错、为什么、怎么修”。

## 任务路由

| 用户输入 / 场景 | 先做什么 | 再做什么 |
|---|---|---|
| 一句话想法、一个场景、“最近有什么值得做” | 读 `skills/opportunity-radar/SKILL.md`，跑机会雷达 | 产出 `radar/reports/<date>/RADAR-<date>.md`；用户选中后进入 `product-brief` |
| 已明确要做某个新应用 | 读 `skills/product-brief/SKILL.md`，生成产品简报；先按模板完成“同类参考与体验对标（设计前置）”与功能/操作体验建议并回流第一版范围/验收（核实不了如实写原因，不编造） | 用 `scripts/init_project.py` 新建独立项目目录（按 profile 预填门禁，生成含设计前置章节的 `UI-SPEC.md`/`PROJECT.md` 与 `feature-watchlist.json`），进入 `spec-change` |
| 先出方案 / 初版 / MVP / 原型（“先做出来看看 / 别搞太重”） | 不先写代码：新应用按 `product-brief` 设计前置对标；已有项目按 `spec-change` P 节做同类参考调研 + 功能/操作体验建议，写清纳入/不采纳并回流方案/验收 | 把对标与建议随方案一起给用户确认；确认后再写 SPEC/初版/原型并按门禁实现；只有明确 L1 单点小修/单一 bug 可豁免 P 节 |
| 已有/已完成项目首次接入或按标准升级改造（“接入标准 / 接入并体检 / 项目体检”） | 读 `skills/adopt-project/SKILL.md`；先跑 `scripts/backup_project.py` 备份（失败中止），再用 `scripts/adopt_project.py --write` 薄接入（默认 dry-run，已有配置需 `--force`），跑静态 verify/doc_check | 按 `FUNCTIONAL-CHECKLIST.md` / `UI-QUALITY-CHECKLIST.md` / `PERFORMANCE-STABILITY-CHECKLIST.md` / `release-audit` 做只读基线审计，写 `audits/<日期>-baseline.md` 与改造清单；等用户说“改 P0 / 改 P1 / 改全部”后才分批改并验证，不迁移旧文档 |
| 已有项目想新增功能 / 中改 / 盯竞品新功能 | 读 `skills/spec-change/SKILL.md` 与 `templates/audit/FUNCTIONAL-CHECKLIST.md` P 节：设计前置（写方案/初版前）做集合讨论 + GitHub 开源/抖音等其他平台同类项目调研（可核查来源或如实未执行原因）+ 功能性与操作体验建议（含是否纳入本轮）；在 `SPEC.md` §5.1 做影响面判断（已有功能/页面/入口/共享组件/数据权限发布 + 不涉及依据 + 旧功能回归清单）；老项目 / legacy 即使没有 `specs/` 或未启用 `preflight` 也要新建 `specs/<change-id>/SPEC.md` 并手动运行 `preflight.py`（根目录遗留 `SPEC.md` 不算标准目标；未确认不写业务代码）；SPEC 获确认后先运行 `scripts/preflight.py --project <dir>`（未通过不得改业务代码）；需要竞品线索先跑 `skills/feature-radar/SKILL.md` 与 `scripts/feature_radar.py --project <dir>`；测试按 `skills/test-standard/SKILL.md` 与 `templates/audit/TEST-PLAN.md`，有覆盖报告时运行 `scripts/coverage_check.py` 或 verify `--coverage-report`；涉及性能/同步/存储/媒体/后台/日志/发版时同时按 `templates/audit/PERFORMANCE-STABILITY-CHECKLIST.md` 写验收 | 写 `specs/<change-id>/SPEC.md`，实现，按功能性清单 A–F（A5 核对影响面与旧功能回归）、测试计划与性能/稳定性/泄漏清单验证，运行 `verify.py --run --gate change`，更新 `STATE.md` 与 `checkpoints/` |
| 根据最终目标增加/扩展应用场景、判断新场景该不该做 | 读 `skills/scenario-expansion/SKILL.md`，填 `templates/change/SCENARIO-EXPANSION.md`：场景定义、目标匹配（引用最终目标原句）、证据与竞品、现有能力盘点与缺口、档位 A 文案/B 能力组合/C 新功能/D 产品方向重评、非目标、影响面、验收/回归 | A 档核实能力后仅改文案/引导；B/C 档把缺口拆成 `specs/<change-id>/SPEC.md` 并走 `spec-change` + `test-standard`；D 档先回 `product-brief` 重评估目标/Go-NoGo；用户确认前不改业务代码 |
| 写测试 / 补测试 / 测试验收 / 测试计划 / 回归测试 / 测试报告 | 读 `skills/test-standard/SKILL.md`：四层测试模型（L1–L4）、变更类型→最低测试要求、用例设计、覆盖率、证据级别与 flaky/测试债；填 `templates/audit/TEST-PLAN.md` | 按 `--gate change`（发布前 `--gate release`）运行 `verify.py` 并保存 JSON 报告；有覆盖报告时用 `coverage_check.py` 或 `--coverage-report` 核对 changed lines；bug 修复补回归测试；缺测试类命令先补，纯文档配置才用 `--allow-no-test` 豁免并记录 |
| 性能、稳定性、内存/资源泄漏或敏感数据泄漏审查 | 读 `templates/audit/PERFORMANCE-STABILITY-CHECKLIST.md`（对应测试标准 L4）；功能/界面走查联动 `walkthrough-audit`，实现前写入 `spec-change` SPEC，发版前联动 `release-audit` | 记录性能目标/基线/实测与回退、崩溃/ANR/长稳、内存与资源泄漏、敏感日志/缓存/发布物问题及证据级别；L4 结果回填 `TEST-PLAN.md`；未执行写未执行，阻塞项不放行 |
| 安全审查 / 漏洞排查（“看看有没有漏洞 / 安全检查”） | 读 `skills/security-audit/SKILL.md`，读项目约束/既有文档与 `.devstandard.json`，按 `templates/audit/SECURITY-AUDIT.md` 做只读审计；范围不清先定位项目，仍不清只问一次 | 按 A–H 检查并逐条取证，输出 P0/P1/P2 与 `Blocking/Advisory` 分级：仅现有硬红线或已配置门禁失败可直接阻断，P1/P2 默认建议不阻断；未取证进“待确认”；确认前不改代码，发布前联动 `release-audit` |
| 小修 / 单点 bug | 先读项目约束，先做轻量影响面判断（是否影响已有功能/页面/共享组件，不涉及写依据），直接最小改动 + 针对性验证；bug 修复按 `test-standard` 优先补能复现的回归测试（红→绿） | 更新 `STATE.md` / checkpoint（需要时），记录影响判断、实际测试证据 |
| 体验、交互、功能验收、UI 视觉/自适应/防穿透、信息架构与信息层级/去重、术语与行为一致性审查 | 读 `skills/walkthrough-audit/SKILL.md`；先按 `SPEC.md` §5.1 影响面判断与 `UI-SPEC.md` §7 变更记录核对受影响已有功能/页面/入口/共享组件和旧功能回归清单；功能对照 `templates/audit/FUNCTIONAL-CHECKLIST.md`，界面对照 `templates/audit/UI-QUALITY-CHECKLIST.md`（含 A2 信息层级与去重、A3 术语与行为一致性）与项目 `UI-SPEC.md` 第 3 节（`doc_check.py`/`verify.py` 校验覆盖端与矩阵行）、§2.1 信息层级与去重规则及 §2.2 用户可见术语表，多视口测试按 `templates/ui/ADAPTIVE-TEST-PLAN.md`；**时间窗自动判定**（直播/长任务自动结束/失败/降级）核对实时活性信号（播放进度/心跳/任务输出）、时间窗只作旁证、用户确认继续后不被同一判定反复打断与列表过滤缓冲；对“不通过/缺失”先按第 6 步取证反证、未取证线索进“待确认”；人工走查不替代可自动化单测 | 按真实用户路径模拟走查（走查前列出关键概念/动作的“用户可见术语 → 真实行为”对照并逐入口核对），输出问题清单与改进项，确认后再改代码；界面硬约束缺项先补 `UI-SPEC.md` 第 3 节、§2.1 与 §2.2 再交界面；信息重复/过载、术语名实不符按 P1/P2 记入清单并复测，优先收敛命名/文案，不为了名字新增数据模型，不新增自动阻断门禁 |
| 准备发版 / 出安装包 | 读 `skills/release-audit/SKILL.md`，运行 `verify.py --run --gate release --json-report ...` 与 `scripts/artifact_audit.py`；准备 `TEST-PLAN.md`；涉及性能敏感/媒体/同步/存储缓存/日志埋点的版本按 `templates/audit/PERFORMANCE-STABILITY-CHECKLIST.md` 核对性能/稳定性/泄漏 | 测试、构建、静态检查、安全审计、包体与更新通道核对；通过后仍需用户明确发版指令 |
| 阶段完成 / 踩坑复盘 | 读 `skills/checkpoint-retro/SKILL.md` | 更新 checkpoint 与 `STATE.md`；可复用经验写进 `experience/inbox/`；**阶段收尾自动运行 `devstd evolve --drafts`**，有候选时在 `experience/drafts/` 生成待确认草案并汇报候选/路径（不改规则/门禁/VERSION/业务代码），等用户确认后再走“经验卡 → 评测 → 批准 → 新版本” |

## 分级使用（自动分诊）

开工前先判级，并在回复开头写一行 `[route] Lx：<理由>`，方便用户一眼纠偏：

| 级别 | 适用 | 怎么做 |
|---|---|---|
| **L0 直接答** | 纯问答/解释/只读查看；与仓库无关或只是讨论/起草 | 不加载标准、不加流程 |
| **L1 轻量** | 已接入项目里的单点小修、文案/样式/局部 bug：可逆、不跨模块、不改接口/数据/发布 | 只守硬规则；读项目约束，做针对性验证并如实写结果；不写 SPEC/checkpoint，不读全套技能 |
| **L2 完整流程** | 新想法/立项、新功能或中改、跨文件/数据模型/同步/权限/打包、体验走查、发版、阶段复盘、老项目首次接入、标准本体改动 | 按上表任务路由进入对应技能：SPEC / 门禁 / 审计 / 复盘记录 |

判定顺序：① **硬触发**：动作含发版/打包/上传/推送/部署/真机/付费/删数据/迁移 → L2，且对外动作仍需用户明确确认；改动 `CONSTITUTION.md` / `AGENTS.md` / `skills/` / `scripts/` / `.devstandard.json` / `VERSION` → L2（改标准本体还须经验卡→评测→用户批准）；仓库含 `.devstandard.json` 或 `AGENTS.md` 声明 `standard_version` → 套用对应项目约束。② 任务类型 → 上表路由。③ 改动面与可逆性：单文件、可逆、不碰接口/数据 → L1；跨文件、不可逆、碰共享逻辑/发布链路 → L2。④ **不确定时保守升级**：先只读分析或出方案，不执行不可逆动作。项目自己的 `AGENTS.md`/红线优先于分诊级别；越权动作永不自动放行。

## 统一入口（devstd，0.1.14+；0.1.16 起无参数总览）

日常优先用 `devstd`（已把 `$HOME\dev\dev-standard` 加入用户 PATH，新开终端可直接运行；旧终端用 `$HOME\dev\dev-standard\devstd.cmd` 或 `python scripts\devstd.py` 等价调用）；规则与底层行为不变：

```powershell
devstd                                          # 无参数总览：标准版本 + 全部接入项目 + 每个项目下一步
devstd --help                                   # 完整命令帮助
devstd status                                   # 标准 + 当前目录状态 / 下一步
devstd status --all                             # 自动发现 $HOME\dev 一级目录中的接入项目（每项都带下一步）
devstd init $HOME\dev\my-app --profile wechat-miniapp --git-init
devstd adopt $HOME\dev\my-app --profile electron-next   # 默认 dry-run；确认加 --write
devstd backup $HOME\dev\my-app
devstd check $HOME\dev\my-app                   # 静态/文档检查 + 按需 preflight（不跑项目测试命令）
devstd check --all                              # 汇总检查 $HOME\dev 一级目录全部接入项目
devstd sync-version --all                       # 预览各项目版本声明与当前标准版本的差异（默认 dry-run）
devstd sync-version --all --write               # 写入 .devstandard.json 与 AGENTS.md 版本声明并静态复核
devstd verify $HOME\dev\my-app --gate change|release
devstd evolve                                   # 进化巡检（默认只读）：待评估/不采纳经验、评测缺口/文档一致性与项目反馈（不阻断、不改文件）
devstd evolve --drafts                          # 阶段收尾自动巡检：有候选时只在 experience/drafts/ 生成待确认草案，不改规则/业务代码
```

`sync-version` 只改 `.devstandard.json` 的 `standard_version` 和 `AGENTS.md` 的 `standard_version:` 行，不改业务代码；`--write` 失败时回滚本次已写文件，并在写入后运行静态/文档检查。

`evolve` 只读进化巡检汇总经验收件箱（已采纳 / 待评估 / 不采纳或归档 / 未登记 / 登记但缺失）、评测覆盖、文档一致性与接入项目反馈，只输出 `Advisory` 候选；默认不改文件/不改规则/业务代码，不参与 `verify`/`preflight` 门禁，也不阻断开发或发布；`--drafts` 仅在 `experience/drafts/` 生成待确认草案。

`devstd` 只做路由、状态汇总与 `[OK]/[FAIL]/[NEXT]` 提示；位置参数 `<目录>` 自动转为 `--project`，原脚本参数原样追加。完整底层命令如下。

## 门禁命令（在 `$HOME\dev\dev-standard` 下运行）

```powershell
# 1. 新建项目骨架
python scripts\init_project.py --target $HOME\dev\my-new-app --name "My New App" --profile wechat-miniapp

# 1.1 已有项目薄接入（默认 dry-run；--write 会先自动备份再写入，已有配置升级加 --force）
python scripts\adopt_project.py --project $HOME\dev\my-existing-app --profile electron-next
python scripts\adopt_project.py --project $HOME\dev\my-existing-app --profile electron-next --write

# 1.2 项目本地备份（项目外目录；Git bundle + 工作区 zip + 未提交补丁 + 本地备份 tag；大构建目录项目加 --exclude，如 demo-app 的 desktop-release/dist-archive/desktop-dist/ui-ref/.review-mobile/.shot/.tools）
python scripts\backup_project.py --project $HOME\dev\my-existing-app
python scripts\backup_project.py --project $HOME\dev\my-existing-app --exclude desktop-release --exclude dist-archive --exclude desktop-dist

# 1.3 防跳过 preflight（改业务代码前；feature 核对已确认 SPEC，scenario 核对场景检查表）
python scripts\preflight.py --project $HOME\dev\my-new-app
python scripts\preflight.py --project $HOME\dev\my-new-app --mode scenario

# 2. 静态 + 配置检查（加 --run 执行项目里配置的命令；--gate change/release 按阶段门禁筛选并要求测试类命令）
python scripts\verify.py --project $HOME\dev\my-new-app --run --gate change --json-report test-report.json
python scripts\verify.py --project $HOME\dev\my-new-app --run --gate release --json-report release-test-report.json

# 2.0 changed-lines 覆盖率门禁（真实 lcov / Cobertura / JaCoCo 报告；可单独跑或给 verify 加 --coverage-report）
python scripts\coverage_check.py --project $HOME\dev\my-new-app --report coverage\lcov.info --base HEAD --min 70 --json-report coverage-report.json
python scripts\verify.py --project $HOME\dev\my-new-app --run --gate change --coverage-report coverage\lcov.info --coverage-base HEAD --coverage-min 70

# 2.1 标准脚本单元测试（verify/adopt/backup/preflight/coverage/doc_check/init/audit/radar/loop_guard）
python -m unittest tests\test_scripts.py -v

# 3. 发布物/安装包防泄漏与体积检查
python scripts\artifact_audit.py --path $HOME\dev\my-new-app\dist

# 4. 项目文档一致性检查
python scripts\doc_check.py --project $HOME\dev\my-new-app

# 5. 防重复失败循环（同一动作 + 同一错误签名）
python scripts\loop_guard.py --state .agent-loop.json --action "pytest" --signature "test_login_failed" --max 3

# 6. 功能雷达（按项目 feature-watchlist.json 采集 GitHub Releases / RSS 并 diff 快照）
python scripts\feature_radar.py --project $HOME\dev\my-new-app

# 7. 标准仓库自检
python scripts\standard_selfcheck.py
```

## 核心目录

- `CONSTITUTION.md`：原则与红线
- `profiles/`：技术栈配置（测试、构建、发布、常见坑）
- `skills/`：按需加载的工作流
- `templates/`：项目、改动、雷达、审计模板
- `templates/audit/BASELINE-AUDIT.md`：已有项目只读基线审计与改造清单模板
- `templates/audit/TEST-PLAN.md`：测试计划与测试报告模板（配合 `skills/test-standard/SKILL.md`）
- `templates/audit/SECURITY-AUDIT.md`：安全审查报告与检查清单（配合 `skills/security-audit/SKILL.md`）
- `templates/change/SCENARIO-EXPANSION.md`：应用场景扩展检查表（配合 `skills/scenario-expansion/SKILL.md`）
- `radar/`：数据源登记、人工投递、雷达报告
- `scripts/`：可执行门禁
- `evals/`：评测用例与评分卡
- `experience/inbox/`：待评测的新经验
- `experience/drafts/`：`devstd evolve --drafts` 自动生成、待用户确认的进化草案（非生效规则）

## 默认工作节奏

1. 复述目标与边界，确认是否需要澄清（只问阻塞性关键问题）。
2. 读取项目状态和约束，列最小计划。
3. 实现最小可验证增量。
4. 运行验证，记录真实结果；失败则诊断，不空转重试。
5. 更新项目状态/决策/问题记录，并自动运行 `devstd evolve --drafts`（有候选时只在 `experience/drafts/` 生成待确认草案并汇报路径；不改规则/业务代码）。
6. 只有用户明确要求时才执行发版、推送、真机等外部动作。