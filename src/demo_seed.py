"""Seed the baseline B001/P001 complete Stage 0-8 demo run for UI verification and tests."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def _empty_dimensions(
    age: int,
    occupation: str,
    career_goal: str,
    cond_rules: list[dict[str, str]],
) -> dict[str, Any]:
    return {
        "demographics": {"age": age, "sex": None, "education": None, "occupation": occupation},
        "personality": {
            "big_five": {
                "openness": None,
                "conscientiousness": None,
                "extraversion": None,
                "agreeableness": None,
                "neuroticism": None,
            },
            "impulsivity": None,
            "self_control": None,
        },
        "moral_values": {
            "integrity": None,
            "fairness": None,
            "loyalty": None,
            "responsibility": None,
            "rule_orientation": None,
        },
        "personal_values": {
            "freedom": None,
            "achievement": None,
            "security": None,
            "family": None,
            "wealth": None,
            "status": None,
        },
        "cognitive_style": {
            "analytical": None,
            "intuitive": None,
            "independent_judgment": None,
            "cognitive_flexibility": None,
        },
        "risk_preferences": {"financial": None, "career": None, "social": None, "physical": None},
        "social_preferences": {"trust": None, "cooperation": None, "competition": None},
        "decision_style": {
            "decision_speed": None,
            "information_need": None,
            "loss_aversion": None,
            "time_preference": None,
        },
        "conflict_style": {
            "avoidance": None,
            "compromise": None,
            "competition": None,
            "cooperation": None,
            "submission": None,
        },
        "emotional_patterns": {
            "stress_sensitivity": None,
            "emotion_regulation": None,
            "coping_with_setbacks": None,
        },
        "motivations": {"intrinsic": None, "extrinsic": None, "achievement": None},
        "life_goals": {"career": career_goal, "family": None, "financial": None},
        "socioeconomic_state": {
            "income": None,
            "assets": None,
            "debt": None,
            "financial_pressure": None,
        },
        "social_relationships": {"family": None, "intimate": None, "workplace": None},
        "behavioral_patterns": {"conditional_rules": cond_rules},
    }


def _write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def seed_demo_b001(runs_root: Path) -> Path:
    run_dir = runs_root / "demo_B001_P001"
    run_dir.mkdir(parents=True, exist_ok=True)

    source = {
        "schema_version": "1.1",
        "book_id": "B001",
        "title": "示例自传 B001（基线文档质检员案例）",
        "subject": {"person_id": "P001", "display_name": "示例传主 P001", "birth_year": 1990},
        "source": {"type": "autobiography", "language": "zh", "publication_date": "2024-05-01"},
        "permission": {"status": "approved", "reference": "AUTH001"},
    }
    _write_json(run_dir / "00_source.json", source)

    segments = [
        {
            "book_id": "B001",
            "person_id": "P001",
            "segment_id": "SEG025",
            "chapter": "第四章",
            "paragraph": 1,
            "char_start": 0,
            "char_end": 47,
            "text": "25岁时，我开始在工厂做质检。我希望学会独立完成检测。遇到不确定的读数，我习惯先复查原始记录。",
        },
        {
            "book_id": "B001",
            "person_id": "P001",
            "segment_id": "SEG028",
            "chapter": "第六章",
            "paragraph": 1,
            "char_start": 0,
            "char_end": 98,
            "text": "2018年，我28岁。主管要求改动测试报告。当时交付在即。主管说我可以照改，也可以保留原报告。答复前我有些紧张，我认为改动会掩盖检测结果。我拒绝了，因为我担心产品安全。当天答复后，主管暂停了交接。",
        },
        {
            "book_id": "B001",
            "person_id": "P001",
            "segment_id": "SEG032",
            "chapter": "第八章",
            "paragraph": 1,
            "char_start": 0,
            "char_end": 33,
            "text": "32岁时，我开始负责管理质检团队。我当时的目标是教会新人独立复核。",
        },
        {
            "book_id": "B001",
            "person_id": "P001",
            "segment_id": "SEG032A",
            "chapter": "第八章",
            "paragraph": 2,
            "char_start": 34,
            "char_end": 82,
            "text": "接手团队三个月后，遇到不确定的读数，我改为先让新人独立复核，再由我核对原始记录。",
        },
        {
            "book_id": "B001",
            "person_id": "P001",
            "segment_id": "SEG032B",
            "chapter": "第八章",
            "paragraph": 3,
            "char_start": 83,
            "char_end": 184,
            "text": "次日排班员请我在下班前选择直接放行或等复核。两位同事当面催我先放行。答复前我很平静。我认为两份记录不一致，放行依据不足。我选择等复核，因为我想让新人亲自查清差异。当天复核找到了抄录错误。",
        },
    ]
    _write_jsonl(run_dir / "01_segments.jsonl", segments)

    mentions = [
        {
            "person_id": "P001",
            "time_id": "T025",
            "event_time": {"start": "2015-01-01", "end": "2015-12-31", "precision": "year"},
            "age": {"min": 25, "max": 25, "basis": "explicit"},
            "reflection_time": None,
            "record_time": "2024-05-01",
            "time_source": "explicit_age",
            "relative_before": ["T028"],
            "evidence": [{"segment_id": "SEG025", "quote": "25岁时，我开始在工厂做质检。"}],
        },
        {
            "person_id": "P001",
            "time_id": "T028",
            "event_time": {"start": "2018-01-01", "end": "2018-12-31", "precision": "year"},
            "age": {"min": 28, "max": 28, "basis": "explicit"},
            "reflection_time": None,
            "record_time": "2024-05-01",
            "time_source": "explicit_year",
            "relative_before": ["T032"],
            "evidence": [{"segment_id": "SEG028", "quote": "2018年，我28岁。"}],
        },
        {
            "person_id": "P001",
            "time_id": "T032",
            "event_time": {"start": "2022-01-01", "end": "2022-12-31", "precision": "year"},
            "age": {"min": 32, "max": 32, "basis": "explicit"},
            "reflection_time": None,
            "record_time": "2024-05-01",
            "time_source": "explicit_age",
            "relative_before": ["T032A"],
            "evidence": [{"segment_id": "SEG032", "quote": "32岁时，我开始负责管理质检团队。"}],
        },
        {
            "person_id": "P001",
            "time_id": "T032A",
            "event_time": {"start": "2022-01-01", "end": "2022-12-31", "precision": "range"},
            "age": {"min": 32, "max": 32, "basis": "derived"},
            "reflection_time": None,
            "record_time": "2024-05-01",
            "time_source": "relative_order",
            "relative_before": ["T032B"],
            "evidence": [{"segment_id": "SEG032A", "quote": "接手团队三个月后"}],
        },
        {
            "person_id": "P001",
            "time_id": "T032B",
            "event_time": {"start": "2022-01-01", "end": "2022-12-31", "precision": "range"},
            "age": {"min": 32, "max": 32, "basis": "derived"},
            "reflection_time": None,
            "record_time": "2024-05-01",
            "time_source": "relative_order",
            "relative_before": [],
            "evidence": [{"segment_id": "SEG032B", "quote": "次日排班员请我在下班前选择直接放行或等复核。"}],
        },
    ]
    _write_jsonl(run_dir / "02_temporal_mentions.jsonl", mentions)

    stages = [
        {
            "person_id": "P001",
            "stage_id": "LS02",
            "name": "初入职场",
            "start_time_id": "T025",
            "end_time_id": "T032",
            "age_range": {"min": 25, "max": 31},
            "evidence": [
                {"segment_id": "SEG025", "quote": "25岁时，我开始在工厂做质检。"},
                {"segment_id": "SEG032", "quote": "32岁时，我开始负责管理质检团队。"},
            ],
        },
        {
            "person_id": "P001",
            "stage_id": "LS03",
            "name": "团队管理",
            "start_time_id": "T032",
            "end_time_id": None,
            "age_range": {"min": 32, "max": None},
            "evidence": [{"segment_id": "SEG032", "quote": "32岁时，我开始负责管理质检团队。"}],
        },
    ]
    _write_jsonl(run_dir / "02_life_stages.jsonl", stages)

    events = [
        {
            "person_id": "P001",
            "event_id": "E025",
            "time_id": "T025",
            "stage_id": "LS02",
            "event_type": "experience",
            "domain": "workplace",
            "behavior_categories": ["career_behavior"],
            "behavior_subcategories": {"career_behavior": ["就业"]},
            "pre_decision": {
                "situation": "25岁开始在工厂从事质检工作，遇到不确定读数习惯先复查原始记录。",
                "context": {},
                "constraints": {},
                "internal_state": {},
                "alternatives": [],
                "perception": None,
                "evidence": [{"segment_id": "SEG025", "quote": "25岁时，我开始在工厂做质检。"}],
            },
            "decision": None,
            "post_decision": None,
        },
        {
            "person_id": "P001",
            "event_id": "E028",
            "time_id": "T028",
            "stage_id": "LS02",
            "event_type": "decision",
            "domain": "workplace",
            "behavior_categories": ["ethical_behavior", "authority_behavior"],
            "behavior_subcategories": {"ethical_behavior": ["道德冲突"], "authority_behavior": ["反抗"]},
            "pre_decision": {
                "situation": "主管要求改动测试报告。",
                "context": {
                    "counterparty_role": "supervisor",
                    "power_asymmetry": "上下级关系",
                    "social_pressure": None,
                },
                "constraints": {
                    "delivery_deadline": "临近交付",
                    "career_risk": None,
                    "safety_risk": None,
                    "ethical_violation": None,
                },
                "internal_state": {"emotion": "紧张", "financial_pressure": None, "perceived_risk": None},
                "alternatives": [
                    {"option_id": "revise", "text": "照改报告"},
                    {"option_id": "retain", "text": "保留原报告"},
                ],
                "perception": "改动会掩盖检测结果。",
                "evidence": [
                    {"segment_id": "SEG028", "quote": "主管要求改动测试报告。"},
                    {"segment_id": "SEG028", "quote": "当时交付在即。"},
                    {"segment_id": "SEG028", "quote": "主管说我可以照改，也可以保留原报告。"},
                    {"segment_id": "SEG028", "quote": "答复前我有些紧张，我认为改动会掩盖检测结果。"},
                ],
            },
            "decision": {
                "action": "拒绝修改测试报告",
                "chosen_option_id": "retain",
                "reported_motivations": ["担心产品安全"],
                "action_evidence_type": "explicit",
                "motivation_evidence_type": "self_reported",
                "evidence": [{"segment_id": "SEG028", "quote": "我拒绝了，因为我担心产品安全。"}],
            },
            "post_decision": {
                "outcome": "主管暂停了交接。",
                "outcome_time_id": "T028",
                "reflection": None,
                "relationship_impact": None,
                "career_outcome": None,
                "evidence": [{"segment_id": "SEG028", "quote": "当天答复后，主管暂停了交接。"}],
            },
        },
        {
            "person_id": "P001",
            "event_id": "E032",
            "time_id": "T032",
            "stage_id": "LS03",
            "event_type": "experience",
            "domain": "workplace",
            "behavior_categories": ["career_behavior"],
            "behavior_subcategories": {"career_behavior": ["职业选择"]},
            "pre_decision": {
                "situation": "32岁开始负责管理质检团队，目标是教会新人独立复核。",
                "context": {},
                "constraints": {},
                "internal_state": {},
                "alternatives": [],
                "perception": None,
                "evidence": [{"segment_id": "SEG032", "quote": "32岁时，我开始负责管理质检团队。"}],
            },
            "decision": None,
            "post_decision": None,
        },
        {
            "person_id": "P001",
            "event_id": "E032A",
            "time_id": "T032A",
            "stage_id": "LS03",
            "event_type": "experience",
            "domain": "workplace",
            "behavior_categories": ["learning_behavior"],
            "behavior_subcategories": {"learning_behavior": ["学习"]},
            "pre_decision": {
                "situation": "接手团队三个月后，调整了处理不确定读数的复核顺序。",
                "context": {},
                "constraints": {},
                "internal_state": {},
                "alternatives": [],
                "perception": None,
                "evidence": [
                    {
                        "segment_id": "SEG032A",
                        "quote": "遇到不确定的读数，我改为先让新人独立复核，再由我核对原始记录。",
                    }
                ],
            },
            "decision": None,
            "post_decision": None,
        },
        {
            "person_id": "P001",
            "event_id": "E032B",
            "time_id": "T032B",
            "stage_id": "LS03",
            "event_type": "decision",
            "domain": "workplace",
            "behavior_categories": ["social_behavior"],
            "behavior_subcategories": {"social_behavior": ["冲突"]},
            "pre_decision": {
                "situation": "排班员要求传主在下班前选择是否直接放行。",
                "context": {
                    "counterparty_role": "scheduler",
                    "social_pressure": "两位同事当面催促先放行",
                    "power_asymmetry": None,
                },
                "constraints": {
                    "delivery_deadline": "下班前",
                    "career_risk": None,
                    "safety_risk": None,
                    "ethical_violation": None,
                },
                "internal_state": {"emotion": "平静", "financial_pressure": None, "perceived_risk": None},
                "alternatives": [
                    {"option_id": "release", "text": "直接放行"},
                    {"option_id": "verify", "text": "等复核"},
                ],
                "perception": "两份记录不一致，放行依据不足。",
                "evidence": [
                    {"segment_id": "SEG032B", "quote": "排班员请我在下班前选择直接放行或等复核。"},
                    {"segment_id": "SEG032B", "quote": "两位同事当面催我先放行。"},
                    {"segment_id": "SEG032B", "quote": "答复前我很平静。"},
                    {"segment_id": "SEG032B", "quote": "我认为两份记录不一致，放行依据不足。"},
                ],
            },
            "decision": {
                "action": "等待复核",
                "chosen_option_id": "verify",
                "reported_motivations": ["让新人亲自查清差异"],
                "action_evidence_type": "explicit",
                "motivation_evidence_type": "self_reported",
                "evidence": [{"segment_id": "SEG032B", "quote": "我选择等复核，因为我想让新人亲自查清差异。"}],
            },
            "post_decision": {
                "outcome": "复核找到了抄录错误。",
                "outcome_time_id": "T032B",
                "reflection": None,
                "relationship_impact": None,
                "career_outcome": None,
                "evidence": [{"segment_id": "SEG032B", "quote": "当天复核找到了抄录错误。"}],
            },
        },
    ]
    _write_jsonl(run_dir / "03_events.jsonl", events)

    rule_v1 = [{"condition": "读数不确定", "response": "先复查原始记录"}]
    rule_v2 = [{"condition": "读数不确定", "response": "先让新人独立复核，再由本人核对原始记录"}]

    profiles = [
        {
            "person_id": "P001",
            "profile_id": "P001_BEFORE_E028",
            "stage_id": "LS02",
            "age": {"min": 28, "max": 28, "basis": "explicit"},
            "cutoff": {"type": "before_event", "target_event_id": "E028", "time_id": "T028"},
            "history_event_ids": ["E025"],
            "previous_profile_id": None,
            "dimensions": _empty_dimensions(28, "质检员", "学会独立完成检测", rule_v1),
            "layers": {
                "identity_attributes": [],
                "long_term_dispositions": [
                    {
                        "key": "behavioral_patterns.conditional_rules",
                        "value": rule_v1,
                        "evidence_type": "explicit_statement",
                        "confidence": "high",
                        "evidence_event_ids": ["E025"],
                        "evidence": [{"segment_id": "SEG025", "quote": "遇到不确定的读数，我习惯先复查原始记录。"}],
                    }
                ],
                "life_stage_attributes": [
                    {
                        "key": "demographics.occupation",
                        "value": "质检员",
                        "evidence_type": "explicit_statement",
                        "confidence": "high",
                        "evidence_event_ids": ["E025"],
                        "evidence": [{"segment_id": "SEG025", "quote": "25岁时，我开始在工厂做质检。"}],
                    },
                    {
                        "key": "life_goals.career",
                        "value": "学会独立完成检测",
                        "evidence_type": "explicit_statement",
                        "confidence": "high",
                        "evidence_event_ids": ["E025"],
                        "evidence": [{"segment_id": "SEG025", "quote": "我希望学会独立完成检测。"}],
                    },
                ],
                "situational_states": [],
            },
            "changes": [],
        },
        {
            "person_id": "P001",
            "profile_id": "P001_BEFORE_E032B",
            "stage_id": "LS03",
            "age": {"min": 32, "max": 32, "basis": "derived"},
            "cutoff": {"type": "before_event", "target_event_id": "E032B", "time_id": "T032B"},
            "history_event_ids": ["E025", "E028", "E032", "E032A"],
            "previous_profile_id": "P001_BEFORE_E028",
            "dimensions": _empty_dimensions(32, "质检团队负责人", "教会新人独立复核", rule_v2),
            "layers": {
                "identity_attributes": [],
                "long_term_dispositions": [
                    {
                        "key": "behavioral_patterns.conditional_rules",
                        "value": rule_v2,
                        "evidence_type": "explicit_statement",
                        "confidence": "high",
                        "evidence_event_ids": ["E032A"],
                        "evidence": [
                            {
                                "segment_id": "SEG032A",
                                "quote": "遇到不确定的读数，我改为先让新人独立复核，再由我核对原始记录。",
                            }
                        ],
                    }
                ],
                "life_stage_attributes": [
                    {
                        "key": "demographics.occupation",
                        "value": "质检团队负责人",
                        "evidence_type": "explicit_statement",
                        "confidence": "high",
                        "evidence_event_ids": ["E032"],
                        "evidence": [{"segment_id": "SEG032", "quote": "32岁时，我开始负责管理质检团队。"}],
                    },
                    {
                        "key": "life_goals.career",
                        "value": "教会新人独立复核",
                        "evidence_type": "explicit_statement",
                        "confidence": "high",
                        "evidence_event_ids": ["E032"],
                        "evidence": [{"segment_id": "SEG032", "quote": "我当时的目标是教会新人独立复核。"}],
                    },
                ],
                "situational_states": [],
            },
            "changes": [
                {
                    "field": "demographics.occupation",
                    "from": "质检员",
                    "to": "质检团队负责人",
                    "evidence": [{"segment_id": "SEG032", "quote": "32岁时，我开始负责管理质检团队。"}],
                },
                {
                    "field": "life_goals.career",
                    "from": "学会独立完成检测",
                    "to": "教会新人独立复核",
                    "evidence": [{"segment_id": "SEG032", "quote": "我当时的目标是教会新人独立复核。"}],
                },
                {
                    "field": "behavioral_patterns.conditional_rules",
                    "from": rule_v1,
                    "to": rule_v2,
                    "evidence": [
                        {
                            "segment_id": "SEG032A",
                            "quote": "遇到不确定的读数，我改为先让新人独立复核，再由我核对原始记录。",
                        }
                    ],
                },
            ],
        },
    ]
    _write_jsonl(run_dir / "04a_temporal_profiles.jsonl", profiles)

    labels = [
        {
            "person_id": "P001",
            "label_id": "L028A",
            "event_id": "E028",
            "task": "action",
            "value": "拒绝修改测试报告",
            "source": "explicit_self_report",
            "evidence": [{"segment_id": "SEG028", "quote": "我拒绝了"}],
        },
        {
            "person_id": "P001",
            "label_id": "L028M",
            "event_id": "E028",
            "task": "motivation",
            "value": ["担心产品安全"],
            "source": "explicit_self_report",
            "evidence": [{"segment_id": "SEG028", "quote": "因为我担心产品安全"}],
        },
        {
            "person_id": "P001",
            "label_id": "L028P",
            "event_id": "E028",
            "task": "preference",
            "value": "retain",
            "source": "observed_choice",
            "evidence": [
                {"segment_id": "SEG028", "quote": "主管说我可以照改，也可以保留原报告。"},
                {"segment_id": "SEG028", "quote": "我拒绝了"},
            ],
        },
        {
            "person_id": "P001",
            "label_id": "L032BA",
            "event_id": "E032B",
            "task": "action",
            "value": "等待复核",
            "source": "explicit_self_report",
            "evidence": [{"segment_id": "SEG032B", "quote": "我选择等复核"}],
        },
        {
            "person_id": "P001",
            "label_id": "L032BM",
            "event_id": "E032B",
            "task": "motivation",
            "value": ["让新人亲自查清差异"],
            "source": "explicit_self_report",
            "evidence": [{"segment_id": "SEG032B", "quote": "因为我想让新人亲自查清差异。"}],
        },
        {
            "person_id": "P001",
            "label_id": "L032BP",
            "event_id": "E032B",
            "task": "preference",
            "value": "verify",
            "source": "observed_choice",
            "evidence": [
                {"segment_id": "SEG032B", "quote": "排班员请我在下班前选择直接放行或等复核。"},
                {"segment_id": "SEG032B", "quote": "我选择等复核"},
            ],
        },
    ]
    _write_jsonl(run_dir / "04b_labels.jsonl", labels)

    samples = [
        {
            "sample_id": "P001_E028_action",
            "person_id": "P001",
            "target_event_id": "E028",
            "task": "action",
            "input": {
                "temporal_context": {"age": 28, "life_stage": "初入职场"},
                "profile": {
                    "demographics": {"age": 28, "occupation": "质检员"},
                    "life_goals": {"career": "学会独立完成检测"},
                    "behavioral_patterns": {"conditional_rules": rule_v1},
                },
                "history": [{"summary": "25岁时开始在工厂从事质检工作。"}],
                "scenario": {
                    "description": "主管要求改动测试报告。",
                    "context": {"counterparty_role": "supervisor", "power_asymmetry": "上下级关系", "social_pressure": None},
                    "constraints": {"delivery_deadline": "临近交付"},
                    "internal_state": {"emotion": "紧张"},
                    "alternatives": [
                        {"option_id": "revise", "text": "照改报告"},
                        {"option_id": "retain", "text": "保留原报告"},
                    ],
                    "perception": "改动会掩盖检测结果。",
                },
                "question": "传主实际会怎么做？",
                "options": [],
            },
            "output": {"value": "拒绝修改测试报告"},
            "metadata": {
                "profile_id": "P001_BEFORE_E028",
                "label_id": "L028A",
                "history_event_ids": ["E025"],
                "group_id": "P001_E028",
                "parent_sample_id": None,
                "is_synthetic": False,
            },
        },
        {
            "sample_id": "P001_E028_motivation",
            "person_id": "P001",
            "target_event_id": "E028",
            "task": "motivation",
            "input": {
                "temporal_context": {"age": 28, "life_stage": "初入职场"},
                "profile": {
                    "demographics": {"age": 28, "occupation": "质检员"},
                    "life_goals": {"career": "学会独立完成检测"},
                    "behavioral_patterns": {"conditional_rules": rule_v1},
                },
                "history": [{"summary": "25岁时开始在工厂从事质检工作。"}],
                "scenario": {
                    "description": "主管要求改动测试报告。",
                    "context": {"counterparty_role": "supervisor", "power_asymmetry": "上下级关系", "social_pressure": None},
                    "constraints": {"delivery_deadline": "临近交付"},
                    "internal_state": {"emotion": "紧张"},
                    "alternatives": [
                        {"option_id": "revise", "text": "照改报告"},
                        {"option_id": "retain", "text": "保留原报告"},
                    ],
                },
                "question": "传主明确说自己为什么这样选择？",
                "options": [],
            },
            "output": {"value": ["担心产品安全"]},
            "metadata": {
                "profile_id": "P001_BEFORE_E028",
                "label_id": "L028M",
                "history_event_ids": ["E025"],
                "group_id": "P001_E028",
                "parent_sample_id": None,
                "is_synthetic": False,
            },
        },
        {
            "sample_id": "P001_E028_preference",
            "person_id": "P001",
            "target_event_id": "E028",
            "task": "preference",
            "input": {
                "temporal_context": {"age": 28, "life_stage": "初入职场"},
                "profile": {
                    "demographics": {"age": 28, "occupation": "质检员"},
                    "life_goals": {"career": "学会独立完成检测"},
                    "behavioral_patterns": {"conditional_rules": rule_v1},
                },
                "history": [{"summary": "25岁时开始在工厂从事质检工作。"}],
                "scenario": {
                    "description": "主管要求改动测试报告。",
                    "context": {"counterparty_role": "supervisor", "power_asymmetry": "上下级关系", "social_pressure": None},
                    "constraints": {"delivery_deadline": "临近交付"},
                    "internal_state": {"emotion": "紧张"},
                    "alternatives": [
                        {"option_id": "revise", "text": "照改报告"},
                        {"option_id": "retain", "text": "保留原报告"},
                    ],
                    "perception": "改动会掩盖检测结果。",
                },
                "question": "传主最终选择了哪个选项？",
                "options": [
                    {"option_id": "revise", "text": "照改报告"},
                    {"option_id": "retain", "text": "保留原报告"},
                ],
            },
            "output": {"value": "retain"},
            "metadata": {
                "profile_id": "P001_BEFORE_E028",
                "label_id": "L028P",
                "history_event_ids": ["E025"],
                "group_id": "P001_E028",
                "parent_sample_id": None,
                "is_synthetic": False,
            },
        },
        {
            "sample_id": "P001_E032B_action",
            "person_id": "P001",
            "target_event_id": "E032B",
            "task": "action",
            "input": {
                "temporal_context": {"age": 32, "life_stage": "团队管理"},
                "profile": {
                    "demographics": {"age": 32, "occupation": "质检团队负责人"},
                    "life_goals": {"career": "教会新人独立复核"},
                    "behavioral_patterns": {"conditional_rules": rule_v2},
                },
                "history": [
                    {"summary": "开始在工厂做质检。"},
                    {"summary": "拒绝了主管修改测试报告的要求。"},
                    {"summary": "开始负责管理质检团队。"},
                    {"summary": "接手团队三个月后，传主改变了处理不确定读数的复核顺序。"},
                ],
                "scenario": {
                    "description": "排班员要求传主在下班前选择是否直接放行。",
                    "context": {"counterparty_role": "scheduler", "social_pressure": "两位同事当面催促先放行", "power_asymmetry": None},
                    "constraints": {"delivery_deadline": "下班前"},
                    "internal_state": {"emotion": "平静"},
                    "alternatives": [
                        {"option_id": "release", "text": "直接放行"},
                        {"option_id": "verify", "text": "等复核"},
                    ],
                    "perception": "两份记录不一致，放行依据不足。",
                },
                "question": "传主实际会怎么做？",
                "options": [],
            },
            "output": {"value": "等待复核"},
            "metadata": {
                "profile_id": "P001_BEFORE_E032B",
                "label_id": "L032BA",
                "history_event_ids": ["E025", "E028", "E032", "E032A"],
                "group_id": "P001_E032B",
                "parent_sample_id": None,
                "is_synthetic": False,
            },
        },
        {
            "sample_id": "P001_E032B_motivation",
            "person_id": "P001",
            "target_event_id": "E032B",
            "task": "motivation",
            "input": {
                "temporal_context": {"age": 32, "life_stage": "团队管理"},
                "profile": {"demographics": {"age": 32, "occupation": "质检团队负责人"}},
                "history": [
                    {"summary": "开始在工厂做质检。"},
                    {"summary": "拒绝了主管修改测试报告的要求。"},
                    {"summary": "开始负责管理质检团队。"},
                ],
                "scenario": {
                    "description": "排班员要求传主在下班前选择是否直接放行。",
                    "context": {"counterparty_role": "scheduler", "social_pressure": "两位同事当面催促先放行", "power_asymmetry": None},
                    "constraints": {"delivery_deadline": "下班前"},
                    "internal_state": {"emotion": "平静"},
                    "alternatives": [
                        {"option_id": "release", "text": "直接放行"},
                        {"option_id": "verify", "text": "等复核"},
                    ],
                },
                "question": "传主明确说自己为什么这样选择？",
                "options": [],
            },
            "output": {"value": ["让新人亲自查清差异"]},
            "metadata": {
                "profile_id": "P001_BEFORE_E032B",
                "label_id": "L032BM",
                "history_event_ids": ["E025", "E028", "E032"],
                "group_id": "P001_E032B",
                "parent_sample_id": None,
                "is_synthetic": False,
            },
        },
        {
            "sample_id": "P001_E032B_preference",
            "person_id": "P001",
            "target_event_id": "E032B",
            "task": "preference",
            "input": {
                "temporal_context": {"age": 32, "life_stage": "团队管理"},
                "profile": {
                    "demographics": {"age": 32, "occupation": "质检团队负责人"},
                    "life_goals": {"career": "教会新人独立复核"},
                    "behavioral_patterns": {"conditional_rules": rule_v2},
                },
                "history": [
                    {"summary": "开始在工厂做质检。"},
                    {"summary": "拒绝了主管修改测试报告的要求。"},
                    {"summary": "开始负责管理质检团队。"},
                    {"summary": "接手团队三个月后，传主改变了处理不确定读数的复核顺序。"},
                ],
                "scenario": {
                    "description": "排班员要求传主在下班前选择是否直接放行。",
                    "context": {"counterparty_role": "scheduler", "social_pressure": "两位同事当面催促先放行", "power_asymmetry": None},
                    "constraints": {"delivery_deadline": "下班前"},
                    "internal_state": {"emotion": "平静"},
                    "alternatives": [
                        {"option_id": "release", "text": "直接放行"},
                        {"option_id": "verify", "text": "等复核"},
                    ],
                    "perception": "两份记录不一致，放行依据不足。",
                },
                "question": "传主最终选择了哪个选项？",
                "options": [
                    {"option_id": "release", "text": "直接放行"},
                    {"option_id": "verify", "text": "等复核"},
                ],
            },
            "output": {"value": "verify"},
            "metadata": {
                "profile_id": "P001_BEFORE_E032B",
                "label_id": "L032BP",
                "history_event_ids": ["E025", "E028", "E032", "E032A"],
                "group_id": "P001_E032B",
                "parent_sample_id": None,
                "is_synthetic": False,
            },
        },
    ]
    _write_jsonl(run_dir / "05_samples.jsonl", samples)

    qc = [
        {"sample_id": s["sample_id"], "status": "pass", "issues": [], "reviewer_id": "R001"}
        for s in samples
    ]
    _write_jsonl(run_dir / "06_qc.jsonl", qc)
    _write_jsonl(run_dir / "07_augmented.jsonl", [])
    _write_jsonl(run_dir / "08_training_samples.jsonl", samples)

    splits = [
        {
            "book_id": "B001",
            "person_id": "P001",
            "group_id": "P001_E028",
            "target_event_id": "E028",
            "protocol": "temporal_holdout",
            "split": None,
            "reason": "insufficient_events",
        },
        {
            "book_id": "B001",
            "person_id": "P001",
            "group_id": "P001_E032B",
            "target_event_id": "E032B",
            "protocol": "temporal_holdout",
            "split": None,
            "reason": "insufficient_events",
        },
    ]
    _write_jsonl(run_dir / "08_split_assignments.jsonl", splits)

    summary = {
        "schema_version": "1.1",
        "source": source,
        "counts": {
            "segments": len(segments),
            "temporal_mentions": len(mentions),
            "life_stages": len(stages),
            "events": len(events),
            "decision_events": sum(1 for e in events if e["event_type"] == "decision"),
            "profiles": len(profiles),
            "labels": len(labels),
            "valid_original_samples": len(samples),
            "rejected_samples": 0,
            "pending_samples": 0,
        },
    }
    _write_json(run_dir / "08_person_summary.json", summary)
    return run_dir
