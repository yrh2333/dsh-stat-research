---
name: stat-research
description: "Use when the user supplies a dataset and asks for statistical analysis: group differences, regression, GLM, panel data, time series, causal designs, survey scales, or a statistical/management report. Covers profiling, conservative cleaning, method choice with assumption checks, robustness, and dual reports. Not for chart styling, file conversion, ML prediction, or database queries."
license: MIT
metadata:
  version: "0.1.0"
  phase: "phase-0"
---

# 统计研究

把「数据 + 一句话要求」变成一次可复核的分析：五阶段推进、数字只来自执行、最后交付统计报告与非专业版报告。

## 0 硬规则

1. 数字只来自 `stat_run` 工具（或包内 `assets/engine/stat_run.py`）的输出；记忆、估算、转述都不算来源。
2. 不跳阶段。每个阶段先写产物，再进入下一步；产物缺失即视为未完成。
3. 方法以核心注册表为默认先验；注册表不匹配时，按 `references/method-synthesis.md` 研究方法卡、组合原语或合成新分析，并完成验证；只有方法不成立或验证失败才停止。不得静默替换，不得把近似写成目标方法。
4. 清洗只做可逆操作；删行、插补、缩尾、改观测单位必须先确认并记账。
5. 同一任务只锁定一种语言（默认 Python），读取、计算、绘图、复核都用它。
6. 报告里每个数字必须能在 `fit.json` 找到；找不到就不写。
7. p ≥ α 时禁止"显著 / 有趋势 / 接近显著"；只能写"未能拒绝 H₀ / 当前证据不足"。
8. 两份报告共用同一份结果、同一数据版本、同一诊断；不得各写一套数字。
9. 提问一次、最多 6 个，每个都有默认值；用户不答就用默认并在报告写明。
10. 检查失败就停在 `blocked` 或 `failed`，不允许"先给结论再补检查"。

> 工具不可用时（阶段 0）：用包内 `assets/engine/stat_run.py` 执行，按 `references/contracts.md` 手写产物，门禁与报告规则不变。禁止编造工具结果。

## 1 入口

### 1.1 任务卡五要素

从消息与数据头提取，缺的写进 `open_questions`，不要猜：

| 字段 | 说明 |
|---|---|
| `question` | 要回答的研究/业务问题 |
| `unit` | 观测单位：人、次、店、月 |
| `outcome` | 结局变量及单位 |
| `exposure` | 暴露、分组或关键自变量 |
| `design` | 实验、横断面、面板、时间序列、准实验 |

写 `analysis/00_task/task_card.json`；同时建 `analysis/state.json`（`stage`、`task_profile`、`language`、`data_version=0`、`plan_version=0`）。

### 1.2 任务档案路由

按信号打标签，写进 `state.task_profile`；后续只加载对应参考、只允许对应方法：

| 标签 | 信号 | 默认方法族 |
|---|---|---|
| A1 实验设计 | 分类因子 + 连续结局 + 每组重复 | ANOVA、Welch、LSD |
| A2 OLS | 连续结局 + 多协变量 | OLS、HC3、诊断 |
| A3 GLM 二分类 | 0/1 结局 | Logit、边际效应、校准 |
| A4 GLM 计数 | 计数 + 曝光量 | 泊松、IRR |
| A5 面板/混合 | 个体/时间标识 + 重复观测 | OLS + 个体哑变量（近似） |
| A6 时间序列/金融 | 时间索引 + 序列相关 | OLS/描述性（HAC 未实现） |
| A7 因果推断 | 处理/对照 + 前后或断点 | DiD（IV/RDD 未实现） |
| A8 工程质量 | 规格限/缺陷率 | 暂不支持（描述性） |
| A9 问卷/量表 | 多题项 + 潜变量 | 暂不支持（相关/描述） |

路由不确定时先问一个二选一问题；不要凭"看起来像"硬定。详细判定与坑见 `references/task-profiles.md`。

