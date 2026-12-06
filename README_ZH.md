<p align="center">
  <img src="docs/readme-hero.svg" width="100%" alt="stat-research 流程：数据与要求、画像、计划、执行、报告">
</p>

# dsh-stat-research

<p align="center"><b>统计分析的每个数字都能追溯，而不是靠模型心算。</b></p>

<p align="center">
  <a href="./README.md">English</a> · 简体中文
</p>

<p align="center">
  <img alt="npm version" src="https://img.shields.io/npm/v/dsh-stat-research">
  <img alt="npm downloads" src="https://img.shields.io/npm/dm/dsh-stat-research">
  <img alt="DSH" src="https://img.shields.io/badge/DSH-0.2.2--rc.3%2B-4d6bfe">
  <img alt="Node" src="https://img.shields.io/badge/Node-22%2B-339933">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.10%2B-3776AB">
  <img alt="license" src="https://img.shields.io/badge/license-MIT-green">
</p>

面向 DeepSeek Harness 的**统计研究 skill + bundle**：先画像数据、再校验方法，用固定 Python 引擎执行，最后把报告里的每个数字锁到结果文件。

- **Skill**：任务路由、提问、五阶段流程、报告规则；
- **工具**：`stat_profile`、`stat_plan`、`stat_run`、`stat_report`；
- **引擎**：15 个方法、5 类图表、`manifest.json`。

---

## 为什么

| | |
|---|---|
| **数字来自执行** | 报告从 `fit.json` 取值；草稿里出现无法追溯的数字会被拒绝。 |
| **方法有门禁** | 注册表只放行 14 个方法；未知方法或档案不匹配会拒绝并给替代。 |
| **前提会被检查** | 诊断返回 `pass` / `warn` / `fail`；硬失败会阻止推断，而不是硬给一个数。 |
| **结果可复现** | `manifest.json` 记录数据、fit、引擎哈希、包版本与 seed。 |

## 安装

### 桌面端

打开 **插件 → 添加插件**，输入包名，或选择本仓库目录：

```text
dsh-stat-research
```

### 命令行

```sh
dsh plugin --profile web add dsh-stat-research
```

把 `web` 换成你的 profile 名（桌面端通常是 `desktop`）。本地 checkout 可以直接装目录：

```sh
dsh plugin --profile web add /path/to/dsh-stat-research
```

### 依赖

- DeepSeek Harness **0.2.2-rc.3+**，Node.js **22+**
- Python **3.10+**，安装引擎依赖：

```sh
python -m pip install pandas numpy scipy statsmodels matplotlib
```

`stat_run` 的 Python 解析顺序：`python_path` 参数 → `config.pythonPath` → `DSH_STAT_PYTHON` → `python3` → `python` → `py -3`。找不到解释器返回 `PYTHON_NOT_FOUND`，缺包返回 `PYTHON_DEPS_MISSING` 并给出安装命令。

## 快速开始

把数据文件和要求交给 agent：

> 分析 `data.csv`，比较各组差异，并生成统计报告和给管理者看的简报。

Skill 会依次调用：

1. `stat_profile` — 产出 `profile.json`：类型、缺失率、重复、离群值、SHA-256；
2. `stat_plan` — 校验方法、任务档案、参数与含数字的理由；
3. `stat_run` — 执行引擎，写出 `fit.json`、`figures/`、`manifest.json`；
4. `stat_report` — 审计草稿数字，返回标准结果表。

## 方法

| 类别 | 方法 |
|---|---|
| 描述 | `descriptive` |
| 组间比较 | `t_test`、`welch_t`、`paired_t`、`mann_whitney`、`wilcoxon`、`one_way_anova`、`welch_anova`、`anova`（多因子/交互/ANCOVA）、`pairwise`（LSD/Tukey，可传模型 MSE） |
| 关联 | `correlation`（Pearson / Spearman） |
| 回归 / GLM | `ols`、`logit`、`poisson` |
| 因果 | `did`（HC3 或聚类标准误） |

## 工具

| 工具 | 作用 |
|---|---|
| `stat_profile` | CSV/TSV 画像，写 `profile.json`，不改源文件。 |
| `stat_plan` | 注册表校验：方法、任务档案、必填参数、理由必须引用数据数字。 |
| `stat_run` | 固定引擎执行；不跑自由代码；带超时与依赖预检。 |
| `stat_report` | 数字锁定：草稿数字必须能在 `fit.json` 找到；返回结果表。 |

## 图表

组均值 + 95%CI · 系数森林图 · 残差 Q–Q + 残差 vs 拟合 · Logistic 校准图 · 相关散点。图表可选：失败只记 `CHARTS_FAILED`，不阻断分析。

## 配置

| 字段 | 默认 | 说明 |
|---|---|---|
| `pythonPath` | 自动探测 | Python 解释器 |
| `enginePath` | 包内 `assets/engine/stat_run.py` | 引擎脚本 |
| `skillsRoot` | 包内 `skills/` | 技能目录 |
| `workspaceRoot` | 会话 cwd | 输出必须落在其中，越界返回 `OUTSIDE_WORKSPACE` |

## 工作方式

```
数据 + 要求
  → 画像（事实、SHA-256）
  → 计划（注册表、理由）
  → 执行（fit、诊断、图表、manifest）
  → 报告（数字锁定、统计版 + 非专业版）
```

Skill 负责流程、提问与叙事；工具负责校验、执行与数字溯源。计划无法进入未实现该方法的引擎；报告无法写入 `fit.json` 之外的数字。

## 兼容性

| 组件 | 要求 |
|---|---|
| DeepSeek Harness | `>= 0.2.2-rc.3` |
| Node.js | `>= 22` |
| Python | `>= 3.10` |
| Python 包 | pandas、numpy、scipy、statsmodels、matplotlib |

## 安全与限制

- 引擎只接受注册表方法与参数，不执行模型自由编写的代码。
- 输出被限制在 `workspaceRoot`；输入可读取 OS 用户可访问的任意路径。
- 0.6 不支持：面板/混合模型、控制图、信度/因子模型、IV/RDD、复杂抽样、多重插补。
- `stat_profile` 只读 CSV/TSV；引擎在安装对应 pandas 扩展后可读 Excel/Parquet/Stata/SPSS。
- 插件以 Harness 进程权限运行；工具审批不构成对插件代码的沙箱。详见 [SECURITY.md](./SECURITY.md)。

## 文档

| 文档 | 内容 |
|---|---|
| [SKILL.md](./skills/stat-research/SKILL.md) | 流程、路由、报告规则 |
| [docs/DETAIL.md](./docs/DETAIL.md) | 插件详情页 |
| [CHANGELOG.md](./CHANGELOG.md) | 版本记录 |
| [CONTRIBUTING.md](./CONTRIBUTING.md) | 目录、测试、发布 |
| [SECURITY.md](./SECURITY.md) | 权限与边界 |
| [test/README.md](./test/README.md) | 黄金测试与期望值来源 |

## 开发

```powershell
$env:DSH_STAT_PYTHON = "F:/path/to/python.exe"
npm test      # 3 个报告门禁 + 18 例黄金测试
npm pack      # 37 个条目，约 48KB
```

仓库已是发布形状：`package.json` 指向最终路径，`test/` 不进入 npm 包，`CHANGELOG.md` 随包发布。

## License

MIT。为 [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) 生态构建。
