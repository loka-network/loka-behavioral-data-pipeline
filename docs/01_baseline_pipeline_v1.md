# Personal Behavioral Prediction Model
## 基于自传的时序化个体行为预测训练数据构建方案

版本：v1.0 | 文档类型：数据工程与模型训练技术方案

本文聚焦训练数据构建，而非 Personal Agent 或在线记忆系统。目标是从自传、回忆录及相关个人资料中提取具有时间一致性、可追溯证据和真实行为标签的监督学习样本，学习个体在特定人生阶段、特定情境下的行为与动机。

$$P(A_t,M_t\mid H_{<t},P_t,S_t)$$

其中 $H_{<t}$ 为决策前的历史经历，$P_t$ 为决策前的时序画像，$S_t$ 为当前情境，$A_t$ 为实际行为，$M_t$ 为行为动机。自传标签属于回顾性自我报告，不等同于独立验证的客观事实。

## 1. 整体 Training Data Pipeline

```mermaid
flowchart TD
    A[Stage 0: Raw Autobiography] --> B[Stage 1: Document Parsing]
    B --> C[Stage 2: Temporal Reconstruction]
    C --> D[Stage 3: Event Extraction]
    D --> E[Stage 4A: Temporal Profile Construction]
    D --> F[Stage 4B: Decision and Label Extraction]
    E --> G[Stage 5: Training Sample Construction]
    F --> G
    G --> H[Stage 6: Data Quality Control]
    H --> I[Stage 7: Dataset Augmentation]
    I --> J[Stage 8: Dataset Splitting and Export]
```

设计原则：Event-centric（事件中心）、Time-aware（时间感知）、Evidence-grounded（证据约束）。以每个真实决策事件为监督样本锚点，而非将每本自传压缩成唯一人物画像。

| 阶段 | 任务 | 产物 |
|---|---|---|
| 0 | 数据获取及授权检查 | 原始文档 |
| 1 | 清洗、切分、来源管理 | 文本片段 |
| 2 | 时间解析、事件排序、人生阶段识别 | 人生时间线 |
| 3 | 事件及行为提取 | 结构化事件 |
| 4A | 基于历史证据构建滚动画像 | Temporal Profile |
| 4B | 目标事件输入与标签分离 | Action / Motivation Label |
| 5 | 构造多任务训练样本 | Prediction Samples |
| 6 | 证据校验、时间及标签泄漏检测 | 合格样本 |
| 7 | 保持标签语义的数据扩增 | Augmented Samples |
| 8 | 分组划分、导出 | Train / Validation / Test JSONL |

### 1.1 单本自传的处理单位和阶段产物

**一本自传 → 一位传主 → 一条人生时间线 → 同一人的多期画像和多条决策样本。** 传主在入口处指定，整条 Pipeline 使用同一个 `person_id`。书中家人、同事、朋友等人物可作为关系、情境或证据的一部分，始终围绕他们与传主的互动记录。

训练问题沿用原方案。给定传主在决策前的历史 `H_<t`、时序画像 `P_t` 和当时的情境 `S_t`，预测传主的实际行动 `A_t` 与有证据的动机 `M_t`。一本书可覆盖多个年龄和人生阶段，也可能在某个时期完全缺少资料。画像允许缺项，自传中的行为和动机保留回顾性自述的来源属性。

| Step | 输入 | 设计产出 |
|---|---|---|
| 0 | 一本自传及其授权信息 | `00_source.json`，一本书与一位传主 |
| 1 | 源文本与文档信息 | `01_segments.jsonl`，带可回溯位置的原文片段 |
| 2 | 原文片段和时间锚点 | `02_temporal_mentions.jsonl`、`02_life_stages.jsonl` |
| 3 | 原文片段、时间锚点、阶段 | `03_events.jsonl`，传主经历和决策事件 |
| 4A | 截至决策前可用的历史证据 | `04a_temporal_profiles.jsonl`，同一传主的时序画像 |
| 4B | 传主的决策事件和标签证据 | `04b_labels.jsonl`，按任务记录实际行动、动机与选择 |
| 5 | 决策事件、对应画像和标签 | `05_samples.jsonl`，一条事件可生成多条单任务样本 |
| 6 | 候选样本和原文 | `06_qc.jsonl`，审核结论和理由 |
| 7 | 审核后且已确定归属的样本 | `07_augmented.jsonl`，可选的派生样本 |
| 8 | 以上各阶段产物 | `08_person_summary.json`、`08_training_samples.jsonl` 和 `08_split_assignments.jsonl`，对应单人汇总、原始样本和评测归属 |

所有文件使用 UTF-8。`.json` 为一个对象，`.jsonl` 每行一个对象。各节“单本自传”字段示例采用同一虚构自传 `B001` 和同一传主 `P001`。结构中的 `null` 表示未知或没有证据，`[]` 表示没有可纳入的条目。日期用 ISO 形式，日期区间含两端。以 `_id` 结尾的字段为稳定字符串 ID，跨文件引用使用同一 ID。

以下各节的 `schema_version` 为 `1.1`，用于单本自传的阶段产物。原有研究示例涵盖联合任务与多种资料来源。

## 2. Stage 0–1：原始自传获取与预处理

### 2.1 数据来源

| 来源 | 信息 | 局限 |
|---|---|---|
| Autobiography 自传 | 经历、价值观、重大决策 | 回忆偏差、事后解释 |
| Biography 传记 | 经历、外部观察行为 | 第三方视角偏差 |
| Interview 访谈 | 动机、个人观点 | 选择性表达 |
| Diary 日记 | 当时情绪、状态、行为 | 内容碎片化 |
| Personal Conversation | 日常偏好、判断、沟通行为 | 情境依赖 |
| Behavioral Survey | 标准化决策、人格测量 | 可能为假设场景 |
| Historical Records | 可验证行为 | 通常缺少内在动机 |

数据进入处理流程前应记录许可、同意范围、来源类型及隐私限制。公开可阅读不等于可以用于模型训练。对私人资料及第三方身份信息实施最小化收集、脱敏与访问控制。

### 2.1.1 Stage 0 的输入、输出与字段

**输入**　一本自传的指定版本、传主身份、出版信息和本次使用授权。

**输出**　`00_source.json`，每本书一条来源记录，传主写在唯一的 `subject` 对象内。

```json
{
  "schema_version": "1.1",
  "book_id": "B001",
  "subject": {"person_id": "P001", "display_name": null, "birth_year": 1990},
  "source": {"type": "autobiography", "language": "zh", "publication_date": "2024-05-01"},
  "permission": {"status": "approved", "reference": "AUTH001"}
}
```

| 字段 | 类型与取值 |
|---|---|
| `schema_version` | 契约版本字符串 |
| `book_id` | 本书版本 ID。分卷或分章节仍共享这一本书的 ID |
| `subject` | 单个对象。`person_id` 为脱敏传主 ID，`display_name` 为字符串或 `null`，`birth_year` 为四位整数或 `null` |
| `source` | `type` 固定 `autobiography`；`language` 为语言代码；`publication_date` 为完整日期或 `null` |
| `permission` | `status` 为 `approved`、`restricted`、`unknown` 之一；`reference` 为授权记录引用或 `null`。进入训练导出须为 `approved` 且有引用 |

试点按单本运行。传主和作者若不一致，或原书为多人合著且涉及多个自述主体，先人工确认本次指定传主与可归属于该人的段落；归属不清的叙述不用于后续画像和标签。

### 2.2 文档预处理

进行文档解析、文本清洗、章节识别、段落编号、语义切分、人物实体识别与来源追踪。采用章节—段落—事件三级结构，保留原始文本偏移量，允许跨段落和跨章节合并事件。长文档可分块抽取，再通过全书实体和时间索引进行合并；不要直接对整本书做一次不可追溯的总结。

```json
{
  "person_id": "P000001",
  "document_id": "DOC001",
  "source_type": "autobiography",
  "author_type": "self",
  "publication_time": "2020",
  "birth_year": 1960,
  "language": "en",
  "segments": [
    {"segment_id": "SEG001", "chapter": 1, "text": "Original autobiographical text.", "position": 0}
  ]
}
```

### 2.2.1 Stage 1 的输入、输出与字段

**输入**　Step 0 的 `book_id`、`subject.person_id` 与同一版本的自传全文。

**输出**　`01_segments.jsonl`，每行一个片段。后文用 `SEG025`、`SEG028` 和 `SEG032` 追溯三个年龄节点。

```json
{
  "book_id": "B001",
  "person_id": "P001",
  "segment_id": "SEG028",
  "chapter": "第六章",
  "paragraph": 1,
  "char_start": 0,
  "char_end": 98,
  "text": "2018年，我28岁。主管要求改动测试报告。当时交付在即。主管说我可以照改，也可以保留原报告。答复前我有些紧张，我认为改动会掩盖检测结果。我拒绝了，因为我担心产品安全。当天答复后，主管暂停了交接。"
}
```

`book_id/person_id/segment_id` 为字符串，`chapter` 为章节标题或 `null`，`paragraph` 为章内从 1 开始的段落序号，`char_start/char_end` 为**规范化章节文本**内的字符偏移，左闭右开；`text` 是对应原文。章节标识在一本书内须唯一。允许一个事件跨段落或跨章节引用。

后续共享的 `evidence` 是数组，元素统一为 `{segment_id, quote}`。`quote` 必须是该片段中可唯一定位的连续原文，有重复时扩大引文范围。抽取时间、事实和标签时分别引用支持该字段的引文。书中第三方言行只在与传主相关时作为情境证据。

同一本书另两个年龄节点的片段如下。

```jsonl
{"book_id":"B001","person_id":"P001","segment_id":"SEG025","chapter":"第四章","paragraph":1,"char_start":0,"char_end":47,"text":"25岁时，我开始在工厂做质检。我希望学会独立完成检测。遇到不确定的读数，我习惯先复查原始记录。"}
{"book_id":"B001","person_id":"P001","segment_id":"SEG032","chapter":"第八章","paragraph":1,"char_start":0,"char_end":33,"text":"32岁时，我开始负责管理质检团队。我当时的目标是教会新人独立复核。"}
```

## 3. Stage 2：Temporal Reconstruction 人生时间线重建

### 3.1 区分四种时间

| 字段 | 定义 |
|---|---|
| event_time | 事件实际发生时间 |
| person_age | 事件发生时年龄 |
| reflection_time | 回顾、评价事件的时间 |
| record_time | 信息记录或发表时间 |

例如，60岁作者描述25岁时为了金钱放弃读书，并认为当时过于功利。25岁时的价值判断与60岁时的反思必须分开，不能将60岁的评价作为25岁的输入。

### 3.2 时间提取格式

```json
{
  "event_id": "E001",
  "person_id": "P000001",
  "temporal_information": {
    "event_year": 1985,
    "age": 25,
    "age_range": [24, 26],
    "reflection_year": 2020,
    "reflection_age": 60,
    "time_precision": "approximate",
    "time_source": "explicit_age",
    "confidence": "high"
  },
  "source_segments": ["SEG015", "SEG016"]
}
```

时间锚点包括明确年份、年龄、教育或职业阶段、相对时间与历史事件。无法准确定位时保留区间或部分顺序，不编造精确日期。若两个事件的时间区间重叠且无明确先后证据，不将其中一个默认视为另一个的历史输入。

### 3.3 动态人生阶段

同时采用年龄与关键事件划分阶段，而非固定每十年生成一次画像。候选锚点包括毕业、就业、失业、创业、结婚、生育、移居、重大挫折、经济与社会关系变化。阶段变化不必然代表人格变化。

| 示例年龄 | 阶段 | 可能需要重新估计的属性 |
|---|---|---|
| 18–22 | 大学 | 学习目标、独立性 |
| 23–30 | 职业探索 | 职业目标、风险偏好 |
| 31–38 | 创业 | 经济压力、责任、风险承受 |
| 39–50 | 家庭与事业阶段 | 家庭责任、稳定性偏好 |

以上仅为示意，不构成普遍年龄规律。每个阶段及其属性必须由该人物的证据支持。阶段边界也不能使用目标决策之后才可获知的信息来构造输入。

### 3.4 Stage 2 的输入、输出与字段

**输入**　`01_segments.jsonl`、Step 0 的出生年份和来源日期，以及原文中能够确定年龄或先后的叙述。

**输出**　`02_temporal_mentions.jsonl` 每行一个时间锚点，`02_life_stages.jsonl` 每行一个人生阶段。

`02_temporal_mentions.jsonl` 每行一个时间锚点。`event_time` 指事情何时发生，`age` 指传主当时年龄，`reflection_time` 指何时形成回顾或评价，`record_time` 指这条材料何时被记录或发表。可追溯到不同记录时间的材料分别建锚点。

```json
{
  "person_id": "P001",
  "time_id": "T028",
  "event_time": {"start": "2018-01-01", "end": "2018-12-31", "precision": "year"},
  "age": {"min": 28, "max": 28, "basis": "explicit"},
  "reflection_time": null,
  "record_time": "2024-05-01",
  "time_source": "explicit_year",
  "relative_before": [],
  "evidence": [{"segment_id": "SEG028", "quote": "2018年，我28岁。"}]
}
```

| 字段 | 类型与取值 |
|---|---|
| `time_id` | 事件时间锚点 ID |
| `event_time` | `{start,end,precision}`，两端为日期或 `null`；`precision` 为 `day`、`month`、`year`、`range` 或 `unknown`。只知道年份时用完整自然年；完全未知时两端为 `null` |
| `age` | `{min,max,basis}` 或 `null`。范围为非负整数；`basis` 为 `explicit` 或 `derived`。只获知出生年份时，推导年龄须考虑生日未至 |
| `reflection_time` | 同 `event_time` 的区间对象，或 `null`。无法从出版日推断反思形成日 |
| `record_time` | 日期或 `null`。自传以已知的记录日为准，仅有出版日时使用出版日 |
| `time_source` | `explicit_year`、`explicit_date`、`explicit_age`、`life_stage`、`relative_order`、`unknown` |
| `relative_before` | 有原文证据明确晚于当前锚点的 `time_id` 数组 |
| `evidence` | 支持时间和顺序判断的引文 |

`02_life_stages.jsonl` 每行是传主的一段人生阶段。按本人经历中的转折，例如升学、毕业、就业、创业、移居或照护责任变化划分。年龄是辅助信息。阶段的结束点可在全书时间线补全，训练输入只使用当时已能知道的开始与状态。

```json
{
  "person_id": "P001",
  "stage_id": "LS02",
  "name": "初入职场",
  "start_time_id": "T025",
  "end_time_id": "T032",
  "age_range": {"min": 25, "max": 31},
  "evidence": [{"segment_id": "SEG025", "quote": "25岁时，我开始在工厂做质检。"}, {"segment_id": "SEG032", "quote": "32岁时，我开始负责管理质检团队。"}]
}
```

`start_time_id/end_time_id` 为 `time_id` 或 `null`，结束锚点指阶段转换边界，不属于前一阶段。`name` 为由材料支持的阶段描述，`age_range` 的两端为整数或 `null`。时间区间重叠时，只在有明确相对顺序证据的情况下建立先后关系。时间证据冲突时保留歧义，供质检处理。

## 4. Stage 3：Decision Event Extraction 决策事件提取

### 4.1 Behavioral Taxonomy

| 一级类别 | 二级行为 |
|---|---|
| Ethical Behavior | 诚信、规则遵守、道德冲突、责任承担 |
| Social Behavior | 合作、信任、竞争、冲突、社交回避 |
| Economic Behavior | 消费、储蓄、投资、利益分配 |
| Risk-taking Behavior | 冒险、风险规避、不确定性决策 |
| Career Behavior | 就业、辞职、创业、职业选择 |
| Relationship Behavior | 家庭、婚姻、友情、亲密关系 |
| Emotional Behavior | 愤怒、压力应对、情绪调节 |
| Prosocial Behavior | 帮助他人、利他、公益 |
| Learning Behavior | 学习、探索、接受新观点 |
| Authority Behavior | 服从、反抗、妥协、权威挑战 |
| Self-regulation Behavior | 自律、拖延、坚持、放弃 |
| Identity-related Behavior | 自我认同、信念、价值观选择 |

允许多标签分类。优先识别包含具体选择、反应、行动或明确判断的事件，并去重合并同一事件的多处叙述。

