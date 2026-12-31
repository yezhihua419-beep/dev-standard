# {{PROJECT_NAME}}

（一句话介绍项目）

## 开发标准

本项目使用用户个人开发标准 dev-standard {{STANDARD_VERSION}}，入口见 `AGENTS.md`。

## 目录

- `PROJECT.md`：产品定义与边界
- `STATE.md`：当前进度与下一步
- `DECISIONS.md`：关键决策
- `ISSUES.md`：问题台账
- `UI-SPEC.md`：项目级界面视觉、自适应、防穿透与操作便利性规范
- `feature-watchlist.json`：功能雷达的竞品来源、模块与观察清单（项目自己维护）
- `specs/`：改动规格
- `checkpoints/`：阶段检查点
- `audits/`：体验/发布审计
- `releases/`：发布记录
- `radar/`：功能雷达报告与快照状态

## 快速验证

```powershell
python {{STANDARD_PATH}}\scripts\verify.py --project . --run
python {{STANDARD_PATH}}\scripts\doc_check.py --project .
python {{STANDARD_PATH}}\scripts\feature_radar.py --project .
```