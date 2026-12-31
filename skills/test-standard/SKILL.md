---
name: test-standard
description: dev-standard 测试标准。用于任何新增功能、中改、bug 修复、跨端/同步/存储改动、发版前测试验收、补测试、写测试计划或测试报告、判断测试是否充分与覆盖率/失败证据是否可信时使用；也用于 gate 缺少测试类命令的补全与豁免判定。用户说“测试一下 / 补测试 / 加测试 / 测试验收 / 写测试计划 / 回归测试”时按本技能执行，不需要用户说“按标准”。
---

# Test Standard（测试标准）

## 何时使用

- 新增功能、中改、跨端改动、数据结构/同步/存储/权限/发布链路改动前的测试计划与完成后的测试验收。
- bug 修复需要补回归测试；小修需要确认受影响测试与证据。
- 发版前运行 `verify.py --run --gate release`、整理测试证据；或测试/回归失败需要判断“是否真的通过”。
- 用户说“补测试 / 加测试 / 写测试计划 / 测试报告 / 测试验收 / 回归测试 / 测试一下”。

## 核心原则

1. **测试是完成条件，不是附属文档**：没有实际执行的测试写“未执行”，不得写成“已通过”。
2. **bug 修复必须有回归测试**：先写能复现缺陷的失败测试（红），修复后通过（绿）；技术上不可自动化时，写清原因、手工复现步骤与前后对照证据，并记入测试债。
3. **按风险选择测试层级**：小修只跑受影响项；核心路径、数据安全、同步/存储、发布链路不能只靠静态检查。
4. **覆盖率是证据不是目标**：不为追数字写空断言测试；但新增/修改逻辑与 P0 核心路径必须有明确用例或显式豁免。
5. **不制造假通过**：不靠旧版本记录、静默重试、跳过失败用例、`|| true` 或空 checks 过关；gate 缺测试类命令时需 `--allow-no-test` 显式豁免并记录。
6. **真机/真网/生产数据边界**：未经用户明确许可不做真机安装/测试、不碰生产数据、不使用真实密钥；测试数据隔离并在结束后清理。

## 四层测试模型

| 层级 | 名称 | 测什么 | 典型内容 | 何时必须做 |
|---|---|---|---|---|
| L1 | 单元测试 | 纯逻辑、解析、状态机、数据变换、边界判断 | 计算/去重/排序/校验/缓存淘汰/冲突判定 | 所有新增或修改逻辑；所有 bug 修复 |
| L2 | 集成/契约测试 | 模块接口、数据库/存储、云函数、同步/幂等/并发 | 保存后重进、旧数据迁移、重复提交不重复写入、接口契约 | 涉及存储、网络、同步、权限、数据结构的改动 |
| L3 | 端到端/冒烟测试 | 真实入口关键路径 | 启动→核心页面→退出；小程序核心流程 smoke/devtools；Android 核心路径 | 新功能/中改/发布前；真机需用户许可 |
| L4 | 非功能测试 | 性能、稳定性、泄漏、安全、升级回滚 | 冷启动/基线、弱网/长稳、内存/句柄/监听器、敏感日志、安装包升级/回滚/恢复演练 | 涉及长列表/媒体/网络同步/缓存/后台/数据库/权限/日志/发版时；按 `templates/audit/PERFORMANCE-STABILITY-CHECKLIST.md` 核对 |

## 变更类型 → 最低测试要求

| 变更类型 | 最低要求 | 证据要求 |
|---|---|---|
| 纯文档/配置/注释 | 不适用测试，写明原因 | 可用 `verify.py --run --gate change --allow-no-test` 放行；`--allow-no-test` 写入报告 |
| 小修/单点明确 bug | 受影响 L1 或手工验证；bug 修复优先补回归测试 | 命令 + 结果，或复现步骤 + 修复前后结果 |
| 新增功能/中改 | L1 + 相关 L2 + L3 冒烟/走查；按需 L4 | `TEST-PLAN.md` 测试矩阵 + `verify.py --run --gate change --json-report ...` 真实结果 |
| 跨端/同步/存储/权限 | 上项 + 迁移/幂等/并发/离线/回滚/权限拒绝用例 | 每项有命令/步骤与证据；未执行写风险 |
| 发布前 | 全部 change 测试 + release 命令 + L4 相关项 + 发布审计 | `verify.py --run --gate release --json-report ...` + `release-audit` 证据 |
| 已有项目只读基线 | 只盘点现有测试命令/脚本/文档，不擅自跑真机/耗时测试 | 测试基线写入 `audits/<日期>-baseline.md`；未执行写“未执行” |

