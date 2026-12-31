# Profile: wechat-miniapp（微信小程序）

## 适用

- 微信小程序原生 / Taro / uni-app
- 云开发或自建后端小程序
- 面向国内用户的轻量工具

## 最低验证要求

- [ ] 代码检查 / 类型检查通过（按项目配置）
- [ ] 构建通过（开发者工具 CLI 或项目脚本）
- [ ] 核心路径真机或开发者工具走查（未执行真机必须标注）
- [ ] 发布前核对：隐私协议、用户信息收集、域名白名单、类目与审核风险、包体大小
- [ ] 不稳定外部数据源必须有降级/错误提示，不把失败伪装成空数据
- [ ] 按 `skills/test-standard/SKILL.md` 运行 `verify.py --run --gate change`（发布前 `--gate release`），填写 `TEST-PLAN.md`；默认 `smoke-test` 命令 `npm run smoke` 会按项目实际兼容 `smoke` / `smoke:all` / `smoke:test`（也可改为 `npm test`/`npm run smoke:all` 等真实脚本，并在 `type` 标注 unit/smoke）；真机/开发者工具实测需用户许可

## 界面质量必查（按 `templates/audit/UI-QUALITY-CHECKLIST.md`）

- [ ] 有 `UI-SPEC.md` 或项目内既有视觉 Token；颜色/字号/间距/圆角/z-index 不在页面里散落硬编码
- [ ] 小屏/大屏、iOS/Android、系统字体放大（至少 1.3×，关键页 200%）、长标题/长金额不截断、不横向溢出
- [ ] 固定底栏/自定义 tabBar 留出滚动底部 padding 并适配 `env(safe-area-inset-bottom)`；不遮挡内容与主操作
- [ ] 遮罩/弹层拦截下层点击（`catchtouchmove`/`pointer-events`/滚动锁），关闭后恢复滚动位置；路由切换防连点/幽灵点击
- [ ] 输入页键盘弹起不遮挡输入框与提交按钮；错误提示落在对应字段
- [ ] 触控热区建议 ≥44px（或平台等效值）；危险操作与常用操作拉开间距并有确认/撤销

## 多视口自适应测试模板

- 按 `UI-SPEC.md` 第 3 节与共享模板 `templates/ui/ADAPTIVE-TEST-PLAN.md` 填写视口/条件矩阵（ID、端、视口/窗口、必须断言、自动化方式、结果、证据）。
- 微信小程序重点：360px 窄屏 / 393px 常规屏 / 大屏、iOS/Android、系统字体 1.3× 与关键页 200%、安全区 `env(safe-area-inset-*)`、自定义 tabBar/固定底栏不遮内容、键盘弹起、rpx 与 px 使用边界；未执行写原因。
- `UI-SPEC.md` 第 3 节由 `doc_check.py` / `verify.py` 校验：`覆盖端` 必填、矩阵至少 1 行完整填写、声明的目标端必须有对应行（不适用写原因）；占位/待定/缺行会阻断静态门禁。
- `npm run smoke` 或现有组件测试只能作为自动化证据之一；未实测的真机/开发者工具视口在矩阵中写“未执行 + 原因”。

## 常见坑

1. **包体限制**：主包与总包有大小上限；图片进 CDN，非首屏用分包/懒加载。
2. **域名白名单**：请求、上传、下载、WebSocket 域名需在后台配置，不能用本地 IP 或未备案域名。
3. **审核与类目**：涉及用户生成内容、支付、医疗、教育等需要对应资质，先确认再开发。
4. **隐私协议**：调用用户信息、位置、相册、剪贴板前声明用途；未声明会导致审核失败或接口不可用。
5. **开发/生产隔离**：appid、接口地址、云环境、支付参数不能混用。
6. **弱网与授权失败**：首次授权拒绝、网络超时、接口失败要有可理解提示与重试路径。
7. **本地缓存**：清理/升级后 schema 变化要有迁移或兜底，不能因旧缓存崩溃。
8. **发布边界**：上传体验版、提交审核、正式发布是不同动作，默认都要用户明确指令。

## 性能 / 稳定性 / 泄漏默认检查建议

- 按 `templates/audit/PERFORMANCE-STABILITY-CHECKLIST.md` 核对；涉及长列表/媒体/同步/缓存/后台/埋点改动时必跑相关章节。
- 性能：主包/分包与总体积、首屏/页面切换、`setData` 数据量与次数、长列表分页与图片懒加载；可用开发者工具性能面板（未执行写“未执行”）。
- 稳定性：弱网/断网/超时/授权拒绝、旧缓存/配置升级迁移、页面卸载重进、异常不白屏；未实测写原因。
- 内存/资源泄漏：页面/组件 `onUnload` 清理 timer/轮询/全局事件/订阅，不无界缓存大对象或临时文件；静态结论标“代码级（未实测）”。
- 敏感数据：日志/埋点不输出用户隐私或令牌；不上传项目红线禁止上传的数据（以项目 `AGENTS.md` 为准）；发布前 `artifact_audit.py` 检查构建产物。

## 默认门禁配置示例

```json
{
  "standard_version": "0.1.26",
  "profile": "wechat-miniapp",
  "checks": [
    {"name": "lint", "command": "npm run lint", "type": "lint", "required_for": "change"},
    {"name": "typecheck", "command": "npm run typecheck", "type": "typecheck", "required_for": "change"},
    {"name": "smoke-test", "command": "npm run smoke", "type": "smoke", "required_for": "change"},
    {"name": "build", "command": "npm run build:mp-weixin", "type": "build", "required_for": "change"}
  ],
  "release_commands": [
    {"name": "preview", "command": "npm run preview:mp-weixin", "type": "package", "required_for": "release"}
  ]
}
```

`smoke-test` 的 `npm run smoke` 可替换为项目真实存在的 `test` / `smoke:all` 等脚本命令；发布 gate 会执行全部 checks 与 release_commands，至少包含一个 unit/integration/e2e/smoke 测试类命令。

## 覆盖率报告（changed lines）

- 若项目已有 Vitest/c8/istanbul 等覆盖率输出，生成 `lcov.info` 或 Cobertura XML 后运行 `python $HOME\dev\dev-standard\scripts\coverage_check.py --project . --report coverage/lcov.info --base <改动前 commit/tag> --min 70`，或给 `verify.py` 加 `--coverage-report <file> --coverage-base <ref> --coverage-min 70`。
- 微信小程序 `miniprogram-simulate` 单测可用其现有覆盖率工具；未配置时在 TEST-PLAN 写“未测量 + 原因”，不得编造覆盖率或擅自新增依赖。