# DECISIONS — {{PROJECT_NAME}}

记录重要的产品/技术取舍。每条包含：日期、决策、原因、放弃的选项、影响、是否可回滚。

## {{CREATED_DATE}} — 采用 dev-standard {{STANDARD_VERSION}}

- 决策：项目遵循 `{{STANDARD_PATH}}` 的 v{{STANDARD_VERSION}} 标准与 `{{PROFILE}}` profile。
- 原因：统一验证、发布审计与知识沉淀方式。
- 放弃的选项：无标准约束的临时开发流程。
- 影响：阶段完成需更新 STATE、checkpoint，并在发布前做 release-audit。
- 可回滚：是（移除标准入口即可，但会失去门禁记录）。