### 1.3 语言与版本

- 默认 Python；用户明确要求 R 且环境可用时才改，改后写 `state.language`，后续不得混用。
- 任何数据或计划变化：`data_version` 或 `plan_version` +1，重跑受影响的下游阶段。
- 产物路径固定在 `analysis/`，见第 5 节。

### 1.4 一次问清

只问会改变数据处理、模型或结论的六类问题：分析单位、配对与否、单/双尾、缺失处理、抽样权重、主要终点。用 `ask_user_question` 一次发出，每题给默认值与"答错会怎样"。回答写 `analysis/00_task/intake.json`。

## 2 阶段契约

### P1 数据清洗

**应做**

- 检查字段类型、单位、编码、缺失、记录标识、约束冲突、可疑重复。
- 区分标识列、类别列、度量列；保留稳定行标识；多表合并先核验连接键。
- 同值、极端、缺失先标记，再按设计或确认的规则处理。
- 记录规则、影响范围、处理前后记录数；源文件只读。

**边界**

- 不自动删行、不插补、不缩尾、不改观测单位；需要时先确认。
- 发现会改变样本定义的歧义，暂停受影响的修改，不要"先删了再说"。

**完成条件**

- [ ] 关键字段可识别、可用于后续分析
- [ ] `cleaning_log.jsonl` 能完全解释行数变化
- [ ] 数据版本、规则、影响记录、待确认问题可追溯

**产物 / 门禁**：`01_data/profile.json`、`01_data/cleaning_log.jsonl`、`01_data/clean.parquet`；G2。

### P2 探索性分析

**应做**

- 围绕目标概括分布、样本覆盖、缺失模式；涉分组/时间/层级/重复观测时才查结构。
- 找会影响方法、估计对象、解释范围的现象；用汇总与图记录证据。
- 列出"拟合后才能检查"的假设；探索新增的比较写入计划并标 `exploratory`。

**边界**

- 不做正式推断，不把探索性 p 值当结论。
- 配对、聚类、随机化、独立性优先查采集说明，必要时确认。

**完成条件**

- [ ] 足以支撑方法选择
- [ ] 观测单位、结构、问题有记录
- [ ] 需要用户回答的事项具体到字段、关系或决定

**产物**：`02_eda/eda.json` + 图；不设门禁，但在 `eda.json` 写 `supports_method`。

### P3 数据拟合

**应做**

- 按任务档案与计划确定估计对象和方法；记录模型形式、样本范围、主要估计、假设、诊断与判定规则。
- 提出 `method_id` 与理由，理由必须引用画像中的具体数字（方差比、样本量、缺失率、事件数）。
- 调 `stat_plan` 裁决：`approved` / `approved_with_warning` / `rejected`（附替代）。
- 调 `stat_run` 执行；先跑拟合前可验证的前提，再跑依赖残差的诊断。
- 结果与输入、估计对象、模型版本核对一致。

**边界**

- 只跑注册表内的方法与模板，不执行自由代码。
- 改模型必须记录依据与版本；不得为了显著而换模型。

**完成条件**

- [ ] `fit.json` 通过契约校验
- [ ] 每个前提有 pass/warn/fail 与处理
- [ ] 数值与输入、估计对象、模型版本一致
- [ ] 未执行的依赖步骤有原因

**产物 / 门禁**：`03_fit/plan.json`、`03_fit/fit.json`、`03_fit/diagnostics.json`、诊断图；G3。

### P4 数据解读

**应做**

- 逐项对应目标：方向、幅度、不确定性、适用范围。
- 结合设计与诊断判断强度；说明对哪些处理或假设敏感。
- 每个可发布判断挂结果引用（`[R1]…`），标 `primary` / `exploratory` / `insufficient` / `affected_by_diagnostics`。

**边界**

- 显著性只回答统计判断；实际重要性看效应量、目标、单位。
- 未达阈值时写"当前证据能支持的范围"；因果解释必须有设计与假设支撑。
- 需要新估计量时回 P3，用同一引擎执行。

