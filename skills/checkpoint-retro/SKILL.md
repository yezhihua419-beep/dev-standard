---
name: checkpoint-retro
description: 阶段完成或踩坑解决后，生成检查点与复盘：做了什么、验证了什么、遗留什么、下次如何避免，自动运行 devstd evolve --drafts 生成待确认进化草案，并把可复用经验送入 experience/inbox 等待评测提升。
---

# Checkpoint & Retro（检查点与复盘）

## 何时使用

- 一个功能/改动完成并验证后
- 一次发布/实机/真机验收后
- 一次踩坑排查结束或用户说“先记录，明天继续”
- 里程碑结束或大文件拆分批次完成

## 流程

### 1. 刷新状态

更新项目 `STATE.md`：

- 当前版本/里程碑
- 已完成（带验证证据）
- 进行中
- 下一步（可直接继续的具体动作）
- 阻塞与未验证项

### 2. 写检查点

文件：`checkpoints/<YYYY-MM-DD>-<short-name>.md`，模板：`templates/checkpoints/CHECKPOINT.md`。

必须回答：

- 本次目标是什么
- 实际改了什么（文件/模块）
- 实际运行了什么验证，结果如何（使用 `skills/test-standard/SKILL.md` 的证据字段：命令/环境/版本或 commit/退出码/通过失败跳过数/耗时/证据级别）
- 哪些没验证（明确写未执行）
- 测试债与 flaky 记录：本轮跳过的测试、不稳定用例、缺失的回归测试、未达覆盖率目标及其原因与补测计划（写入 `ISSUES.md` 或本项目测试债清单，不得静默忽略）
- 遗留问题与下一步

### 3. 提炼经验卡

如果本次出现了可复用的教训，写一张经验卡到：

`$HOME\dev\dev-standard\experience\inbox\<YYYY-MM-DD>-<slug>.md`

格式：

- 标题
- 触发场景 / 问题
- 根因
- 解决做法
- 如何验证有效
- 适用范围（通用 / 某 profile / 仅本项目）
- 建议沉淀到哪个 skill/脚本/profile
- 证据链接或提交/文件位置

### 4. 阶段收尾自动进化巡检（0.1.22+）

阶段完成/交付/复盘收尾时**自动运行**（不等用户说“看看标准能不能进化”）：

```powershell
python $HOME\dev\dev-standard\scripts\evolve_check.py --drafts
# 等价：devstd evolve --drafts（默认 devstd evolve 仍只读、不写文件）
```

- 有候选时：在 `$HOME\dev\dev-standard\experience\drafts\` 生成“待确认草案”（状态 `pending-review`；同一候选同日幂等、不覆盖已有草案），把候选摘要与草案路径写进交付说明 / `STATE.md`。
- 无候选时：明确汇报“暂无新进化候选，未生成草案”。
- 边界：`--drafts` 只写草案文件，不改 `CONSTITUTION.md` / `AGENTS.md` / `skills/` / `scripts/` / `VERSION`，不改接入项目业务代码；草案不是生效规则，也不代表用户已批准。
- 定时/周期巡检可作为可选增强，但阶段收尾必须自动执行一次。

### 5. 不直接改标准

- 不得直接把单次经验写成全局硬规则。
- 由维护者（用户确认后）把经验转成评测用例，回归通过后再更新 skill/profile/script，并记入 `CHANGELOG.md`。
- 自动生成草案仍需用户明确确认“采纳”后才进入“经验卡 → 评测回归 → 用户批准 → 新版本”，不得自动升版本或同步修改接入项目业务代码。

## 完成条件

- `STATE.md` 刷新
- 检查点文件存在且含未验证项、测试债/flaky 记录（无则写无）
- 可复用经验已进 inbox（没有则说明“无通用经验”）
- 阶段收尾已自动运行 `devstd evolve --drafts`，有候选时已生成并汇报 `experience/drafts/` 待确认草案路径（无候选写“暂无新进化候选，未生成草案”）
- 没有未经用户指令的外部动作