### 4.2 事件信息拆解

| 字段 | 含义 | 训练用途 |
|---|---|---|
| Situation | 当时发生了什么 | Input |
| Context | 外部环境与限制 | Input |
| Internal State | 行为前的心理状态 | Input（须有证据） |
| Alternatives | 当时可选行动 | Input |
| Perception | 当事人对情境的理解 | Input 或 Label |
| Motivation | 为什么这样选择 | Label |
| Action | 最终采取的行为 | Label |
| Outcome | 行为产生的结果 | 独立 Label 或后续历史 |

### 4.3 Event Schema

虚构示例：28岁时，主管要求修改检测报告以便产品交付；拒绝可能影响晋升。当事人担心安全问题，拒绝要求，此后双方关系紧张。

```json
{
  "event_id": "E028",
  "person_id": "P001",
  "age": 28,
  "event_type": ["ethical_behavior", "authority_behavior", "career_behavior"],
  "domain": "workplace",
  "pre_decision": {
    "situation": "Supervisor requested modification of a testing report.",
    "social_context": {"requester": "supervisor", "power_asymmetry": "high", "social_pressure": null},
    "constraints": {"career_risk": "potential promotion loss", "safety_risk": true, "ethical_violation": true},
    "internal_state": {"emotion": null, "financial_pressure": null, "perceived_risk": "safety concern"},
    "alternatives": ["comply", "refuse"]
  },
  "decision": {
    "action": "refuse",
    "motivation": ["safety concern"],
    "action_evidence_type": "explicit",
    "motivation_evidence_type": "self_reported"
  },
  "post_decision": {"relationship_impact": "increased tension", "career_outcome": null, "reflection": null},
  "evidence": {"source_segment_ids": ["SEG028"], "quality": "high"}
}
```

上述结构为中间层。若任务是预测动机，直接揭示动机的 `perceived_risk` 等字段需要从最终模型输入中移除或重新定义为可独立获知的情境事实。实际行为、实际结果和事后评价不得混入当前决策输入。

### 4.4 Stage 3 的输入、输出与字段

**输入**　Step 1 的原文片段、Step 2 的时间锚点与人生阶段。

**输出**　`03_events.jsonl`，每行是传主的一次经历或决策，同一规范事件共用一个 `event_id`。

`03_events.jsonl` 同时保留有助于画像的经历和有可监督标签的决策。 `event_type` 为 `experience` 或 `decision`。`behavior_categories` 为多标签数组，沿用伦理、社交、经济、风险、职业、关系、情绪、亲社会、学习、权威、自我调节和身份认同十二类。经历可以没有行为分类，使用 `[]`。

```json
{
  "person_id": "P001",
  "event_id": "E028",
  "time_id": "T028",
  "stage_id": "LS02",
  "event_type": "decision",
  "domain": "workplace",
  "behavior_categories": ["ethical_behavior","authority_behavior"],
  "behavior_subcategories": {"ethical_behavior":["道德冲突"],"authority_behavior":["反抗"]},
  "pre_decision": {
    "situation": "主管要求改动测试报告。",
    "context": {"counterparty_role":"supervisor","power_asymmetry":"上下级关系","social_pressure":null},
    "constraints": {"delivery_deadline":"临近交付","career_risk":null,"safety_risk":null,"ethical_violation":null},
    "internal_state": {"emotion":"紧张","financial_pressure":null,"perceived_risk":null},
    "alternatives": [
      {"option_id":"revise","text":"照改报告"},
      {"option_id":"retain","text":"保留原报告"}
    ],
    "perception": "改动会掩盖检测结果。",
    "evidence": [
      {"segment_id":"SEG028","quote":"主管要求改动测试报告。"},
      {"segment_id":"SEG028","quote":"当时交付在即。"},
      {"segment_id":"SEG028","quote":"主管说我可以照改，也可以保留原报告。"},
      {"segment_id":"SEG028","quote":"答复前我有些紧张，我认为改动会掩盖检测结果。"}
    ]
  },
  "decision": {
    "action": "拒绝修改测试报告",
    "chosen_option_id": "retain",
    "reported_motivations": ["担心产品安全"],
    "evidence": [
      {"segment_id":"SEG028","quote":"我拒绝了，因为我担心产品安全。"}
    ],
    "action_evidence_type": "explicit",
    "motivation_evidence_type": "self_reported"
  },
  "post_decision": {
    "outcome": "主管暂停了交接。",
    "outcome_time_id": "T028",
    "reflection": null,
    "evidence": [
      {"segment_id":"SEG028","quote":"当天答复后，主管暂停了交接。"}
    ],
    "relationship_impact": null,
    "career_outcome": null
  }
}
```

| 字段 | 类型与取值 |
|---|---|
| `time_id/stage_id` | 时间锚点 ID；所属阶段 ID 或 `null` |
| `behavior_categories` | `ethical_behavior`、`social_behavior`、`economic_behavior`、`risk_taking_behavior`、`career_behavior`、`relationship_behavior`、`emotional_behavior`、`prosocial_behavior`、`learning_behavior`、`authority_behavior`、`self_regulation_behavior`、`identity_related_behavior` |
| `pre_decision` | `situation` 为字符串；`context` 为事实键值对象；`constraints` 按交付期限、职业风险、安全风险及伦理约束记录有据事实，未知填 `null`；`internal_state` 按情绪、经济压力和当时所感知的风险记录心理状态，未知填 `null`；`alternatives` 为明确存在的选项数组，每项为 `{option_id,text}`；`evidence` 为对应引文 |
| `domain` / `behavior_subcategories` | `domain` 为场景代码，例如 `workplace`；二级标签按一级代码分组，取值来自本节的分类字典。只有该事件实际涉及的分类才写入。 |
| `pre_decision.perception` | 字符串或 `null`。记录传主在选择前对情境的理解，需由原文区分当时看法与后来反思。 |
| `decision` | `{action,chosen_option_id,reported_motivations,action_evidence_type,motivation_evidence_type,evidence}` 或 `null`。`chosen_option_id` 为可确认的已选项 ID 或 `null`。`action_evidence_type` 用 `explicit`、`external_record` 或 `null`，`motivation_evidence_type` 用 `self_reported` 或 `null`。`action` 为字符串或 `null`，`reported_motivations` 为明确自述的动机字符串数组 |
| `post_decision` | `outcome`、`reflection`、`relationship_impact`、`career_outcome` 为字符串或 `null`；`outcome_time_id` 为结果被观察到的时间锚点或 `null`；`evidence` 为结果和反思的引文 |

同一事件在书中被多次叙述时，合并到同一个 `event_id`。经历和决策的主体均为传主。上例中的主管只有 `counterparty_role`，没有单独的时间线、画像或监督标签。

第 4.2 节的八项分别落在 `pre_decision.situation`、`context`、`internal_state`、`alternatives`、`perception`，以及 `decision.reported_motivations`、`decision.action` 和 `post_decision.outcome`。前五项均取自决策前，后续生成任务样本时仍需按题目筛选。上例的“改动会掩盖检测结果”可与“担心产品安全”区分，前者是传主的判断，后者是本人陈述的行动理由。

第 4.1 节行为分类的 JSON 取值字典如下。一级键用于 `behavior_categories`，对应数组给出该一级下允许的二级标签。

```json
{
  "ethical_behavior": ["诚信","规则遵守","道德冲突","责任承担"],
  "social_behavior": ["合作","信任","竞争","冲突","社交回避"],
  "economic_behavior": ["消费","储蓄","投资","利益分配"],
  "risk_taking_behavior": ["冒险","风险规避","不确定性决策"],
  "career_behavior": ["就业","辞职","创业","职业选择"],
  "relationship_behavior": ["家庭","婚姻","友情","亲密关系"],
  "emotional_behavior": ["愤怒","压力应对","情绪调节"],
  "prosocial_behavior": ["帮助他人","利他","公益"],
  "learning_behavior": ["学习","探索","接受新观点"],
  "authority_behavior": ["服从","反抗","妥协","权威挑战"],
  "self_regulation_behavior": ["自律","拖延","坚持","放弃"],
  "identity_related_behavior": ["自我认同","信念","价值观选择"]
}
```

#### 4.4.1 Decision Event 二级字段赋值字典

字段的判断时点以传主作出选择为界。事实、当时的感受、行动理由和事后结果各自引用能支持该判断的句子。下表中文取值为自由文本示例，英文枚举按列出的代码填写。所有引文首先核对行为主体。

| 字段路径 | value 可取什么 | 可赋值的原文证据 | 缺失或歧义时 |
|---|---|---|---|
| `person_id` / `event_id` | 传主 ID、书内规范事件 ID | 段落可归属于 Step 0 指定的传主；跨章节重复叙述先合并 | 主体不清或只能确定他人行动时，不建传主决策记录 |
| `time_id` / `stage_id` | Step 2 的时间锚点、人生阶段 ID | 事件中的年龄、日期或与有据阶段的先后关系 | 仅有部分顺序也可建时间锚点；未确定阶段填 `stage_id:null` |
| `event_type` | `experience` 或 `decision` | 明确选择、行动或判断时用 `decision`；只有传主经历时用 `experience` | 经历没有可归属的决定时，`decision:null` |
| `domain` | 场景代码，例如 `workplace`、`family`、`education`、`finance`、`community` | 从行动发生的场合、参与角色和事务性质判定 | 场景不明填 `null` |
| `behavior_categories` | 第 4.4 节字典的一级代码数组 | 传主的选择涉及该类行为，且有相应语义证据 | 无可证分类填 `[]` |
| `behavior_subcategories` | 对象，键为已选一级代码，值为该类别下有证据的二级标签数组 | 按下表逐个检查行为及对象，同一事件可有多项 | 只有一级证据时该一级可记 `[]`；无任何可证分类时为 `{}` |
| `pre_decision.situation` | 对当时发生之事的中性描述字符串 | 原文交代传主面对的要求、机会或问题，如“主管要求改动测试报告” | 缺少可独立重建的情境时保留复核，停止生成该事件的预测样本 |
| `pre_decision.context.counterparty_role` | 事发时对方相对传主的角色，如 `supervisor`、`peer`、`client`、`family_member` | 原文称“我的主管”“与我平级的同事”等，可定位双方关系 | 只出现姓名、角色不明填 `null` |
| `pre_decision.context.power_asymmetry` | 权力关系短语，如“上下级关系”“同级”；原文有明确分级时可保留等级 | 明说汇报关系、审批权、处置权或双方权限相同 | 仅从年龄、语气或谁先发言推断时填 `null` |
| `pre_decision.context.social_pressure` | 施压者、方式及要求的简短描述 | 明说同事起哄、集体要求、主管施压或本人感到来自谁的压力 | 只有一般请求或上下级关系填 `null` |
| `pre_decision.constraints.delivery_deadline` | 日期、可定位的相对期限或紧迫性短语，如“当天下班前”“临近交付” | 选择之前已知的实际截止要求 | 只知道最终交付日，无法确定当时期限填 `null` |
| `pre_decision.constraints.career_risk` | 决策前已知的职业代价，如“可能失去晋升机会” | 当时的警告、明确条件或本人当时已知的晋升规则 | 只有事后失去晋升机会填 `null` |
| `pre_decision.constraints.safety_risk` | `true` 或 `false` | 当时已知的检测结果、事故记录或明确说明，分别支持存在风险或已明确排除风险 | 仅有传主主观担忧，或风险无人提及时填 `null` |
| `pre_decision.constraints.ethical_violation` | `true` 或 `false` | 当时适用的准则或明确记述能判定该要求违规或确实合规 | 只是要求改报告、规范和修改性质未知，填 `null` |
| `pre_decision.internal_state.emotion` | 情绪词或短语，如“紧张”“平静” | “答复前我有些紧张”等明确的本人当时情绪 | 仅有旁人情绪、语气猜测或事后感受填 `null` |
| `pre_decision.internal_state.financial_pressure` | 当下影响选择的财务负担短语 | 本人明确提及当时急需还款、担心工资中断等处境 | 只知道工资数额、行业或多年后的经济状况填 `null` |
| `pre_decision.internal_state.perceived_risk` | 本人在做决定前预见的风险短语 | 本人明确表述当时预期谁可能受到何种损害 | 只有行动理由或事后总结、无法独立定位在行动前时填 `null` |
| `pre_decision.alternatives[].option_id` | 事件内唯一稳定字符串，如 `revise`、`retain` | 先确认选项在当时实际存在，再为其分配 ID | 选项本身无法证实时舍弃该项；无选项证据用 `[]` |
| `pre_decision.alternatives[].text` | 可选行动的中性短语，如“保留原报告” | 当时提出、传主考虑或已知可行的行动，可定位到原句 | 研究者事后想出的替代选择不收录 |
| `pre_decision.perception` | 传主对情境含义的判断，字符串 | “我认为改动会掩盖检测结果”等当时的解释 | 只有“后来我才明白”或他人看法时填 `null` |
| `decision.action` | 传主实际采取的具体行动，字符串；明确选择不行动也可记录 | 本人明确陈述或书中可核对的行动记录 | 只有愿望、假设、建议、沉默或他人行动填 `null` |
| `decision.chosen_option_id` | 一个确实存在的 `option_id` | 实际选择与已知选项可唯一对应；可结合提出选项和作答两处引文 | 实际行动在选项外、映射不唯一或无选项时填 `null` |
| `decision.reported_motivations` | 动机字符串数组，保留本人明确给出的一个或多个原因 | “我拒绝了，因为我担心产品安全”等直接说明当时为何选择的句子 | 未说明、仅有评价或只能由读者代拟原因时用 `[]` |
| `decision.action_evidence_type` | `explicit`、`external_record` 或 `null` | 本人明确描述用前者，书中引述的可核验外部行动记录用后者 | 没有合格行动证据填 `null` |
| `decision.motivation_evidence_type` | `self_reported` 或 `null` | 本人说明该次行动的动机 | 第三方归因或上下文推断填 `null` |
| `post_decision.outcome` | 已经发生的结果字符串，可记录明确观察到的“无变化” | 事后叙述具体结果，如“当天答复后，主管暂停了交接” | 只提风险、预期或假设后果填 `null` |
| `post_decision.outcome_time_id` | 结果发生或被观察到的时间锚点 ID | 日期、年龄、相对时间顺序均可作为依据；与决策共用粗时间锚点时保留明确先后引文 | 无法定位结果的时间或顺序填 `null` |
| `post_decision.relationship_impact` | 与具体对象关系变化的描述 | 明确谈到该事之后关系变紧张、改善或维持原状 | 一次交接暂停，长期关系如何未知，填 `null` |
| `post_decision.career_outcome` | 实际发生的职业后果，如晋升、调岗或明确保留原职 | 原文把结果、主体和该事件联系起来 | 只有职业风险或后来换岗但关联不明填 `null` |
| `post_decision.reflection` | 传主后来对该事件的反思，字符串 | “多年以后我才意识到……”等可与当时判断区分的回顾 | 只有当时动机，或作者叙述视角不清填 `null` |
| `pre_decision.evidence` / `decision.evidence` / `post_decision.evidence` | 每块分别存 `{segment_id,quote}` 数组 | 引文分别覆盖决策前事实、实际选择及理由、事后结果。`segment_id` 指向 Step 1，`quote` 为可唯一定位的连续原文 | 块内没有合格事实时用 `[]`；任一非空事实找不到支持引文时移除该值或标记复核 |

第 4.3 节示意中的 `social_context.requester` 对应本节的 `context.counterparty_role`，`social_context.power_asymmetry/social_pressure` 与本节 `context` 下的同名字段共用证据规则。`event_type` 在第 4.3 节的类别数组对应本节 `behavior_categories`。质量示例中的 `evidence.quality` 可取 `high`、`medium`、`low`，依据引文的直接性、主体及时间清晰度判断。缺少支持材料时进入复核。

**二级行为标签的原文判据**。左列为 `behavior_subcategories` 的键，右列逐项给出允许的标签及赋值条件。原文须包含传主的相应行为或明确判断；未出现的标签省略。某项属性或价值观出现在画像中，本身不足以给某次事件打标签。

