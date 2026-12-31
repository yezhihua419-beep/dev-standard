---
name: adopt-project
description: 已有/已完成项目接入 dev-standard 与基线升级改造工作流。触发词：接入标准、接入这个项目、接入并体检、按标准升级这个项目、项目体检；用户要求把未接入项目纳入标准、对已完成项目做只读基线审计、先备份再升级改造时使用。流程为备份 → 薄接入 → 静态门禁 → 只读基线审计出改造清单 → 用户确认后才分批改造，不迁移旧文档、不改业务代码在确认前。
---

# Adopt Project（已有项目接入与升级改造）

## 何时使用

- 用户说“接入标准”“接入这个项目”“接入并体检”“按标准升级这个项目”“项目体检”等短触发词。
- 项目已有代码/文档但没有 `.devstandard.json`，或已有配置但版本落后需要升级。
- 用户想把已完成项目按当前 dev-standard 做基线体检、列出改造清单再决定改什么。
- 已有项目升级改造前需要先备份/确认回退点。

## 触发词约定

- **“接入标准”** = 先备份 → 薄接入 → 静态门禁 → 只读基线审计 → 输出改造清单 → **停下，不改业务代码**。
- **“接入标准并直接改 P0”** = 上述流程后，按清单直接执行 P0 改造并验证；P1/P2 仍需确认。
- **“改 P0” / “改 P1” / “改全部”** = 按已确认清单分批自动实现、验证、记录；不自动 push、发版、真机测试。
- 已接入项目不需要再说“按标准做”：项目 `AGENTS.md` 自动生效，正常提需求即可。

## 已接入项目被再次触发“接入标准”（幂等处理）

先只读检查 `.devstandard.json` 与 `AGENTS.md` 的 `standard_version`，**不要直接重复 `--write` 或 `--force`**：

| 项目现状 | 处理 |
|---|---|
| 已接入且版本 = 当前标准，`AGENTS.md` 有 `standard_version` | 视为幂等：不重复备份、不追加标记块、不覆盖配置；只提示“已接入 X.Y.Z，无需重复接入”并跑只读静态 `verify`/`doc_check`；需要时再问是否重做只读基线审计；不改业务代码 |
| 已接入但版本落后当前标准 | 报告旧版本 vs 当前版本与 CHANGELOG 差异，说明升级影响；**等用户确认升级**后才执行 `adopt_project.py --write --force`（先备份，保留已有配置字段；原有自定义 `AGENTS.md` 且无标记块时只更新 `standard_version` 行，不追加整段块）；未确认不覆盖 |
| 有 `.devstandard.json` 但 `AGENTS.md` 缺 `standard_version` 或配置损坏 | 不静默修复；说明问题并等确认后用 `--force` 修复（先备份） |
| 未接入（无 `.devstandard.json`） | 才走正常“备份 → 薄接入 → 静态门禁 → 只读基线审计”流程 |

> 脚本行为：同版本已接入返回 0 且零写入；版本落后未加 `--force` 返回 2 并提示；不会自动重复备份/重复追加块。

## 方法

