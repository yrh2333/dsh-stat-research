# 数据契约

六个产物文件的最小字段集。字段名固定；新增字段可以，删除或改名不行。

路径根：`analysis/`。所有写入使用 UTF-8；数值保留完整精度，展示精度由报告层决定。

---

## 1 `00_task/task_card.json`

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `task_id` | string | 是 | 稳定标识，如 `3-7` |
| `question` | string | 是 | 研究/业务问题 |
| `unit` | string | 是 | 观测单位 |
| `outcome` | string | 是 | 结局变量名 |
| `outcome_unit` | string | 否 | 单位，如 `lb/in²` |
| `exposure` | string | 是 | 暴露/分组/关键自变量 |
| `design` | enum | 是 | `experiment` / `cross_sectional` / `panel` / `time_series` / `quasi_experiment` |
| `task_profile` | enum | 是 | `A1`…`A9` |
| `deliverables` | string[] | 是 | 默认 `["statistical_report","management_report"]` |
| `open_questions` | object[] | 是 | `{id, why, impact}` |

```json
{
  "task_id": "3-7",
  "question": "拌合工艺是否影响抗拉强度",
  "unit": "一次强度测量",
  "outcome": "tensile_strength_lb_per_in2",
  "outcome_unit": "lb/in²",
  "exposure": "mixing_technique",
  "design": "experiment",
  "task_profile": "A1",
  "deliverables": ["statistical_report", "management_report"],
  "open_questions": []
}
```

---

## 2 `00_task/intake.json`

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `unit` | string | 是 | 确认后的分析单位 |
| `paired` | boolean | 是 | 是否配对 |
| `tails` | enum | 是 | `two` / `one_sided_greater` / `one_sided_less` |
| `missing_policy` | string | 是 | `listwise` / `listwise+sensitivity` / `impute` |
| `weights` | string \| null | 是 | 权重列名或 null |
| `primary_endpoint` | string | 是 | 主要终点 |
| `defaulted` | string[] | 是 | 用了默认值的字段 |
| `answered_at` | string | 是 | ISO 8601 |

```json
{
  "unit": "一次强度测量",
  "paired": false,
  "tails": "two",
  "missing_policy": "listwise",
  "weights": null,
  "primary_endpoint": "tensile_strength_lb_per_in2",
  "defaulted": ["tails", "missing_policy"],
  "answered_at": "2026-12-03T16:20:00+08:00"
}
```

---

## 3 `01_data/profile.json`

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `dataset` | object | 是 | `rows`、`cols`、`sha256`、`encoding`、`path` |
| `columns` | object[] | 是 | 每列：`name`、`dtype`、`missing_rate`、`unique`、`sample`、`outliers`、`suspicious` |
| `issues` | object[] | 是 | `{level, code, column?, count?}` |
| `suggested_questions` | object[] | 否 | `{id, reason}` |
| `supports_method` | boolean | 否 | 由 EDA 写入 |

```json
{
  "dataset": { "rows": 16, "cols": 2, "sha256": "3f11c0…", "encoding": "utf-8" },
  "columns": [
    { "name": "mixing_technique", "dtype": "category", "missing_rate": 0, "unique": 4, "suspicious": [] },
    { "name": "tensile_strength_lb_per_in2", "dtype": "float", "missing_rate": 0, "unique": 16,
      "outliers": { "iqr": 0, "z3": 0 }, "suspicious": [] }
  ],
  "issues": [],
  "suggested_questions": []
}
```

---

## 4 `03_fit/plan.json`

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `decision` | enum | 是 | `approved` / `approved_with_warning` / `rejected` |
| `method` | string | 是 | 注册表 `method_id` |
| `parameters` | object | 是 | 变量、分组、协变量、α |
| `rationale` | string | 是 | 必须引用画像数字 |
| `evidence` | object[] | 是 | `{ref, fact}` |
| `assumptions_to_test` | string[] | 是 | 诊断项 id |
| `fallback` | string \| null | 是 | 备选方法 |
| `version` | number | 是 | 计划版本 |

```json
{
  "decision": "approved",
  "method": "one_way_anova",
  "parameters": { "outcome": "tensile_strength_lb_per_in2", "group": "mixing_technique", "alpha": 0.05 },
  "rationale": "单一分类因子 4 水平、每格 4 条、结局连续，符合单因素方差分析",
  "evidence": [{ "ref": "profile.columns.mixing_technique.unique", "fact": "4" }],
  "assumptions_to_test": ["normality_residuals", "equal_variance"],
  "fallback": "welch_anova",
  "version": 1
}
```

---

## 5 `03_fit/fit.json`

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `method` | string | 是 | 与 plan 一致 |
| `n` | number | 是 | 实际纳入样本 |
| `estimates` | object[] | 是 | 每项：`term`、`estimate`、`se`、`ci95`、`p`、`effect_size?` |
| `diagnostics` | object[] | 是 | `{test, stat, p?, verdict}` |
| `warnings` | object[] | 是 | `{code, message}` |
| `seed` | number | 是 | 随机种子 |
| `engine` | object | 是 | `{language, version, packages}` |

```json
{
  "method": "one_way_anova",
  "n": 16,
  "estimates": [
    { "term": "mixing_technique", "df": [3, 12], "f": 12.7281, "p": 0.0004887 }
  ],
  "diagnostics": [
    { "test": "shapiro_residuals", "stat": 0.97, "p": 0.83, "verdict": "pass" },
    { "test": "levene", "stat": 0.42, "p": 0.74, "verdict": "pass" }
  ],
  "warnings": [],
  "seed": 20261203,
  "engine": { "language": "python", "version": "3.11.9", "packages": { "scipy": "1.14.1" } }
}
```

---

## 6 `07_delivery/manifest.json`

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `data_sha256` | string | 是 | 原始数据哈希 |
| `clean_sha256` | string | 是 | 清洗后数据哈希 |
| `method` | string | 是 | 方法 id |
| `plan_version` | number | 是 | 计划版本 |
| `script` | string | 是 | `run.py` |
| `script_sha256` | string | 是 | 脚本哈希 |
| `seed` | number | 是 | 随机种子 |
| `created_at` | string | 是 | ISO 8601 |
| `artifacts` | object[] | 是 | `{path, sha256}` |

```json
{
  "data_sha256": "3f11c0…",
  "clean_sha256": "9a02be…",
  "method": "one_way_anova",
  "plan_version": 1,
  "script": "run.py",
  "script_sha256": "…",
  "seed": 20261203,
  "created_at": "2026-12-03T16:30:00+08:00",
  "artifacts": [{ "path": "03_fit/fit.json", "sha256": "…" }]
}
```

---

## 7 `state.json`（不参与报告，只用于流程）

```json
{
  "task_id": "3-7",
  "stage": "P3",
  "task_profile": "A1",
  "language": "python",
  "data_version": 1,
  "plan_version": 1,
  "status": "in_progress",
  "resume": { "blocked_on": null, "next": "fit" }
}
```

约束：`status` ∈ `in_progress` / `blocked` / `failed` / `completed`；`blocked` 时 `resume` 必须写恢复条件。