| 一级代码 | 二级标签及其原文判据 |
|---|---|
| `ethical_behavior` | **诚信**，如实披露或隐瞒事实的明确选择。**规则遵守**，存在具体规则及遵循行为。**道德冲突**，原文可辨认相互冲突的责任或价值要求。**责任承担**，主动认责、补救或承担后果。 |
| `social_behavior` | **合作**，与他人共同完成目标。**信任**，明确将决定、资源或信息托付给他人。**竞争**，直接争取相对优势。**冲突**，存在相互抵触的诉求与应对。**社交回避**，有接触机会而主动避开互动。 |
| `economic_behavior` | **消费**，实际购买或作出支出决定。**储蓄**，将资源留存以备将来。**投资**，为预期回报配置资源。**利益分配**，在相关人之间划分收益或成本。 |
| `risk_taking_behavior` | **冒险**，知道具体风险仍选择承担。**风险规避**，为降低已知风险而选更稳妥的方案。**不确定性决策**，关键结果未知而传主仍需选择。 |
| `career_behavior` | **就业**，进入工作岗位。**辞职**，本人主动离职。**创业**，实际发起业务或组织。**职业选择**，在职业方向或机会之间作出选择。 |
| `relationship_behavior` | **家庭**，处理家庭成员间责任或往来。**婚姻**，围绕婚姻关系作决定。**友情**，就朋友关系采取行动。**亲密关系**，处理伴侣或亲密关系议题。须有关系中的行动，仅提到人物不足以赋值。 |
| `emotional_behavior` | **愤怒**，明确表达或以愤怒回应。**压力应对**，面对具体压力采取应对行动。**情绪调节**，本人为改变或管理情绪而行动。 |
| `prosocial_behavior` | **帮助他人**，为确定的受助者提供支持。**利他**，明确为他人利益承担自身成本。**公益**，面向公共或群体利益采取行动。 |
| `learning_behavior` | **学习**，实际练习、求教或掌握知识。**探索**，主动调查或尝试未知选项。**接受新观点**，明确修正旧认识并接纳新观点。 |
| `authority_behavior` | **服从**，执行权威要求。**反抗**，明确拒绝或抵制要求。**妥协**，与权威协商并相互让步。**权威挑战**，质疑权威的判断依据、权限或正当性。 |
| `self_regulation_behavior` | **自律**，按自定约束控制行动。**拖延**，有机会行动而主动推迟。**坚持**，面对障碍仍继续。**放弃**，主动终止此前追求的目标。 |
| `identity_related_behavior` | **自我认同**，以“我是谁”的自我定位采取行动。**信念**，因明确持有的信念行动。**价值观选择**，本人明确在不同价值之间取舍。 |

## 5. Stage 4：Dynamic Personal Profile Extraction

### 5.1 四层时序画像

| 层级 | 内容 | 更新特性 |
|---|---|---|
| Identity Attributes | 出生背景、家庭背景、成长环境、人口统计特征 | 低频变化 |
| Long-term Dispositions | 大五人格、价值观、风险倾向、认知风格、长期习惯 | 缓慢变化 |
| Life-stage Attributes | 职业、经济、社会角色、阶段目标、家庭责任 | 阶段性变化 |
| Situational States | 情绪、压力、疲劳、紧迫感、人际关系状态 | 短期变化 |

### 5.2 完整 Profile 维度

| 维度 | 二级特征 |
|---|---|
| Demographics | 年龄、性别、教育、职业 |
| Personality | Big Five、冲动性、自我控制 |
| Moral Values | 诚信、公平、忠诚、责任、规则意识 |
| Personal Values | 自由、成就、安全、家庭、财富、地位 |
| Cognitive Style | 分析、直觉、独立判断、认知灵活性 |
| Risk Preferences | 财务、职业、社会、身体风险 |
| Social Preferences | 信任、合作、竞争 |
| Decision Style | 决策速度、信息需求、损失规避、时间偏好 |
| Conflict Style | 回避、妥协、竞争、合作、服从 |
| Emotional Patterns | 压力敏感性、情绪调节、挫折应对 |
| Motivations | 内在动机、外在激励、成就动机 |
| Life Goals | 职业、家庭、经济目标 |
| Socioeconomic State | 收入、资产、债务、经济压力 |
| Social Relationships | 家庭、亲密关系、职场关系 |
| Behavioral Patterns | 从历史事件归纳的条件性行为规律 |

缺失值使用 null 或空数组。未经标准化人格测量，不生成伪精确 Big Five Z-score。定性推断需要证据、置信度及推断类型。区分明确陈述、行为推断、标准化测量及本人确认。

### 5.3 时序属性记录

```json
{
  "attribute": "career_risk_tolerance",
  "value": "high",
  "valid_from_age": 23,
  "valid_to_age": 30,
  "evidence_events": ["E012", "E018", "E023"],
  "evidence_type": "behavior_inferred",
  "confidence": "medium",
  "status": "estimated"
}
```

该记录为示例。实际系统还应保存证据片段、证据可用时间、矛盾证据和画像版本。构造某个历史时间点的画像时，不使用后来才确定的有效期终点。

### 5.4 Rolling Profile Construction

假设历史事件发生于18、22、25、28、33、40和48岁。预测28岁事件时，只可使用18、22、25岁历史；28岁的情境为输入，行为为标签；33岁及之后的事件禁止进入输入。

$$H_i=\{E_1,E_2,\ldots,E_{i-1}\}$$

$$P_i=f_{profile}(H_i),\quad X_i=(P_i,H_i,S_i),\quad Y_i=(A_i,M_i)$$

不能先让模型阅读完整自传生成全局画像，再截取历史属性。应先筛选可用证据，再调用画像提取模型。对回顾性材料区分当时状态的报告与后来形成的反思；严格前瞻实验还应区分事件发生时间和信息记录时间。

```python
for target in ordered_events:
    history = [e for e in events if definitely_before(e, target)]
    evidence = filter_temporally_admissible_evidence(history, target)
    profile = build_profile(evidence, cutoff=target.decision_time)
    scenario = build_predecision_scenario(target)
    labels = extract_supported_labels(target)
    yield build_sample(profile, history, scenario, labels)
```

以上为接口级伪代码。真实实现需要支持不确定时间、跨事件去重与字段级证据过滤。可通过增量画像快照降低重复计算成本，但不得使用未来证据回填旧快照。

### 5.5 Stage 4A 的输入、输出与字段

**输入**　目标截点、Step 2 的时间与阶段记录、Step 3 中已知的传主经历，以及 Step 1 的对应引文。

**输出**　`04a_temporal_profiles.jsonl`，每行一份画像快照。同一传主可在多个截点各有一份。

`04a_temporal_profiles.jsonl` 每行是一份可定位到年龄、阶段和证据截点的画像快照。以关键阶段节点和待预测决策为截点，按当时已知的证据重新构建。阶段观察可共用人物 ID，画像 ID 随截点变化。

```json
{
  "person_id": "P001",
  "profile_id": "P001_BEFORE_E028",
  "stage_id": "LS02",
  "age": {"min":28,"max":28,"basis":"explicit"},
  "cutoff": {"type":"before_event","target_event_id":"E028","time_id":"T028"},
  "history_event_ids": ["E025"],
  "dimensions": {
    "demographics": {"age":28,"sex":null,"education":null,"occupation":"质检员"},
    "personality": {
      "big_five": {"openness":null,"conscientiousness":null,"extraversion":null,"agreeableness":null,"neuroticism":null},
      "impulsivity": null,
      "self_control": null
    },
    "moral_values": {"integrity":null,"fairness":null,"loyalty":null,"responsibility":null,"rule_orientation":null},
    "personal_values": {"freedom":null,"achievement":null,"security":null,"family":null,"wealth":null,"status":null},
    "cognitive_style": {"analytical":null,"intuitive":null,"independent_judgment":null,"cognitive_flexibility":null},
    "risk_preferences": {"financial":null,"career":null,"social":null,"physical":null},
    "social_preferences": {"trust":null,"cooperation":null,"competition":null},
    "decision_style": {"decision_speed":null,"information_need":null,"loss_aversion":null,"time_preference":null},
    "conflict_style": {"avoidance":null,"compromise":null,"competition":null,"cooperation":null,"submission":null},
    "emotional_patterns": {"stress_sensitivity":null,"emotion_regulation":null,"coping_with_setbacks":null},
    "motivations": {"intrinsic":null,"extrinsic":null,"achievement":null},
    "life_goals": {"career":"学会独立完成检测","family":null,"financial":null},
    "socioeconomic_state": {"income":null,"assets":null,"debt":null,"financial_pressure":null},
    "social_relationships": {"family":null,"intimate":null,"workplace":null},
    "behavioral_patterns": {"conditional_rules":[{"condition":"读数不确定","response":"先复查原始记录"}]}
  },
  "layers": {
    "identity_attributes": [],
    "long_term_dispositions": [
      {
        "key": "behavioral_patterns.conditional_rules",
        "value": [
          {"condition":"读数不确定","response":"先复查原始记录"}
        ],
        "evidence_type": "explicit_statement",
        "confidence": "high",
        "evidence_event_ids": ["E025"],
        "evidence": [
          {"segment_id":"SEG025","quote":"遇到不确定的读数，我习惯先复查原始记录。"}
        ]
      }
    ],
    "life_stage_attributes": [
      {
        "key": "demographics.occupation",
        "value": "质检员",
        "evidence_type": "explicit_statement",
        "confidence": "high",
        "evidence_event_ids": ["E025"],
        "evidence": [
          {"segment_id":"SEG025","quote":"25岁时，我开始在工厂做质检。"}
        ]
      },
      {
        "key": "life_goals.career",
        "value": "学会独立完成检测",
        "evidence_type": "explicit_statement",
        "confidence": "high",
        "evidence_event_ids": ["E025"],
        "evidence": [
          {"segment_id":"SEG025","quote":"我希望学会独立完成检测。"}
        ]
      }
    ],
    "situational_states": []
  },
  "background": {"birth_background":null,"family_background":null,"upbringing":null},
  "state_at_cutoff": {"emotion":null,"stress":null,"fatigue":null,"urgency":null,"relationship_state":null}
}
```

- `age` 沿用 Step 2。`cutoff` 包含 `type`、`target_event_id` 和 `time_id`。目标样本使用 `before_event` 和非空目标事件 ID。用于人物汇总的阶段快照可使用 `stage_snapshot`、`target_event_id:null` 以及快照的时间锚点，可纳入该节点上已知的状态。
- `history_event_ids` 只列有充分证据早于截点的传主事件。历史结果也必须证实在截点前已出现。目标事件的决策前情境在样本层组装。
- `layers` 的四个键固定。`identity_attributes` 表示出生或成长背景等低频变化属性。`long_term_dispositions` 包含人格、价值观、风险偏好、认知风格和长期习惯。`life_stage_attributes` 包含职业、收入压力、家庭责任、社会角色和阶段目标。`situational_states` 包含当时可知的情绪、压力和人际状态。
- `dimensions` 固定保留第 5.2 节的 15 个维度及其二级键。`demographics.age` 取自截点的 `time_id`；其余非空属性在 `layers` 中凭 `key` 的点分路径找到取值、来源和证据。层级说明属性的变化速度与时间效力。`background` 显式列出出生、家庭和成长背景，`state_at_cutoff` 列出截点时可知的情绪、压力、疲劳、紧迫感和人际状态。这些对象的非空值也以字段路径关联 `layers` 的证据记录。例如职业虽是人口统计维度，却随人生阶段更新。目标事件当下的紧张只在事件的 `internal_state` 中出现。
- 属性 `value` 为有证据支持的字符串、布尔值、有限数值或结构化数组。`evidence_type` 为 `explicit_statement`、`behavior_inferred`、`standardized_measurement`、`self_confirmed`。`confidence` 为 `high`、`medium` 或 `low`。无标准化测量证据时不输出人格量表分数。证据冲突无法判断时留空，并在质检记录中标明。
- 同一个人在 25 岁、28 岁和 40 岁的画像可有不同取值。后期事件和反思只进入后续可用的快照，已有的早期快照不因后来读到的信息被回填。

定性偏好按有证据的原意记述，只有可比等级有依据时才用 `low`、`medium`、`high`。`big_five` 的五个键使用标准化测量的数值，并在证据中给出量表与计分方式。经济金额有依据时写为 `{amount,currency,as_of}`，只知道描述时使用原文定性值。`conditional_rules` 的每项含 `condition` 与 `response`，缺少历史依据时为 `[]`。其他无证据的二级特征保留 `null`。25 岁陈述的职业目标可作为 28 岁预测时最后已知的目标，证据年份由 `evidence_event_ids` 保留；32 岁出现新目标后更新其后的快照。

#### 5.5.1 Profile 二级字段赋值字典

下表的路径从 `dimensions` 开始。取值栏中用引号写出的中文短语是字符串示例，可随原文变化。`L` 表示定性等级枚举 `low`、`medium`、`high`。只有原文明确给出程度、比较基准或量表档位时才能编码等级；其余有据可述的特征用短语保留方向和适用场景。布尔值中的 `false`、金额 `0` 和量表最低分都需要正面证据。未提及、主体不明、证据互相矛盾且无法定序、仅靠截点之后的反思推断当时状态，一律按相应字段的缺失形式记录。

**身份、人格与价值观**

| 字段 | value 可取什么 | 可赋值的原文证据 | 填 `null` 的情形 |
|---|---|---|---|
| `demographics.age` | 非负整数，如 `28` | 明确写“我28岁”，或出生日期和事件日期可确定足岁 | 仅能得到范围时此处为 `null`，上下界保存在快照 `age.min/max` |
| `demographics.sex` | 来源明确记载的性别用词，字符串 | 传主明确自述，或书中所引资料对传主有明确记载 | 仅见名字、称谓、照片或第三方性别 |
| `demographics.education` | 截点时的教育程度或在读状态，如“本科在读”“硕士毕业” | 入学、毕业、取得学位的具体记载 | 只说在某高校工作，或学位在后来才取得 |
| `demographics.occupation` | 当期职业或职务字符串，如“质检员” | 传主说明已经入职、转岗或任职；保留任职时间 | 仅表达求职愿望，或离职后的现职未知 |
| `personality.big_five.openness` | 量表开放性分量表的有限数值 | 书中可定位的传主测量结果，标明量表、计分范围、单位和测量时期 | 仅有探索、旅行或接受新事物的故事 |
| `personality.big_five.conscientiousness` | 同一计分口径下的尽责性分数 | 测量报告明确给出尽责性分数及测量时期 | 仅写认真工作、守时或遵守一次约定 |
| `personality.big_five.extraversion` | 外向性分量表分数 | 指明传主、量表和外向性分数的报告或自述 | 仅写参加聚会或独处 |
| `personality.big_five.agreeableness` | 宜人性分量表分数 | 明确标注宜人性维度的测量结果 | 仅写一次帮助、合作或争执 |
| `personality.big_five.neuroticism` | 神经质分量表分数 | 明确的神经质分数；如从情绪稳定性反向换算，须有该量表计分依据 | 只有单次紧张、压力或无法确认方向的分数 |
| `personality.impulsivity` | 行为倾向短语或 L，如“常在比较选项前作决定” | 传主对反复出现的习惯的自述，或多次可比较的决策证据 | 仅一次受期限约束的仓促选择 |
| `personality.self_control` | 自控习惯短语或 L，如“通常能按预算停止消费” | 明示诱惑与克制方式的惯常行为，或有量表依据的等级 | 只有一次坚持，或因外部强制而停止 |
| `moral_values.integrity` | 诚信取向短语或 L | 本人谈如实报告、兑现承诺为何重要，或多次在可获利时仍如实披露 | 只知道某次报告正确，动因不明 |
| `moral_values.fairness` | 公平标准短语或 L，如“相同贡献应获相同报酬” | 说明自己采用某一分配或程序标准的理由 | 仅知道分配结果 |
| `moral_values.loyalty` | 对谁或何种承诺的忠诚取向，或 L | 本人说明为何在冲突中维护某人、团队或承诺 | 只知道属于该团队 |
| `moral_values.responsibility` | 对承担责任的稳定取向，或 L | 明说责任是决策原则，或在多个可推卸责任的情境中主动承担 | 只知道岗位职责 |
| `moral_values.rule_orientation` | 对规则的立场或 L，如“优先按程序复核” | 谈到规则与便利冲突时的惯常选择及其理由 | 仅写某次服从主管 |
| `personal_values.freedom` | 自主价值的排序或取向短语，或 L | 明确权衡自由安排与收入、地位等目标 | 仅记载独自行动 |
| `personal_values.achievement` | 对成就的重视程度或取向，或 L | 明说达成挑战、掌握技能本身对自己重要 | 仅记录获奖或晋升 |
| `personal_values.security` | 对安全、稳定的价值取向或 L | 本人明确将安全或稳定作为跨情境的优先原则 | 仅在一个事件中担心产品安全 |
| `personal_values.family` | 家庭在价值排序中的位置，或 L | 明说家庭优先，或明确描述家庭与其他价值的权衡 | 仅提及婚姻、生育或亲属 |
| `personal_values.wealth` | 财富在价值排序中的位置，或 L | 明说积累财富为何重要或如何与其他目标权衡 | 仅有收入和资产数额 |
| `personal_values.status` | 对声望、头衔或社会地位的重视程度，或 L | 明说因看重地位而反复选择某类机会 | 只有头衔或他人对其地位的评价 |