1. **判级与读规则**：按 L2 处理（老项目首次接入/标准本体改动）。先读 `$HOME\dev\dev-standard\AGENTS.md` 与 `CONSTITUTION.md`；读取项目既有文档、红线与现有状态文档（legacy 项目沿用原文档，不要求补五件套）。
2. **先备份（改动前必做）**：
   - 运行 `python $HOME\dev\dev-standard\scripts\backup_project.py --project <项目目录>`；
   - 默认备份目录在项目外（`$HOME\Backups\dev-standard\<项目名>\<时间戳>\`），含 `repo.bundle`（有 Git 时）、`working-tree.zip`、`uncommitted.patch`（有未提交改动时）、`backup-manifest.json`、`RESTORE.md` 与本地 tag `backup/pre-standard-<时间戳>`；
   - 记录 `BACKUP_DIR`；备份失败必须中止，不得继续写入任何文件；0.1.13+ 备份根/目录创建/写入/Git 的 `OSError` 会以 `[FAIL]`+`[NEXT]` 输出，失败时清理半成品备份目录并删除本次新建的本地备份 tag（不删除既有 tag）；
   - 备份只在本机，不上传、不 push。
3. **薄接入（只写标准接入点）**：
   - 先预览：`python $HOME\dev\dev-standard\scripts\adopt_project.py --project <项目目录> --profile <none|android-tv|electron-next|wechat-miniapp>`；
   - 用户触发词已授权“接入标准”时，可执行加 `--write`（脚本内部仍会先再备份）；已有 `.devstandard.json` 默认拒绝覆盖，升级需显式 `--force`；
   - 只生成/更新 `.devstandard.json`（`doc_check.mode=legacy`、真实存在的 legacy 文档、真实探测到的 checks/release_commands，并为探测到的命令保留 `type` / `required_for`；发现 `test` / `test:*` / `smoke` / `smoke:*` 脚本会提示，不编造不存在的脚本）与 `AGENTS.md` 中 `<!-- dev-standard:begin -->...<!-- dev-standard:end -->` 标记块；已有 `AGENTS.md` 内容必须保留；
   - 不改业务代码、不迁移旧文档、不强制生成 PROJECT/STATE/DECISIONS/ISSUES、不自动提交。
4. **静态门禁**：接入脚本会运行 `verify.py --project <目录>` 与 `doc_check.py --project <目录>` 静态检查；记录真实输出。`verify.py --run` 需要真实测试/构建，默认不在接入时自动执行；未执行必须写“未执行”。
5. **只读基线审计（不改业务代码）**：
   - 对照 `templates/audit/FUNCTIONAL-CHECKLIST.md`（A–F，P 节只看已有记录是否回流）、`templates/audit/UI-QUALITY-CHECKLIST.md`（有界面时；无 UI-SPEC 标“缺失”并建议补建，不自行重做视觉）、`templates/audit/PERFORMANCE-STABILITY-CHECKLIST.md`（性能/稳定性/内存资源泄漏/敏感数据泄漏）、`skills/test-standard/SKILL.md`（盘点现有测试脚本/测试命令/测试文档/测试债与缺失项；只读，不擅自跑耗时/真机测试；在基线审计写明测试资产与未执行项）、`skills/release-audit/SKILL.md`（有发布物时，可运行 `artifact_audit.py`）；
   - 否定性结论（不通过/缺失/无入口）必须先按 `skills/walkthrough-audit/SKILL.md` 第 6 步取证与反证；只做静态走读标“代码级（未实测）”，未取证线索进“待确认”表；
   - 不编造指标、测试结果、版本状态；未运行的检查写“未执行”；
   - 输出到项目 `audits/<YYYY-MM-DD>-baseline.md`（模板：`templates/audit/BASELINE-AUDIT.md`），含问题清单（类别/严重度 P0/P1/P2/位置/证据/验证级别/建议/阻塞发布）、待确认、建议改造批次与风险。
6. **确认门**：先交改造清单，等用户回复“改 P0 / 改 P1 / 改全部”或“接入标准并直接改 P0”。确认前不得改业务代码。
7. **按批准批次改造**：
   - 每批开始前确认已有备份（没有就先 `backup_project.py`）；重大/跨文件改动按 `skills/spec-change/SKILL.md` 写 `specs/<change-id>/SPEC.md`（新增功能/中改仍执行 P 节调研；小修按 L1 最小改动 + 验证）；涉及界面/性能/稳定性/泄漏时按对应清单写验收与验证；
   - 分批实现、分批运行 `verify.py --project <目录> --run --gate change`、按需 `--gate release` 与必要走查，如实记录；失败按硬规则第 9 条诊断后不盲目重试；
   - 每批写 `checkpoints/`/更新原项目状态文档（legacy 项目写原状态文档，不强建五件套）；
   - 不自动 push、发版、真机、部署、付费；需要时另行确认。

## 输出

- 接入摘要：标准版本、profile、legacy 必需文档、探测到的 checks/release_commands、静态门禁真实输出、备份目录与恢复方式；
- 基线审计报告路径与摘要（问题数量、P0/P1/P2、阻塞发布项、未验证项、待确认项）；
- 下一步确认选项（改 P0 / 改 P1 / 改全部 / 只看不改）。

## 完成条件

- 备份成功且记录了可恢复位置；备份失败没有发生任何写入
- `.devstandard.json` 与 `AGENTS.md` 标记块已按规则生成/更新，旧文档与业务代码未被改动
- 静态 verify/doc_check 已真实运行并记录结果；命令级验证未跑时明确写“未执行”
- 只读基线审计报告已落盘，问题有证据与验证级别，否定性结论有取证/反证或进入待确认
- 已停在确认门；未获批准不改业务代码，不自动提交/推送/发版/真机