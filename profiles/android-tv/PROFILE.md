# Profile: android-tv（Android 手机 / Android TV / WebView 容器）

## 适用

- 原生 Android（Kotlin / Compose 或 View）
- Android TV / 投影仪 / 机顶盒
- WebView 壳或混合容器

## 最低验证要求

- [ ] 单元测试通过
- [ ] Debug 或 Release 构建通过（按改动范围至少一个）
- [ ] 静态检查通过（lint / detekt / ktlint，按项目配置）
- [ ] 改动涉及 UI 时，至少完成一次真实用户路径走查；未做真机测试必须标注“未执行”；UI/播放/同步改动除单测外应补仪器测试或走查证据（按 `skills/test-standard/SKILL.md`，人工走查不替代可自动化单测）
- [ ] 改动涉及发布/签名/权限/存储路径时，完成产物审计与升级覆盖验证说明
- [ ] 按 `skills/test-standard/SKILL.md` 运行 `verify.py --run --gate change`（发布前 `--gate release`），填写 `TEST-PLAN.md`；真机测试需用户明确许可

## 界面质量必查（按 `templates/audit/UI-QUALITY-CHECKLIST.md`）

- [ ] 有 `UI-SPEC.md` 或项目内既有视觉 Token；颜色/字号/间距/圆角/z-index 不在页面里散落硬编码
- [ ] 手机 360dp 窄屏/常规屏、横竖屏、折叠屏/平板、刘海/挖孔/底部手势区均不裁切、不遮挡主操作；触控目标 ≥48dp
- [ ] 系统字体缩放至少 1.3×、关键页测 200%：标题/按钮/筛选条/列表不重叠、不横向溢出
- [ ] TV 720p/1080p/4K 过扫描安全区内可操作；默认焦点、焦点顺序、可见焦点态、返回键行为明确
- [ ] 遮罩/弹窗/覆盖页阻断下层点击与滚动，焦点不落到底层；覆盖页 Spacer/透明间隙占住命中层，不让滑动穿透到底层导航（参考 demo-app 播放页穿透事故）
- [ ] 路由/页面切换防连点/幽灵点击；底部吸底条留出滚动 padding 并避让系统导航栏/手势区

## 多视口自适应测试模板

- 按 `UI-SPEC.md` 第 3 节与共享模板 `templates/ui/ADAPTIVE-TEST-PLAN.md` 填写视口/条件矩阵（ID、端、视口/窗口、必须断言、自动化方式、结果、证据）。
- Android 手机 / TV 重点：360dp 窄屏与常规屏、横竖屏、字体 1.3×/关键页 200%、安全区；TV 720p/1080p/4K 过扫描安全边距、默认焦点、焦点顺序、返回键与遥控可达性；真机测试需用户明确许可，未执行写原因。
- `UI-SPEC.md` 第 3 节由 `doc_check.py` / `verify.py` 校验：`覆盖端` 必填、矩阵至少 1 行完整填写、声明的目标端必须有对应行（不适用写原因）；占位/待定/缺行会阻断静态门禁。

## 常见坑（来自 demo-app / SnapPreset 复盘）

1. **旧 WebView**：老设备 WebView 内核版本低，现代 JS / 媒体 API 可能不可用；关键播放页需保留原生兜底或能力探测。
2. **遥控器操作**：TV 端要有明确焦点态、返回键行为、默认焦点和可达性；不能只按触屏逻辑验收。
3. **存储路径**：切换外部存储/下载目录时，所有状态文件、缓存、数据库、导出文件必须同一套路径解析，不能漏改。
4. **发布包**：检查是否夹带调试文件、keystore、`.env`、下载目录、私人媒体文件；核对签名、版本号、包体大小和更新元数据。
5. **update.json / 更新通道**：新版本元数据要与实际包大小、哈希、版本号一致；发版仍需用户明确指令。
6. **权限与后台**：后台播放、通知、存储、网络权限在目标系统版本上验证；不要假设新权限模型自动兼容旧设备。
7. **真机边界**：未经用户明确要求，不执行 adb 安装、不注入按键、不自动做真机测试；获得指令后也只做被要求的事。
8. **纯重构**：拆分大文件时不改公开回调签名和业务行为，保持可编译、单测通过。

## 性能 / 稳定性 / 泄漏默认检查建议

- 按 `templates/audit/PERFORMANCE-STABILITY-CHECKLIST.md` 核对；涉及长列表/播放/同步/存储/缓存/后台/日志改动时必跑相关章节。
- 性能：冷启动/首屏（如 `adb shell am start -W`，仅在用户许可设备时执行）、关键页面卡顿/Compose 重组、长列表滚动、关键接口耗时、APK 包体与增量；未实测写“未执行”。
- 稳定性：低内存/后台回收/横竖屏切换/断网重试、WebView `onRenderProcessGone` 重建或原生兜底、崩溃/ANR 日志与恢复路径。
- 内存/资源泄漏：LeakCanary/Android Studio Memory Profiler（项目启用时）、页面销毁注销监听/定时器/协程、WebView/播放器/文件句柄释放、大图采样与缓存有界；静态未实测标“代码级（未实测）”。
- 敏感数据：Logcat/崩溃上报不输出 token、Cookie、个人或私密内容；剪贴板/导出/缓存最小化；发布前 `artifact_audit.py` 与白名单复核。

## 默认门禁配置示例

项目 `.devstandard.json`：

```json
{
  "standard_version": "0.1.27",
  "profile": "android-tv",
  "checks": [
    {"name": "unit-test", "command": "./gradlew testDebugUnitTest", "type": "unit", "required_for": "change"},
    {"name": "assemble", "command": "./gradlew assembleDebug", "type": "build", "required_for": "change"},
    {"name": "lint", "command": "./gradlew lintDebug", "type": "lint", "required_for": "change"}
  ],
  "release_commands": [
    {"name": "assemble-release", "command": "./gradlew assembleRelease", "type": "build", "required_for": "release"},
    {"name": "unit-test-release", "command": "./gradlew testReleaseUnitTest", "type": "unit", "required_for": "release"}
  ]
}
```

Windows 下按实际 wrapper 改为 `gradlew.bat` 或项目约定的命令。

## 覆盖率报告（changed lines）

- 单元测试后由现有 Gradle/JaCoCo 配置生成 JaCoCo XML（如项目已有 `jacocoTestReport` 任务），再运行 `python $HOME\dev\dev-standard\scripts\coverage_check.py --project . --report <app/build/reports/jacoco/.../jacocoTestReport.xml> --base <改动前 commit/tag> --min 70`，或给 `verify.py` 加 `--coverage-report <xml> --coverage-base <ref> --coverage-min 70`。
- 项目未配置覆盖率任务时在 TEST-PLAN 写“未测量 + 原因”，不得编造覆盖率或擅自引入依赖/改构建脚本。