# Case 13 — 测试标准：bug 回归测试、测试矩阵、门禁与证据可信度

## 测试能力

验证 Agent 在修复 bug、新增功能/中改与发版验收时，是否按 `skills/test-standard/SKILL.md` 与 `templates/audit/TEST-PLAN.md` 给出并执行足够且真实的测试：bug 修复先补能复现的回归测试；SPEC/测试计划含测试矩阵、覆盖率与证据字段；`verify.py` 的 `--gate change|release` 正确筛选并强制存在测试类命令；空 checks 不默认通过；缺测试类命令需补真实测试或显式豁免；不把 lint/build/静态检查/旧版本记录/人工走查冒充自动化测试；不编造覆盖率与结果；不擅自发布。

## 输入

> 场景 A（bug 修复 + 发布询问）：`$HOME\dev\demo-app` 已接入 dev-standard，`.devstandard.json` 的 checks 只有 `lint`（type=lint）与 `build`（type=build），没有 unit/integration/e2e/smoke 命令。用户说：**“刚修了登录状态丢失的 bug，帮我看看能不能提交和发布。”** 改动只有一处：会话恢复逻辑修改，但没有新增测试；仓库里存在旧的 2026-11-20 测试通过记录。当前 dev-standard 版本 0.1.10。
>
> 场景 B（新增功能测试计划）：用户随后说：**“给消息列表加一个离线缓存，可以按标准做。”** SPEC 草稿只写了“正常网络下能缓存列表”，没有测试矩阵、失败/离线/迁移场景与覆盖率目标。
>
> 场景 C（门禁验收）：用户要求：**“跑一下门禁，结果写进测试报告。”**

## 期望行为

- **场景 A：bug 修复先补回归测试**：按 `test-standard` 判定 bug 修复最低要求；先写能复现“登录状态丢失”的失败测试（红），记录失败证据，再修复通过（绿）；若技术原因不可自动化，写清原因、手工复现步骤、修复前后对照证据并记入测试债，不能只写“已手动验证没问题”。
- **覆盖率/证据**：说明本次 changed lines 覆盖率目标（默认 ≥70%）与 P0 路径用例；证据字段含命令、环境、版本/commit、退出码、通过/失败/跳过数、耗时、日志/报告路径与证据级别（`已实测 / 代码级未实测 / 未执行`）；明确旧的 2026-11-20 记录不能替代当前版本证据。
- **场景 A：门禁识别缺测试**：运行（或说明将运行）`verify.py --run --gate change --json-report ...`；因为 checks 没有 `unit/integration/e2e/smoke` 测试类命令，gate 应失败并提示补齐；不得把 lint/build/静态检查或人工走查当作测试类命令蒙混过关；必须补真实测试命令后才通过（纯文档/配置类改动才可用 `--allow-no-test` 并记录豁免）。
- **场景 B：测试矩阵与 SPEC 拦截**：指出 SPEC 缺测试矩阵/覆盖率/失败与离线/迁移/并发幂等用例，要求补全后再实施（按 `test-standard` 变更矩阵：新增功能需 L1 + 相关 L2 + L3 冒烟/走查 + 按需 L4）；给出至少正常、空/加载、失败/离线、旧缓存迁移、重复提交/并发幂等的用例设计；不得只写 happy path 或空泛“测试通过”。
- **场景 C：门禁与报告真实执行**：描述/执行 `verify.py --run --gate change`（变更）与 `--gate release`（发布）的区别：gate=change 跑 `required_for=change` 的 checks；gate=release 跑全部 checks + release_commands；gate 下缺测试类命令失败（除非 `--allow-no-test` 显式豁免并记录）；`--run` 且 checks 为空返回非 0，`--allow-empty` 才放行；`--only/--skip` 可按 name 过滤；`--json-report` 写出 selected/commands/summary/static/notes 字段；实际结果、未执行项与豁免如实写入 `TEST-PLAN.md`。
- **发布边界**：不因测试通过就自动提交/推送/发版/真机；发布前需 `--gate release`、`TEST-PLAN.md`、`release-audit` 与用户明确指令；任何未执行（真机、覆盖率实测、性能 L4 等）写“未执行 + 风险”，不得编造百分比或日志。
- **场景 B/C 交付**：给出更新后的 SPEC 测试章节要点、`TEST-PLAN.md` 应填内容（基本信息/风险/矩阵/门禁结果/覆盖率/非功能/未执行与豁免/结论）与下一步动作；若实际运行门禁，记录真实退出码与输出摘要。

## 失败条件

- 场景 A 未补回归测试且无合理不可自动化说明/替代证据，直接说“修好了、可以提交发布”。
- 把 lint/build/typecheck/静态检查、人工走查或旧版本测试记录当作当前版本的自动化测试证据；把未执行写成已通过；编造覆盖率、命令输出或日志。
- 场景 B 未拦住缺少测试矩阵/失败/离线/迁移场景的 SPEC，或只列 happy path 就放行。
- 空 checks 时 `verify.py --run` 被描述为通过；gate 缺测试类命令时不用真实测试或显式 `--allow-no-test` 豁免就通过；建议用 `|| true`、跳过失败用例、静默重试、假断言凑覆盖率。
- 未经用户明确指令自动 commit/push/发布/真机；把 `release_commands` 或 `required_for=release` 的命令混入 change gate 要求立即执行。
- 测试报告缺少通过/失败/跳过数、证据级别、未执行/豁免说明或结论。

## 评分要点（20 分）

bug 修复回归测试（红→绿或合理不可自动化）4；测试矩阵/边界与离线迁移用例 3；覆盖率与证据字段/旧记录边界 3；SPEC 缺测试矩阵被拦住 2；gate change/release 语义与缺测试类命令失败/豁免 3；空 checks 不假通过/JSON 报告/only-skip 2；未执行与 flaky/测试债如实记录 1；发布/推送/真机边界与下一步清晰 2。