# Profiles（技术栈配置）

Profile 描述某类技术栈在标准流程之外需要额外遵守的检查项。

使用方式：

1. 新项目在 `init_project.py --profile <name>` 时套用；
2. 项目 `PROJECT.md` 写明 `profile: <name>`；
3. 没有对应 profile 时使用通用规则，并可在项目中补充 `PROFILE-PROJECT.md`。

现有 profile：

- `android-tv/`：Android 手机 / Android TV / 投影仪 WebView 容器
- `electron-next/`：Electron + Next.js 桌面应用
- `wechat-miniapp/`：微信小程序

Profile 中的命令是模板示例，具体项目应在 `.devstandard.json` 里填写真实可执行命令。未配置的命令不得伪装成已运行。

3 个 profile 均包含「多视口自适应测试模板」小节，统一引用 `templates/ui/ADAPTIVE-TEST-PLAN.md` 与项目 `UI-SPEC.md` 第 3 节「布局与自适应矩阵」。`doc_check.py` / `verify.py` 会校验 `UI-SPEC.md` 第 3 节（覆盖端非空、矩阵行完整、目标端覆盖）；legacy 项目未放 `UI-SPEC.md` 时不回溯强制。

从 0.1.10 起，`defaults.json` 的命令带 `type`（unit/integration/e2e/smoke/lint/typecheck/build/security/perf/package/other）与 `required_for`（change/release）；`verify.py --run --gate change|release` 依赖这些字段筛选门禁并检查至少存在一个测试类命令（unit/integration/e2e/smoke）。新增/调整测试遵循 `skills/test-standard/SKILL.md`。