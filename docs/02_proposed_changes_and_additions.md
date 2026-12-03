# Pipeline 方案变更提案：建议新增与修改清单（待确认）

> **目的**：在原版基线方案 [01_baseline_pipeline_v1.md](01_baseline_pipeline_v1.md) 的基础上，结合论文 `arXiv:2602.17222v1`（*Decoding the Human Factor*）的实证结论与我们实际掌握的数据源（自传 + 访谈 + 问卷），逐项列出**建议保持不变、建议新增、建议修改**的具体内容。  
> **用法**：请针对每一条（尤其是第 4 节的 6 项决策）直接反馈同意 / 调整意见，确认后我们将合并为最终定稿并立刻启动工程开发。

---

## 1. 保持不变的部分（直接沿用原版基线）

原版基线方案在工程严谨性上已经非常完善，以下核心设计与原则**完全保留，不做推翻**：

1. **核心建模公式与三大原则**：$P(A_t, M_t \mid H_{<t}, P_t, S_t)$，坚持 **Event-centric（事件中心）**、**Time-aware（时间感知）**、**Evidence-grounded（证据约束）**。
2. **Stage 0 → Stage 8 单人全流程与 11 个阶段产物文件**：保留 `00_source.json` ~ `08_training_samples.jsonl` / `08_split_assignments.jsonl` / `08_person_summary.json` 的分步落地架构，便于断点续跑与逐层排错。
3. **四种时间严格区分与 Rolling Profile 防泄漏机制**：严格区分 `event_time` / `person_age` / `reflection_time` / `record_time`；**先按截点过滤历史事件，再构建画像**，严禁全局读完再截取、严禁未来结果或事后反思进入输入（原版方案在这一点上比论文 Appendix B Example 1 的 DTD 样例更严谨，直接保留）。
4. **独立质检与防泄漏红线（Stage 6）**：保留独立的 `Evidence Verifier` + `Leakage Detector` 回查原文机制，以及 8 类错误码（`wrong_subject`、`unsupported_fact`、`unsupported_label`、`ambiguous_time`、`future_leakage`、`label_leakage`、`duplicate_event`、`invalid_options`）。
5. **“无证据填 `null`”与禁止伪造量表分数**：未经过标准化心理量表测量的自传/访谈，严禁生成伪精确的 Big Five Z-score。

---

## 2. 建议新增的部分（Additions）

以下为原版基线方案尚未展开、但结合论文和我们多源数据目标建议**新增**的模块与字段：

### [新增 1] 多源 Stage 0–1 入口适配器（新增「访谈」与「问卷」接入规范）
* **现状**：原版方案第 2.1 节提到了多来源，但 `00_source.json` 和 `01_segments.jsonl` 仅细写了单本自传（`source.type` 固定为 `autobiography`）。
* **建议新增**：
  * 将 `00_source.json` 的 `source.type` 扩展为枚举：`autobiography` | `interview` | `survey`。
  * **访谈适配器（`interview`）**：`01_segments.jsonl` 支持记录 `speaker_role`（`interviewer` / `subject`）与 `turn_index`，确保仅把受访者发言作为传主证据，主持人提问作为情境上下文。
  * **问卷适配器（`survey`）**：支持直接导入标准量表原始分、常模参数与单时点快照，跳过文本切分直接进入 Stage 4A（画像）和 Stage 4B（选择题标签）。

