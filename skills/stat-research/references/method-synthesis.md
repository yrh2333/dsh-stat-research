# 方法合成协议（MSP）

> 核心原则：**缺模板不是失败，是合成的触发条件。**  
> 先复用原语，再组计划，必要时生成受限代码，最后用参考实现或已知答案验证；验证不过才降级或停止。

---

## 1 失败阶梯

| 层级 | 做法 | 状态 |
|---|---|---|
| S0 | 核心模板直接可用 | `core` |
| S1 | 核心方法 + 公式/项规格可表达 | `composed` |
| S2 | 借用多个模板的原语，合成新分析 | `synthesized` |
| S3 | 只能近似 | `approximation`，必须标注 |
| S4 | 方法不成立，或合成后验证失败 | `blocked` / `unverified` |

"没有模板"只触发 S1/S2，不触发 S4。

---

## 2 原语层

原语是稳定、可复用、有明确输入/输出/假设的函数；合成计划是原语的 DAG，不是黑箱代码。

| 原语 | 来源 | 输入 | 输出 |
|---|---|---|---|
| `fit_ols_formula` | `regression.ols` / `factorial.anova_factorial` | 公式、数据 | 模型、残差、拟合值 |
| `anova_table` | `factorial.anova_factorial` | 模型、type | SS/df/MS/F/p |
| `partial_eta_squared` | `factorial.anova_factorial` | SS、残差 SS | 效应量 |
| `pairwise` | `pairwise.pairwise` | 组、MSE、df | 对比、p、CI |
| `diagnostics` | `common.py` / `regression.py` | 模型/残差 | Shapiro、Levene、VIF、R² |
| `formula_for` | `factorial.formula_for` | 因子、协变量、交互 | 公式字符串 |

已落地的第一个组合方法族：**`anova`（单/多因子、交互、协变量、区组）**，由 OLS 设计矩阵 + ANOVA 表 + partial η² + 诊断组合而成。它不是一个 `two_way_anova` 变体，而是覆盖整个方差分析族的公式入口。

---

## 3 合成计划

```json
{
  "mode": "composed",
  "method_card": "two_way_anova",
  "steps": [
    {"id": "fit", "primitive": "fit_ols_formula", "formula": "yield ~ C(pressure) * C(temperature)"},
    {"id": "table", "primitive": "anova_table", "input": "fit", "type": 2},
    {"id": "effect", "primitive": "partial_eta_squared", "input": "table"},
    {"id": "diag", "primitive": "diagnostics", "input": "fit"},
    {"id": "tukey", "primitive": "pairwise", "input": "fit", "factor": "pressure"}
  ],
  "validation": {
    "reference": "Design Expert / R",
    "checks": ["F_A", "F_B", "F_AB", "p_AB"]
  }
}
```

规则：

- 每一步只调用已登记原语；
- 步骤输入只能来自前序步骤或原始数据；
- 不允许网络、文件系统写入工作区外、任意 import；
- 代码/计划落盘、哈希、可复现；
- 合成方法默认**任务级**，不自动升级为注册表方法。

---

## 4 验证阶梯

| 级别 | 方法 | 适用 |
|---|---|---|
| V1 | 与参考实现对照（R/statsmodels/Design Expert） | 首选 |
| V2 | 教科书例题/已知答案 | 有标准例 |
| V3 | 解析恒等式（SS 分解、df 可加、OLS 等价） | 无外部实现 |
| V4 | 模拟校准（已知真值、覆盖率） | 新效应量/区间 |
| V5 | 敏感性/替代实现 | 前四关都弱 |

验证结果写 `synthesis_validation.json`。没有验证的合成结果只能标 `provisional`，不能写"显著/稳健/导致"。

---

## 5 示例：双因素 ANOVA

目标：`yield ~ pressure * temperature`，每格 2 次重复。

借用：

| 步骤 | 借自 |
|---|---|
| 设计矩阵 | `fit_ols_formula`（哑变量 + 交互） |
| 方差表 | `anova_table`（Type II） |
| 效应量 | `partial_eta_squared` |
| 诊断 | `diagnostics`（Shapiro、R²；每格 n=2 时 Levene 跳过） |
| 两两 | `pairwise` + 模型 MSE/df |

验证（Tutorial 2 / Problem 5-6）：

| 项 | 期望 |
|---|---|
| A | F=21.59，p=0.0004 |
| B | F=8.47，p=0.0085 |
| AB | F=0.97，p=0.4700 |

通过后状态：`synthesized + verified`。  
不通过：`synthesis_unverified`，不进入推断报告。

---

## 6 安全边界

- 合成不等于放任：只允许受控原语/受限代码；
- 不得为了显著而合成；主方法先定，敏感性分析另列；
- 近似必须标注（`approximation`），并说明与目标方法的差异；
- 外部来源只作为资料，不执行网页代码；
- 至少两个独立权威来源支持方法选择；
- 合成失败时，保留可验证的中间产物，说明恢复条件。

---

## 7 晋升机制

1. 任务级合成 → 多案例验证 → 方法卡；
2. 方法卡 → 通用模板 → 黄金测试 → 注册表；
3. 晋升必须带：方法卡、验证记录、至少一个已知答案用例、失败模式。

---

## 8 门禁

- **G7 方法适配**：`method_decision.json` 有估计对象、候选、淘汰理由、假设、验证方式；
- **G8 合成验证**：V1–V5 至少一关通过；
- **G9 无静默替换**：合成/近似必须标注，报告不得写成目标方法；
- **G10 可复现**：计划、代码、验证、哈希齐全。