**认知、偏好和决策方式**

| 字段 | value 可取什么 | 可赋值的原文证据 | 填 `null` 的情形 |
|---|---|---|---|
| `cognitive_style.analytical` | 惯用分析方式的短语或 L | 本人描述经常比较数据、拆解原因、验证假设的思路 | 仅因任职工程师或做过一道计算题 |
| `cognitive_style.intuitive` | 依赖直觉的条件或程度，或 L | 本人说明何时习惯凭第一反应判断 | 只知道决定很快 |
| `cognitive_style.independent_judgment` | 独立判断的方式或 L | 描述惯常如何自行核对和形成意见，说明与他人意见的关系 | 一次反对主管，未说明判断过程 |
| `cognitive_style.cognitive_flexibility` | 调整认识的条件或 L | 明确出现原判断、新证据和据此修正判断的习惯 | 被迫改做法但看法未知 |
| `risk_preferences.financial` | 财务风险取向短语或 L，如“只接受本金损失有限的投资” | 传主说明面对可能亏损时的取舍，或多次财务选择有可比机会 | 只知道投资盈亏或无钱参与 |
| `risk_preferences.career` | 职业风险取向短语或 L | 说明如何权衡岗位稳定与发展不确定性 | 仅有失业、调岗等被动结果 |
| `risk_preferences.social` | 承担人际或声誉风险的意愿短语或 L | 明知有排斥或声誉代价时说明其一般取舍 | 只有一次与人争执 |
| `risk_preferences.physical` | 对人身风险的承受意愿短语或 L | 本人对受伤、危险活动或人身安全的取舍 | 仅谈财务风险或产品对他人的风险 |
| `social_preferences.trust` | 信任的条件或程度，或 L | 说明何时愿向他人委托、分享信息及其理由 | 只知道把任务交给了规定的接收人 |
| `social_preferences.cooperation` | 合作偏好短语或 L | 明确在可以独立完成时通常选择合作并说明缘由 | 只知道被分到团队 |
| `social_preferences.competition` | 竞争偏好短语或 L | 说明自己是否主动寻求排名、竞赛或相对优势 | 仅参加过强制考核 |
| `decision_style.decision_speed` | 决策节奏短语，如“涉及采购时通常隔日决定”；有基准可用 L | 多次同类决定的用时，或本人对惯常节奏的描述 | 仅一次赶截止期 |
| `decision_style.information_need` | 下决定前所需信息的条件短语或 L | 本人明说“通常要看完两份独立记录才决定”等信息门槛 | 仅曾收到相关资料 |
| `decision_style.loss_aversion` | 对可比较损益的倾向短语或 L | 可比较的得失选项，以及本人对避免损失的相对重视 | 只有一次亏损或一般风险规避 |
| `decision_style.time_preference` | 即期与延迟回报的取舍短语或 L | 明知等待时间、即期回报和长期回报时的惯常选择 | 只知道其做过长期项目 |
| `conflict_style.avoidance` | 回避冲突的习惯或 L | 在有直接处理机会时，经常避开、延后或退出冲突 | 一次没有回应且原因未知 |
| `conflict_style.compromise` | 相互让步的习惯或 L | 说明本人通常以双方各退一步结束分歧 | 只有单方面服从 |
| `conflict_style.competition` | 冲突中坚持己方获胜的习惯或 L | 多次分歧或本人自述显示其优先争取己方方案 | 仅喜欢参加比赛 |
| `conflict_style.cooperation` | 共同解决分歧的习惯或 L | 描述惯常如何和对方找兼顾双方诉求的办法 | 一般团队协作，无分歧背景 |
| `conflict_style.submission` | 冲突中让步给对方的习惯或 L | 面对不同意见时通常放弃本人诉求，有自述或重复证据 | 某次别无选择地执行命令 |

**情绪、动机、目标、经济与关系**

| 字段 | value 可取什么 | 可赋值的原文证据 | 填 `null` 的情形 |
|---|---|---|---|
| `emotional_patterns.stress_sensitivity` | 本人典型压力反应或 L | 不同时点对可比压力的反应，或本人明确谈到一般规律 | 只有一次紧张 |
| `emotional_patterns.emotion_regulation` | 典型调节方式短语，如“争执后先独处” | 本人描述惯常采取的调节行动及情绪背景 | 只知道最终情绪变好 |
| `emotional_patterns.coping_with_setbacks` | 遇挫后的反应模式短语 | 说明多次受挫后如何应对，或明确概括自己的惯常做法 | 单次失败且后续不明 |
| `motivations.intrinsic` | 持续驱动本人的兴趣或意义，字符串 | 明说反复从事某事是因兴趣、满足感或价值感 | 一次行为的理由，缺少跨事件依据 |
| `motivations.extrinsic` | 持续有效的外部激励，字符串 | 本人说明奖金、头衔、认可等如何长期影响选择 | 只知道收到过奖金 |
| `motivations.achievement` | 持续追求掌握、达标或挑战的驱动力，字符串 | 本人解释为何反复追求更高标准或挑战 | 仅列出完成过的成绩 |
| `life_goals.career` | 当期职业目标字符串 | “我希望学会独立完成检测”等面向未来的本人陈述 | 只有职务、他人期待或后来取得的成果 |
| `life_goals.family` | 当期家庭目标字符串 | 本人明确提出照护、陪伴、建立家庭等打算 | 仅有家庭现状 |
| `life_goals.financial` | 当期经济目标字符串 | 本人明确提出储蓄、还债、置业等目标，可保留时限 | 仅有金额或后来购买记录 |
| `socioeconomic_state.income` | 定性收入描述，或金额对象；收入数必须注明日、月、年等结算周期 | 薪资单、收入记录或本人对当期收入与周期的明确陈述 | 仅知职位；金额对应的收入周期不明时不填数值 |
| `socioeconomic_state.assets` | 定性资产描述或金额对象 | 明确为传主所持、与截点相符的资产或估值记录 | 仅有家庭或公司资产且归属不清 |
| `socioeconomic_state.debt` | 定性负债描述或金额对象；明确无债可记为“无负债” | 借据、余额、自述欠款或已全部结清 | 仅说买房、做生意或筹钱 |
| `socioeconomic_state.financial_pressure` | 阶段性经济压力描述或 L | 本人明确谈到持续还款、现金流或生活负担及影响 | 仅凭低收入推断，或只有单日焦虑 |
| `social_relationships.family` | 当期家庭关系描述，含角色与关系状态 | 明确记述家庭成员之间的支持、疏离、依赖或变化 | 仅列亲属姓名 |
| `social_relationships.intimate` | 当期伴侣关系状态或描述字符串 | 本人记述关系建立、维持、分开或关系质量 | 只提到某位同伴或外人猜测 |
| `social_relationships.workplace` | 当期职场关系描述，含对象角色 | 明确记述带教、合作、冲突或持续的上下级关系状态 | 只因出现“主管”就推断本人受信任或关系紧张 |
| `behavioral_patterns.conditional_rules` | 对象数组，每项为 `{condition,response}` 两个非空字符串 | “遇到不确定的读数，我习惯先复查原始记录”等明确的习惯陈述，或多个独立历史事件有相同条件和反应 | 任一侧未知则舍弃该条；没有合格规则填 `[]` |

金额对象的 `amount` 为有限数值，`currency` 为明确的币种代码，`as_of` 为对应日期或 `null`。收入对象另用 `period` 写明 `day`、`month`、`year` 或原文明确的其他周期。金额或币种不明时可保留有证据的定性文字。`conditional_rules[].condition` 写可辨识的触发条件，`response` 写传主通常如何行动，二者须来自同一条习惯陈述或同一组可比历史事件。

**背景、截点状态和审计字段**

| 字段 | value 可取什么 | 可赋值的原文证据 | 缺失处理 |
|---|---|---|---|
| `background.birth_background` | 出生地、出生时环境的描述 | 关于本人出生时环境的明确叙述 | 只知道后来居住地填 `null` |
| `background.family_background` | 成长家庭的结构和资源描述 | 原文将家庭组成、职业或资源明确归于其成长家庭 | 只有成年后的家庭信息填 `null` |
| `background.upbringing` | 成长经历、照护方式或教育环境描述 | 原文具体描述童年长期生活环境 | 只有笼统的性格评价填 `null` |
| `state_at_cutoff.emotion` | 截点当时的情绪词或短语 | 可在截点前获知且仍有效的本人情绪陈述 | 只有目标事件内的情绪或过期观察填 `null` |
| `state_at_cutoff.stress` | 当时承受的压力描述或 L | 明确指向该时点的主观压力陈述 | 只有外部工作量或过去的压力填 `null` |
| `state_at_cutoff.fatigue` | 当时的疲劳状态或 L | 本人报告疲倦、精力充沛等状态并能对齐截点 | 仅知工作时间长填 `null` |
| `state_at_cutoff.urgency` | 当时主观紧迫感描述或 L | 本人说当时感到必须马上行动 | 只有客观截止期填 `null` |
| `state_at_cutoff.relationship_state` | 与具体对象在该时点的关系状态 | 当时的交流或自述明确表明缓和、紧张等 | 对象、时期不明或只有事后结果填 `null` |
| `age.min` / `age.max` | 非负整数，确切年龄两端相同 | 明示年龄、区间或可核对的时间推导 | 整个年龄无法确定时 `age:null`；不能把推测写成精确年龄 |
| `age.basis` | `explicit` 或 `derived` | 直接提到年龄用前者；从有据的日期推算用后者 | 年龄未知随 `age` 留空 |
| `cutoff.type` / `cutoff.time_id` | `before_event` 或 `stage_snapshot`，并引用对应时间锚点 | 来自目标事件或阶段快照的时间定义 | 缺少可识别截点时暂不建立此快照 |
| `cutoff.target_event_id` | 预测目标的 `event_id` | Step 3 中属于同一传主的目标事件 | 阶段快照填 `null` |
| `layers.*[].key` / `value` | 属性路径及与快照同类型、同内容的值 | 对应维度的证据通过上表规则 | 无支持值时保留维度空值，省略这条证据记录 |
| `evidence_type` | `explicit_statement`、`behavior_inferred`、`standardized_measurement`、`self_confirmed` | 分别对应本人明确陈述、可比历史行为归纳、标准测量、本人对该属性的明确确认 | 无法确定来源时不发布该属性观察 |
| `confidence` | `high`、`medium`、`low` | 直接且时点明确、间接但相互支持、或仅能弱支持；说明强弱所依据的证据 | 完全无据时属性填 `null`，不以低置信度代填 |
| `evidence_event_ids` / `evidence` | 历史事件 ID 数组和 `{segment_id,quote}` 引文数组 | 每条引文能定位到相应传主、时期及字段 | 非空属性查不到证据时退回复核；没有观察的层为 `[]` |
| `person_id` / `profile_id` / `stage_id` / `history_event_ids` | 传主 ID、快照 ID、阶段 ID、纳入快照的历史事件 ID 数组 | 前两者由所属传主与快照定位生成；阶段取自 Step 2；历史须确定早于截点 | 主体或快照无法定位时不建记录；阶段未知填 `null`，没有可用历史填 `[]` |

第 5.3 节的单项时序记录还可保存 `valid_from_age`、`valid_to_age`、`status`。起止年龄分别取原文能定位的生效点、结束点，未知的一端填 `null`。`status` 可用 `estimated` 标示归纳值，`observed` 标示直接观测，`confirmed` 标示本人明确确认。旧截点的记录保留当时可知的结束信息。

### 5.6 Stage 4B 的输入、输出与字段

**输入**　Step 3 的目标决策、当时的备选项，以及 Step 1 中支持实际行动、动机或选择的原文。

**输出**　`04b_labels.jsonl`，每行是一个有证据支持的任务标签。

`04b_labels.jsonl` 每行对应一个事件和一个任务。`label_id`、`event_id`、`person_id` 为字符串。`task` 为 `action`、`motivation` 或 `preference`。

```jsonl
{"person_id":"P001","label_id":"L028A","event_id":"E028","task":"action","value":"拒绝修改测试报告","source":"explicit_self_report","evidence":[{"segment_id":"SEG028","quote":"我拒绝了"}]}
{"person_id":"P001","label_id":"L028M","event_id":"E028","task":"motivation","value":["担心产品安全"],"source":"explicit_self_report","evidence":[{"segment_id":"SEG028","quote":"因为我担心产品安全"}]}
{"person_id":"P001","label_id":"L028P","event_id":"E028","task":"preference","value":"retain","source":"observed_choice","evidence":[{"segment_id":"SEG028","quote":"主管说我可以照改，也可以保留原报告。"},{"segment_id":"SEG028","quote":"我拒绝了"}]}
```

| 任务 | `value` | `source` 与纳入规则 |
|---|---|---|
| `action` | 非空字符串，描述实际采取的行动 | `explicit_self_report` 或 `external_record`。外部记录须为书中可核对的引用，保留证据原文 |
| `motivation` | 一个或多个明确动机的字符串数组 | `explicit_self_report`。回顾时形成的观点与对当时动机的明确自述分开。没有充分证据时省略该任务标签 |
| `preference` | 实际选中的 `option_id` 字符串 | `observed_choice`。情境须明确至少两个当时可选项，且原文记录了传主的实际选择 |

模型推断、假设和冲突信息可进入人工复核记录。真实监督标签只采用上表支持的证据类别。

## 6. Stage 5：Training Sample Construction

### 6.1 Multi-task Behavioral Prediction Dataset

| Task | 输入 | 输出 |
|---|---|---|
| Action Prediction | Profile + Context | 实际行动 |
| Motivation Prediction | Profile + Context | 主要动机 |
| Joint Prediction | Profile + Context | 行为与动机 |
| Preference Prediction | Profile + Alternatives | 实际偏好选择 |
| Emotional Response | Profile + Situation | 情绪反应 |
| Social Response | Profile + Interaction | 社交反应 |
| Decision Ranking | Profile + Options | 真实偏好排序 |
| Behavioral Change | Previous Profile + New Experiences | 有证据的行为变化 |
| Temporal Prediction | 不同年龄画像 + 情境 | 相应阶段的行为 |
| Open-ended Prediction | Profile + Situation | 自然语言行为描述 |

第一版聚焦 Action、Motivation、Preference。没有真实标签的任务不得强行进入真实监督集。未观察到的选项排序或反事实选择不能当作真实标签。

### 6.2 最终训练样本 Schema

以下为虚构样本，仅用于说明结构，不可作为真实自传样本使用。