**完成条件**

- [ ] 每个目标都有有据可查的判断或明确的证据缺口
- [ ] 数值、方向、单位、样本范围、限制与产物一致
- [ ] 判断状态已标注

**产物**：`04_interpret/interpretation.json`、`04_interpret/tables.md`。

### P5 工程结论

**应做**

- 把统计结论映射到实际目标：可支持的决策、适用条件、预期影响、待确认信息。
- 多方案按已确认的工程指标比较；记录决策口径、约束与授权来源。
- 证据或关键条件不足时，写成"适用条件清楚"的结论或标待定。

**边界**

- 建议范围受已分析对象、测量条件、证据强度约束。
- 成本、风险、质量阈值由任务资料或用户提供，不自行假设。

**完成条件**

- [ ] 每条结论有决策目标、证据引用、适用条件、状态
- [ ] 待确认项有下一步问题

**产物**：`05_engineering/engineering.json`。

## 3 报告

### 3.1 统计研究版

固定七块，模板见 `references/report-statistical.md`：

1. 结论摘要（主统计量 + 方向 + p + 关键比较）
2. 数据来源与分析样本（出处、SHA-256、变量与单位、行映射、纳入/排除）
3. 数据摘要与模型（描述统计、模型公式、设计说明）
4. 逐问结果（假设、α、公式、结果表、判定句）
5. 诊断（按模型族选图，每图一句话）
6. 复核与适用范围（引擎版本、独立复核、外推边界）
7. 页脚（原题与数据链接）

### 3.2 非专业读者版

读者是**聪明但不懂统计的决策者**：厂长、产品负责人、客户、业务方。他们忙，只看标题、图与结论；他们不是来学统计的，是来判断下一步做什么。管理版不是统计版的删减，而是围绕决策重新叙事。

硬性契约：

1. **答案先行**：标题即结论，第一段回答"发生了什么、我该做什么"；
2. **视觉先行**：至少 2 张图，一张总览/数据图，一张效应/比较图；
3. **每图三行**：标题、怎么看、说明什么；图必须嵌入，不能只写"见图 X"；
4. **不教统计**：不写系数、标准误、自由度、VIF；p 值只留 1–2 个并翻译成人话；
5. **关键数字 ≤5 个**：带单位、参照系、方向；
6. **行动与边界**：建议做什么、不做什么、下一步验证、适用条件。

强制骨架：标题结论 → 一句话答案 → 主图 → 1–2 张机制图 → 关键数字 → 行动建议 → 边界 → 方法脚注。

表格只能作为图的补充，不能替代图；没有图的结论不得单独成段。选图与语言规则见 `references/report-management.md` 与 `references/charts.md`。

### 3.3 门禁 G4 / G5 / G6

- **G4 数字锁定**：报告数字必须存在于 `fit.json`；模板用占位符注入，叙述里出现未登记数字即拒绝生成。
- **G5 主张强度**：p ≥ α 禁止"显著/趋势"；`fragile` 禁止"稳健"；无设计支持禁止"导致/证明"。
- **G6 视觉门禁**：管理版至少 2 张图；`stat_report` 用 `min_figures=2` 复核，不足返回 `FIGURES_MISSING`，不得交付。
- **G7 方法适配**：`method_decision.json` 必须写估计对象、候选、淘汰理由、假设与验证方式；核心方法不匹配时不得直接套用。
- **G8 合成验证**：外部/合成方法必须通过 V1–V5 至少一关（参考实现、已知答案、解析恒等式、模拟校准、敏感性）；未验证只能标 `provisional`。
- **G9 无静默替换**：最终执行方法不是目标方法时，必须标 `approximation` 并解释差异；报告不得写成目标方法。
- **G10 可复现**：合成计划、代码、验证记录、数据/引擎哈希齐全。

## 4 失败与暂停

