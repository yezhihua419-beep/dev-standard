# Profile: electron-next（Electron + Next.js 桌面应用）

## 适用

- Electron 主进程 / preload / 渲染进程
- Next.js 或同类前端构建产物
- NSIS / MSI / dmg / AppImage 桌面安装包
- 自动更新通道与签名

## 最低验证要求

- [ ] 单元测试 / 类型检查通过（按项目配置）
- [ ] 构建通过
- [ ] 端到端或启动冒烟验证通过（至少启动、核心页面、退出/更新检查）
- [ ] 发布前完成产物审计：包体异常、敏感文件、多余目录、签名/哈希
- [ ] 更新通道元数据与实际安装包一致，且保留上一版可回滚
- [ ] 按 `skills/test-standard/SKILL.md` 运行 `verify.py --run --gate change`（发布前 `--gate release`，e2e 纳入发布 gate），填写 `TEST-PLAN.md`；人工走查不替代可自动化单测

## 界面质量必查（按 `templates/audit/UI-QUALITY-CHECKLIST.md`）

- [ ] 有 `UI-SPEC.md` 或项目内既有视觉 Token；深浅色/主题切换后对比度与状态正常
- [ ] 最小窗口、常规/最大化、100%/125%/150% DPI 下布局不破；窄窗侧栏收起且主操作仍可见
- [ ] 弹层/模态阻断下层点击与滚动，焦点限制在弹层内并回到触发控件；z-index 使用统一层级表
- [ ] `-webkit-app-region: drag` 区域不吞按钮点击；透明窗口/置顶/点击穿透仅在明确场景启用并验证不误伤正常操作
- [ ] 自定义标题栏/底部固定栏不遮挡内容与窗口控制；标签按钮有可见 hover/focus 态
- [ ] 长列表/长文本/多语言不横向溢出；窗口 resize 不丢滚动位置与表单状态

## 多视口自适应测试模板

- 按 `UI-SPEC.md` 第 3 节与共享模板 `templates/ui/ADAPTIVE-TEST-PLAN.md` 填写视口/条件矩阵（ID、端、视口/窗口、必须断言、自动化方式、结果、证据）。
- Electron 桌面重点：最小窗口、常规/最大化、100%/125%/150% DPI、窄窗断点/侧栏收起、内容滚动不漏按钮、系统标题栏/拖拽区不吞点击、深浅色主题；优先用现有 Playwright Electron/e2e 设置窗口尺寸与缩放，未执行写原因。
- `UI-SPEC.md` 第 3 节由 `doc_check.py` / `verify.py` 校验：`覆盖端` 必填、矩阵至少 1 行完整填写、声明的目标端必须有对应行（不适用写原因）；占位/待定/缺行会阻断静态门禁。

## 常见坑（来自 demo-app 复盘）

1. **打包范围失控**：不要把仓库目录、`download/`、`storage/`、开发缓存、用户数据目录整体打进安装包；使用白名单 `files` / `extraResources`。
2. **包体突增**：发布前对比上一版大小与文件数；出现异常增长必须查清新增内容。
3. **数据目录**：运行时数据放系统用户数据目录，不写仓库或安装目录；切换根目录时覆盖全部受管目录。
4. **更新通道**：`latest.yml` / `update.json` / 哈希 / 文件名 / 版本号一致；上传后抽查可下载；禁用或替换不可用的镜像时验证回退。
5. **签名与安全**：核对签名、完整性和下载校验；不把私钥、令牌写进包内或仓库。
6. **主进程与渲染进程边界**：preload 暴露最小 API，不开放无约束 `nodeIntegration`。
7. **e2e 只跑过旧版本**：版本变更后 e2e 结果要重跑，不能拿旧记录冒充当前通过。
8. **发版边界**：构建、打包、上传通道、推送更新、发布声明是不同动作；未经用户明确指令不自动上传或推送。

## 性能 / 稳定性 / 泄漏默认检查建议

- 按 `templates/audit/PERFORMANCE-STABILITY-CHECKLIST.md` 核对；涉及长列表/大文件/同步/缓存/后台/日志改动时必跑相关章节。
- 性能：启动到首屏、主进程/渲染进程内存与进程数、关键接口耗时、包体/文件数对比；大文件与同步任务不阻塞主进程；未实测写“未执行”。
- 稳定性：启动/退出冒烟、窗口关闭重开、未捕获异常/渲染进程崩溃日志、更新检查失败降级、长时间运行（soak）记录。
- 内存/资源泄漏：BrowserWindow 关闭时清理 IPC/菜单/托盘/webContents 监听与定时器；文件流/句柄释放；DevTools heap snapshot 或进程内存趋势（未执行写未执行）。
- 敏感数据：日志/崩溃上报脱敏；不把 `.env`、用户数据、下载目录、日志/数据库打进包；发布前 `artifact_audit.py` 与白名单复核。

## 默认门禁配置示例

```json
{
  "standard_version": "0.1.26",
  "profile": "electron-next",
  "checks": [
    {"name": "lint", "command": "npm run lint", "type": "lint", "required_for": "change"},
    {"name": "typecheck", "command": "npm run typecheck", "type": "typecheck", "required_for": "change"},
    {"name": "unit", "command": "npm test", "type": "unit", "required_for": "change"},
    {"name": "build", "command": "npm run build", "type": "build", "required_for": "change"}
  ],
  "release_commands": [
    {"name": "e2e", "command": "npm run e2e", "type": "e2e", "required_for": "release"},
    {"name": "package", "command": "npm run dist", "type": "package", "required_for": "release"}
  ]
}
```

## 覆盖率报告（changed lines）

- 若项目已有 Vitest/Jest + c8/istanbul 覆盖率配置，生成 `lcov.info` 或 Cobertura XML 后运行 `python $HOME\dev\dev-standard\scripts\coverage_check.py --project . --report coverage/lcov.info --base <改动前 commit/tag> --min 70`，或给 `verify.py` 加 `--coverage-report <file> --coverage-base <ref> --coverage-min 70`。
- 未配置覆盖率工具时在 TEST-PLAN 写“未测量 + 原因”，不得编造覆盖率或擅自新增依赖。