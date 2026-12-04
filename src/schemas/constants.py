"""Constants aligned with docs/01_baseline_pipeline_v1.md and docs/02_proposed_changes_and_additions.md."""

from __future__ import annotations

SCHEMA_VERSION = "1.1"

SOURCE_TYPES = ("autobiography", "interview", "survey")
PERMISSION_STATUSES = ("approved", "restricted", "unknown")
SPEAKER_ROLES = ("subject", "interviewer", "other")

TIME_PRECISIONS = ("day", "month", "year", "range", "unknown")
TIME_SOURCES = (
    "explicit_year",
    "explicit_date",
    "explicit_age",
    "life_stage",
    "relative_order",
    "unknown",
)
AGE_BASES = ("explicit", "derived")

EVENT_TYPES = ("experience", "decision")
ACTION_EVIDENCE_TYPES = ("explicit", "external_record", None)
MOTIVATION_EVIDENCE_TYPES = ("self_reported", None)

PROFILE_CUTOFF_TYPES = ("before_event", "stage_snapshot")
PROFILE_EVIDENCE_TYPES = (
    "explicit_statement",
    "behavior_inferred",
    "standardized_measurement",
    "self_confirmed",
)
CONFIDENCE_LEVELS = ("high", "medium", "low")

TASKS = ("action", "motivation", "preference")
LABEL_SOURCES = ("explicit_self_report", "external_record", "observed_choice")

QC_STATUSES = ("pass", "needs_review", "reject")
QC_ERROR_CODES = (
    "wrong_subject",
    "unsupported_fact",
    "unsupported_label",
    "ambiguous_time",
    "future_leakage",
    "label_leakage",
    "duplicate_event",
    "invalid_options",
)

PROTOCOLS = (
    "temporal_holdout",
    "unseen_person",
    "cross_domain",
    "few_shot_personalization",
)
SPLITS = ("train", "validation", "test", None)

BEHAVIOR_TAXONOMY: dict[str, list[str]] = {
    "ethical_behavior": ["诚信", "规则遵守", "道德冲突", "责任承担"],
    "social_behavior": ["合作", "信任", "竞争", "冲突", "社交回避"],
    "economic_behavior": ["消费", "储蓄", "投资", "利益分配"],
    "risk_taking_behavior": ["冒险", "风险规避", "不确定性决策"],
    "career_behavior": ["就业", "辞职", "创业", "职业选择"],
    "relationship_behavior": ["家庭", "婚姻", "友情", "亲密关系"],
    "emotional_behavior": ["愤怒", "压力应对", "情绪调节"],
    "prosocial_behavior": ["帮助他人", "利他", "公益"],
    "learning_behavior": ["学习", "探索", "接受新观点"],
    "authority_behavior": ["服从", "反抗", "妥协", "权威挑战"],
    "self_regulation_behavior": ["自律", "拖延", "坚持", "放弃"],
    "identity_related_behavior": ["自我认同", "信念", "价值观选择"],
}

STAGE_FILES: dict[str, str] = {
    "stage_0": "00_source.json",
    "stage_1": "01_segments.jsonl",
    "stage_2_mentions": "02_temporal_mentions.jsonl",
    "stage_2_stages": "02_life_stages.jsonl",
    "stage_3": "03_events.jsonl",
    "stage_4a": "04a_temporal_profiles.jsonl",
    "stage_4b": "04b_labels.jsonl",
    "stage_5": "05_samples.jsonl",
    "stage_6": "06_qc.jsonl",
    "stage_7": "07_augmented.jsonl",
    "stage_8_samples": "08_training_samples.jsonl",
    "stage_8_splits": "08_split_assignments.jsonl",
    "stage_8_summary": "08_person_summary.json",
}

# Tier 1 core 18 fields (Modification 1: aligned with arXiv:2602.17222v1 ~20-trait sweet spot)
TIER1_CORE_FIELDS: list[tuple[str, str]] = [
    ("demographics.age", "年龄"),
    ("demographics.sex", "性别"),
    ("demographics.occupation", "职业"),
    ("personality.big_five.openness", "开放性"),
    ("personality.big_five.conscientiousness", "尽责性"),
    ("personality.big_five.extraversion", "外向性"),
    ("personality.big_five.agreeableness", "宜人性"),
    ("personality.big_five.neuroticism", "神经质"),
    ("personality.impulsivity", "冲动性"),
    ("personality.self_control", "自我控制"),
    ("emotional_patterns.coping_with_setbacks", "挫折应对/韧性"),
    ("emotional_patterns.emotion_regulation", "情绪调节"),
    ("risk_preferences.career", "职业风险偏好"),
    ("risk_preferences.financial", "财务风险偏好"),
    ("social_relationships.workplace", "职场社会支持/关系"),
    ("moral_values.integrity", "诚信价值观"),
    ("life_goals.career", "阶段职业目标"),
    ("behavioral_patterns.conditional_rules", "条件性行为规律"),
]

PROFILE_DIMENSION_KEYS: tuple[str, ...] = (
    "demographics",
    "personality",
    "moral_values",
    "personal_values",
    "cognitive_style",
    "risk_preferences",
    "social_preferences",
    "decision_style",
    "conflict_style",
    "emotional_patterns",
    "motivations",
    "life_goals",
    "socioeconomic_state",
    "social_relationships",
    "behavioral_patterns",
)