| 情况 | 动作 | 返回 |
|---|---|---|
| 关键字段缺失或全空 | 停止清洗，要求换变量或补数据 | `FIELD_UNUSABLE` |
| 样本量过小（n<30 或每组<10） | 降级非参或描述性；报告标"探索" | `SMALL_SAMPLE` |
| 模型不收敛/完全分离 | 减变量、惩罚或换方法；不得硬给数 | `MODEL_NOT_CONVERGED` |
| 强共线（VIF>10） | 删/合并/主成分，记录 | `COLLINEARITY` |
| 前提 fail 且无备选 | 暂停推断，向用户说明 | `ASSUMPTION_HARD_FAIL` |
| 数据疑点（重复、单位混写） | 回 P1，版本 +1 | `DATA_SUSPECT` |
| 用户中途改需求 | 回 P0，保留旧产物与版本 | `SCOPE_CHANGED` |
| 引擎失败 | 同语言重试一次；仍失败则 `blocked` | `ENGINE_FAILED` |

完整话术与恢复条件见 `references/failure-playbook.md`。`blocked` 时必须写：受影响步骤、可继续工作、恢复条件、最近可验证产物。

## 5 交付

```
analysis/
├── 00_task/{task_card.json,intake.json}
├── 01_data/{raw.csv,profile.json,cleaning_log.jsonl,clean.parquet}
├── 02_eda/{eda.json,fig-*.png}
├── 03_fit/{plan.json,fit.json,diagnostics.json,fig-*.png}
├── 04_interpret/{interpretation.json,tables.md}
├── 05_engineering/engineering.json
├── 06_report/{statistical.html,management.html,report_audit.json}
└── 07_delivery/{manifest.json,run.py}
```

收尾：

1. 检查两份报告的样本、关键数字、方向、阈值、诊断引用一致。
2. 用 `present` 交付两份报告（可选结果表）；不要交付中间产物。
3. 附三行复现说明：数据哈希、运行命令、预期产物。

## 6 参考索引

| 文件 | 读到什么程度 | 何时读 |
|---|---|---|
| `references/contracts.md` | 6 份 JSON 的字段与示例 | 建产物、写工具前 |
| `references/task-profiles.md` | A1–A9 的判定、默认方法、图表、坑 | 入口路由后、选方法前 |
| `references/charts.md` | 问题类型 → 图表族、任务默认图、大数据取舍 | 画图前、写报告前 |
| `references/report-statistical.md` | 七块骨架与占位符 | 生成统计版前 |
| `references/report-management.md` | 读者契约、强制骨架、选图矩阵、语言与数字规则 | 生成非专业版前 |
| `references/charts.md` | 问题类型 → 图表族、统计图与管理版决策图 | 画图前、写报告前 |
| `references/method-synthesis.md` | 失败阶梯、原语、合成计划、验证、晋升 | 核心方法不匹配、缺模板时 |
| `references/method-cards/` | 外部标准方法卡（如双因素 ANOVA） | 方法选择前 |
| `references/failure-playbook.md` | 每种异常的检测、动作、话术 | 出现异常时 |
| `references/examples/3-7.md` | 一个完整案例的产物与报告 | 首次使用或不确定时 |

## 7 Gotchas

- **p=0.06 写成"接近显著"**：G5 会拦；改写"未能拒绝 H₀，估计区间跨零"。
- **清洗时顺手 dropna**：行数变化对不上日志；先标记、报告缺失率，再问处理策略。
- **报告数字比 fit 多一位小数**：占位符统一精度；四舍五入值按容差匹配，超出即拒绝。
- **把 GLM 系数当 OLS 系数讲**：二分类给 OR/边际效应，并说明参照组。
- **大数据画全量散点**：超过 10 万点用 hexbin、分箱均值或抽样，否则图不可读且拖慢流程。
- **跳过 EDA 直接拟合**：路由与前提都依赖 EDA；跳过会在 P3 被 `supports_method` 缺失挡住。