### [新增 2] 论文标准化心理量表结构（`psychometric_traits` 标准化计分与分档）
* **现状**：原版方案 `dimensions.personality.big_five` 仅预留了数值占位，未定义标准化分档结构，也未覆盖论文验证有效的其他量表（如 `EPQ-RS` 掩饰度、`BIS-11`/`UPPS-P` 冲动性、`CD-RISC-10` 韧性、`IUS-12` 不确定性不耐受、`Brief-COPE` 应对方式、`MSPSS` 社会支持、`MLQ-5X` 领导力、`ERQ` 情绪调节等）。
* **建议新增**：
  * 在 `04a_temporal_profiles.jsonl` 中为支持量表测量的心理特质提供统一对象结构：
    ```json
    {
      "instrument": "NEO-FFI",
      "raw_score": null,
      "z_score": -1.56,
      "bin": "low",
      "qualitative_value": null,
      "measurement_mode": "standardized_instrument"
    }
    ```
  * **问卷来源**填 `instrument` + `z_score` + `bin`（5 档：`very_low` / `low` / `normal` / `high` / `very_high`）；**自传/访谈来源**保持 `z_score: null, bin: null`，有据时仅填 `qualitative_value` 与原文 `evidence`。
  * 增补 `social_desirability`（对应 `EPQ-RS` Lie Scale）与 `uncertainty_tolerance`（对应 `IUS-12`）两个论文核心特质键。

### [新增 3] 6 大战略领域映射 + 标准化「5 选 1」行为策略选项库（补齐 `Distractor Generator`）
* **现状**：原版方案有 12 大行为分类，Stage 11 列了 `Distractor Generator`（选择题干扰项生成），但未给出标准选项体系；论文 `2602.17222v1` 的核心训练与评测强依赖标准化 5 选 1 策略选择题（例如面对违规要求：`1.完全拒绝 / 2.折中妥协 / 3.完全服从 / 4.升级上报 / 5.抽身退出`）。
* **建议新增**：
  * 在 `03_events.jsonl` 增加 `strategic_domain` 字段，与论文 6 大核心领域对齐并映射到原版 12 大类：
    * `trust_dynamics` / `conflict_and_resolution` / `power_and_influence` / `risk_and_decision` / `integrity_and_compliance` / `strategic_adaptation`
  * 建立**分领域标准行为策略选项模板库**，并在 Stage 8 导出器支持**双出口**：
    * **出口 A（`mcq` 选择题格式）**：优先使用原文明确选项；若允许，也可通过模板库/干扰项生成器构造 4~5 选 1（并在 `metadata.options_source` 严格区分 `explicit_in_source` 与 `generated_distractors`，严禁混淆）。
    * **出口 B（`open_action` / `open_motivation` 开放式格式）**：沿用原版第 6.3 节单任务格式，不强行编造选项。

### [新增 4] Stage 8 新增「跨场景留出（`unseen_scenario`）」评测协议
* **现状**：原版方案定义了 `unseen_person`、`temporal_holdout`、`cross_domain`、`few_shot_personalization`。
* **建议新增**：在 `08_split_assignments.jsonl` 的 `protocol` 枚举中增加 `unseen_scenario`（对齐论文 75% 场景训练 / 25% 未见场景测试协议），方便与论文基线做横向对比。

### [新增 5] Stage 0 上游语料准入筛选规范（针对现有本地书库）
* **现状**：我们本地 `~/datasets/` 现有 1,100+ 本公版书（`gutenberg_bio` + `bettergutenberg_autobiography_txt`），其中混杂第三人称传记、书信集、合集与纯文学游记。
* **建议新增**：在 Stage 0 入口前增加自动化**书目准入筛选器（Book Screener）**，按 4 个硬指标打分筛选：
  1. 第一人称单一传主（非第三方传记、非多人合集）；
  2. 明确的时间跨度与年龄/年份锚点密度；
  3. 决策事件密度（非纯风景/文学散文）；
  4. 明确可商用/研究授权。

---

## 3. 建议修改与微调的部分（Modifications）

以下为对原版基线细节的**轻量化优化与务实调整**：

### [修改 1] 画像维度优先级分层：聚焦论文验证的「黄金 15–20 维」
* **原版做法**：15 个大类共约 60 个二级字段平铺同等对待。
* **修改建议**：**Schema 保持全部兼容（不删原版字段）**，但在提示词抽取与试点验收报告中，将 **15–20 个高预测价值维度**标为 **Tier 1 核心维度**（依据论文 Table 4 实证：5 维 → 20 维 Accuracy 从 `0.480` 飙升至 `0.622`、Macro-F1 从 `0.256` 升至 `0.455`，超过 20 维后边际收益趋零）。
  * **Tier 1 核心维度建议**：人口统计（年龄/性别/职业）+ 大五人格（5 维）+ 冲动性/自控 + 韧性 + 适应性应对 + 不确定性容忍/风险偏好 + 情绪调节 + 社会支持 + 核心道德/个人价值观 + 条件行为规律（`conditional_rules`）。
  * **试点验收**：在 1 本真实自传跑通后，优先统计这 15–20 个核心维度的真实填充率，再决定其余长尾字段的取舍。