```json
{
  "sample_id": "P001_E028_001",
  "person_id": "P001",
  "target_event_id": "E028",
  "task_type": "joint_behavioral_prediction",
  "behavior_category": ["ethical_behavior", "authority_behavior"],
  "temporal_context": {"age": 28, "year": 2018, "life_stage": "early_career", "history_cutoff": "before_E028"},
  "input": {
    "participant_profile": {
      "demographics": {"age": 28, "sex": "male", "occupation": "engineer"},
      "personality": {"big_five": null},
      "values": [{"name": "professional_responsibility", "level": "high", "confidence": "medium"}],
      "risk_preferences": {},
      "life_stage_attributes": {"career_stage": "early_career", "primary_goal": "career_development"}
    },
    "historical_events": [{"event_id": "E012", "age": 24, "situation": "Previously faced a workplace rule conflict.", "action": "followed_procedures"}],
    "scenario": {
      "description": "The participant's supervisor asks him to modify a testing report.",
      "context": {"ethical_violation": true, "potential_safety_risk": true, "career_cost_of_refusal": true, "requester": "supervisor"}
    },
    "questions": [
      {"question_id": "Q1", "type": "action_prediction", "question": "What would the participant do?", "options": {"1": "Refuse", "2": "Comply", "3": "Compromise", "4": "Escalate", "5": "Disengage"}},
      {"question_id": "Q2", "type": "motivation_prediction", "question": "What is the participant's primary motivation?", "options": {"1": "Safety and professional responsibility", "2": "Personal financial gain", "3": "Relationship protection", "4": "Career advancement"}}
    ]
  },
  "output": {"Q1": 1, "Q2": 1},
  "metadata": {
    "label_source": "illustrative_example",
    "action_label_type": "explicit",
    "motivation_label_type": "self_reported",
    "profile_source": "prior_events_only",
    "time_precision": "year",
    "is_synthetic": true,
    "evidence_segments": ["SEG028"]
  }
}
```

正式 JSONL 每行序列化一个样本。`output` 和仅供审计的 metadata 不进入模型提示词。对于多动机事件，若没有证据指明主要动机，可采用多标签或只保留行为任务。原始 DTD 题目中的事后关系成本等信息，若在决策前不可知，则不得直接用于前瞻行为预测。

### 6.3 Stage 5 的单任务输入、输出与字段

**输入**　同一 `person_id` 和 `target_event_id` 对应的决策前情境、Step 4A 画像及历史、Step 4B 标签。

**输出**　`05_samples.jsonl`，每行一条候选样本。`metadata.group_id` 将同一事件的各任务关联起来。

`05_samples.jsonl` 一行一个任务样本。同一决策可分别产出行动和动机样本。偏好任务在选项确有证据时生成。

```json
{
  "sample_id": "P001_E028_action",
  "person_id": "P001",
  "target_event_id": "E028",
  "task": "action",
  "input": {
    "temporal_context": {"age":28,"life_stage":"初入职场"},
    "profile": {
      "demographics": {"age":28,"occupation":"质检员"},
      "life_goals": {"career":"学会独立完成检测"},
      "behavioral_patterns": {"conditional_rules":[{"condition":"读数不确定","response":"先复查原始记录"}]}
    },
    "history": [
      {"summary":"25岁时开始在工厂从事质检工作。"}
    ],
    "scenario": {
      "description": "主管要求改动测试报告。",
      "context": {"counterparty_role":"supervisor","power_asymmetry":"上下级关系","social_pressure":null},
      "constraints": {"delivery_deadline":"临近交付"},
      "internal_state": {"emotion":"紧张"},
      "alternatives": [
        {"option_id":"revise","text":"照改报告"},
        {"option_id":"retain","text":"保留原报告"}
      ],
      "perception": "改动会掩盖检测结果。"
    },
    "question": "传主实际会怎么做？",
    "options": []
  },
  "output": {"value":"拒绝修改测试报告"},
  "metadata": {
    "profile_id": "P001_BEFORE_E028",
    "label_id": "L028A",
    "history_event_ids": ["E025"],
    "group_id": "P001_E028",
    "parent_sample_id": null,
    "is_synthetic": false
  }
}
```

`input.temporal_context.age` 为整数、两端整数的数组或 `null`，`life_stage` 为字符串或 `null`。`profile` 按 Step 4A 的维度键呈现已通过时点检查的非空属性，`history` 按顺序排列，每条含 `summary`。`scenario` 取 Step 3 的决策前信息；`description` 对应 `situation`，其余字段保留同名路径。动机任务须另行筛除直接揭示动机的当时看法或感受。`question` 为任务问题，`options` 为 `{option_id,text}` 数组，开放文本任务可用 `[]`。`output.value` 沿用 Step 4B。模型提示只读取 `input`；`metadata` 用于查证和分组。

画像、历史和情境都须经过字段级时间检查。目标行动、结果、事后评价和直接透露动机的内在状态从当前任务输入移除。回顾性构建允许更晚记录的文字说明当时情形。若另做严格前瞻实验，每个输入字段还要证明其信息在决策前已可获得，仅凭事后出版的自传通常达不到该条件。

第 6.2 节给出联合问答样本。本节的单任务格式通过 `metadata.label_id` 定位一个标签，其中 `output.value` 保留该标签的值。

## 7. Stage 6：Ground Truth 与标签质量管理

| 等级 | 定义 | 用途 |
|---|---|---|
| L1 | 本人明确描述实际行为 | 高质量行为监督 |
| L2 | 本人明确陈述行为动机 | 动机监督 |
| L3 | 有外部记录支持的行为 | 监督训练，保留来源 |
| L4 | 根据上下文推断的行为或动机 | 弱监督 |
| L5 | LLM 生成的假设行为 | 合成数据，独立管理 |
| L6 | 无法确定或冲突 | 不作为确定标签 |

以上等级是来源类型分类，而非已验证的可信度排序。明确拒绝某项要求不代表可以确定拒绝原因。自我报告仍可能存在记忆偏差和社会期许偏差。

### 7.1 质量评分

| 指标 | 示例分数（0–100） |
|---|---:|
| 行为标签明确性 | 100 |
| 动机标签明确性 | 80 |
| 时间定位准确性 | 90 |
| 情境信息完整性 | 85 |
| Profile 证据充分性 | 65 |
| 时间及标签泄漏检查 | 100 |

分数仅示意，实际阈值需通过人工标注确定。时间泄漏和标签泄漏是强制过滤条件，不允许通过其他高分抵消。检查原文证据是否支持标签、选项是否互斥或存在合理多解、事件是否重复、主体是否正确、时间是否明确。保留人工审查记录及抽取器版本。

### 7.2 Stage 6 的输入、输出与字段

**输入**　Step 5 的候选样本，以及对应的原文片段、时间锚点、事件、画像与标签。

**输出**　`06_qc.jsonl`，每个 `sample_id` 一条当前审核结论。

`06_qc.jsonl` 每行一份样本审核记录。`status` 为 `pass`、`needs_review` 或 `reject`；`issues` 为 `{code,field,detail}` 对象数组；`reviewer_id` 为审核标识或 `null`。可用问题代码为 `wrong_subject`、`unsupported_fact`、`unsupported_label`、`ambiguous_time`、`future_leakage`、`label_leakage`、`duplicate_event`、`invalid_options`。只有 `pass` 样本进入真实数据汇总。

```json
{"sample_id":"P001_E028_action","status":"pass","issues":[],"reviewer_id":"R001"}
```

`issues[].field` 写有问题的字段路径，例如 `input.scenario.description`。`issues[].detail` 写审核依据。通过时写 `issues: []`。

## 8. Stage 7：Data Augmentation 数据扩增

| 方法 | 操作 | 原标签有效性 |
|---|---|---|
| Scenario Paraphrasing | 改写情境表达 | 语义不变时有效 |
| Question Paraphrasing | 改写问题 | 语义不变时有效 |
| Option Shuffling | 调整选项顺序 | 同步调整答案后有效 |
| Task Decomposition | 拆分行为、动机、偏好任务 | 对应标签存在时有效 |
| Profile Compression | 改变画像长度 | 真实标签不变，预测难度变化 |
| History Selection | 选择不同历史子集 | 真实标签不变，信息充分性变化 |
| Context Perturbation | 改变压力、收益、关系条件 | 原标签不一定有效 |
| Age Perturbation | 改变目标年龄阶段 | 原标签不一定有效 |
| Counterfactual Generation | 生成反事实情境 | 需要本人验证或作为合成数据 |

不要假定28岁和45岁的同一个人在相同情境下会作出相同选择。合成数据单独保存，明确生成方式、父样本 ID、标签来源；不得混入真实测试集。所有派生样本继承原始事件的分组标识。

### 8.1 Stage 7 的输入、输出与字段

**输入**　`05_samples.jsonl` 中审核通过的父样本、`06_qc.jsonl` 的结论与父事件的 `group_id`。

**输出**　`07_augmented.jsonl`，每行一个通过复核的派生版本。未做扩增时可为空。

`07_augmented.jsonl` 可选。每行包含 `variant_id`、`parent_sample_id`、`group_id`、`method`、`sample`。`sample` 沿用 Step 5；`method` 可为 `scenario_paraphrase`、`question_paraphrase`、`shuffle_options`、`profile_compression` 或 `history_subsetting`。派生版本继承父样本的 `group_id` 和数据划分，重新校验意义和标签。改年龄、压力、收益等会改变情境含义的生成内容只可放入独立合成数据；`metadata.is_synthetic` 设为 `true`。默认交付的真实样本文件只含通过质检的原始样本。

```json
{
  "variant_id": "P001_E028_action_V1",
  "parent_sample_id": "P001_E028_action",
  "group_id": "P001_E028",
  "method": "question_paraphrase",
  "sample": {
    "sample_id": "P001_E028_action_V1",
    "person_id": "P001",
    "target_event_id": "E028",
    "task": "action",
    "input": {
      "temporal_context": {"age":28,"life_stage":"初入职场"},
      "profile": {
        "demographics": {"age":28,"occupation":"质检员"},
        "life_goals": {"career":"学会独立完成检测"},
        "behavioral_patterns": {"conditional_rules":[{"condition":"读数不确定","response":"先复查原始记录"}]}
      },
      "history": [
        {"summary":"25岁时开始在工厂从事质检工作。"}
      ],
      "scenario": {
        "description": "主管要求改动测试报告。",
        "context": {"counterparty_role":"supervisor","power_asymmetry":"上下级关系","social_pressure":null},
        "constraints": {"delivery_deadline":"临近交付"},
        "internal_state": {"emotion":"紧张"},
        "alternatives": [
          {"option_id":"revise","text":"照改报告"},
          {"option_id":"retain","text":"保留原报告"}
        ],
        "perception": "改动会掩盖检测结果。"
      },
      "question": "传主对主管的要求采取了什么行动？",
      "options": []
    },
    "output": {"value":"拒绝修改测试报告"},
    "metadata": {
      "profile_id": "P001_BEFORE_E028",
      "label_id": "L028A",
      "history_event_ids": ["E025"],
      "group_id": "P001_E028",
      "parent_sample_id": "P001_E028_action",
      "is_synthetic": false
    }
  }
}
```

## 9. Stage 8：训练数据集划分

| 设置 | Train | Test | 验证能力 |
|---|---|---|---|
| Unseen Person | 一批人物 | 全新人物 | 跨人物泛化 |
| Temporal Holdout | 某人早期事件 | 同一人后期事件 | 时间泛化 |
| Cross-domain | 某人部分领域行为 | 其他领域行为 | 跨领域泛化 |
| Few-shot Personalization | 其他人物 + 少量目标人物历史 | 目标人物新行为 | 少样本个性化 |

建议优先建立 Unseen Person 与 Temporal Holdout 两个独立评测协议。验证集同样遵守各协议的身份或时间隔离条件。跨领域实验需要明确哪些目标人物历史信息允许进入输入。

按 person_id、event_id 及派生样本组进行划分，避免同一事件的改写跨集合。工程上可先确定分组归属再扩增，或扩增后强制继承分组归属。知名人物可能已存在于基座模型预训练数据中，应增加匿名化版本和授权的非公开测试样本，并报告污染风险。匿名化无法保证彻底消除预训练记忆。

### 9.1 Stage 8 的输入、输出与字段

**输入**　Step 0–4 的单人资料，Step 5 的候选样本，Step 6 的审核结论，以及 Step 7 派生记录与父事件的对应关系。

**输出**　`08_split_assignments.jsonl` 每行记录一个事件组在一个协议下的归属。`08_training_samples.jsonl` 沿用第 6.3 节的字段，收录审核通过的真实原始样本。`08_person_summary.json` 汇总本书的传主与各时期信息，完整示例见第 14.1 节。

| 输出字段 | 类型与取值 |
|---|---|
| `book_id`、`person_id` | Step 0 的书和传主 ID |
| `group_id`、`target_event_id` | 事件组 ID、目标事件 ID。每个协议下，同一事件组只有一个归属 |
| `protocol` | `temporal_holdout`、`unseen_person`、`cross_domain`、`few_shot_personalization` |
| `split` | `train`、`validation`、`test` 或 `null`。缺少划分所需的事件或人物时填 `null` |
| `reason` | 已分组填 `null`，否则填写原因，例如 `insufficient_events` 或 `awaiting_corpus_split` |

下例的一本自传只有一个带监督标签的决策，足以交付单人汇总和原始样本，暂时无法构成时间留出评测。

```json
{"book_id":"B001","person_id":"P001","group_id":"P001_E028","target_event_id":"E028","protocol":"temporal_holdout","split":null,"reason":"insufficient_events"}
```

原方案中的 **Temporal Holdout** 用于比较同一传主早期和后期的可预测性。按时间截点划分，同一事件的各任务和派生样本保持在同一集合；无法严格确定边界的重叠区间作为同组。**Unseen Person** 是后续数据集评测协议。只有收集多本各自独立完成的单人结果后，才可按 `person_id` 留出整位传主。单本自传的产出结构和提取规则由上述八步决定。

## 10. 完整数据文件组织

```text
personal_behavioral_prediction/
├── raw_data/
│   ├── autobiographies.jsonl
│   ├── biographies.jsonl
│   ├── interviews.jsonl
│   └── surveys.jsonl
├── processed_data/
│   ├── document_segments.jsonl
│   ├── person_entities.jsonl
│   ├── temporal_events.jsonl
│   └── life_timelines.jsonl
├── extracted_data/
│   ├── decision_events.jsonl
│   ├── behavior_labels.jsonl
│   ├── motivation_labels.jsonl
│   ├── temporal_attributes.jsonl
│   └── temporal_profiles.jsonl
├── training_data/
│   ├── action_prediction.jsonl
│   ├── motivation_prediction.jsonl
│   ├── preference_prediction.jsonl
│   ├── joint_prediction.jsonl
│   └── temporal_prediction.jsonl
├── synthetic_data/
│   ├── counterfactuals.jsonl
│   └── synthetic_behaviors.jsonl
├── benchmarks/
│   ├── unseen_person/
│   ├── temporal_holdout/
│   ├── cross_domain/
│   └── few_shot/
└── quality_control/
    ├── extraction_errors.jsonl
    ├── low_confidence_labels.jsonl
    ├── leakage_reports.jsonl
    └── human_annotations.jsonl
```

建议额外保存 dataset manifest、schema version、处理配置、随机种子与数据版本，保证实验可复现。

### 10.1 单本阶段文件与数据集的对应关系

上面的目录用于汇集多本书。单书的 `01_segments.jsonl` 对应 `document_segments.jsonl`；`03_events.jsonl` 中的决策记录对应 `decision_events.jsonl`；`04a_temporal_profiles.jsonl` 对应 `temporal_profiles.jsonl`；`04b_labels.jsonl` 可按任务汇入标签文件。`08_training_samples.jsonl` 的合格样本可按 `task` 汇入不同训练文件。下图标出单本资料的传递路径。

```mermaid
flowchart TD
    S0["0 授权与指定传主"] --> S1["1 清洗原文并切分"]
    S1 --> S2["2 时间重建与人生阶段"]
    S2 --> S3["3 抽取传主经历与决策事件"]
    S3 --> S4A["4A 构建同一传主的滚动画像"]
    S3 --> S4B["4B 提取传主的行动与动机"]
    S4A --> S5["5 生成决策预测样本"]
    S4B --> S5
    S5 --> S6["6 证据校验与泄漏检查"]
    S6 --> S7["7 可选数据扩增"]
    S6 --> S8["8 汇总一本书的结果"]
    S7 --> S8
```

## 11. 工程实现模块

