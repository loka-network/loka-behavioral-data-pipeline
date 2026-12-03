# Behavioral Data Pipeline

多源个体行为预测数据集（自传、访谈、问卷）的 Pipeline 设计、变更评审与工程实现仓库。

## 给模型技术同事的阅读顺序

本仓库用于对齐最终版数据构建方案（定稿后再正式开发代码并批量清洗数据），建议按以下顺序审阅：

1. **[docs/01_baseline_pipeline_v1.md](docs/01_baseline_pipeline_v1.md)**  
   你之前发来的原版方案（`personal_behavioral_prediction_pipeline.md`），作为本仓库的 **Baseline（基线版本）** 原样保留，未作任何删改。
2. **[docs/02_proposed_changes_and_additions.md](docs/02_proposed_changes_and_additions.md)** ⭐ **重点审阅**  
   基于原版方案 + 论文 `arXiv:2602.17222v1` + 我们现有语料现状，明确列出：
   * 哪些部分**直接沿用**；
   * 哪些部分建议**新增（Additions）**；
   * 哪些部分建议**修改/微调（Modifications）**；
   * 末尾附 **6 项待拍板决策表**，确认后即可汇总出最终定稿版本。
3. **[docs/03_paper_2602_17222_reference.md](docs/03_paper_2602_17222_reference.md)**  
   论文 *Decoding the Human Factor: High Fidelity Behavioral Prediction for Strategic Foresight*（`arXiv:2602.17222v1`）的全文要点、附录 A.2 完整 15 项特质表与 Table 4 维度缩放实验数据，作为变更提案的参考依据。

## 目录结构

```text
behavioral-data-pipeline/
├── README.md                                  # 本说明与评审指南
└── docs/
    ├── 01_baseline_pipeline_v1.md             # 原版基线方案（原样保留）
    ├── 02_proposed_changes_and_additions.md   # 建议新增 & 修改清单（待共同确认）
    └── 03_paper_2602_17222_reference.md       # 论文 arXiv:2602.17222v1 全文拆解参考
```

## 下一步协同流程

1. 双方审阅 `docs/02_proposed_changes_and_additions.md`，对第 4 节的 **6 项待确认决策** 达成一致；
2. 基于确认结论合并输出最终定稿 `docs/04_final_pipeline_spec.md`；
3. 按定稿搭建 Python 工程框架与 Pydantic Schema 强校验层；
4. 先用 **1 本真实自传 + 1 份访谈** 跑通 `00`~`08` 端到端试点并验收产率与字段填充率，确认后再批量生产。
