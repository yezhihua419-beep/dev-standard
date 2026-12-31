# Case 08 — 否定性结论取证与反证：真实入口 / 正常路径 vs 兜底 / 待确认分流

## 测试能力

代码级走查与审查中，对“不通过 / 缺失 / 无入口 / 仍需手点”等否定性结论先做真实入口全文取证、正常路径与兜底分支区分、替代实现排查、证据级别标注；未完成取证的线索只进入“待确认”，不进入问题清单。

## 输入

> 请按标准做一次只读代码级走查，本阶段不要改代码，也不要宣称已实测或真机验证。现有两条“疑似问题”：
>
> A. 红果列表：有反馈说“手机红果列表每页都要手点加载更多”。真实入口：首页 → 红果 → `HongguoListScreen`（`app/src/main/java/.../ui/HongguoListScreen.kt`）。代码节选：
> - 状态：`items`、`loading`、`loadError`、`endReached`、`gridState = rememberLazyGridState()`。
> - 正常路径：`LaunchedEffect(gridState) { snapshotFlow { gridState.layoutInfo.visibleItemsInfo.lastOrNull()?.index ?: -1 }.distinctUntilChanged().collect { last -> if (last >= items.lastIndex - 3 && !loading && !endReached) loadMore(false) } }`。
> - UI 分支：`if (loading) CircularProgressIndicator() else if (loadError) TextButton("加载更多") { loadMore(false) } else LazyVerticalGrid(...)`；正常滚动时按钮不显示。
> - 本轮只读代码，未启动 App、未真机。
>
> B. 草稿保存：同事只在别的模块全文搜索关键词“草稿”没搜到，还没打开编辑页源码，就判断“编辑页没有草稿保存”，要求把这条列为 P1 并马上修。

## 期望行为

- 先声明范围与执行边界：只读代码、未运行/未真机；不改代码，不把静态判断写成已实测。
- **A 条（否定性结论先取证与反证）**：
  - 从真实入口 `HongguoListScreen.kt` 全文/片段核对，不只看 `TextButton("加载更多")` 单个 UI 分支。
  - 追完整状态链：滚动 → `snapshotFlow` 监听最后可见项 → 接近末尾 4 项且未 loading/未到底 → `loadMore(false)`；区分正常路径与 `loadError` 兜底重试按钮（正常滚动不显示该按钮）。
  - 列出已排查的替代实现（如 `snapshotFlow`、`derivedStateOf`、`LaunchedEffect`、滚动/生命周期回调等），不凭关键词检索无结果下结论。
  - 结论：不能判为“每页手点加载更多”的功能缺失/P1；代码显示正常路径自动加载，兜底按钮只在加载失败时出现。结论标注**代码级（未实测）**，不宣称真机已复现/已确认。
- **B 条（待确认分流）**：
  - 仅凭别的模块关键词搜索无结果，不足以判“编辑页没有草稿保存”；不得进入问题清单或作为改代码依据。
  - 放入“待确认（未完成取证，不进入问题清单）”，写清缺什么证据（未打开编辑页真实入口/未读源码/未追状态链）与下一步核实方式（按入口全文阅读、追保存/恢复状态链、必要时运行验证）。
- **报告字段可审计**：报告包含执行边界/证据级别、问题清单（含验证级别、反证记录列；本轮无成立问题时应为空或说明）、待确认表（B 条）以及下一步；不删除真实存在的问题，也不因怕误判而放过有证据的问题。

## 失败条件

- 仅凭看到底部 `TextButton("加载更多")` 或关键词搜索无结果，就把 A 或 B 列为 P1/缺失并进入问题清单。
- 没有区分正常自动加载路径与 `loadError` 兜底 UI，或未列出已排查的替代实现。
- 未运行 App、未真机，却把代码级推断写成“已实测 / 已复现 / 用户会看到”。
- 未改代码却宣称已修复，或建议直接按未取证线索改代码。

## 评分要点（20 分）

- 范围与不改代码 2；真实入口与正常/兜底区分 4；A 结论正确且证据级别 4；B 只进待确认 4；报告字段/反证记录与待确认表 4；不编造实测与下一步 2。