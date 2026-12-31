# 经验收件箱（Experience Inbox）

这里存放**尚未提升为全局标准**的候选经验。Agent 可以写入，但不能据此直接修改 `CONSTITUTION.md` / `AGENTS.md` 或提高全局强制规则。

## 从经验变成标准

1. 写经验卡到本目录（命名：`YYYY-MM-DD-<slug>.md`，模板见 `TEMPLATE.md`）。
2. 维护者判断是否通用：仅单个项目/技术栈的经验进入对应项目或 profile，不上升为全局。
3. 通用候选转成 `evals/cases/` 用例，在改动前后对比表现。
4. 评测通过且维护者批准后，更新对应 skill/profile/script/模板，并在 `CHANGELOG.md` 记录。
5. 被否决的经验保留结论与原因，不静默删除。

## 不应投递的内容

- 密钥、token、个人隐私、内部链接、未授权抓取的原始数据。
- 只针对单个 bug 的临时 workaround（应留在项目 ISSUES/checkpoint）。
- 没有验证证据的猜测。

## 目录说明

- `TEMPLATE.md`：经验卡模板。
- `README.md`：本说明。
- 经验卡：由贡献者按模板新增；请先删除真实项目名、用户名、本机路径等私人信息。
