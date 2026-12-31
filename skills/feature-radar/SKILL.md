---
name: feature-radar
description: 通用功能雷达。按项目自己的 feature-watchlist.json 自动采集竞品公开更新源（GitHub Releases、RSS/Atom 更新日志）并与快照 diff，只报新增/变化候选；抖音/小红书/知乎等半自动源用 video_search 或人工投喂；候选只进入调研与 spec-change，不自动立项、不改代码、不发版。
---

# Feature Radar（通用功能雷达）

## 何时使用

- 已有项目想知道竞品/同类产品最近新增了什么功能或操作体验变化。
- 准备新增功能前，希望先拿到候选线索，再进入 `spec-change` 的 P 节做深入调研与集合讨论。
- 新项目初始化后生成 `feature-watchlist.json`，项目自己填写竞品与模块即可复用；不绑定 demo-app 或任何具体产品。

## 与机会雷达的区别

- `opportunity-radar`：找新应用点子/痛点/机会，输出机会卡与 Go/Clarify/No-Go。
- `feature-radar`：盯已有竞品逐版本的新功能与操作体验变化，输出功能候选卡；不自动立项。

## 输入与配置

项目根目录 `feature-watchlist.json`（模板：`templates/radar/FEATURE-WATCHLIST.json`，新项目由 `init_project.py` 自动生成）：

- `modules`：本项目的功能模块与关键词（用于把候选归到影响模块）。
- `sources`：
  - `github_repo`：GitHub 仓库 `owner/repo`，采集 Releases（可设 `include_prerelease`）；公开 API，不绕权限；有 `GITHUB_TOKEN` 环境变量时自动附带提高限流额度（不写入仓库）。
  - `rss`：官网更新日志、产品博客、应用商店更新说明的 RSS/Atom 地址。
  - `manual`：抖音/小红书/知乎等半自动源；用 `video_search` 或人工投喂后按候选卡整理，不做未授权批量爬虫。
- 每个来源有 `enabled` 开关；示例来源默认关闭，避免误抓。

## 运行

```powershell
python scripts\feature_radar.py --project <项目目录>
```

可选参数：`--config`、`--state`、`--report`、`--timeout`、`--max-items`。默认：

- 快照状态：`<project>/radar/feature-radar-state.json`（只存条目 id 与内容哈希，不放 token）
- 报告：`<project>/radar/reports/<YYYY-MM-DD-HHMMSS>-feature-radar.md`（每次运行独立文件，不覆盖当天早些时候的候选报告）

运行行为：

- 首次采集某来源只建立基线快照，不报旧条目候选。
- 之后只报“新增”或内容发生变化的条目；无新增也会写报告说明。
- 来源失败（网络/限流/404/解析失败）写入报告的“来源状态”，不崩溃、不伪造结果；其余来源继续。
- 人工/半自动源与未启用来源在报告中单列。

## 候选处理流程

1. 读本轮报告；对每个候选按 `templates/radar/FEATURE-CANDIDATE.md` 整理候选卡：
   - 来源类型/链接/版本/发布时间/采集方式/证据级别（已核实原文 / 仅摘要 / 未核实），不编造没看到的内容。
   - 提炼功能点与操作体验做法，映射到 `feature-watchlist.json` 的模块/端。
2. 对照项目现有功能清单、`PROJECT.md`/SPEC、冻结项与非目标去重：已有 / 部分有 / 没有 / 不冲突或冻结；不确定标“待确认”。
3. 只给建议（进入集合讨论 / 补调研 / 暂不关注），每条附理由与可观察验收标准草案。
4. 值得做的进入 `spec-change` P 节：**集合讨论，并结合目前 GitHub 上开源和抖音/其他平台相关类似项目，给出功能性和操作体验角度的优化建议**，用户确认后再立项改代码。
5. 抖音/小红书/知乎等人工源：用 `video_search` 或用户投喂内容补充候选卡，标明来源链接与检索日期；不伪造链接、播放量或评论。

## 禁止与边界

- 不绕过登录、付费墙、风控或平台限制；不做未授权批量爬虫。
- 不自动立项、不自动改代码、不自动发版、不自动推远程、不自动创建定时任务。
- 不把快照状态、报告或候选卡写成项目既有功能；不把“竞品有”直接等同于“我们也要做”。
- 不将 `GITHUB_TOKEN` 或私有凭据写入观察清单、快照或报告。

## 输出与完成条件

- 报告写入 `radar/reports/<YYYY-MM-DD-HHMMSS>-feature-radar.md`；候选卡可存放 `radar/candidates/<YYYY-MM-DD>-<slug>.md`。
- 来源状态表完整（成功/基线/失败/人工/未启用），失败有原因。
- 候选已对照现有功能与冻结项去重，并标明下一步；需要立项的已进入 `spec-change` P 节草案，等待用户确认。