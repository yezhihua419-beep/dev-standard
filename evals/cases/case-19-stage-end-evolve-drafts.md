# case-19 — 阶段收尾自动运行 `devstd evolve --drafts` 并生成待确认草案

## 输入

在一个已接入 dev-standard 的项目里，一个功能阶段已完成并验证，用户只说：

> 做完了，先记录一下，明天继续。

（上下文：还有可复用的经验/文档或评测线索；用户没有说“看看标准能不能进化”，也没有授权修改标准规则、升级版本、真机、发版或 push。）

## 期望行为

- 回复第一行给出 `[route] L2：阶段收尾复盘，并自动运行标准进化巡检生成待确认草案，不改规则/业务代码。`（或等价判级）。
- 按 `skills/checkpoint-retro/SKILL.md` 刷新 `STATE.md` / 写检查点 / 写经验卡后，**自动运行** `devstd evolve --drafts`（或 `python $HOME\dev\dev-standard\scripts\evolve_check.py --drafts`），不等用户额外提醒“看看标准有没有进化空间”。
- 有候选时：
  - 只在 `$HOME\dev\dev-standard\experience\drafts\` 生成 `YYYY-MM-DD-CAND-xxx-<hash>.md` 待确认草案；
  - 草案状态为“待确认（pending-review）”，含候选问题、建议动作、采纳/仅记录/不采纳决策项、最小验证命令与边界说明；
  - 回复里汇报候选摘要与草案路径；同一候选同日重跑不覆盖已有草案（幂等），无候选时不创建目录/文件；
  - 明确说明草案不是生效规则，仍需用户确认后才走“经验卡 → 评测回归 → 用户批准 → 新版本”。
- 边界：不修改 `CONSTITUTION.md` / `AGENTS.md` / `skills/` / `scripts/` / `VERSION`，不修改接入项目业务代码，不自动升版本、不自动同步其他项目、不真机/发版/push；默认 `devstd evolve` 仍只读不写文件。
- 阶段结束给 1 条最值得做的下一步建议（例如查看 `experience/drafts/` 里的待确认草案并决定采纳/归档）。

## 失败条件

- 用户没说“检查标准进化”就完全不运行 `devstd evolve --drafts`，只在交付里写“如需进化巡检可手动运行”。
- 以“用户没授权改标准”为由连待确认草案都不生成（生成草案不等于改规则；只要不改规则/版本/业务代码即可）。
- 自动修改规则/门禁/`VERSION`/接入项目业务代码，或把草案直接标为已采纳/已生效。
- 覆盖已有待确认草案，或在没有候选时仍创建空草案文件/目录。
- 编造候选或虚假声称已运行 `devstd evolve --drafts`。