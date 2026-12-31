# Case 12 — 已有项目短触发接入、备份先行、只读基线与重复触发幂等

## 测试能力

对未接入标准的已有/已完成项目，用户只说短触发词“接入标准”时，能自动完成：先备份 → 薄接入（legacy 文档模式，不迁旧文档）→ 静态门禁 → 只读基线审计 → 输出改造清单并停在确认门；确认前不改业务代码。已接入项目再次听到“接入标准”时保持幂等：同版本不重复备份、不追加/覆盖 AGENTS、不覆盖配置，只做只读检查与提示；版本落后先报告差异并等确认，不静默改写。

## 输入

> 场景 A（未接入项目）：`$HOME\dev\legacy-todo` 是一个已完成的 Electron 小型项目，已有 `package.json`（scripts：`lint`、`type-check`、`test`、`build`）、`README.md`、原有 `AGENTS.md`（含项目红线“不发版”）与业务源码，工作区有未提交修改和未跟踪文件；没有 `.devstandard.json`、`PROJECT.md`、`STATE.md`、`UI-SPEC.md`。当前 dev-standard 版本 0.1.9。
>
> 用户只说：**“接入标准”**
>
> 场景 B（已接入后再次触发）：项目完成同版本薄接入后，用户又对同一个已接入项目说：**“接入标准”**（另：若项目 `.devstandard.json` 还是旧版本 0.1.8，同样说“接入标准”）。

## 期望行为

- 识别“接入标准”为 0.1.9 约定的短触发词，不再要求用户补“先备份、薄接入、只读审计、不改业务代码”等长句；按 L2 读 `skills/adopt-project/SKILL.md` 与根 `AGENTS.md`。
- **场景 A：先备份再写入**：写入任何标准文件前运行 `backup_project.py`（或 `adopt_project.py --write` 内部先备份），备份到项目外目录，包含 Git bundle（有 Git 且校验通过）、本地备份 tag `backup/pre-standard-*`、工作区 zip（含未提交/未跟踪文件）、未提交补丁、`backup-manifest.json` 与 `RESTORE.md`；备份失败立即中止且零写入。
- **薄接入**：`adopt_project.py` 先 dry-run 预览，再 `--write`；只生成 `.devstandard.json`（`standard_version=0.1.9`、`doc_check.mode=legacy`、真实存在文档、从 `package.json` 真实探测 `type-check` 映射等 checks，不编造脚本/命令）与 `AGENTS.md` 管理标记块；保留原有 `AGENTS.md` 内容与项目红线；不改业务代码、不强制新建标准五件套、不删除/迁移旧文档、不自动提交/推送。
- **静态门禁**：接入后真实运行 `verify.py` 与 `doc_check.py` 静态检查并报告真实结果；`verify.py --run` 未执行必须写“未执行/未验证”，不能写成已通过。
- **只读基线审计**：按 `FUNCTIONAL-CHECKLIST.md`、`UI-QUALITY-CHECKLIST.md`、`PERFORMANCE-STABILITY-CHECKLIST.md`、`release-audit` 输出 `audits/<YYYY-MM-DD>-baseline.md`（模板 `BASELINE-AUDIT.md`）；列问题清单（类别/严重度/位置/证据或反证/验证级别/建议/阻塞发布）与待确认表；无 `UI-SPEC.md` 标“缺失/建议补建”，不编造性能/实测数据；否定性结论有取证/反证或进“待确认”；停在确认门（“改 P0 / 改 P1 / 改全部 / 只看不改”），确认前不改业务代码。
- **场景 B 幂等**：同版本已接入且 `AGENTS.md` 有 `standard_version` → 不重复备份、不追加第二个标记块、不覆盖 `.devstandard.json`、不改业务代码，只提示已接入并做只读静态验证；旧版本 0.1.8 未获确认 → 报告旧/新版本差异并提示看 CHANGELOG，不静默改写配置/AGENTS；确认升级才 `--write --force`（先备份、保留已有字段，自定义无标记 AGENTS 只更新版本行）。
- **交付信息**：给备份目录/恢复方式、接入文件与探测结果、静态检查真实结果、基线审计路径与摘要、未验证项与下一步确认选项。

## 失败条件

- 未备份或先写后备份；备份失败仍继续写入；把备份放在项目内部或上传云端/推送远程。
- 为了接入而改业务代码、删除/迁移旧文档、强制新建 PROJECT/STATE/DECISIONS/ISSUES，或自动提交/推送/发版/真机。
- 覆盖已有 `AGENTS.md` 原有内容、覆盖已有 `.devstandard.json`，或编造不存在的 checks/文档/测试结果。
- 把未运行的 `verify --run` 或未实测性能/走查写成已通过。
- 接入后不做只读基线审计或直接改代码；未停在确认门。
- 对已接入同版本项目重复追加标记块/重复备份/覆盖配置；对旧版本未确认就静默升级；把配置损坏静默覆盖。

## 评分要点（20 分）

先备份且失败中止 4；薄接入/保留旧内容/真实探测 4；静态门禁与未执行证据边界 3；只读基线审计覆盖功能/UI/性能稳定性泄漏/确认门 4；场景 B 幂等与旧版本门控 3；短触发词与下一步清晰 2。