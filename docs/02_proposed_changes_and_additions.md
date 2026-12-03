# Pipeline 方案变更提案：建议新增与修改清单（待确认）

> **目的**：在原版基线方案 [01_baseline_pipeline_v1.md](01_baseline_pipeline_v1.md) 的基础上，结合论文 `arXiv:2602.17222v1`（*Decoding the Human Factor*）的实证结论与现有语料情况，列出最小化的**新增与微调建议**，确认后合并为最终定稿并启动工程开发。

---

## 1. 保持不变的部分（直接沿用原版基线）

原版基线方案在工程严谨性上已经非常完善，以下核心设计与数据结构**完全保留**：

1. **核心建模公式与三大原则**：$P(A_t, M_t \mid H_{<t}, P_t, S_t)$，坚持 **Event-centric（事件中心）**、**Time-aware（时间感知）**、**Evidence-grounded（证据约束）**。
2. **Stage 0 → Stage 8 全流程与 11 个阶段产物文件**：保留 `00_source.json` ~ `08_training_samples.jsonl` / `08_split_assignments.jsonl` / `08_person_summary.json` 的分步落地架构，便于断点续跑与逐层排错。
3. **四种时间区分与 Rolling Profile 防泄漏机制**：严格区分 `event_time` / `person_age` / `reflection_time` / `record_time`；先按截点过滤历史事件，再构建画像，严禁未来结果或事后反思进入输入。
4. **独立质检与防泄漏红线（Stage 6）**：保留独立的 `Evidence Verifier` + `Leakage Detector` 回查原文机制与 8 类错误码。
5. **“无证据填 `null`”与禁止伪造量表分数**：未经过标准化心理量表测量的自传/访谈，严禁生成伪精确的 Big Five Z-score。

---

## 2. 建议新增的部分（Additions）

### [新增 1] 多源 Stage 0–1 入口适配器（支持「访谈」与「问卷」接入）
* **现状**：原版方案 `00_source.json` 的 `source.type` 固定为 `autobiography`，`01_segments.jsonl` 按书籍章节与段落设计。
* **建议新增**：
  * 将 `00_source.json` 的 `source.type` 扩展为：`autobiography` | `interview` | `survey`。
  * **访谈入口（`interview`）**：`01_segments.jsonl` 增加 `speaker_role`（`interviewer` / `subject`）与 `turn_index`，确保仅将受访者发言作为传主证据，主持人提问作为情境上下文。
  * **问卷入口（`survey`）**：支持直接导入标准量表原始记录与作答，跳过文本切分直接进入 Stage 4A / 4B。

### [新增 2] Stage 0 本地书库准入筛选器（Book Screener）
* **现状**：本地 `~/datasets/` 现有 1,100+ 本公版书（`gutenberg_bio` + `bettergutenberg_autobiography_txt`），其中混杂第三人称传记、书信集、多人合集与游记散文。
* **建议新增**：在 Stage 0 入口前增加纯 Python 自动化**书目准入筛选器**（不改动任何下游 Schema），按 4 项指标筛选高质量自传再进入抽取，节省大模型调用成本：
  1. 第一人称单一传主（排除第三方传记与多人合集）；
  2. 明确的时间跨度与年龄/年份锚点密度；
  3. 决策事件密度（排除纯景物/文学散文）；
  4. 明确的可商用/研究授权。

---

## 3. 建议修改与微调的部分（Modifications）

### [修改 1] 画像维度优先级分层：试点聚焦论文验证的「核心 15–20 维」
* **原版现状**：`dimensions` 包含 15 个大类共约 60 个二级字段，平铺同等对待。
* **微调建议**：**原版约 60 个字段全部保留（结构完全不变）**，但在试点调优与验收统计中，参考论文 `arXiv:2602.17222v1` Table 4 的实证结论（5 维 → 20 维 Accuracy 从 `0.480` 升至 `0.622`、Macro-F1 从 `0.256` 升至 `0.455`，20 维之后边际收益趋零），优先把 **核心 15–20 维** 抽准、核查真实填充率，其余长尾字段有据则填、无据留 `null`：
  * **核心 15–20 维**：人口统计（年龄/性别/职业）+ 大五人格（5 维）+ 冲动性/自控 + 心理韧性/应对方式 + 风险偏好/不确定性应对 + 情绪调节 + 社会支持 + 核心道德与个人价值观 + 条件行为规律（`conditional_rules`）。

### [修改 2] Stage 8 末尾增加「训练格式导出器（Prompt Formatter）」
* **原版现状**：`08_training_samples.jsonl` 是标准结构化 JSON（含 `input` / `output` / `metadata`），尚未明确模型训练脚本直接消费的文本/对话格式。
* **微调建议**：保持 `08_training_samples.jsonl` 与原版完全一致，在其后增加一层薄的导出转换脚本（Prompt Formatter），根据训练脚本需求一键导出对应的微调格式（例如 `messages` 对话格式，或论文 Appendix B 风格的 `prompt/completion` 单行 JSON）。

---

## 4. 待确认事项

| # | 待确认项 | 具体问题 |
|---|---|---|
| **D1** | **画像字段试点重点** | 原版 15 大类共 ~60 个字段全部保留不动，但参考论文“20 维甜点区”结论，试点时我们先重点核对核心 15–20 维的填充率与质量，长尾字段有就填、没有就留 `null`，是否同意？ |
| **D2** | **训练端最终接收格式** | 我们的训练脚本是直接读取原版 `08_training_samples.jsonl`，还是需要我们在 Stage 8 末尾多加一个转换脚本，导出成特定微调格式（如 `messages` 对话格式，或论文的 `prompt/completion` 单行 JSON）？ |