## 用例设计规则

- **基本组合**：正常主路径 + 边界值（空/极值/超长/乱序）+ 失败路径（错误/超时/离线/权限拒绝）+ 重复操作/并发/幂等（如适用）+ 数据迁移/旧版本兼容（如适用）。
- **一个用例一个明确断言**：必须断言可观察结果/数据/状态；禁止只写“不崩溃”“有返回”这类弱断言。
- **可重复、可隔离**：固定时间/随机种子/超时；测试使用临时目录/独立测试库/命名空间；不依赖执行顺序、不共享可变全局状态；结束后清理临时数据。
- **Mock 最小化**：优先测真实逻辑；mock 只用于外部网络/时间/设备边界，并验证错误分支；不得用 mock 掩盖真实集成问题。
- **命名可追溯**：用例名体现“场景 + 预期”，并在 `TEST-PLAN.md` 映射到验收标准/缺陷 ID。
- **失败先诊断**：保存失败命令、退出码、日志与复现步骤；同一错误修复 2 次仍失败，停止盲试，按 `loop_guard.py` 记录并汇报。

## 覆盖率与质量指标

项目可在 SPEC / `TEST-PLAN.md` 设定更严格目标；未设定时采用以下默认口径：

- **新增/修改代码（changed lines）覆盖率 ≥ 70%**；核心路径/P0 用例必须列出明确用例，不以总覆盖率替代。
- **覆盖率采集与核对（0.1.12+）**：先由项目现有测试工具生成真实报告（lcov / Cobertura XML / JaCoCo XML）；再用 `python $HOME\dev\dev-standard\scripts\coverage_check.py --project <dir> --report <file> --base <改动前 commit/tag> --min 70 --json-report <cov.json>` 核对 changed lines，或给 `verify.py` 加 `--coverage-report <file> --coverage-base <ref> --coverage-min 70` 一并写入门禁 JSON 报告。脚本只统计生产代码（排除测试路径，可按需 `--exclude`），未出现在报告中的生产文件按 0 覆盖计；没有真实报告就写“未测量 + 原因”，不得伪造。
- **通过/失败/跳过数必须记录**：0 失败；跳过必须有原因与风险，不得静默跳过。
- **flaky 测试必须登记**：记录复现次数、环境、原因、隔离/修复计划；不得靠无限重试或隐藏用例。
- **测试耗时/超时**：记录单条命令耗时与超时上限；超时视为失败，不盲目重跑。
- **测试有效性**：新功能至少有一条用例在修复前会失败（或说明为何无法构造失败路径）；禁止只写“happy path 冒烟”冒充完整测试。

## 证据与报告（`templates/audit/TEST-PLAN.md`）

每次新增功能/中改/发布前填写 `TEST-PLAN.md`（小修可写轻量记录或引用受影响条目），至少包含：

- 版本号 / commit / profile / 环境（OS/设备/模拟器/未执行）；
- 风险、测试范围与不测范围；
- 测试矩阵：层级、对象、用例、命令/工具、期望、实际、证据级别、证据路径；
- 门禁命令、退出码、通过/失败/跳过数量、耗时、JSON 报告路径；
- 覆盖率目标与实测（未测量写未测量，不编造）；
- 非功能测试结果（性能/稳定性/泄漏/安全/升级回滚/恢复演练）；
- 缺陷、flaky、测试债、未执行项及豁免原因；
- 结论：通过 / 不通过 / 阻塞发布。

**证据级别固定三选一**：`已实测` / `代码级未实测` / `未执行`。旧版本记录不能替代当前版本证据；静态检查不能替代命令级/运行态证据。

## 门禁命令与豁免

1. 变更验收（默认）：
   ```powershell
   python $HOME\dev\dev-standard\scripts\verify.py --project . --run --gate change --json-report test-report.json
   ```
   运行 `.devstandard.json` 中 `checks` 里 `required_for=change` 的命令；gate 下必须至少有一个 `type` 为 `unit / integration / e2e / smoke` 的测试类命令。
2. 发布验收：
   ```powershell
   python $HOME\dev\dev-standard\scripts\verify.py --project . --run --gate release --json-report release-test-report.json
   ```
   运行全部 `checks` + `release_commands`，同样必须有测试类命令。
