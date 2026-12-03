# 论文参考：arXiv:2602.17222v1 核心拆解与指标汇总

* **论文标题**：*Decoding the Human Factor: High Fidelity Behavioral Prediction for Strategic Foresight*
* **作者 / 机构**：Ben Yellin, Ehud Ezra, Mark Foreman, Shula Grinapol（OMGene AI Lab，2026-01）
* **原文链接**：https://arxiv.org/html/2602.17222v1

---

## 1. 核心数据与训练配置

* **受试者规模**：目标 2,500 名真人（美国英语主群体 + 以色列希伯来语子群体）。
* **心理量表体系**：20 套标准心理量表，汇总为 **$K=74$ 个特质维度**，经标准化后分档。
* **行为场景库**：55 个固定场景，分 3 类（`Retro` 重大人生回顾 / `DTD` 近 12 个月日常事件 / `Hypothetical` 假设情境），覆盖 **6 大行为领域**：
  1. `Trust Dynamics`（信任动态）
  2. `Conflict and Resolution`（冲突与解决）
  3. `Power and Influence`（权力与影响）
  4. `Risk and Decision Behavior`（风险与决策行为）
  5. `Integrity and Compliance`（诚信与合规）
  6. `Strategic Adaptation`（策略适应）
* **基座与 LoRA 训练配置**：`Llama-3.1-8B-Instruct` + `RS-LoRA`（全线性层，`r=16`, `alpha=32`, `dropout=0.1`），2 epochs，`lr=5e-5`，推理阶段强制输出单行 JSON `{"predictions": {"Q4": 5, "Q5": 3}, "reasoning": {...}}`。
* **评测切分**：Held-out Scenario（75% 场景训练、25% 未见场景测试）；主指标为 **Balanced Accuracy** 与 **Macro-F1**（5 选 1 随机基线约 `0.20`）。

---

## 2. 关键实验发现：特质维度缩放曲线（Table 4 原文数据）

| 模型 | 5 维（仅大五）Acc / F1 | 10 维 Acc / F1 | **20 维 Acc / F1** | 40 维 Acc / F1 | 74 维 Acc / F1 |
|---|---|---|---|---|---|
| **LBM-2（8B LoRA 微调）** | `0.480` / `0.256` | `0.564` / `0.386` | **`0.622` / `0.455`** | `0.615` / `0.443` | `0.628` / `0.478` |
| Claude 4.5 Sonnet（仅 Prompt） | `0.464` / `0.250` | `0.468` / `0.252` | `0.460` / `0.243` | `0.472` / `0.257` | `0.468` / `0.245` |
| Llama 3.1 8B（未微调基座） | `0.427` / `0.164` | `0.424` / `0.163` | `0.427` / `0.164` | `0.428` / `0.164` | `0.427` / `0.164` |
| Grok 4（仅 Prompt） | `0.370` / `0.167` | `0.384` / `0.172` | `0.384` / `0.184` | `0.399` / `0.194` | `0.379` / `0.180` |

**核心结论**：
1. 仅靠 Prompt 存在明显的“复杂度天花板”，必须通过监督微调（SFT / LoRA）才能吃透高维心理画像；
2. **15–20 维是投入产出比最高的甜点区**（5 → 20 维带来几乎全部性能跃升，20 → 74 维边际收益递减）。

---

## 3. 附录 A.2 完整 15 项特质表（Table 2 原文整理）

| # | Trait（特质） | 中文含义 | 量表 | 题数 | 标准化与分档规则 |
|---|---|---|---|---:|---|
| 1 | `Openness` | 开放性 | NEO-FFI | 12 | Schmitt(2007) 常模，5 档（`±1σ, ±2σ`） |
| 2 | `Conscientiousness` | 尽责性 | NEO-FFI | 12 | 同上 |
| 3 | `Extraversion` | 外向性 | NEO-FFI | 12 | 同上 |
| 4 | `Agreeableness` | 宜人性 | NEO-FFI | 12 | 同上 |
| 5 | `Neuroticism` | 神经质 | NEO-FFI | 12 | 同上 |
| 6 | `Lie / Social Desirability` | 掩饰度 / 社会期许 | EPQ-RS | 12 | `0–4` 低 / `5–8` 正常 / `9–12` 高掩饰 |
| 7 | `Impulsivity` | 冲动性 | BIS-11 | 30 | `≤52` 低 / `53–71` 中 / `≥72` 高 |
| 8 | `Resilience` | 心理韧性 | CD-RISC-10 | 10 | 人群常模四分位（低/中/高） |
| 9 | `Optimism` | 乐观倾向 | LOT | 8 | 原始分 8–40 三分位（低/中/高） |
| 10 | `Intolerance of Uncertainty` | 不确定性不耐受 | IUS-12 | 12 | `12–30` 低 / `31–45` 中 / `46–60` 高 |
| 11 | `Social Support` | 感知社会支持 | MSPSS | 12 | 均分 `1–2.9` 低 / `3–5` 中 / `>5` 高 |
| 12 | `Coping Style (Adaptive)` | 适应性应对方式 | Brief-COPE | 12 | 中位数或三分位（低/中/高） |
| 13 | `Psychological Distress (GSI)` | 心理困扰总指数 | BSI | 53 | T 分数 `≥63` 临床显著 |
| 14 | `Transformational Leadership` | 变革型领导力 | MLQ-5X | 20 | `0–1.9` 低 / `2.0–2.9` 中 / `3.0–4.0` 高 |
| 15 | `PTSD Severity` | 创伤后应激严重度 | PCL-5 | 20 | `<33` 非临床 / `≥33` 高风险 |

**附录 A.1 中其余量表**：`UPPS-P`（5 维冲动）、`Hope Scale`（希望感）、`Mastery Scale`（个人掌控感）、`ERQ`（情绪调节）、`PBI`（父母教养）、`DeJong Gierveld`（孤独感）、`WHO-5`（主观幸福感）、`ADHD Screening`、`AUDIT`（酒精风险）。
