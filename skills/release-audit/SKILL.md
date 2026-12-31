---
name: release-audit
description: 发布前审计流程：测试/构建/静态检查/安全审计、性能基线回归、稳定性与内存/敏感数据泄漏核对、安装包防泄漏与体积控制、更新通道与哈希核对、发布声明与回滚准备。适用于桌面、Android/TV、小程序和任何对外产物。
---

# Release Audit（发布审计）

**硬边界：审计通过不等于可以发版。未经用户明确指令，不上传、不推送远程、不发布、不推更新通道、不真机安装。**

## 流程

### 1. 变更与版本核对

- 列出本版本实际修复的问题/新增功能（按实际解决的问题写清楚，不写“修复了一些 bug”）。
- 核对版本号在代码、安装包、更新元数据中一致。
- 确认没有未提交/临时调试改动混入。

### 2. 验证证据

- 运行 `scripts/verify.py --project <dir> --run --gate release --json-report releases/<version>/test-report.json`（执行全部 checks + release_commands，并要求至少一个测试类命令）；未执行必须写明原因，不能拿静态检查或旧记录替代。项目 `.devstandard.json` 启用 `preflight` 时，gate 会先运行 `preflight.py --project <dir>`（feature）核对已确认 SPEC；覆盖率报告可用 `--coverage-report` / `--coverage-base` / `--coverage-min` 一并写入报告（或单独运行 `scripts/coverage_check.py`）。
- 核对测试、构建、静态检查、e2e/走查结果为本版本真实运行，不用旧版本记录替代。
- 准备 `TEST-PLAN.md`（模板 `templates/audit/TEST-PLAN.md`）作为发布审计材料：测试矩阵、通过/失败/跳过数量、耗时、覆盖率、证据级别、flaky/测试债、未执行项与豁免；按 `skills/test-standard/SKILL.md` 判定是否达到发布最低要求。
- 涉及长列表、媒体、网络/同步、存储/缓存、后台任务、数据库、权限/日志/埋点的版本，按 `templates/audit/PERFORMANCE-STABILITY-CHECKLIST.md` 核对：**性能目标/基线无回退、无已知崩溃/ANR/长稳问题、无已知内存/资源泄漏、无敏感数据运行日志/缓存/发布物泄漏**；未执行写“未执行”及风险，阻塞项不得放行。
- 未运行的检查必须写“未执行”并说明风险。

### 3. 产物审计

运行：

```powershell
python $HOME\dev\dev-standard\scripts\artifact_audit.py --path <安装包或产物目录>
```

- 解包目录（如 electron-builder 的 `win-unpacked`）是压缩前体积，未显式传 `--max-mb` 时超限只告警；发布判定以安装包体积为准，并同时审计安装包本身与更新元数据。
- 警告按类别聚合展示（每类最多 3 条示例）；放行前须逐类确认，不能只看示例。

必须人工复核：

- 包体大小与上一版对比，异常增长要定位新增文件
- 无密钥、`.env`、下载目录、私人文件、日志、数据库、仓库缓存
- 文件白名单/额外资源目录正确
- 签名/哈希/更新元数据与实际产物一致
- 更新通道可下载、可回滚到上一版

### 4. 安全与隐私

- 需要系统安全审查时，读 `skills/security-audit/SKILL.md` 并按 `templates/audit/SECURITY-AUDIT.md` 输出只读审计报告；**只有现有硬红线或已配置门禁失败可直接否决，P1/P2 默认 `Advisory` 不阻断发布**；发布红线（密钥、用户数据等进入发布物）不提供豁免。
- 权限最小化；不把用户数据或私密配置打包。
- 外部链接、第三方源、下载解析等遵守项目既定边界。
- 敏感字符串扫描结果逐项确认（误报要记录原因）。

### 5. 发布说明与回滚

- 写清：解决了什么、影响谁、如何验证、已知问题。
- 写清回滚方法（保留上一版安装包/元数据）。
- 获得用户明确发版指令后才执行上传/推送/发布。

## 输出

写入项目 `releases/<version>/RELEASE-AUDIT.md`，模板：`templates/audit/RELEASE-AUDIT.md`。

## 禁止

- 审计发现高风险问题仍宣称“可以发布”。
- 缺少本版本真实测试证据（`--gate release` 结果 / `TEST-PLAN.md`）仍放行，或把“未执行”写成通过。
- 把 `artifact_audit.py` 的“未发现规则命中”写成“绝对安全”。
- 自动上传更新通道或自动推送 Git tag。