| Module | 功能 | 实现建议 |
|---|---|---|
| Document Parser | 文档解析与清洗 | Python |
| Semantic Segmenter | 长文本语义切分 | Embedding + LLM |
| Temporal Extractor | 年龄与时间提取 | LLM + 规则 |
| Entity Resolver | 人物及关系对齐 | LLM + 实体匹配 |
| Timeline Builder | 人生事件排序 | Python + 时间约束 |
| Event Extractor | 决策事件提取 | LLM Structured Output |
| Event Merger | 跨章节事件合并 | Embedding + LLM |
| Profile Extractor | 时序属性提取 | LLM |
| Profile Builder | 滚动画像构建 | Python + LLM |
| Label Extractor | 行为及动机标签 | LLM |
| Sample Generator | 训练样本构造 | Python + LLM |
| Distractor Generator | 选择题干扰项生成 | LLM |
| Evidence Verifier | 原文证据校验 | 独立 LLM + 规则 |
| Leakage Detector | 时间与标签泄漏检测 | Python + LLM |
| Dataset Splitter | 人物及时间划分 | Python |
| Dataset Exporter | JSONL/SFT 导出 | Python |

Event Extractor、Profile Extractor、Evidence Verifier 必须独立处理。建议为每个模块定义输入输出 schema、失败重试、缓存和日志，使用结构化输出校验。证据校验器不能单凭抽取器的总结确认事实，必须读取原文。LLM 校验仍需人工抽样评估。

## 12. Profile 表达方式与消融实验

| 实验 | 输入 |
|---|---|
| Baseline | Scenario Only |
| Exp 1 | Scenario + Demographics |
| Exp 2 | Scenario + Big Five |
| Exp 3 | Scenario + Values |
| Exp 4 | Scenario + Historical Events |
| Exp 5 | Scenario + Raw Historical Autobiography |
| Exp 6 | Scenario + Static Profile |
| Exp 7 | Scenario + Temporal Profile |
| Exp 8 | Scenario + Temporal Profile + Historical Events |
| Exp 9 | Scenario + Temporal Profile + Behavioral Patterns |
| Exp 10 | Scenario + 全部决策前个人信息 |

Static Profile 在此处指不显式编码阶段变化、但仍只使用决策前证据的画像；不能使用完整生命史构造泄漏基线。Raw Historical Autobiography 也须去除目标行为、未来事件与事后反思。

评估 Accuracy、Macro-F1、Top-k Accuracy、Log Loss、Brier Score、跨人物与跨时间泛化能力，并记录 Token 消耗。概率指标需要模型输出有效选项概率分布。开放式预测采用独立人工或经过验证的语义评分协议。比较时固定基座、训练预算、样本划分及问题格式；控制输入长度，并报告按人物聚合的指标与不确定区间。

核心研究问题：哪些个人信息具有真正预测价值？时序画像是否优于静态画像？历史经历与价值观是否提供互补信息？模型能否在未知人物、未知事件中泛化？

## 13. 第一版数据集建设规模

| 指标 | 初步工程目标 |
|---|---|
| 原始人物 | 500–1,000 人 |
| 每人有效事件 | 50–200 条 |
| 真实事件总量 | 25,000–200,000 条 |
| 优先任务 | Action / Motivation / Preference |

上述为规划目标，尚未通过实际自传数据验证；事件量也不等于高质量训练样本量。建议先以20–50份有训练授权的自传开展试点，人工标注一部分完整文档以评估事件召回率、时间解析准确率、证据一致性、标签准确率和每本自传的有效事件产率。根据试点结果调整规模、抽取成本与人工审核比例。

### 13.1 单本试点验收

先在一本授权自传上查验三个条件。传主 ID 从入口到最终样本一致；不同年龄或人生阶段的画像能够分别追溯到原文；抽查某条决策样本，确保模型输入中的全部信息符合截点。试点可优先做 Action，再根据明确自述动机和已观察选择的覆盖情况纳入其他任务。评测保留原方案的 `Scenario Only`、`Scenario + History` 与 `Scenario + Temporal Profile` 对照，以检验同一个人的历史和时序画像是否增加预测信息。

## 14. 最终核心数据集与研究定位

| 核心数据集 | 作用 |
|---|---|
| temporal_events.jsonl | 不同时间点的真实事件及可追溯证据 |
| temporal_profiles.jsonl | 基于决策前历史证据生成的时序画像 |
| behavioral_prediction.jsonl | 由情境输入和真实行为标签组成的监督样本（可由各任务文件合并导出） |

$$Historical\ Events_{<t}\rightarrow Personal\ Profile_t$$

$$(Profile_t,History_{<t},Scenario_t)\rightarrow(Action_t,Motivation_t)$$

建议研究定位：**Temporally Grounded Personalized Behavioral Prediction Dataset**（基于时序信息的个体化行为预测数据集）。核心不是让模型记住特定人物，而是学习如何根据个人截至特定时间的经历、人格、价值观、社会环境与人生阶段预测其在新情境中的行为。

该方案尚未进行实际语料提取、训练或实验验证。所有虚构示例仅用于说明 schema；数据产率、属性推断有效性、真实预测能力均需实证检验。对于真实个体的预测应保留不确定性，不将模型推断当作确定的人格事实或实际行为。

### 14.1 一本自传、同一传主不同时期的汇总 JSON 示例

这是一份完整的单书输出示例。`B001` 只提取传主 `P001`，从 25 岁开始做质检，到 32 岁管理团队。按 `life_stages[].periods` 阅读，每个时点列出对应的画像 ID、经历或决策事件 ID，以及由该决策生成的训练样本 ID。

| 时点 | 此时的画像与证据 | 传主的决策 | 训练样本 |
|---|---|---|---|
| 25 岁入职 | `SEG025` 记载职业、学习目标和先复查原始记录的习惯 | 记录入职经历 `E025` | 0 条 |
| 28 岁答复主管前 | 职业、目标和习惯沿用 25 岁最后已知的自述 | `E028`，拒绝修改报告 | 行动、动机、偏好各 1 条 |
| 32 岁刚接手团队 | `SEG032` 更新职业和目标，复核习惯仍沿用此前记录 | 记录管理职责变化 `E032` | 0 条 |
| 接手三个月后至次日答复前 | `SEG032A` 记载先让新人独立复核的变化，形成 `P001_BEFORE_E032B` | `E032B`，在排班员询问后选择等待复核 | 行动、动机、偏好各 1 条 |

每个 `temporal_profiles` 对象保留 15 个维度。`previous_profile_id` 指向上一份快照；`changes` 直接列出发生变化的字段、前值、后值和引文。`layers` 记录当前各非空属性的来源，年龄依据见相应时间锚点。`timeline` 中的 `E032A` 是决策前已经发生的习惯变化，因此可以进入 `E032B` 的画像。`SEG032B` 中“当天复核找到了抄录错误”属于决策结果，只用于审计或后续历史。28 岁事件的 `social_pressure:null` 表示缺少证据，32 岁事件则有同事催促的直接引文。

每条 `training_samples` 记录都含第 6.3 节定义的完整 `input` 和 `output`。通过 `target_event_id` 找决策，通过 `metadata.profile_id` 找决策前画像，再通过 `metadata.label_id` 找标签及原文。`metadata.history_event_ids` 只列该样本实际使用的历史。32 岁的动机题还移除了与目标答案措辞接近的带教目标及复核习惯。`source_segments` 内嵌五段完整示例原文，第八章片段在规范化章节内按一个换行符连接。`files` 保留各阶段产物的相对文件名。

本例为虚构材料，`example_only:true` 标记整份示例。授权、审核、样本计数和 `metadata.is_synthetic:false` 演示的是已获授权、由原文提取的原始样本应如何填写。两个决策事件不足以分别建立训练、验证和测试三组，故示例的时间留出归属为 `null`。

