# dev-standard 快速使用卡

> 日常使用先看这一页；规则细节按需再看 `AGENTS.md`、`CONSTITUTION.md`、`skills/<name>/SKILL.md`。标准版本以 `VERSION` 为准。

> **首轮硬约束（0.1.17+）**：任何开发任务回复第一行先给 `[route] L0/L1/L2：<理由>` 判级；**新项目先建骨架**（`product-brief` → `devstd init`）再写代码；**老项目 / legacy** 即使没有 `specs/` 或未启用 `preflight` 也不能跳过标准 SPEC 与手动 preflight；只说“看看怎么优化”时先诊断 + 给标准下一步，不会直接问“要不要直接改”。
>
> **安全审查（0.1.18+）**：“看看有没有漏洞”自动走 `security-audit` 只读审计并输出 `SECURITY-AUDIT.md`；仅现有硬红线或已配置门禁失败可直接阻断，P1/P2 默认建议不阻断，确认前不改代码。
>
> **时间窗自动判定（0.1.20+）**：直播/长任务等自动结束、失败或降级不能单凭固定时间窗下结论，须核对实时活性信号（播放进度/心跳/任务输出），时间窗只作旁证；用户点“继续观看/重试”后当前会话不被同一判定反复打断，列表过滤窗口留缓冲（`walkthrough-audit` / `UI-QUALITY-CHECKLIST` B、E 节）。
>
> **设计前置对标（0.1.21+）**：方案设计/初版/MVP/原型开始前先做同类参考与体验对标（GitHub 开源 + 抖音/其他平台，可核查来源或如实写未执行原因）与功能/操作体验建议，把纳入/不采纳结论回流方案、范围与验收；**不要等初版做完、用户说“请优化”才补对比**。仅明确 L1 单点小修/单一 bug 可豁免 P 节。
>
> **阶段收尾自动巡检（0.1.22+）**：每次交付/阶段结束/复盘自动运行 `devstd evolve --drafts`；有候选时只在 `$HOME\dev\dev-standard\experience\drafts\` 生成待确认草案并汇报候选摘要与路径，不改规则/门禁/VERSION/业务代码，仍需你确认后才进入新版本；默认 `devstd evolve` 仍只读不写文件。
>
> **界面自适应硬约束（0.1.23+）**：涉及界面设计/改版/优化时，`UI-SPEC.md` 第 3 节「布局与自适应矩阵」必须有实际 `覆盖端` 与每端至少 1 行完整的「端 / 视口｜必须验证｜关键约束」（不适用写原因）；`doc_check.py` / `verify.py` 会校验缺行、占位、待定并阻断静态门禁；多视口测试按 `templates/ui/ADAPTIVE-TEST-PLAN.md` 与对应 profile 填写。legacy 项目未放 `UI-SPEC.md` 不回溯强制，界面改动需新建/补充。
>
> **信息层级与去重（0.1.24+）**（0.1.25+ 补防穿透回归）：界面设计、改版或优化时，同时核对 `UI-SPEC.md` §2.1「信息层级与去重规则」与 `UI-QUALITY-CHECKLIST.md` A2 节：同一核心信息只保留一个权威展示位，不在卡片/列表/统计/空错态/提示中堆叠重复，首屏不被冗余信息挤占；仅危险/费用/隐私/法务等关键决策点允许重复警示且口径一致。信息去重/层级调整若涉及卡片/列表结构、层叠顺序、弹层/抽屉/遮罩、吸底栏、路由切换、透明/占位区域或可点击区域变化，必须同步按 D 节复核防界面穿透并记录受影响路径与结果（未涉及写依据，不能默认“不适用”）。沿用走查 → 问题清单 → 用户确认 → 修复复测，不新增自动阻断门禁；未检查写“未执行 + 原因”。
>
> **术语与行为一致性（0.1.26+）**：界面设计/改版/优化时核对 `UI-SPEC.md` §2.2「用户可见术语表」与 `UI-QUALITY-CHECKLIST.md` A3 节；走查前列出“用户可见术语 → 真实行为”对照（真实字段/动作/结果 + 涉及入口）并逐入口核对，确保同一概念使用权威术语、名称和行为一致，不把“收藏/加入片库/自动追更”等混用或写错。处理原则：优先收敛命名/文案，不为了名字新增数据模型，确需独立能力再单独立项；高频主路径名实不符记 P1，局部旧文案漂移记 P2；沿用走查 → 问题清单 → 确认 → 修复复测，不新增自动阻断门禁。
>
> **变更影响面判断（0.1.27+）**：任何功能/界面改动（含小修）先判断是否影响已有功能/主路径、页面/入口/导航/共享组件、数据/接口/同步/权限/发布链路；中改/新功能在 `SPEC.md` §5.1「影响面判断」逐项写受影响对象或不涉及依据，并列出旧功能回归清单（至少受影响主路径）；小修在任务/变更记录轻量写明。不涉及也要写依据，不能留空或默认“不影响”；界面变更同步 `UI-SPEC.md` §7 变更记录，验收核对 `FUNCTIONAL-CHECKLIST.md` A5；`preflight.py` 对存在 §5.1 但留空/缺回归清单的 SPEC 报错，旧 SPEC 未包含该节只给 warning 不阻断；不新增独立自动阻断门禁。

## 记住 4 句话（也可以都不记，直接说需求）

> 所有软件开发任务默认按本标准执行，不用背触发词或命令；下面只是常用说法示例。

1. **新项目**：说“做一个 xxx，用小程序 / 桌面 / TV profile”即可 → 产品简报（含设计前置对标与建议）→ 生成骨架 → UI-SPEC / 观察清单 → 写 SPEC。
2. **老项目接入**：说 **“接入标准”** → 备份 → 薄接入 → 静态检查 → 只读基线审计 → 出清单后停下；确认后说 **“改 P0 / 改 P1 / 改全部”**。
3. **已接入项目日常**：正常说需求，例如“给收藏列表加批量删除”“按最终目标增加应用场景”“补测试”“做完了检查一下”“先给我出个初版方案”；不需要说“按标准 / 集合讨论 / 写 SPEC / 请优化”。
4. **不想记命令**：直接运行 `devstd` 看标准版本、全部接入项目与每个项目的下一步；`devstd --help` 看完整帮助；会话没加载规则时说 **“按标准做”** 兜底。

## 场景对照表

| 你想做什么 | 你只需要说 | 会发生什么 |
|---|---|---|
| 一句话想法 / 找点子 | “帮我跑机会雷达” | 机会雷达 → 场景卡 → 产品简报 |
| 新建项目 | “按标准新建一个 xxx，profile=wechat-miniapp” | 产品简报（先做设计前置对标与建议）→ 生成骨架（含 UI-SPEC 第 0 节/PROJECT 对标表）→ 写 SPEC |
| 老项目首次接入 | “接入标准” | 先备份 → `.devstandard.json` + `AGENTS.md` 薄接入 → 静态检查 → 基线审计清单，不改业务代码 |
| 接入后开始改造 | “改 P0” / “改 P1” / “改全部” | 按清单分批改、验证、记录 |
| 新增功能 / 中改 | “给 xxx 增加功能：……” | 设计前置（写方案/初版前）：集合讨论 + GitHub 开源/抖音等其他平台对标 + 功能性与操作体验建议（含纳入/不纳入）→ SPEC（§5.1 影响面判断含已有功能/页面/共享组件影响与旧功能回归清单）→ 确认 → preflight → 实现 → 测试门禁 |
| 先出方案 / 初版 / MVP / 原型 | “先给我出个方案/初版，别搞太重” | 不先写代码：先对标 GitHub 开源/抖音等其他平台 + 给功能/操作体验建议与纳入结论 → 随方案确认 → 再写 SPEC/初版并过 preflight（仅 L1 小修/bug 可豁免 P 节） |
| 按最终目标扩展场景 | “按最终目标增加场景：……” | 场景扩展检查表 A/B/C/D 分档；B/C 档拆 SPEC；确认前不改代码 |
| 补测试 / 验收 | “补测试” / “做完了检查一下” | TEST-PLAN + `verify --gate change`；有覆盖报告时核对 changed lines |
| 界面设计 / 改版 / 优化 | “给这个页面做自适应优化” / “优化这个界面” | 先核对 `SPEC.md` §5.1 影响面判断与 `UI-SPEC.md` §7 变更记录（影响页面/入口/共享组件 + 旧功能回归）；再看 `UI-SPEC.md` 第 3 节（覆盖端 + 布局与自适应矩阵，`doc_check`/`verify` 静态门禁）、§2.1（信息层级与去重规则）与 §2.2（用户可见术语表）→ 按 `ADAPTIVE-TEST-PLAN.md` 与对应 profile 记录多视口测试 → 走查/实现（含 `UI-QUALITY-CHECKLIST` A2 信息重复与过载、A3 术语与行为一致性检查；走查前列“用户可见术语 → 真实行为”对照；去重/层级改动涉及层叠/弹层/吸底栏/路由/遮罩/点击区域时同步按 D 节复核防界面穿透并记录结果）；未执行写原因 |
| 安全审查 / 看看有没有漏洞 | “看看有没有漏洞” | `security-audit` 只读审计 + `SECURITY-AUDIT.md`；仅现有红线/已配置门禁失败可直接阻断，P1/P2 默认建议不阻断；确认前不改代码 |
| 发版前 | “发版前检查一下” | release audit + `verify --gate release` + `artifact_audit.py`；仍需你明确确认才发版 |
| 阶段完成 / 复盘 | “做完了 / 先记录” | 更新 `STATE.md`/检查点，并自动运行 `devstd evolve --drafts`；有候选时只在 `experience/drafts/` 生成待确认草案并汇报，不改规则/业务代码 |
| 看标准自身有哪些可进化候选（只读） | `devstd evolve` | 汇总待评估/未登记/不采纳归档经验、评测缺口、文档一致性与项目反馈线索；只给 `Advisory` 建议，不改规则、不阻断（`--drafts` 才写待确认草案） |
| 单独备份 | “先备份一下” | 项目外备份（bundle + 工作区 zip + 补丁 + manifest + 备份 tag） |

## 最短命令（devstd）

克隆本仓库后运行 `.\install.ps1`（可先加 `-DryRun` 预览）把 `$HOME\dev\dev-standard` 加入用户 PATH（新开终端生效）；不装 PATH 时直接用 `python $HOME\dev\dev-standard\scripts\devstd.py ...`。在任意目录可运行：

```powershell
devstd          # 无参数总览：标准版本 + 全部接入项目 + 每个项目下一步
devstd --help   # 完整命令帮助
```

旧终端 PATH 尚未刷新时，用仓库根目录的包装脚本或 Python 入口（等价）：

```powershell
$HOME\dev\dev-standard\devstd.cmd status
python $HOME\dev\dev-standard\scripts\devstd.py status
```

| 目的 | 命令 |
|---|---|
| 看标准 + 所有项目 + 每个项目下一步 | `devstd` |
| 看完整命令帮助 | `devstd --help` |
| 看标准和当前目录状态 | `devstd status` |
| 看所有接入项目 | `devstd status --all` |
| 汇总检查所有接入项目 | `devstd check --all` |
| 看标准自身可进化候选（只读） | `devstd evolve`（`--json` 结构化输出） |
| 阶段收尾自动巡检并生成待确认草案 | `devstd evolve --drafts`（有候选才写 `experience/drafts/`，不改规则/业务代码） |
| 预览标准升级后的项目版本差异 | `devstd sync-version --all` |
| 同步所有项目版本声明 | `devstd sync-version --all --write` |
| 新建项目 | `devstd init $HOME\dev\my-app --profile wechat-miniapp --git-init` |
| 预览老项目接入（dry-run） | `devstd adopt $HOME\dev\my-app --profile electron-next` |
| 确认接入（先自动备份） | `devstd adopt $HOME\dev\my-app --profile electron-next --write` |
| 升级旧版本项目声明（先备份） | `devstd adopt $HOME\dev\my-app --write --force` |
| 单独备份 | `devstd backup $HOME\dev\my-app` |
| 静态/文档检查 + 按需 preflight | `devstd check $HOME\dev\my-app` |
| 场景检查表 preflight | `devstd preflight $HOME\dev\my-app --mode scenario` |
| 改动门禁 | `devstd verify $HOME\dev\my-app --gate change` |
| 发版前门禁 | `devstd verify $HOME\dev\my-app --gate release` |

说明：

- `devstd`（无参数）默认显示标准版本、全部接入项目和每个项目的下一步；`--help` 才显示完整命令帮助。
- `devstd check` 只做静态/文档检查和 preflight（项目启用 preflight 或 `specs/**` 下发现标准 SPEC/场景检查表时才运行 preflight），不执行项目测试命令；`devstd check --all` 汇总所有接入项目，失败时再用单个 `devstd check <目录>` 看详情。
- `devstd sync-version` 默认只预览，`--write` 才写入 `.devstandard.json` 与 `AGENTS.md` 的版本声明，不改业务代码；写入后自动做静态/文档检查。
- `devstd verify --gate change|release` 会真正执行 `.devstandard.json` 里的配置命令。
- `devstd evolve` 默认只读：汇总待评估/未登记/不采纳或归档的经验卡、缺少评测记录的用例、文档一致性提示和项目反馈线索；所有候选标为 `Advisory`，不写文件、不改规则、不阻断开发和发布。`--drafts` 仅额外把每条候选写成 `$HOME\dev\dev-standard\experience\drafts\` 下的待确认草案（同日同候选幂等、不覆盖已有草案），不改规则/门禁/VERSION/业务代码；阶段收尾自动运行 `--drafts`，是否采纳仍由你确认并走“经验卡 → 评测 → 用户批准 → 新版本”。
- `devstd` 只是现有脚本的薄封装，所有原脚本参数仍可原样追加。

## 一次典型流程

1. `devstd init` 新建项目，或对老项目说“接入标准”。
2. 说需求 → 设计前置对标/集合讨论/场景分档 → 写 `specs/<change-id>/SPEC.md`（含 §5.1 影响面判断：已有功能/主路径、页面/入口/共享组件影响、不涉及依据与旧功能回归清单）并确认（状态 `approved`）；用户只要求方案/初版也先完成对标与建议再出方案，不要等用户说“请优化”。
3. 改业务代码前：`devstd check <目录>`（或 `devstd preflight <目录>`）；涉及界面时确认 `UI-SPEC.md` 第 3 节已填写（覆盖端 + 完整矩阵行）、§2.1 信息层级与去重规则、§2.2 用户可见术语表与 §7 变更记录已明确，按 `templates/ui/ADAPTIVE-TEST-PLAN.md` 准备多视口测试记录，并按 `UI-QUALITY-CHECKLIST.md` A2 节核对信息重复与过载、A3 节核对术语与行为一致性（走查前列“用户可见术语 → 真实行为”对照并逐入口核对），验收时对照 `FUNCTIONAL-CHECKLIST.md` A5 核对影响面与旧功能回归清单。
4. 实现并补测试；改完运行 `devstd verify <目录> --gate change --json-report test-report.json`。
5. 发版前：读 `release-audit`，运行 `devstd verify <目录> --gate release` 与 `artifact_audit.py`，等用户明确确认。
6. 阶段收尾：自动运行 `devstd evolve --drafts`，有候选时汇报 `experience/drafts/` 待确认草案路径；用户确认后才进入“经验卡 → 评测回归 → 用户批准 → 新版本”。

## 边界

- 未经你明确指令：不真机测试、不发版、不推送远程、不部署生产、不做付费操作。
- 备份失败立即中止，不写入项目任何文件；接入、升级、大改前自动先备份。
- 没有实际执行的验证写“未执行”，不冒充通过。
- 改标准本体需走“经验卡 → 评测回归 → 用户批准”，Agent 不自行提高规则强度。

## 文件分工（避免重复维护）

| 文件 | 什么时候看 / 负责什么 |
|---|---|
| `QUICKSTART.md` | 人的日常使用卡：触发词、最短命令、典型流程 |
| `AGENTS.md` | Agent 最短入口：硬规则、任务路由、完整命令参考 |
| `CONSTITUTION.md` | 不可违反的原则与红线 |
| `README.md` | 标准是什么、能力总览、目录结构、版本范围 |
| `skills/<name>/SKILL.md` | 执行具体工作流时按需加载 |
| `STATE.md` / `CHANGELOG.md` | 当前状态与续接 / 版本历史 |