# Statistical research

统计研究 bundle：一个 skill + 四个 Host 工具 + 固定 Python 引擎。

## 行为

- bundle 自带 skill provider，从包内 `skills/stat-research/SKILL.md` 读取技能；安装后无需再向 `.agents/skills` 放文件。
- `stat_profile` 只读数据，产出 `profile.json` 与 SHA-256。
- `stat_plan` 按注册表校验方法、档案、参数与含数字的理由。
- `stat_run` 自动探测 Python、预检依赖，再执行引擎；产出 `fit.json`、`figures/` 与 `manifest.json`。
- `stat_report` 扫描 Markdown 草稿，拒绝无法追溯到 `fit.json` 的数字。
- 所有输出路径必须落在 `workspaceRoot`（默认当前工作目录）内，越界返回 `OUTSIDE_WORKSPACE`。

## 方法

描述统计、t/Welch/配对 t、Mann-Whitney、Wilcoxon、相关、单因素/Welch 方差、OLS、Logit、Poisson、DiD。

## 可移植性

- 包内无绝对路径；
- Python 探测顺序：调用参数 → `config.pythonPath` → `DSH_STAT_PYTHON` → `python3` → `python` → `py -3`；
- 缺解释器返回 `PYTHON_NOT_FOUND`，缺包返回 `PYTHON_DEPS_MISSING` 并给出 `pip install -r requirements.txt`。

## 不适用

- Excel/Parquet/SPSS/Stata 读取；
- 机器学习、复杂抽样、多重插补；
- 交互式看板与完整报告排版。

## 版本

0.7.1 — 修复因子名为 A/B/C 时的 patsy 冲突；组合式 factorial ANOVA、方法合成协议、19 例黄金测试。