### [修改 2] 情境约束字段增加「标准化分档（Low / Moderate / High）」
* **原版做法**：`pre_decision.context`（如 `social_pressure`、`power_asymmetry`）和 `constraints` 多为自由文本短语。
* **修改建议**：参照论文 Appendix B 的结构化追问设计，在保留原版短语描述的同时，为关键约束增加可选的标准化强度分档（`low` / `moderate` / `high` / `null`），例如 `social_pressure_level`、`power_asymmetry_level`、`stakes_level`、`ambiguity_level`、`urgency_level`，降低自由文本噪声，提升 8B LoRA 模型的泛化能力。

### [修改 3] 明确第一版 SFT 导出目标与模型训练对接格式
* **原版做法**：第 6.2 节给出联合多选题 JSON，第 6.3 节给出单任务 JSON，未明确训练脚本直接读取哪种格式。
* **修改建议**：
  * `05_samples.jsonl` 和 `08_training_samples.jsonl` 保持**结构化 JSON 中间标准格式**；
  * 在 Stage 8 末尾增加可插拔的 **Prompt Formatter（导出模板层）**，一键生成两种训练文件：
    1. 对齐论文 Appendix B 风格的 `prompt` / `completion` JSONL（适用于 `Llama-3.1-8B-Instruct` 等 RS-LoRA 微调）；
    2. 结构化原始 JSONL（方便做消融实验 Exp 0–10 动态拼装字段）。

---

## 4. 待双方共同确认的 6 项决策（请同事批注）

确认以下 6 项后，我们即可冻结最终版 `v2.0` 规范并启动工程编码与单书试点：

| # | 待确认项 | 建议默认选项 | 同事确认意见（同意 / 修改为） |
|---|---|---|---|
| **D1** | **多源接入范围**：v1 工程是否按 `autobiography` + `interview` + `survey` 三类入口统一设计，但试点先跑通 **1 本英文第一人称自传 + 1 份访谈**？ | 同意（三入口统一 Schema，试点先跑自传+访谈） | [ ] 待确认 |
| **D2** | **画像字段优先级**：是否保留原版全部 15 大类字段兼容，但试点重点优化并考核 **Tier 1 核心 15–20 维** 的填充率与准确率？ | 同意 | [ ] 待确认 |
| **D3** | **选择题（MCQ）干扰项策略**：当自传/访谈原文没有明确给出备选项时，是否允许用 LLM + 标准策略模板库生成 4~5 选 1 干扰项（并标记 `generated_distractors`），还是第一版只对原文自带选项的事件生成 MCQ？ | 建议：先保留开放式真实样本为主；MCQ 同步支持，但严格区分 `explicit_in_source` 与 `generated_distractors` 两组，测试集优先用真实选项 | [ ] 待确认 |
| **D4** | **情境约束量化分档**：是否同意在 `pre_decision` 增加 `low/moderate/high` 标准化强度分档（如压力、紧迫度、利益权重）？ | 同意（无证据仍填 `null`） | [ ] 待确认 |
| **D5** | **训练端最终导出格式**：模型训练端第一版希望我们直接交付哪种 JSONL？（A. 论文式单行 JSON 回答的选择题 Prompt；B. 开放式 Action/Motivation JSON；C. 两者都导出） | 建议 C（底层同一份数据，Stage 8 双出口一键导出） | [ ] 待确认 |
| **D6** | **问卷（Survey）数据获取**：团队内部是否有现成的心理量表 + 场景决策问卷数据，还是需要我们同步调研可商用/可研究的公开心理学行为数据集？ | 待明确 | [ ] 待确认 |