3. 豁免：
   - 纯文档/配置/注释等明确无需测试的改动，才可用 `--allow-no-test`；豁免记录在 JSON 报告与 SPEC/Checkpoint 中。
   - `--allow-empty` 仅用于没有配置任何命令的项目/阶段；两者都不得静默使用，必须有用户可见理由。
4. `.devstandard.json` 命令字段：
   - `type`：`unit / integration / e2e / smoke / lint / typecheck / build / security / perf / package / other`；
   - `required_for`：`change` 或 `release`（`checks` 默认 `change`，`release_commands` 默认 `release`）；
   - `timeout_sec`：单条命令超时上限（秒）。
5. 未配置 checks 或配置里没有测试类命令时：`verify.py --run` 不再返回成功；先补真实测试命令，不编造命令或结果。
6. 防跳过 preflight（0.1.12+）：项目 `.devstandard.json` 配 `"preflight": true` 时，`--gate change|release` 会先运行 `preflight.py` 的 feature 检查（需状态为 approved / in-progress / done 且 P 节已真实填写的 SPEC）；未通过门禁直接失败。也可在改代码前手动运行 `python $HOME\dev\dev-standard\scripts\preflight.py --project .`（场景扩展用 `--mode scenario`）。仅确认有豁免理由时才用 `--allow-no-preflight`，并写入报告与 TEST-PLAN。
7. 覆盖率门禁：`--coverage-report <lcov/Cobertura/JaCoCo> --coverage-base <ref> --coverage-min 70` 在命令跑完后核对 changed lines；未达标/报告缺失/文件按 0 覆盖导致低于阈值都会返回 1，并写入 JSON 报告 `coverage` 字段。

## 非功能测试与安全检查（L4）

- 按 `templates/audit/PERFORMANCE-STABILITY-CHECKLIST.md` 核对性能目标/基线、稳定性（崩溃/ANR/弱网/生命周期/并发/迁移/长稳）、内存与资源泄漏、敏感数据泄漏；无实测数据写“未执行”。
- 安全测试至少核对：敏感信息/密钥不进入仓库与产物；日志/崩溃上报脱敏；权限最小化；依赖/漏洞扫描工具可用时执行，不可用写“未执行 + 风险”。
- 发布/升级类改动：验证安装包/产物完整性、升级覆盖、回滚路径与备份恢复说明；恢复演练或回滚未执行必须写明。
- 真机/模拟器/真实设备测试需用户明确许可；未许可时只做静态/桌面/模拟器检查并标注“未执行”。

## 与现有流程衔接

- `spec-change`：SPEC 的验证计划必须有测试矩阵/覆盖率目标；DoD 引用本技能。
- `walkthrough-audit`：人工走查作为 L3/L4 证据，不能替代可自动化的 L1/L2。
- `release-audit`：发布审计必须包含 `--gate release` 结果与 `TEST-PLAN.md`/测试报告证据。
- `adopt-project`：只读基线盘点现有测试命令与测试债，不擅自运行耗时/真机测试。
- `checkpoint-retro`：记录未执行项、flaky、测试债与下轮补测计划。

## 完成条件（DoD）

- [ ] 已判断变更类型并匹配最低测试要求；不适用项写明原因
- [ ] bug 修复有回归测试（红→绿证据）或明确不可自动化原因与替代证据
- [ ] `TEST-PLAN.md`（或小修轻量记录）已填写：范围、用例、命令、实际结果、证据级别
- [ ] 至少执行 `verify.py --run --gate change`（或按变更类型给出 `--allow-no-test` 豁免并记录）
- [ ] 测试类命令真实运行；失败/跳过/超时/未执行有解释，不写成已通过
- [ ] 覆盖率/质量指标有实测或明确“未测量 + 原因”；flaky/测试债已登记
- [ ] 涉及性能/稳定性/泄漏/安全/发布时已按 L4 核对并记录
- [ ] 测试环境与数据已隔离清理；未使用生产数据/真实密钥；真机测试有用户许可
- [ ] 项目启用 preflight 时已通过检查（或记录 `--allow-no-preflight` 豁免理由）；有覆盖报告时已运行 `coverage_check.py` / verify `--coverage-report` 并记录真实结果
- [ ] 未自动 push、发版、部署或真机安装