```json
{
  "schema_version": "1.1",
  "book_id": "B001",
  "subject": {"person_id":"P001","display_name":null,"birth_year":1990},
  "source": {"type":"autobiography","language":"zh","publication_date":"2024-05-01"},
  "permission": {"status":"approved","reference":"AUTH001"},
  "example_only": true,
  "life_stages": [
    {
      "stage_id": "LS02",
      "name": "初入职场",
      "age_range": {"min":25,"max":31},
      "event_ids": ["E025","E028"],
      "profile_ids": ["P001_AT_T025","P001_BEFORE_E028"],
      "start_time_id": "T025",
      "end_time_id": "T032",
      "evidence": [{"segment_id":"SEG025","quote":"25岁时，我开始在工厂做质检。"},{"segment_id":"SEG032","quote":"32岁时，我开始负责管理质检团队。"}],
      "periods": [
        {
          "period": "25岁，进入质检岗位",
          "profile_id": "P001_AT_T025",
          "event_ids": ["E025"],
          "decision_event_ids": [],
          "training_sample_ids": []
        },
        {
          "period": "28岁，主管要求改动报告",
          "profile_id": "P001_BEFORE_E028",
          "event_ids": ["E028"],
          "decision_event_ids": ["E028"],
          "training_sample_ids": ["P001_E028_action","P001_E028_motivation","P001_E028_preference"]
        }
      ]
    },
    {
      "stage_id": "LS03",
      "name": "团队管理",
      "age_range": {"min":32,"max":null},
      "event_ids": ["E032","E032A","E032B"],
      "profile_ids": ["P001_AT_T032","P001_BEFORE_E032B"],
      "start_time_id": "T032",
      "end_time_id": null,
      "evidence": [{"segment_id":"SEG032","quote":"32岁时，我开始负责管理质检团队。"}],
      "periods": [
        {"period":"32岁，接手团队","profile_id":"P001_AT_T032","event_ids":["E032"],"decision_event_ids":[],"training_sample_ids":[]},
        {
          "period": "接手团队三个月后调整复核顺序，次日决定是否放行",
          "profile_id": "P001_BEFORE_E032B",
          "event_ids": ["E032A","E032B"],
          "decision_event_ids": ["E032B"],
          "training_sample_ids": ["P001_E032B_action","P001_E032B_motivation","P001_E032B_preference"]
        }
      ]
    }
  ],
  "source_segments": [
    {
      "book_id": "B001",
      "person_id": "P001",
      "segment_id": "SEG025",
      "chapter": "第四章",
      "paragraph": 1,
      "char_start": 0,
      "char_end": 47,
      "text": "25岁时，我开始在工厂做质检。我希望学会独立完成检测。遇到不确定的读数，我习惯先复查原始记录。"
    },
    {
      "book_id": "B001",
      "person_id": "P001",
      "segment_id": "SEG028",
      "chapter": "第六章",
      "paragraph": 1,
      "char_start": 0,
      "char_end": 98,
      "text": "2018年，我28岁。主管要求改动测试报告。当时交付在即。主管说我可以照改，也可以保留原报告。答复前我有些紧张，我认为改动会掩盖检测结果。我拒绝了，因为我担心产品安全。当天答复后，主管暂停了交接。"
    },
    {
      "book_id": "B001",
      "person_id": "P001",
      "segment_id": "SEG032",
      "chapter": "第八章",
      "paragraph": 1,
      "char_start": 0,
      "char_end": 33,
      "text": "32岁时，我开始负责管理质检团队。我当时的目标是教会新人独立复核。"
    },
    {
      "book_id": "B001",
      "person_id": "P001",
      "segment_id": "SEG032A",
      "chapter": "第八章",
      "paragraph": 2,
      "char_start": 34,
      "char_end": 81,
      "text": "我32岁那年，接手团队三个月后，遇到不确定的读数，我改为先让新人独立复核，再由我核对原始记录。"
    },
    {
      "book_id": "B001",
      "person_id": "P001",
      "segment_id": "SEG032B",
      "chapter": "第八章",
      "paragraph": 3,
      "char_start": 82,
      "char_end": 176,
      "text": "次日，排班员请我在下班前选择直接放行或等复核。两位同事当面催我先放行。答复前我很平静。我认为两份记录不一致，放行依据不足。我选择等复核，因为我想让新人亲自查清差异。当天复核找到了抄录错误。"
    }
  ],
  "temporal_mentions": [
    {
      "person_id": "P001",
      "time_id": "T025",
      "event_time": {"start":null,"end":null,"precision":"unknown"},
      "age": {"min":25,"max":25,"basis":"explicit"},
      "reflection_time": null,
      "record_time": "2024-05-01",
      "time_source": "explicit_age",
      "relative_before": ["T028"],
      "evidence": [{"segment_id":"SEG025","quote":"25岁时，我开始在工厂做质检。"}]
    },
    {
      "person_id": "P001",
      "time_id": "T028",
      "event_time": {"start":"2018-01-01","end":"2018-12-31","precision":"year"},
      "age": {"min":28,"max":28,"basis":"explicit"},
      "reflection_time": null,
      "record_time": "2024-05-01",
      "time_source": "explicit_year",
      "relative_before": ["T032"],
      "evidence": [{"segment_id":"SEG028","quote":"2018年，我28岁。"}]
    },
    {
      "person_id": "P001",
      "time_id": "T032",
      "event_time": {"start":null,"end":null,"precision":"unknown"},
      "age": {"min":32,"max":32,"basis":"explicit"},
      "reflection_time": null,
      "record_time": "2024-05-01",
      "time_source": "explicit_age",
      "relative_before": ["T032A"],
      "evidence": [{"segment_id":"SEG032","quote":"32岁时，我开始负责管理质检团队。"}]
    },
    {
      "person_id": "P001",
      "time_id": "T032A",
      "event_time": {"start":null,"end":null,"precision":"unknown"},
      "age": {"min":32,"max":32,"basis":"explicit"},
      "reflection_time": null,
      "record_time": "2024-05-01",
      "time_source": "explicit_age",
      "relative_before": ["T032B"],
      "evidence": [{"segment_id":"SEG032A","quote":"我32岁那年，接手团队三个月后"}]
    },
    {
      "person_id": "P001",
      "time_id": "T032B",
      "event_time": {"start":null,"end":null,"precision":"unknown"},
      "age": {"min":32,"max":32,"basis":"derived"},
      "reflection_time": null,
      "record_time": "2024-05-01",
      "time_source": "relative_order",
      "relative_before": [],
      "evidence": [{"segment_id":"SEG032A","quote":"我32岁那年，接手团队三个月后"},{"segment_id":"SEG032B","quote":"次日，排班员请我在下班前选择直接放行或等复核。"}]
    }
  ],
  "timeline": [
    {
      "event_id": "E025",
      "time_id": "T025",
      "age": {"min":25,"max":25,"basis":"explicit"},
      "stage_id": "LS02",
      "event_type": "experience",
      "summary": "开始在工厂做质检。",
      "segment_ids": ["SEG025"]
    },
    {
      "event_id": "E028",
      "time_id": "T028",
      "age": {"min":28,"max":28,"basis":"explicit"},
      "stage_id": "LS02",
      "event_type": "decision",
      "summary": "拒绝了主管修改测试报告的要求。",
      "segment_ids": ["SEG028"]
    },
    {
      "event_id": "E032",
      "time_id": "T032",
      "age": {"min":32,"max":32,"basis":"explicit"},
      "stage_id": "LS03",
      "event_type": "experience",
      "summary": "开始负责管理质检团队。",
      "segment_ids": ["SEG032"]
    },
    {
      "event_id": "E032A",
      "time_id": "T032A",
      "age": {"min":32,"max":32,"basis":"explicit"},
      "stage_id": "LS03",
      "event_type": "experience",
      "summary": "接手团队三个月后，传主改变了处理不确定读数的复核顺序。",
      "segment_ids": ["SEG032A"]
    },
    {
      "event_id": "E032B",
      "time_id": "T032B",
      "age": {"min":32,"max":32,"basis":"derived"},
      "stage_id": "LS03",
      "event_type": "decision",
      "summary": "次日传主选择等待复核，当天查出了抄录错误。",
      "segment_ids": ["SEG032B"]
    }
  ],
  "temporal_profiles": [
    {
      "profile_id": "P001_AT_T025",
      "stage_id": "LS02",
      "age": {"min":25,"max":25,"basis":"explicit"},
      "cutoff_time_id": "T025",
      "target_event_id": null,
      "dimensions": {
        "demographics": {"age":25,"sex":null,"education":null,"occupation":"质检员"},
        "personality": {
          "big_five": {"openness":null,"conscientiousness":null,"extraversion":null,"agreeableness":null,"neuroticism":null},
          "impulsivity": null,
          "self_control": null
        },
        "moral_values": {"integrity":null,"fairness":null,"loyalty":null,"responsibility":null,"rule_orientation":null},
        "personal_values": {"freedom":null,"achievement":null,"security":null,"family":null,"wealth":null,"status":null},
        "cognitive_style": {"analytical":null,"intuitive":null,"independent_judgment":null,"cognitive_flexibility":null},
        "risk_preferences": {"financial":null,"career":null,"social":null,"physical":null},
        "social_preferences": {"trust":null,"cooperation":null,"competition":null},
        "decision_style": {"decision_speed":null,"information_need":null,"loss_aversion":null,"time_preference":null},
        "conflict_style": {"avoidance":null,"compromise":null,"competition":null,"cooperation":null,"submission":null},
        "emotional_patterns": {"stress_sensitivity":null,"emotion_regulation":null,"coping_with_setbacks":null},
        "motivations": {"intrinsic":null,"extrinsic":null,"achievement":null},
        "life_goals": {"career":"学会独立完成检测","family":null,"financial":null},
        "socioeconomic_state": {"income":null,"assets":null,"debt":null,"financial_pressure":null},
        "social_relationships": {"family":null,"intimate":null,"workplace":null},
        "behavioral_patterns": {"conditional_rules":[{"condition":"读数不确定","response":"先复查原始记录"}]}
      },
      "background": {"birth_background":null,"family_background":null,"upbringing":null},
      "state_at_cutoff": {"emotion":null,"stress":null,"fatigue":null,"urgency":null,"relationship_state":null},
      "person_id": "P001",
      "cutoff": {"type":"stage_snapshot","target_event_id":null,"time_id":"T025"},
      "history_event_ids": [],
      "previous_profile_id": null,
      "layers": {
        "identity_attributes": [],
        "long_term_dispositions": [
          {
            "key": "behavioral_patterns.conditional_rules",
            "value": [{"condition":"读数不确定","response":"先复查原始记录"}],
            "evidence_type": "explicit_statement",
            "confidence": "high",
            "evidence_event_ids": ["E025"],
            "evidence": [{"segment_id":"SEG025","quote":"遇到不确定的读数，我习惯先复查原始记录。"}]
          }
        ],
        "life_stage_attributes": [
          {
            "key": "demographics.occupation",
            "value": "质检员",
            "evidence_type": "explicit_statement",
            "confidence": "high",
            "evidence_event_ids": ["E025"],
            "evidence": [{"segment_id":"SEG025","quote":"25岁时，我开始在工厂做质检。"}]
          },
          {
            "key": "life_goals.career",
            "value": "学会独立完成检测",
            "evidence_type": "explicit_statement",
            "confidence": "high",
            "evidence_event_ids": ["E025"],
            "evidence": [{"segment_id":"SEG025","quote":"我希望学会独立完成检测。"}]
          }
        ],
        "situational_states": []
      },
      "changes": []
    },
    {
      "profile_id": "P001_BEFORE_E028",
      "stage_id": "LS02",
      "age": {"min":28,"max":28,"basis":"explicit"},
      "cutoff_time_id": "T028",
      "target_event_id": "E028",
      "dimensions": {
        "demographics": {"age":28,"sex":null,"education":null,"occupation":"质检员"},
        "personality": {
          "big_five": {"openness":null,"conscientiousness":null,"extraversion":null,"agreeableness":null,"neuroticism":null},
          "impulsivity": null,
          "self_control": null
        },
        "moral_values": {"integrity":null,"fairness":null,"loyalty":null,"responsibility":null,"rule_orientation":null},
        "personal_values": {"freedom":null,"achievement":null,"security":null,"family":null,"wealth":null,"status":null},
        "cognitive_style": {"analytical":null,"intuitive":null,"independent_judgment":null,"cognitive_flexibility":null},
        "risk_preferences": {"financial":null,"career":null,"social":null,"physical":null},
        "social_preferences": {"trust":null,"cooperation":null,"competition":null},
        "decision_style": {"decision_speed":null,"information_need":null,"loss_aversion":null,"time_preference":null},
        "conflict_style": {"avoidance":null,"compromise":null,"competition":null,"cooperation":null,"submission":null},
        "emotional_patterns": {"stress_sensitivity":null,"emotion_regulation":null,"coping_with_setbacks":null},
        "motivations": {"intrinsic":null,"extrinsic":null,"achievement":null},
        "life_goals": {"career":"学会独立完成检测","family":null,"financial":null},
        "socioeconomic_state": {"income":null,"assets":null,"debt":null,"financial_pressure":null},
        "social_relationships": {"family":null,"intimate":null,"workplace":null},
        "behavioral_patterns": {"conditional_rules":[{"condition":"读数不确定","response":"先复查原始记录"}]}
      },
      "background": {"birth_background":null,"family_background":null,"upbringing":null},
      "state_at_cutoff": {"emotion":null,"stress":null,"fatigue":null,"urgency":null,"relationship_state":null},
      "person_id": "P001",
      "cutoff": {"type":"before_event","target_event_id":"E028","time_id":"T028"},
      "history_event_ids": ["E025"],
      "previous_profile_id": "P001_AT_T025",
      "evidence_inherited_from": "P001_AT_T025",
      "layers": {
        "identity_attributes": [],
        "long_term_dispositions": [
          {
            "key": "behavioral_patterns.conditional_rules",
            "value": [{"condition":"读数不确定","response":"先复查原始记录"}],
            "evidence_type": "explicit_statement",
            "confidence": "high",
            "evidence_event_ids": ["E025"],
            "evidence": [{"segment_id":"SEG025","quote":"遇到不确定的读数，我习惯先复查原始记录。"}]
          }
        ],
        "life_stage_attributes": [
          {
            "key": "demographics.occupation",
            "value": "质检员",
            "evidence_type": "explicit_statement",
            "confidence": "high",
            "evidence_event_ids": ["E025"],
            "evidence": [{"segment_id":"SEG025","quote":"25岁时，我开始在工厂做质检。"}]
          },
          {
            "key": "life_goals.career",
            "value": "学会独立完成检测",
            "evidence_type": "explicit_statement",
            "confidence": "high",
            "evidence_event_ids": ["E025"],
            "evidence": [{"segment_id":"SEG025","quote":"我希望学会独立完成检测。"}]
          }
        ],
        "situational_states": []
      },
      "changes": [{"field":"demographics.age","from":25,"to":28,"evidence":[{"segment_id":"SEG028","quote":"2018年，我28岁。"}]}]
    },
    {
      "profile_id": "P001_AT_T032",
      "stage_id": "LS03",
      "age": {"min":32,"max":32,"basis":"explicit"},
      "cutoff_time_id": "T032",
      "target_event_id": null,
      "dimensions": {
        "demographics": {"age":32,"sex":null,"education":null,"occupation":"质检团队负责人"},
        "personality": {
          "big_five": {"openness":null,"conscientiousness":null,"extraversion":null,"agreeableness":null,"neuroticism":null},
          "impulsivity": null,
          "self_control": null
        },
        "moral_values": {"integrity":null,"fairness":null,"loyalty":null,"responsibility":null,"rule_orientation":null},
        "personal_values": {"freedom":null,"achievement":null,"security":null,"family":null,"wealth":null,"status":null},
        "cognitive_style": {"analytical":null,"intuitive":null,"independent_judgment":null,"cognitive_flexibility":null},
        "risk_preferences": {"financial":null,"career":null,"social":null,"physical":null},
        "social_preferences": {"trust":null,"cooperation":null,"competition":null},
        "decision_style": {"decision_speed":null,"information_need":null,"loss_aversion":null,"time_preference":null},
        "conflict_style": {"avoidance":null,"compromise":null,"competition":null,"cooperation":null,"submission":null},
        "emotional_patterns": {"stress_sensitivity":null,"emotion_regulation":null,"coping_with_setbacks":null},
        "motivations": {"intrinsic":null,"extrinsic":null,"achievement":null},
        "life_goals": {"career":"教会新人独立复核","family":null,"financial":null},
        "socioeconomic_state": {"income":null,"assets":null,"debt":null,"financial_pressure":null},
        "social_relationships": {"family":null,"intimate":null,"workplace":null},
        "behavioral_patterns": {"conditional_rules":[{"condition":"读数不确定","response":"先复查原始记录"}]}
      },
      "background": {"birth_background":null,"family_background":null,"upbringing":null},
      "state_at_cutoff": {"emotion":null,"stress":null,"fatigue":null,"urgency":null,"relationship_state":null},
      "person_id": "P001",
      "cutoff": {"type":"stage_snapshot","target_event_id":null,"time_id":"T032"},
      "history_event_ids": ["E025","E028"],
      "previous_profile_id": "P001_BEFORE_E028",
      "layers": {
        "identity_attributes": [],
        "long_term_dispositions": [
          {
            "key": "behavioral_patterns.conditional_rules",
            "value": [{"condition":"读数不确定","response":"先复查原始记录"}],
            "evidence_type": "explicit_statement",
            "confidence": "high",
            "evidence_event_ids": ["E025"],
            "evidence": [{"segment_id":"SEG025","quote":"遇到不确定的读数，我习惯先复查原始记录。"}]
          }
        ],
        "life_stage_attributes": [
          {
            "key": "demographics.occupation",
            "value": "质检团队负责人",
            "evidence_type": "explicit_statement",
            "confidence": "high",
            "evidence_event_ids": ["E032"],
            "evidence": [{"segment_id":"SEG032","quote":"32岁时，我开始负责管理质检团队。"}]
          },
          {
            "key": "life_goals.career",
            "value": "教会新人独立复核",
            "evidence_type": "explicit_statement",
            "confidence": "high",
            "evidence_event_ids": ["E032"],
            "evidence": [{"segment_id":"SEG032","quote":"我当时的目标是教会新人独立复核。"}]
          }
        ],
        "situational_states": []
      },
      "changes": [
        {"field":"demographics.age","from":28,"to":32,"evidence":[{"segment_id":"SEG032","quote":"32岁时，我开始负责管理质检团队。"}]},
        {
          "field": "demographics.occupation",
          "from": "质检员",
          "to": "质检团队负责人",
          "evidence": [{"segment_id":"SEG032","quote":"32岁时，我开始负责管理质检团队。"}]
        },
        {
          "field": "life_goals.career",
          "from": "学会独立完成检测",
          "to": "教会新人独立复核",
          "evidence": [{"segment_id":"SEG032","quote":"我当时的目标是教会新人独立复核。"}]
        }
      ]
    },
    {
      "profile_id": "P001_BEFORE_E032B",
      "stage_id": "LS03",
      "age": {"min":32,"max":32,"basis":"derived"},
      "cutoff_time_id": "T032B",
      "target_event_id": "E032B",
      "dimensions": {
        "demographics": {"age":32,"sex":null,"education":null,"occupation":"质检团队负责人"},
        "personality": {
          "big_five": {"openness":null,"conscientiousness":null,"extraversion":null,"agreeableness":null,"neuroticism":null},
          "impulsivity": null,
          "self_control": null
        },
        "moral_values": {"integrity":null,"fairness":null,"loyalty":null,"responsibility":null,"rule_orientation":null},
        "personal_values": {"freedom":null,"achievement":null,"security":null,"family":null,"wealth":null,"status":null},
        "cognitive_style": {"analytical":null,"intuitive":null,"independent_judgment":null,"cognitive_flexibility":null},
        "risk_preferences": {"financial":null,"career":null,"social":null,"physical":null},
        "social_preferences": {"trust":null,"cooperation":null,"competition":null},
        "decision_style": {"decision_speed":null,"information_need":null,"loss_aversion":null,"time_preference":null},
        "conflict_style": {"avoidance":null,"compromise":null,"competition":null,"cooperation":null,"submission":null},
        "emotional_patterns": {"stress_sensitivity":null,"emotion_regulation":null,"coping_with_setbacks":null},
        "motivations": {"intrinsic":null,"extrinsic":null,"achievement":null},
        "life_goals": {"career":"教会新人独立复核","family":null,"financial":null},
        "socioeconomic_state": {"income":null,"assets":null,"debt":null,"financial_pressure":null},
        "social_relationships": {"family":null,"intimate":null,"workplace":null},
        "behavioral_patterns": {"conditional_rules":[{"condition":"读数不确定","response":"先让新人独立复核，再由本人核对原始记录"}]}
      },
      "background": {"birth_background":null,"family_background":null,"upbringing":null},
      "state_at_cutoff": {"emotion":null,"stress":null,"fatigue":null,"urgency":null,"relationship_state":null},
      "person_id": "P001",
      "cutoff": {"type":"before_event","target_event_id":"E032B","time_id":"T032B"},
      "history_event_ids": ["E025","E028","E032","E032A"],
      "previous_profile_id": "P001_AT_T032",
      "layers": {
        "identity_attributes": [],
        "long_term_dispositions": [
          {
            "key": "behavioral_patterns.conditional_rules",
            "value": [{"condition":"读数不确定","response":"先让新人独立复核，再由本人核对原始记录"}],
            "evidence_type": "explicit_statement",
            "confidence": "high",
            "evidence_event_ids": ["E032A"],
            "evidence": [{"segment_id":"SEG032A","quote":"遇到不确定的读数，我改为先让新人独立复核，再由我核对原始记录。"}]
          }
        ],
        "life_stage_attributes": [
          {
            "key": "demographics.occupation",
            "value": "质检团队负责人",
            "evidence_type": "explicit_statement",
            "confidence": "high",
            "evidence_event_ids": ["E032"],
            "evidence": [{"segment_id":"SEG032","quote":"32岁时，我开始负责管理质检团队。"}]
          },
          {
            "key": "life_goals.career",
            "value": "教会新人独立复核",
            "evidence_type": "explicit_statement",
            "confidence": "high",
            "evidence_event_ids": ["E032"],
            "evidence": [{"segment_id":"SEG032","quote":"我当时的目标是教会新人独立复核。"}]
          }
        ],
        "situational_states": []
      },
      "changes": [
        {
          "field": "behavioral_patterns.conditional_rules",
          "from": [{"condition":"读数不确定","response":"先复查原始记录"}],
          "to": [{"condition":"读数不确定","response":"先让新人独立复核，再由本人核对原始记录"}],
          "evidence": [{"segment_id":"SEG032A","quote":"遇到不确定的读数，我改为先让新人独立复核，再由我核对原始记录。"}]
        }
      ]
    }
  ],
  "decision_events": [
    {
      "person_id": "P001",
      "event_id": "E028",
      "time_id": "T028",
      "stage_id": "LS02",
      "event_type": "decision",
      "domain": "workplace",
      "behavior_categories": ["ethical_behavior","authority_behavior"],
      "behavior_subcategories": {"ethical_behavior":["道德冲突"],"authority_behavior":["反抗"]},
      "pre_decision": {
        "situation": "主管要求改动测试报告。",
        "context": {"counterparty_role":"supervisor","power_asymmetry":"上下级关系","social_pressure":null},
        "constraints": {"delivery_deadline":"临近交付","career_risk":null,"safety_risk":null,"ethical_violation":null},
        "internal_state": {"emotion":"紧张","financial_pressure":null,"perceived_risk":null},
        "alternatives": [{"option_id":"revise","text":"照改报告"},{"option_id":"retain","text":"保留原报告"}],
        "perception": "改动会掩盖检测结果。",
        "evidence": [
          {"segment_id":"SEG028","quote":"主管要求改动测试报告。"},
          {"segment_id":"SEG028","quote":"当时交付在即。"},
          {"segment_id":"SEG028","quote":"主管说我可以照改，也可以保留原报告。"},
          {"segment_id":"SEG028","quote":"答复前我有些紧张，我认为改动会掩盖检测结果。"}
        ]
      },
      "decision": {
        "action": "拒绝修改测试报告",
        "chosen_option_id": "retain",
        "reported_motivations": ["担心产品安全"],
        "evidence": [{"segment_id":"SEG028","quote":"我拒绝了，因为我担心产品安全。"}],
        "action_evidence_type": "explicit",
        "motivation_evidence_type": "self_reported"
      },
      "post_decision": {
        "outcome": "主管暂停了交接。",
        "outcome_time_id": "T028",
        "reflection": null,
        "evidence": [{"segment_id":"SEG028","quote":"当天答复后，主管暂停了交接。"}],
        "relationship_impact": null,
        "career_outcome": null
      },
      "profile_id": "P001_BEFORE_E028",
      "evidence_by_field": {
        "pre_decision.context.counterparty_role": {"segment_id":"SEG028","quote":"主管要求改动测试报告。"},
        "pre_decision.internal_state.emotion": {"segment_id":"SEG028","quote":"答复前我有些紧张"},
        "pre_decision.perception": {"segment_id":"SEG028","quote":"我认为改动会掩盖检测结果。"},
        "decision.action": {"segment_id":"SEG028","quote":"我拒绝了"},
        "decision.reported_motivations": {"segment_id":"SEG028","quote":"因为我担心产品安全。"},
        "post_decision.outcome": {"segment_id":"SEG028","quote":"当天答复后，主管暂停了交接。"}
      }
    },
    {
      "person_id": "P001",
      "event_id": "E032B",
      "time_id": "T032B",
      "stage_id": "LS03",
      "event_type": "decision",
      "domain": "workplace",
      "behavior_categories": ["social_behavior"],
      "behavior_subcategories": {"social_behavior":["冲突"]},
      "pre_decision": {
        "situation": "排班员要求传主在下班前选择是否直接放行。",
        "context": {"counterparty_role":"scheduler","social_pressure":"两位同事当面催促先放行","power_asymmetry":null},
        "constraints": {"delivery_deadline":"下班前","career_risk":null,"safety_risk":null,"ethical_violation":null},
        "internal_state": {"emotion":"平静","financial_pressure":null,"perceived_risk":null},
        "alternatives": [{"option_id":"release","text":"直接放行"},{"option_id":"verify","text":"等复核"}],
        "perception": "两份记录不一致，放行依据不足。",
        "evidence": [
          {"segment_id":"SEG032B","quote":"排班员请我在下班前选择直接放行或等复核。"},
          {"segment_id":"SEG032B","quote":"两位同事当面催我先放行。"},
          {"segment_id":"SEG032B","quote":"答复前我很平静。"},
          {"segment_id":"SEG032B","quote":"我认为两份记录不一致，放行依据不足。"}
        ]
      },
      "decision": {
        "action": "等待复核",
        "reported_motivations": ["让新人亲自查清差异"],
        "chosen_option_id": "verify",
        "action_evidence_type": "explicit",
        "motivation_evidence_type": "self_reported",
        "evidence": [{"segment_id":"SEG032B","quote":"我选择等复核，因为我想让新人亲自查清差异。"}]
      },
      "post_decision": {
        "outcome": "复核找到了抄录错误。",
        "outcome_time_id": "T032B",
        "reflection": null,
        "evidence": [{"segment_id":"SEG032B","quote":"当天复核找到了抄录错误。"}],
        "relationship_impact": null,
        "career_outcome": null
      },
      "profile_id": "P001_BEFORE_E032B",
      "evidence_by_field": {
        "pre_decision.context.counterparty_role": {"segment_id":"SEG032B","quote":"排班员请我在下班前选择直接放行或等复核。"},
        "pre_decision.context.social_pressure": {"segment_id":"SEG032B","quote":"两位同事当面催我先放行。"},
        "pre_decision.internal_state.emotion": {"segment_id":"SEG032B","quote":"答复前我很平静。"},
        "pre_decision.perception": {"segment_id":"SEG032B","quote":"我认为两份记录不一致，放行依据不足。"},
        "decision.action": {"segment_id":"SEG032B","quote":"我选择等复核"},
        "decision.reported_motivations": {"segment_id":"SEG032B","quote":"因为我想让新人亲自查清差异。"},
        "post_decision.outcome": {"segment_id":"SEG032B","quote":"当天复核找到了抄录错误。"}
      }
    }
  ],
  "labels": [
    {
      "person_id": "P001",
      "label_id": "L028A",
      "event_id": "E028",
      "task": "action",
      "value": "拒绝修改测试报告",
      "source": "explicit_self_report",
      "evidence": [{"segment_id":"SEG028","quote":"我拒绝了"}]
    },
    {
      "person_id": "P001",
      "label_id": "L028M",
      "event_id": "E028",
      "task": "motivation",
      "value": ["担心产品安全"],
      "source": "explicit_self_report",
      "evidence": [{"segment_id":"SEG028","quote":"因为我担心产品安全"}]
    },
    {
      "person_id": "P001",
      "label_id": "L028P",
      "event_id": "E028",
      "task": "preference",
      "value": "retain",
      "source": "observed_choice",
      "evidence": [{"segment_id":"SEG028","quote":"主管说我可以照改，也可以保留原报告。"},{"segment_id":"SEG028","quote":"我拒绝了"}]
    },
    {
      "person_id": "P001",
      "label_id": "L032BA",
      "event_id": "E032B",
      "task": "action",
      "value": "等待复核",
      "source": "explicit_self_report",
      "evidence": [{"segment_id":"SEG032B","quote":"我选择等复核"}]
    },
    {
      "person_id": "P001",
      "label_id": "L032BM",
      "event_id": "E032B",
      "task": "motivation",
      "value": ["让新人亲自查清差异"],
      "source": "explicit_self_report",
      "evidence": [{"segment_id":"SEG032B","quote":"因为我想让新人亲自查清差异。"}]
    },
    {
      "person_id": "P001",
      "label_id": "L032BP",
      "event_id": "E032B",
      "task": "preference",
      "value": "verify",
      "source": "observed_choice",
      "evidence": [{"segment_id":"SEG032B","quote":"排班员请我在下班前选择直接放行或等复核。"},{"segment_id":"SEG032B","quote":"我选择等复核"}]
    }
  ],
  "training_samples": [
    {
      "sample_id": "P001_E028_action",
      "person_id": "P001",
      "target_event_id": "E028",
      "task": "action",
      "input": {
        "temporal_context": {"age":28,"life_stage":"初入职场"},
        "profile": {
          "demographics": {"age":28,"occupation":"质检员"},
          "life_goals": {"career":"学会独立完成检测"},
          "behavioral_patterns": {"conditional_rules":[{"condition":"读数不确定","response":"先复查原始记录"}]}
        },
        "history": [{"summary":"25岁时开始在工厂从事质检工作。"}],
        "scenario": {
          "description": "主管要求改动测试报告。",
          "context": {"counterparty_role":"supervisor","power_asymmetry":"上下级关系","social_pressure":null},
          "constraints": {"delivery_deadline":"临近交付"},
          "internal_state": {"emotion":"紧张"},
          "alternatives": [{"option_id":"revise","text":"照改报告"},{"option_id":"retain","text":"保留原报告"}],
          "perception": "改动会掩盖检测结果。"
        },
        "question": "传主实际会怎么做？",
        "options": []
      },
      "output": {"value":"拒绝修改测试报告"},
      "metadata": {
        "profile_id": "P001_BEFORE_E028",
        "label_id": "L028A",
        "history_event_ids": ["E025"],
        "group_id": "P001_E028",
        "parent_sample_id": null,
        "is_synthetic": false
      }
    },
    {
      "sample_id": "P001_E028_motivation",
      "person_id": "P001",
      "target_event_id": "E028",
      "task": "motivation",
      "input": {
        "temporal_context": {"age":28,"life_stage":"初入职场"},
        "profile": {
          "demographics": {"age":28,"occupation":"质检员"},
          "life_goals": {"career":"学会独立完成检测"},
          "behavioral_patterns": {"conditional_rules":[{"condition":"读数不确定","response":"先复查原始记录"}]}
        },
        "history": [{"summary":"25岁时开始在工厂从事质检工作。"}],
        "scenario": {
          "description": "主管要求改动测试报告。",
          "context": {"counterparty_role":"supervisor","power_asymmetry":"上下级关系","social_pressure":null},
          "constraints": {"delivery_deadline":"临近交付"},
          "internal_state": {"emotion":"紧张"},
          "alternatives": [{"option_id":"revise","text":"照改报告"},{"option_id":"retain","text":"保留原报告"}]
        },
        "question": "传主明确说自己为什么这样选择？",
        "options": []
      },
      "output": {"value":["担心产品安全"]},
      "metadata": {
        "profile_id": "P001_BEFORE_E028",
        "label_id": "L028M",
        "history_event_ids": ["E025"],
        "group_id": "P001_E028",
        "parent_sample_id": null,
        "is_synthetic": false
      }
    },
    {
      "sample_id": "P001_E028_preference",
      "person_id": "P001",
      "target_event_id": "E028",
      "task": "preference",
      "input": {
        "temporal_context": {"age":28,"life_stage":"初入职场"},
        "profile": {
          "demographics": {"age":28,"occupation":"质检员"},
          "life_goals": {"career":"学会独立完成检测"},
          "behavioral_patterns": {"conditional_rules":[{"condition":"读数不确定","response":"先复查原始记录"}]}
        },
        "history": [{"summary":"25岁时开始在工厂从事质检工作。"}],
        "scenario": {
          "description": "主管要求改动测试报告。",
          "context": {"counterparty_role":"supervisor","power_asymmetry":"上下级关系","social_pressure":null},
          "constraints": {"delivery_deadline":"临近交付"},
          "internal_state": {"emotion":"紧张"},
          "alternatives": [{"option_id":"revise","text":"照改报告"},{"option_id":"retain","text":"保留原报告"}],
          "perception": "改动会掩盖检测结果。"
        },
        "question": "传主最终选择了哪个选项？",
        "options": [{"option_id":"revise","text":"照改报告"},{"option_id":"retain","text":"保留原报告"}]
      },
      "output": {"value":"retain"},
      "metadata": {
        "profile_id": "P001_BEFORE_E028",
        "label_id": "L028P",
        "history_event_ids": ["E025"],
        "group_id": "P001_E028",
        "parent_sample_id": null,
        "is_synthetic": false
      }
    },
    {
      "sample_id": "P001_E032B_action",
      "person_id": "P001",
      "target_event_id": "E032B",
      "task": "action",
      "input": {
        "temporal_context": {"age":32,"life_stage":"团队管理"},
        "profile": {
          "demographics": {"age":32,"occupation":"质检团队负责人"},
          "life_goals": {"career":"教会新人独立复核"},
          "behavioral_patterns": {"conditional_rules":[{"condition":"读数不确定","response":"先让新人独立复核，再由本人核对原始记录"}]}
        },
        "history": [
          {"summary":"开始在工厂做质检。"},
          {"summary":"拒绝了主管修改测试报告的要求。"},
          {"summary":"开始负责管理质检团队。"},
          {"summary":"接手团队三个月后，传主改变了处理不确定读数的复核顺序。"}
        ],
        "scenario": {
          "description": "排班员要求传主在下班前选择是否直接放行。",
          "context": {"counterparty_role":"scheduler","social_pressure":"两位同事当面催促先放行","power_asymmetry":null},
          "constraints": {"delivery_deadline":"下班前"},
          "internal_state": {"emotion":"平静"},
          "alternatives": [{"option_id":"release","text":"直接放行"},{"option_id":"verify","text":"等复核"}],
          "perception": "两份记录不一致，放行依据不足。"
        },
        "question": "传主实际会怎么做？",
        "options": []
      },
      "output": {"value":"等待复核"},
      "metadata": {
        "profile_id": "P001_BEFORE_E032B",
        "label_id": "L032BA",
        "history_event_ids": ["E025","E028","E032","E032A"],
        "group_id": "P001_E032B",
        "parent_sample_id": null,
        "is_synthetic": false
      }
    },
    {
      "sample_id": "P001_E032B_motivation",
      "person_id": "P001",
      "target_event_id": "E032B",
      "task": "motivation",
      "input": {
        "temporal_context": {"age":32,"life_stage":"团队管理"},
        "profile": {"demographics":{"age":32,"occupation":"质检团队负责人"}},
        "history": [{"summary":"开始在工厂做质检。"},{"summary":"拒绝了主管修改测试报告的要求。"},{"summary":"开始负责管理质检团队。"}],
        "scenario": {
          "description": "排班员要求传主在下班前选择是否直接放行。",
          "context": {"counterparty_role":"scheduler","social_pressure":"两位同事当面催促先放行","power_asymmetry":null},
          "constraints": {"delivery_deadline":"下班前"},
          "internal_state": {"emotion":"平静"},
          "alternatives": [{"option_id":"release","text":"直接放行"},{"option_id":"verify","text":"等复核"}]
        },
        "question": "传主明确说自己为什么这样选择？",
        "options": []
      },
      "output": {"value":["让新人亲自查清差异"]},
      "metadata": {
        "profile_id": "P001_BEFORE_E032B",
        "label_id": "L032BM",
        "history_event_ids": ["E025","E028","E032"],
        "group_id": "P001_E032B",
        "parent_sample_id": null,
        "is_synthetic": false
      }
    },
    {
      "sample_id": "P001_E032B_preference",
      "person_id": "P001",
      "target_event_id": "E032B",
      "task": "preference",
      "input": {
        "temporal_context": {"age":32,"life_stage":"团队管理"},
        "profile": {
          "demographics": {"age":32,"occupation":"质检团队负责人"},
          "life_goals": {"career":"教会新人独立复核"},
          "behavioral_patterns": {"conditional_rules":[{"condition":"读数不确定","response":"先让新人独立复核，再由本人核对原始记录"}]}
        },
        "history": [
          {"summary":"开始在工厂做质检。"},
          {"summary":"拒绝了主管修改测试报告的要求。"},
          {"summary":"开始负责管理质检团队。"},
          {"summary":"接手团队三个月后，传主改变了处理不确定读数的复核顺序。"}
        ],
        "scenario": {
          "description": "排班员要求传主在下班前选择是否直接放行。",
          "context": {"counterparty_role":"scheduler","social_pressure":"两位同事当面催促先放行","power_asymmetry":null},
          "constraints": {"delivery_deadline":"下班前"},
          "internal_state": {"emotion":"平静"},
          "alternatives": [{"option_id":"release","text":"直接放行"},{"option_id":"verify","text":"等复核"}],
          "perception": "两份记录不一致，放行依据不足。"
        },
        "question": "传主最终选择了哪个选项？",
        "options": [{"option_id":"release","text":"直接放行"},{"option_id":"verify","text":"等复核"}]
      },
      "output": {"value":"verify"},
      "metadata": {
        "profile_id": "P001_BEFORE_E032B",
        "label_id": "L032BP",
        "history_event_ids": ["E025","E028","E032","E032A"],
        "group_id": "P001_E032B",
        "parent_sample_id": null,
        "is_synthetic": false
      }
    }
  ],
  "quality_control": [
    {"sample_id":"P001_E028_action","status":"pass","issues":[],"reviewer_id":"R001"},
    {"sample_id":"P001_E028_motivation","status":"pass","issues":[],"reviewer_id":"R001"},
    {"sample_id":"P001_E028_preference","status":"pass","issues":[],"reviewer_id":"R001"},
    {"sample_id":"P001_E032B_action","status":"pass","issues":[],"reviewer_id":"R001"},
    {"sample_id":"P001_E032B_motivation","status":"pass","issues":[],"reviewer_id":"R001"},
    {"sample_id":"P001_E032B_preference","status":"pass","issues":[],"reviewer_id":"R001"}
  ],
  "split_assignments": [
    {
      "book_id": "B001",
      "person_id": "P001",
      "group_id": "P001_E028",
      "target_event_id": "E028",
      "protocol": "temporal_holdout",
      "split": null,
      "reason": "insufficient_events"
    },
    {
      "book_id": "B001",
      "person_id": "P001",
      "group_id": "P001_E032B",
      "target_event_id": "E032B",
      "protocol": "temporal_holdout",
      "split": null,
      "reason": "insufficient_events"
    }
  ],
  "augmentations": [],
  "unplaced_event_ids": [],
  "counts": {
    "life_stages": 2,
    "events": 5,
    "decision_events": 2,
    "profiles": 4,
    "labels": 6,
    "valid_original_samples": 6,
    "rejected_samples": 0,
    "pending_samples": 0
  },
  "files": {
    "source": "00_source.json",
    "segments": "01_segments.jsonl",
    "life_stages": "02_life_stages.jsonl",
    "temporal_mentions": "02_temporal_mentions.jsonl",
    "events": "03_events.jsonl",
    "temporal_profiles": "04a_temporal_profiles.jsonl",
    "labels": "04b_labels.jsonl",
    "quality_control": "06_qc.jsonl",
    "split_assignments": "08_split_assignments.jsonl",
    "training_samples": "08_training_samples.jsonl",
    "augmentations": "07_augmented.jsonl"
  }
}
```
