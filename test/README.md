# Tests

Two layers:

| 层 | 文件 | 作用 |
|---|---|---|
| 黄金测试 | `golden.py` | 15 个方法与组合/错误路径，共 18 例固定期望值，检测环境迁移与重构回归 |
| 报告门禁 | `report.mjs` | 数字锁定、`min_figures` 视觉门禁、未溯源数字拒绝 |
| 工具/集成 | `../方案/test/bundle-smoke.mjs`、`merge-smoke.mjs`（仓库外） | 工具 schema、路径白名单、skill provider、图表/manifest |

## 运行

```powershell
$env:DSH_STAT_PYTHON = "F:/path/to/python.exe"
npm test
```

`run.mjs` 先跑 `report.mjs` 的 3 个报告门禁用例，再解析 Python、检查 pandas/numpy/scipy/statsmodels，并以同一解释器运行 `golden.py` 的 18 例。夹具在临时目录生成，不写工作区。

## 期望值来源

| 标记 | 含义 | 例子 |
|---|---|---|
| `R` | R 或案例报告独立给出 | 3-7 ANOVA 的 F/p 与案例一致 |
| `truth` | 合成数据的真实参数 | OLS 斜率≈2、DiD ATT≈3 |
| `regression` | 首次运行后批准的基线 | Mann-Whitney、Wilcoxon、Welch ANOVA |
| `contract` | 只断言错误码/方向/显著性 | 负计数 → `NOT_COUNT` |

`regression` 类用例能防漂移，但不能单独证明公式正确；发布前建议用 R 对照一次并在此表登记。当前 3-7 ANOVA、t 检验与 pairwise LSD 已与案例数值对齐（LSD p=0.039241）。

## 容差

- 精确基线：绝对误差 ≤1e-6（p 值 ≤1e-9 的用例单独放宽）。
- 真值类：系数/ATT 允许 0.2–0.3 的抽样误差。
- 浮点差异来自 BLAS/平台，不逐位比较。

## 加用例

1. 在 `golden.py` 增加 `test_<nn>_<name>`；
2. 用固定夹具或已记录的真值；
3. 更新本文件的来源表；
4. `npm test` 全绿后再改版本号与 CHANGELOG。
