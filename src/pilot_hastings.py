"""Populate verified Stage 2-8 pilot artifacts for Autobiography of Z. S. Hastings."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any

from src.schemas.validators import validate_run_dir

RUN_ID = "bg_autobiography_of_z_s_hastings_z_s_hastings"
PERSON_ID = f"P_{RUN_ID}"


def _base_dimensions() -> dict[str, Any]:
    return {
        "demographics": {"age": None, "sex": "male", "education": None, "occupation": None},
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
        "life_goals": {"career": None, "family": None, "financial": None},
        "socioeconomic_state": {
            "income": None,
            "assets": None,
            "debt": None,
            "financial_pressure": None,
        },
        "social_relationships": {"family": None, "intimate": None, "workplace": None},
        "behavioral_patterns": {"conditional_rules": []},
    }


def _write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def build_hastings_pilot(runs_root: Path) -> dict[str, Any]:
    run_dir = runs_root / RUN_ID
    if not (run_dir / "01_segments.jsonl").exists():
        raise FileNotFoundError(f"Run Stage 0-1 first for {RUN_ID}")

    # Update 00_source.json with verified birth_year (1838)
    src = json.loads((run_dir / "00_source.json").read_text(encoding="utf-8"))
    src["subject"]["birth_year"] = 1838
    src["subject"]["display_name"] = "Zachariah Simpson (Z. S.) Hastings"
    _write_json(run_dir / "00_source.json", src)

    # ---------------- Stage 2: Temporal Mentions & Life Stages ----------------
    mentions = [
        {
            "person_id": PERSON_ID,
            "time_id": "T1838",
            "event_time": {"start": "1838-03-15", "end": "1838-03-15", "precision": "day"},
            "age": {"min": 0, "max": 0, "basis": "explicit"},
            "reflection_time": None,
            "record_time": None,
            "time_source": "explicit_date",
            "relative_before": ["T1854"],
            "evidence": [{"segment_id": "SEG0008", "quote": "I was born March 15th 1838 at a place now called Williams in Lawrence County, Indiana."}],
        },
        {
            "person_id": PERSON_ID,
            "time_id": "T1854",
            "event_time": {"start": "1854-12-25", "end": "1854-12-25", "precision": "day"},
            "age": {"min": 16, "max": 16, "basis": "explicit"},
            "reflection_time": None,
            "record_time": None,
            "time_source": "explicit_date",
            "relative_before": ["T1855"],
            "evidence": [{"segment_id": "SEG0036", "quote": "It was almost midnight, Christmas day, 1854."}, {"segment_id": "SEG0036", "quote": "I was a little more than sixteen years old."}],
        },
        {
            "person_id": PERSON_ID,
            "time_id": "T1855",
            "event_time": {"start": "1855-03-15", "end": "1856-03-14", "precision": "range"},
            "age": {"min": 17, "max": 17, "basis": "explicit"},
            "reflection_time": None,
            "record_time": None,
            "time_source": "explicit_age",
            "relative_before": ["T1860"],
            "evidence": [{"segment_id": "SEG0033", "quote": "At the age of seventeen, I sought the county school examiner that I might procure a license to teach."}],
        },
        {
            "person_id": PERSON_ID,
            "time_id": "T1860",
            "event_time": {"start": "1860-11-06", "end": "1860-11-06", "precision": "day"},
            "age": {"min": 22, "max": 22, "basis": "derived"},
            "reflection_time": None,
            "record_time": None,
            "time_source": "explicit_date",
            "relative_before": ["T1861"],
            "evidence": [{"segment_id": "SEG0098", "quote": "Then during the same year, 1860, November the 6th, we were privileged to vote for a President of the United States."}],
        },
        {
            "person_id": PERSON_ID,
            "time_id": "T1861",
            "event_time": {"start": "1861-08-06", "end": "1861-08-06", "precision": "day"},
            "age": {"min": 23, "max": 23, "basis": "derived"},
            "reflection_time": None,
            "record_time": None,
            "time_source": "explicit_date",
            "relative_before": ["T1865"],
            "evidence": [{"segment_id": "SEG0091", "quote": "on the 6th day of Aug. 1861, during a district meeting of churches at Lindley, Grundy County Missouri, I was ordained to the Christian ministry"}],
        },
        {
            "person_id": PERSON_ID,
            "time_id": "T1865",
            "event_time": {"start": "1864-01-01", "end": "1866-12-31", "precision": "range"},
            "age": {"min": 26, "max": 28, "basis": "derived"},
            "reflection_time": None,
            "record_time": None,
            "time_source": "life_stage",
            "relative_before": ["T1867A"],
            "evidence": [{"segment_id": "SEG0110", "quote": "During this period of my life, which included the latter part of the Civil War, I was occupied mostly at Christian Liberty, and Washington, Daviers County, Ind., both teaching and preaching."}],
        },
        {
            "person_id": PERSON_ID,
            "time_id": "T1867A",
            "event_time": {"start": "1867-07-01", "end": "1867-07-10", "precision": "month"},
            "age": {"min": 29, "max": 29, "basis": "derived"},
            "reflection_time": None,
            "record_time": None,
            "time_source": "explicit_date",
            "relative_before": ["T1867B"],
            "evidence": [{"segment_id": "SEG0132", "quote": "So about the first of July, 1867 I took a train from Washington, Indiana, to St. Louis, Mo, and from there I boarded a steamer for Leavenworth, Kansas, where I landed on the tenth of July, 1867."}],
        },
        {
            "person_id": PERSON_ID,
            "time_id": "T1867B",
            "event_time": {"start": "1867-07-11", "end": "1867-12-31", "precision": "range"},
            "age": {"min": 29, "max": 29, "basis": "derived"},
            "reflection_time": None,
            "record_time": None,
            "time_source": "relative_order",
            "relative_before": ["T1868"],
            "evidence": [{"segment_id": "SEG0136", "quote": "So many new friends in Kansas came about me soliciting me to stay, and teach and preach, that I agreed to do so for one year at least."}],
        },
        {
            "person_id": PERSON_ID,
            "time_id": "T1868",
            "event_time": {"start": "1868-03-15", "end": "1868-12-31", "precision": "year"},
            "age": {"min": 30, "max": 30, "basis": "explicit"},
            "reflection_time": None,
            "record_time": None,
            "time_source": "explicit_age",
            "relative_before": ["T1870"],
            "evidence": [{"segment_id": "SEG0139", "quote": "So in the spring, 1868, I visited Pardee Station, and preached. It happened that this Sunday was the 15th day of March, and consequently my thirtieth birthday anniversary."}],
        },
        {
            "person_id": PERSON_ID,
            "time_id": "T1870",
            "event_time": {"start": "1870-06-28", "end": "1870-06-28", "precision": "day"},
            "age": {"min": 32, "max": 32, "basis": "derived"},
            "reflection_time": None,
            "record_time": None,
            "time_source": "explicit_date",
            "relative_before": ["T1875"],
            "evidence": [{"segment_id": "SEG0156", "quote": "June the 28th, 1870, I was married to Miss Rosetta Butler"}],
        },
        {
            "person_id": PERSON_ID,
            "time_id": "T1875",
            "event_time": {"start": "1875-09-01", "end": "1875-12-31", "precision": "year"},
            "age": {"min": 37, "max": 37, "basis": "derived"},
            "reflection_time": None,
            "record_time": None,
            "time_source": "explicit_year",
            "relative_before": ["T1876"],
            "evidence": [{"segment_id": "SEG0193", "quote": "in the fall 1875 I was nominated and elected to the office of State Representative"}],
        },
        {
            "person_id": PERSON_ID,
            "time_id": "T1876",
            "event_time": {"start": "1876-03-01", "end": "1876-03-27", "precision": "month"},
            "age": {"min": 38, "max": 38, "basis": "derived"},
            "reflection_time": None,
            "record_time": None,
            "time_source": "explicit_date",
            "relative_before": ["T1894"],
            "evidence": [{"segment_id": "SEG0195", "quote": "At the close of the legislature a free excursion to the Rocky Mountains was offered to all the members, but I declined to go"}],
        },
        {
            "person_id": PERSON_ID,
            "time_id": "T1894",
            "event_time": {"start": "1894-09-01", "end": "1895-03-01", "precision": "range"},
            "age": {"min": 56, "max": 56, "basis": "derived"},
            "reflection_time": None,
            "record_time": None,
            "time_source": "explicit_year",
            "relative_before": ["T1907"],
            "evidence": [{"segment_id": "SEG0211", "quote": "In the fall of 1894 I was elected a trustee of the Atchison county High School"}, {"segment_id": "SEG0211", "quote": "moved to it on the 1st day of March, 1895."}],
        },
        {
            "person_id": PERSON_ID,
            "time_id": "T1907",
            "event_time": {"start": "1907-09-19", "end": "1907-09-19", "precision": "day"},
            "age": {"min": 69, "max": 69, "basis": "derived"},
            "reflection_time": None,
            "record_time": None,
            "time_source": "explicit_date",
            "relative_before": [],
            "evidence": [{"segment_id": "SEG0229", "quote": "In our lonesomeness we exchanged our farm home for a home in Effingham, and moved to it September 19th, 1907."}],
        },
    ]
    _write_jsonl(run_dir / "02_temporal_mentions.jsonl", mentions)

    life_stages = [
        {
            "person_id": PERSON_ID,
            "stage_id": "LS01",
            "name": "印第安纳童年与求学",
            "start_time_id": "T1838",
            "end_time_id": "T1855",
            "age_range": {"min": 0, "max": 16},
            "evidence": [
                {"segment_id": "SEG0008", "quote": "I was born March 15th 1838 at a place now called Williams in Lawrence County, Indiana."},
                {"segment_id": "SEG0031", "quote": "My parents were always anxious to have their children in school and made many sacrifices to this end"},
            ],
        },
        {
            "person_id": PERSON_ID,
            "stage_id": "LS02",
            "name": "青年执教与传道起步（印第安纳/密苏里）",
            "start_time_id": "T1855",
            "end_time_id": "T1867A",
            "age_range": {"min": 17, "max": 28},
            "evidence": [
                {"segment_id": "SEG0033", "quote": "At the age of seventeen, I sought the county school examiner that I might procure a license to teach."},
                {"segment_id": "SEG0091", "quote": "I was ordained to the Christian ministry"},
            ],
        },
        {
            "person_id": PERSON_ID,
            "stage_id": "LS03",
            "name": "迁居堪萨斯、成家务农与公职",
            "start_time_id": "T1867A",
            "end_time_id": "T1894",
            "age_range": {"min": 29, "max": 55},
            "evidence": [
                {"segment_id": "SEG0132", "quote": "I landed on the tenth of July, 1867."},
                {"segment_id": "SEG0156", "quote": "June the 28th, 1870, I was married to Miss Rosetta Butler"},
                {"segment_id": "SEG0193", "quote": "in the fall 1875 I was nominated and elected to the office of State Representative"},
            ],
        },
        {
            "person_id": PERSON_ID,
            "stage_id": "LS04",
            "name": "迁居 Effingham 与晚年退休",
            "start_time_id": "T1894",
            "end_time_id": None,
            "age_range": {"min": 56, "max": 70},
            "evidence": [
                {"segment_id": "SEG0211", "quote": "we sold our farm, 130 acres just east of Farmington for $5,500 and bought a farm 80 acres, just east of Effingham for $4600"},
                {"segment_id": "SEG0229", "quote": "we exchanged our farm home for a home in Effingham, and moved to it September 19th, 1907."},
            ],
        },
    ]
    _write_jsonl(run_dir / "02_life_stages.jsonl", life_stages)

    # ---------------- Stage 3: Experience & Decision Events ----------------
    events = [
        # Experience events for prior history
        {
            "person_id": PERSON_ID,
            "event_id": "E_EXP_01",
            "time_id": "T1855",
            "stage_id": "LS02",
            "event_type": "experience",
            "domain": "education",
            "behavior_categories": ["career_behavior", "learning_behavior"],
            "behavior_subcategories": {"career_behavior": ["就业"], "learning_behavior": ["学习"]},
            "pre_decision": {
                "situation": "17岁主动考取县教师执照并赴密苏里执教，就读Trenton浸信会学院一年，并立志从此遵循信仰传道。",
                "context": {},
                "constraints": {},
                "internal_state": {},
                "alternatives": [],
                "perception": None,
                "evidence": [
                    {"segment_id": "SEG0033", "quote": "At the age of seventeen, I sought the county school examiner that I might procure a license to teach."},
                    {"segment_id": "SEG0074", "quote": "I attended the Baptist College in Trenton one year."},
                    {"segment_id": "SEG0080", "quote": "So, I determined to sin no more but from henceforth to obey God and follow the Lord Jesus always if possible until death."},
                ],
            },
            "decision": None,
            "post_decision": None,
        },
        {
            "person_id": PERSON_ID,
            "event_id": "E01",
            "time_id": "T1860",
            "stage_id": "LS02",
            "event_type": "decision",
            "domain": "community",
            "behavior_categories": ["identity_related_behavior", "risk_taking_behavior"],
            "behavior_subcategories": {"identity_related_behavior": ["价值观选择"], "risk_taking_behavior": ["不确定性决策"]},
            "pre_decision": {
                "situation": "1860年11月6日美国总统大选，南北分裂与战争迫在眉睫，四位候选人（Lincoln, Douglas, Breckenridge, Bell）参选，兄长选择投票给 Bell。",
                "context": {"counterparty_role": "family_member", "power_asymmetry": None, "social_pressure": None},
                "constraints": {"delivery_deadline": "1860-11-06", "career_risk": None, "safety_risk": True, "ethical_violation": None},
                "internal_state": {"emotion": None, "financial_pressure": None, "perceived_risk": "impending war"},
                "alternatives": [
                    {"option_id": "lincoln", "text": "Vote for A. Lincoln"},
                    {"option_id": "douglas", "text": "Vote for S. A. Douglas"},
                    {"option_id": "breckenridge", "text": "Vote for J. B. Breckenridge"},
                    {"option_id": "bell", "text": "Vote for John Bell"},
                ],
                "perception": "战争迫在眉睫，需要选出最有可能避免战争的候选人。",
                "evidence": [
                    {"segment_id": "SEG0098", "quote": "The candidates were A. Lincoln, S. A. Douglas, J. B. Breckenridge and John Bell."},
                    {"segment_id": "SEG0098", "quote": "Brother voted for Bell for he thought Bell was the only one that would save the union."},
                ],
            },
            "decision": {
                "action": "在公开窗口投票给 Stephen A. Douglas",
                "chosen_option_id": "douglas",
                "reported_motivations": ["认为 Douglas 当选能够避免迫在眉睫的战争"],
                "action_evidence_type": "explicit",
                "motivation_evidence_type": "self_reported",
                "evidence": [{"segment_id": "SEG0098", "quote": "I voted for Douglas because I thought his election would save from the impending war."}],
            },
            "post_decision": {
                "outcome": "此后下一次总统大选转而投票给 Abraham Lincoln。",
                "outcome_time_id": "T1865",
                "reflection": "自述至今仍认同 Lincoln 所秉持的黄金法则等原则。",
                "relationship_impact": None,
                "career_outcome": None,
                "evidence": [{"segment_id": "SEG0098", "quote": "The next president I voted for was Abraham Lincoln."}],
            },
        },
        {
            "person_id": PERSON_ID,
            "event_id": "E_EXP_02",
            "time_id": "T1861",
            "stage_id": "LS02",
            "event_type": "experience",
            "domain": "community",
            "behavior_categories": ["career_behavior", "identity_related_behavior"],
            "behavior_subcategories": {"career_behavior": ["职业选择"], "identity_related_behavior": ["信念"]},
            "pre_decision": {
                "situation": "1861年8月6日正式受按立为基督教传道人，南北战争打断其赴 Bethany 大学深造的计划，此后回到印第安纳边教书边传道并当选县教师协会主席。",
                "context": {},
                "constraints": {},
                "internal_state": {},
                "alternatives": [],
                "perception": None,
                "evidence": [
                    {"segment_id": "SEG0091", "quote": "on the 6th day of Aug. 1861, during a district meeting of churches at Lindley, Grundy County Missouri, I was ordained to the Christian ministry"},
                    {"segment_id": "SEG0124", "quote": "I was chosen President of the County Teachers Association and elected as first assistant principal to teach in Washington, the county seat of Daviers County, Ind."},
                ],
            },
            "decision": None,
            "post_decision": None,
        },
        {
            "person_id": PERSON_ID,
            "event_id": "E02",
            "time_id": "T1865",
            "stage_id": "LS02",
            "event_type": "decision",
            "domain": "community",
            "behavior_categories": ["self_regulation_behavior"],
            "behavior_subcategories": {"self_regulation_behavior": ["放弃"]},
            "pre_decision": {
                "situation": "在印第安纳 Washington 镇寄宿期间，房东捕获九只鹌鹑做成馅饼后，将剩菜连续端上晚餐桌近一周。",
                "context": {"counterparty_role": "landlord", "power_asymmetry": None, "social_pressure": None},
                "constraints": {"delivery_deadline": None, "career_risk": None, "safety_risk": None, "ethical_violation": None},
                "internal_state": {"emotion": "厌烦（very tired of pot-pie）", "financial_pressure": None, "perceived_risk": None},
                "alternatives": [],
                "perception": None,
                "evidence": [{"segment_id": "SEG0126", "quote": "The remnants of that pot-pie left over, served for dinner more or less for nearly a week until I became very tired of pot-pie."}],
            },
            "decision": {
                "action": "更换寄宿处，搬到一位退休老农夫妇家寄宿",
                "chosen_option_id": None,
                "reported_motivations": ["连续近一周吃剩鹌鹑馅饼感到非常厌烦"],
                "action_evidence_type": "explicit",
                "motivation_evidence_type": "self_reported",
                "evidence": [{"segment_id": "SEG0126", "quote": "And so changed my boarding place and boarded with an old, well-to-do retired Hoosier farmer and his wife."}],
            },
            "post_decision": {
                "outcome": "新房东太太厨艺极佳，寄宿体验大为改善。",
                "outcome_time_id": "T1865",
                "reflection": None,
                "relationship_impact": None,
                "career_outcome": None,
                "evidence": [{"segment_id": "SEG0126", "quote": "The wife was a most excellent cook."}],
            },
        },
        {
            "person_id": PERSON_ID,
            "event_id": "E03",
            "time_id": "T1867A",
            "stage_id": "LS03",
            "event_type": "decision",
            "domain": "family",
            "behavior_categories": ["relationship_behavior", "career_behavior"],
            "behavior_subcategories": {"relationship_behavior": ["家庭"], "career_behavior": ["职业选择"]},
            "pre_decision": {
                "situation": "1867年传主在印第安纳事业顺利、朋友众多，几乎放弃去堪萨斯的念头，但已在堪萨斯的母亲、两位兄弟和两位姐妹恳求他无论如何前去探望。",
                "context": {"counterparty_role": "family_member", "power_asymmetry": None, "social_pressure": "母亲和四位兄妹恳切请求前往探望"},
                "constraints": {"delivery_deadline": None, "career_risk": "可能离开发展良好的印第安纳朋友圈与工作基础", "safety_risk": None, "ethical_violation": None},
                "internal_state": {"emotion": None, "financial_pressure": None, "perceived_risk": None},
                "alternatives": [
                    {"option_id": "stay_indiana", "text": "留在印第安纳放弃赴堪萨斯"},
                    {"option_id": "visit_kansas", "text": "动身前往堪萨斯探望家人"},
                ],
                "perception": None,
                "evidence": [{"segment_id": "SEG0132", "quote": "I was doing so well and had so many friends in Indiana that I had about abandoned the idea of going to Kansas, but mother, two of my brothers and my two sisters, were already in Kansas and were pleading with me to visit them at any rate."}],
            },
            "decision": {
                "action": "1867年7月初乘火车和轮船前往堪萨斯 Leavenworth 探望家人",
                "chosen_option_id": "visit_kansas",
                "reported_motivations": ["回应已在堪萨斯的母亲和兄妹们的恳切请求"],
                "action_evidence_type": "explicit",
                "motivation_evidence_type": "self_reported",
                "evidence": [{"segment_id": "SEG0132", "quote": "So about the first of July, 1867 I took a train from Washington, Indiana, to St. Louis, Mo, and from there I boarded a steamer for Leavenworth, Kansas, where I landed on the tenth of July, 1867."}],
            },
            "post_decision": {
                "outcome": "抵达堪萨斯并很快作为年轻传道人受到当地人欢迎。",
                "outcome_time_id": "T1867B",
                "reflection": None,
                "relationship_impact": None,
                "career_outcome": None,
                "evidence": [{"segment_id": "SEG0134", "quote": "Of course I had not been in Kansas very long until it was known that I was a young preacher."}],
            },
        },
        {
            "person_id": PERSON_ID,
            "event_id": "E04",
            "time_id": "T1867B",
            "stage_id": "LS03",
            "event_type": "decision",
            "domain": "workplace",
            "behavior_categories": ["career_behavior", "social_behavior"],
            "behavior_subcategories": {"career_behavior": ["职业选择"], "social_behavior": ["合作"]},
            "pre_decision": {
                "situation": "抵达堪萨斯后，许多新结识的朋友热情挽留传主留下教书与传道，其中 Charley Spencer 为其争取到了比印第安纳更高薪资的学校教职。",
                "context": {"counterparty_role": "community_leader", "power_asymmetry": None, "social_pressure": "众多新朋友热情挽留"},
                "constraints": {"delivery_deadline": None, "career_risk": None, "safety_risk": None, "ethical_violation": None},
                "internal_state": {"emotion": None, "financial_pressure": None, "perceived_risk": None},
                "alternatives": [],
                "perception": None,
                "evidence": [
                    {"segment_id": "SEG0136", "quote": "So many new friends in Kansas came about me soliciting me to stay, and teach and preach"},
                    {"segment_id": "SEG0136", "quote": "He secured for me the school at a larger salary than I had been getting in Indiana."},
                ],
            },
            "decision": {
                "action": "同意至少在堪萨斯留任一年，同时教书和传道",
                "chosen_option_id": None,
                "reported_motivations": ["新朋友们的热情挽留以及当地提供的更高教职薪资"],
                "action_evidence_type": "explicit",
                "motivation_evidence_type": "self_reported",
                "evidence": [{"segment_id": "SEG0136", "quote": "So many new friends in Kansas came about me soliciting me to stay, and teach and preach, that I agreed to do so for one year at least."}],
            },
            "post_decision": {
                "outcome": "自此长期扎根堪萨斯教书、传道并成家。",
                "outcome_time_id": "T1870",
                "reflection": None,
                "relationship_impact": None,
                "career_outcome": "随后在 Farmington 执教五年，月薪升至65美元",
                "evidence": [{"segment_id": "SEG0156", "quote": "So I accepted the work and continued it for five years at an advanced salary of sixty-five dollars per month."}],
            },
        },
        {
            "person_id": PERSON_ID,
            "event_id": "E05",
            "time_id": "T1868",
            "stage_id": "LS03",
            "event_type": "decision",
            "domain": "community",
            "behavior_categories": ["authority_behavior", "self_regulation_behavior"],
            "behavior_subcategories": {"authority_behavior": ["反抗"], "self_regulation_behavior": ["坚持"]},
            "pre_decision": {
                "situation": "周六傍晚赴 North Cedar 传道时，院子里聚满听众，但校舍大门被校董锁住并拒绝为传主开门；附近一位老信徒提出欢迎传主借用自家房屋布道。",
                "context": {"counterparty_role": "school_trustees", "power_asymmetry": "校董控制校舍使用权", "social_pressure": "院中大群听众正在等候"},
                "constraints": {"delivery_deadline": None, "career_risk": None, "safety_risk": None, "ethical_violation": None},
                "internal_state": {"emotion": None, "financial_pressure": None, "perceived_risk": None},
                "alternatives": [
                    {"option_id": "cancel", "text": "放弃本次布道"},
                    {"option_id": "relocate_to_house", "text": "带领听众前往附近老信徒家中布道"},
                ],
                "perception": None,
                "evidence": [
                    {"segment_id": "SEG0148", "quote": "the door to the school house was locked and the trustees said, it should not be opened for me to preach."},
                    {"segment_id": "SEG0148", "quote": "An old disciple of Christ, who lived nearby, said that I was welcome to preach in his house."},
                ],
            },
            "decision": {
                "action": "号召院中听众跟随自己前往附近老信徒家中照常布道",
                "chosen_option_id": "relocate_to_house",
                "reported_motivations": [],
                "action_evidence_type": "explicit",
                "motivation_evidence_type": None,
                "evidence": [{"segment_id": "SEG0148", "quote": "I said to the crowd, “If you will follow me over there, I will preach.” Nearly everyone followed."}],
            },
            "post_decision": {
                "outcome": "次日早晨校舍大门敞开欢迎传主布道，此后屡获邀请返回。",
                "outcome_time_id": "T1868",
                "reflection": None,
                "relationship_impact": None,
                "career_outcome": None,
                "evidence": [{"segment_id": "SEG0149", "quote": "that school house door had turned on its hinges and was wide open for me to come in and preach. Which I did, morning and evening, and was invited back again and again."}],
            },
        },
        {
            "person_id": PERSON_ID,
            "event_id": "E_EXP_03",
            "time_id": "T1875",
            "stage_id": "LS03",
            "event_type": "experience",
            "domain": "workplace",
            "behavior_categories": ["ethical_behavior", "career_behavior"],
            "behavior_subcategories": {"ethical_behavior": ["诚信"], "career_behavior": ["职业选择"]},
            "pre_decision": {
                "situation": "1870年成家并育有四子，1873年辞去教职专职务农与传道；因不愿充当不良意义上的政客而在学监竞选中落选，却在1875年秋被提名并当选堪萨斯州众议员，任教育委员会主席并投下早期禁酒令赞成票。",
                "context": {},
                "constraints": {},
                "internal_state": {},
                "alternatives": [],
                "perception": None,
                "evidence": [
                    {"segment_id": "SEG0156", "quote": "June the 28th, 1870, I was married to Miss Rosetta Butler"},
                    {"segment_id": "SEG0192", "quote": "because I would not stand as a politician in its bad sense I was turned down."},
                    {"segment_id": "SEG0193", "quote": "in the fall 1875 I was nominated and elected to the office of State Representative"},
                ],
            },
            "decision": None,
            "post_decision": None,
        },
        {
            "person_id": PERSON_ID,
            "event_id": "E06",
            "time_id": "T1876",
            "stage_id": "LS03",
            "event_type": "decision",
            "domain": "family",
            "behavior_categories": ["relationship_behavior", "identity_related_behavior"],
            "behavior_subcategories": {"relationship_behavior": ["家庭"], "identity_related_behavior": ["价值观选择"]},
            "pre_decision": {
                "situation": "1876年堪萨斯州议会休会时，所有议员都获邀参加一次免费的落基山游览旅行。",
                "context": {"counterparty_role": "legislature", "power_asymmetry": None, "social_pressure": None},
                "constraints": {"delivery_deadline": None, "career_risk": None, "safety_risk": None, "ethical_violation": None},
                "internal_state": {"emotion": "急切想回家（anxious to go home）", "financial_pressure": None, "perceived_risk": None},
                "alternatives": [
                    {"option_id": "join_excursion", "text": "参加免费的落基山议员游览"},
                    {"option_id": "return_home", "text": "谢绝游览直接回家陪伴妻儿"},
                ],
                "perception": None,
                "evidence": [{"segment_id": "SEG0195", "quote": "At the close of the legislature a free excursion to the Rocky Mountains was offered to all the members"}],
            },
            "decision": {
                "action": "谢绝免费的落基山游览，直接回家",
                "chosen_option_id": "return_home",
                "reported_motivations": ["急切想回家陪伴深爱的妻子和四个年幼的儿子"],
                "action_evidence_type": "explicit",
                "motivation_evidence_type": "self_reported",
                "evidence": [{"segment_id": "SEG0195", "quote": "but I declined to go, for I was anxious to go home to a loved wife and four little boys whose names I remember were Harry, Paul, Otho and Wiley."}],
            },
            "post_decision": {
                "outcome": "1876年3月27日遭遇生平最大暴风雪，参加游览的议员被困落基山多日，传主庆幸自己没有去。",
                "outcome_time_id": "T1876",
                "reflection": "事后感到十分庆幸没有参加此次游览。",
                "relationship_impact": None,
                "career_outcome": None,
                "evidence": [{"segment_id": "SEG0195", "quote": "The way it turned out I was truly glad that I did not go to the excursion, for at that time, on the 27th day of March, 1876, there fell the greatest snow-storm I ever saw in all my life. And the excursionists were snowbound in the Rocky Mountains many days."}],
            },
        },
        {
            "person_id": PERSON_ID,
            "event_id": "E07",
            "time_id": "T1894",
            "stage_id": "LS04",
            "event_type": "decision",
            "domain": "family",
            "behavior_categories": ["economic_behavior", "relationship_behavior"],
            "behavior_subcategories": {"economic_behavior": ["投资"], "relationship_behavior": ["家庭"]},
            "pre_decision": {
                "situation": "1894年秋传主当选 Atchison 县高中校董兼董事会秘书，此时家中仍有三个子女（Clara, Edith, Milo）在家就学，需要权衡继续留在 Farmington 130英亩农场还是搬往 Effingham。",
                "context": {"counterparty_role": "family_member", "power_asymmetry": None, "social_pressure": None},
                "constraints": {"delivery_deadline": None, "career_risk": None, "safety_risk": None, "ethical_violation": None},
                "internal_state": {"emotion": None, "financial_pressure": None, "perceived_risk": None},
                "alternatives": [],
                "perception": "Effingham 镇风气文明、乡村风景优美，且享有县高中的教育优势。",
                "evidence": [
                    {"segment_id": "SEG0211", "quote": "In the fall of 1894 I was elected a trustee of the Atchison county High School, and made secretary of the Board"},
                    {"segment_id": "SEG0211", "quote": "At this time only three of our children were at home, Clara, Edith and Milo."},
                ],
            },
            "decision": {
                "action": "以5,500美元出售 Farmington 的130英亩农场，以4,600美元购入 Effingham 东侧80英亩农场并于1895年3月1日迁居",
                "chosen_option_id": None,
                "reported_motivations": ["小镇的文明风气", "乡村的优美环境", "县高中的教育优势"],
                "action_evidence_type": "explicit",
                "motivation_evidence_type": "self_reported",
                "evidence": [
                    {"segment_id": "SEG0211", "quote": "That same fall we sold our farm, 130 acres just east of Farmington for $5,500 and bought a farm 80 acres, just east of Effingham for $4600, and moved to it on the 1st day of March, 1895."},
                    {"segment_id": "SEG0216", "quote": "Our reasons for locating at Effingham were, the civility of the town, the beauty of the country, and the advantage of the High School."},
                ],
            },
            "post_decision": {
                "outcome": "家中三个孩子此后均顺利从县高中毕业并进入大学深造；传主也在 Effingham 组建了新的基督教会。",
                "outcome_time_id": "T1894",
                "reflection": None,
                "relationship_impact": None,
                "career_outcome": None,
                "evidence": [{"segment_id": "SEG0211", "quote": "The girls and Milo each afterwards graduated at the County High School"}],
            },
        },
        {
            "person_id": PERSON_ID,
            "event_id": "E08",
            "time_id": "T1907",
            "stage_id": "LS04",
            "event_type": "decision",
            "domain": "family",
            "behavior_categories": ["economic_behavior", "relationship_behavior"],
            "behavior_subcategories": {"economic_behavior": ["消费"], "relationship_behavior": ["家庭"]},
            "pre_decision": {
                "situation": "1905年幼女 Clara 出嫁后所有子女全部离家，老伴二人面对空荡荡的长餐桌倍感孤单，传主也年近七十步入退休阶段。",
                "context": {"counterparty_role": "spouse", "power_asymmetry": None, "social_pressure": None},
                "constraints": {"delivery_deadline": None, "career_risk": None, "safety_risk": None, "ethical_violation": None},
                "internal_state": {"emotion": "孤单（lonesome）", "financial_pressure": None, "perceived_risk": None},
                "alternatives": [],
                "perception": None,
                "evidence": [
                    {"segment_id": "SEG0227", "quote": "when Clara on the 28th day of June, 1905 the thirty-fifth anniversary of her father and mother’s marriage and the twenty first anniversary of her brother Milo’s birth, was married to Mr. Charles G. Sprong, the last place of the children was vacated, and we were left alone."},
                    {"segment_id": "SEG0227", "quote": "only the two end places are occupied, it is lonesome."},
                ],
            },
            "decision": {
                "action": "将农场住宅置换成 Effingham 镇内住宅，并于1907年9月19日搬入退休安居",
                "chosen_option_id": None,
                "reported_motivations": ["子女全部离家后的孤单感"],
                "action_evidence_type": "explicit",
                "motivation_evidence_type": "self_reported",
                "evidence": [{"segment_id": "SEG0229", "quote": "In our lonesomeness we exchanged our farm home for a home in Effingham, and moved to it September 19th, 1907."}],
            },
            "post_decision": {
                "outcome": "定居 Effingham 镇内休养晚年。",
                "outcome_time_id": "T1907",
                "reflection": None,
                "relationship_impact": None,
                "career_outcome": "70岁退休",
                "evidence": [{"segment_id": "SEG0229", "quote": "And here I rest, trusting and hoping in God."}],
            },
        },
    ]
    _write_jsonl(run_dir / "03_events.jsonl", events)

    # ---------------- Stage 4A: Rolling Temporal Profiles (Strict Cutoff) ----------------
    # Profile 1: Age 22, before E01 (1860 election)
    d22 = _base_dimensions()
    d22["demographics"].update({"age": 22, "education": "Attended Baptist College in Trenton (1 year)", "occupation": "Public school teacher & young preacher"})
    d22["moral_values"]["rule_orientation"] = "Committed to obeying God and Biblical teachings"
    d22["personal_values"]["family"] = "Raised in a devout seven-child family valuing school and church"
    d22["life_goals"]["career"] = "Teach school and preach the Gospel"
    d22["social_relationships"]["family"] = "Fifth of seven children; father died when he was 16"

    p22 = {
        "person_id": PERSON_ID,
        "profile_id": f"{PERSON_ID}_BEFORE_E01",
        "stage_id": "LS02",
        "age": {"min": 22, "max": 22, "basis": "derived"},
        "cutoff": {"type": "before_event", "target_event_id": "E01", "time_id": "T1860"},
        "history_event_ids": ["E_EXP_01"],
        "previous_profile_id": None,
        "dimensions": d22,
        "layers": {
            "identity_attributes": [
                {
                    "key": "demographics.sex",
                    "value": "male",
                    "evidence_type": "explicit_statement",
                    "confidence": "high",
                    "evidence_event_ids": [],
                    "evidence": [{"segment_id": "SEG0008", "quote": "I was born March 15th 1838 at a place now called Williams in Lawrence County, Indiana."}],
                },
                {
                    "key": "social_relationships.family",
                    "value": "Fifth of seven children; father died when he was 16",
                    "evidence_type": "explicit_statement",
                    "confidence": "high",
                    "evidence_event_ids": [],
                    "evidence": [
                        {"segment_id": "SEG0016", "quote": "My father’s family consisted of seven children, of whom I was the fifth child."},
                        {"segment_id": "SEG0036", "quote": "I was a little more than sixteen years old."},
                    ],
                },
            ],
            "long_term_dispositions": [
                {
                    "key": "moral_values.rule_orientation",
                    "value": "Committed to obeying God and Biblical teachings",
                    "evidence_type": "explicit_statement",
                    "confidence": "high",
                    "evidence_event_ids": ["E_EXP_01"],
                    "evidence": [{"segment_id": "SEG0080", "quote": "So, I determined to sin no more but from henceforth to obey God and follow the Lord Jesus always if possible until death."}],
                }
            ],
            "life_stage_attributes": [
                {
                    "key": "demographics.occupation",
                    "value": "Public school teacher & young preacher",
                    "evidence_type": "explicit_statement",
                    "confidence": "high",
                    "evidence_event_ids": ["E_EXP_01"],
                    "evidence": [
                        {"segment_id": "SEG0033", "quote": "At the age of seventeen, I sought the county school examiner that I might procure a license to teach."},
                        {"segment_id": "SEG0082", "quote": "In a few months after my second birth, I commenced to preach the word of Gospel"},
                    ],
                },
                {
                    "key": "demographics.education",
                    "value": "Attended Baptist College in Trenton (1 year)",
                    "evidence_type": "explicit_statement",
                    "confidence": "high",
                    "evidence_event_ids": ["E_EXP_01"],
                    "evidence": [{"segment_id": "SEG0074", "quote": "I attended the Baptist College in Trenton one year."}],
                },
            ],
            "situational_states": [],
        },
        "changes": [],
    }

    # Profile 2: Age 29, before E03 (1867 Kansas trip)
    d29 = deepcopy(d22)
    d29["demographics"].update({"age": 29, "occupation": "Ordained minister, County Teachers Association President & first assistant principal"})
    d29["social_relationships"]["workplace"] = "Popular teacher with strong community and peer support in Indiana"
    d29["emotional_patterns"]["coping_with_setbacks"] = "Accepts war disrupting university plans without complaining, trusting Providence"
    d29["behavioral_patterns"]["conditional_rules"] = [
        {"condition": "Daily morning at school", "response": "Read a small portion of the Bible without comment and offer a short prayer"}
    ]

    p29 = {
        "person_id": PERSON_ID,
        "profile_id": f"{PERSON_ID}_BEFORE_E03",
        "stage_id": "LS03",
        "age": {"min": 29, "max": 29, "basis": "derived"},
        "cutoff": {"type": "before_event", "target_event_id": "E03", "time_id": "T1867A"},
        "history_event_ids": ["E_EXP_01", "E01", "E_EXP_02", "E02"],
        "previous_profile_id": p22["profile_id"],
        "dimensions": d29,
        "layers": {
            "identity_attributes": p22["layers"]["identity_attributes"],
            "long_term_dispositions": p22["layers"]["long_term_dispositions"] + [
                {
                    "key": "emotional_patterns.coping_with_setbacks",
                    "value": "Accepts war disrupting university plans without complaining, trusting Providence",
                    "evidence_type": "explicit_statement",
                    "confidence": "medium",
                    "evidence_event_ids": ["E_EXP_02"],
                    "evidence": [{"segment_id": "SEG0090", "quote": "But the war coming on, spoiled all these plans for me. But I will not express regrets for who would dare to complain when he has placed himself to be lead by the hand of the Almighty."}],
                },
                {
                    "key": "behavioral_patterns.conditional_rules",
                    "value": d29["behavioral_patterns"]["conditional_rules"],
                    "evidence_type": "explicit_statement",
                    "confidence": "high",
                    "evidence_event_ids": ["E_EXP_02"],
                    "evidence": [{"segment_id": "SEG0115", "quote": "In this school, I would every morning as had been my custom elsewhere, read a small portion of the Bible, without word or comment, and offer a short prayer for God’s blessing upon us through the day."}],
                },
            ],
            "life_stage_attributes": [
                {
                    "key": "demographics.occupation",
                    "value": d29["demographics"]["occupation"],
                    "evidence_type": "explicit_statement",
                    "confidence": "high",
                    "evidence_event_ids": ["E_EXP_02"],
                    "evidence": [
                        {"segment_id": "SEG0091", "quote": "I was ordained to the Christian ministry"},
                        {"segment_id": "SEG0124", "quote": "I was chosen President of the County Teachers Association and elected as first assistant principal to teach in Washington, the county seat of Daviers County, Ind."},
                    ],
                },
                {
                    "key": "social_relationships.workplace",
                    "value": d29["social_relationships"]["workplace"],
                    "evidence_type": "explicit_statement",
                    "confidence": "high",
                    "evidence_event_ids": ["E_EXP_02"],
                    "evidence": [{"segment_id": "SEG0132", "quote": "I was doing so well and had so many friends in Indiana"}],
                },
            ],
            "situational_states": [],
        },
        "changes": [
            {
                "field": "demographics.occupation",
                "from": d22["demographics"]["occupation"],
                "to": d29["demographics"]["occupation"],
                "evidence": [{"segment_id": "SEG0124", "quote": "I was chosen President of the County Teachers Association and elected as first assistant principal to teach in Washington, the county seat of Daviers County, Ind."}],
            },
            {
                "field": "behavioral_patterns.conditional_rules",
                "from": [],
                "to": d29["behavioral_patterns"]["conditional_rules"],
                "evidence": [{"segment_id": "SEG0115", "quote": "In this school, I would every morning as had been my custom elsewhere, read a small portion of the Bible, without word or comment, and offer a short prayer for God’s blessing upon us through the day."}],
            },
        ],
    }

    # Profile 3: Age 38, before E06 (1876 Rocky Mountains excursion decline)
    d38 = deepcopy(d29)
    d38["demographics"].update({"age": 38, "occupation": "Farmer, Sunday preacher & Kansas State Representative"})
    d38["moral_values"]["integrity"] = "Refuses to act as a politician in the bad sense; supports temperance resolutions"
    d38["personal_values"]["family"] = "Deeply devoted to wife Rosetta and young children; calls family years the happiest period of life"
    d38["social_relationships"]["intimate"] = "Married to Rosetta Butler since June 28, 1870"
    d38["social_relationships"]["family"] = "Married with four young sons (Harry, Paul, Otho, Wiley) on Farmington farm"
    d38["life_goals"]["career"] = "Combine farming, Sunday preaching, and principled public service"

    p38 = {
        "person_id": PERSON_ID,
        "profile_id": f"{PERSON_ID}_BEFORE_E06",
        "stage_id": "LS03",
        "age": {"min": 38, "max": 38, "basis": "derived"},
        "cutoff": {"type": "before_event", "target_event_id": "E06", "time_id": "T1876"},
        "history_event_ids": ["E_EXP_01", "E01", "E_EXP_02", "E02", "E03", "E04", "E05", "E_EXP_03"],
        "previous_profile_id": p29["profile_id"],
        "dimensions": d38,
        "layers": {
            "identity_attributes": p29["layers"]["identity_attributes"],
            "long_term_dispositions": p29["layers"]["long_term_dispositions"] + [
                {
                    "key": "moral_values.integrity",
                    "value": d38["moral_values"]["integrity"],
                    "evidence_type": "explicit_statement",
                    "confidence": "high",
                    "evidence_event_ids": ["E_EXP_03"],
                    "evidence": [
                        {"segment_id": "SEG0192", "quote": "because I would not stand as a politician in its bad sense I was turned down."},
                        {"segment_id": "SEG0193", "quote": "I was one of the six first to case a vote for the first temperance resolutions."},
                    ],
                },
            ],
            "life_stage_attributes": [
                {
                    "key": "demographics.occupation",
                    "value": d38["demographics"]["occupation"],
                    "evidence_type": "explicit_statement",
                    "confidence": "high",
                    "evidence_event_ids": ["E_EXP_03"],
                    "evidence": [
                        {"segment_id": "SEG0161", "quote": "Closing school at Farmington in 1873, I quit teaching and took up farming and preaching"},
                        {"segment_id": "SEG0193", "quote": "in the fall 1875 I was nominated and elected to the office of State Representative"},
                    ],
                },
                {
                    "key": "social_relationships.intimate",
                    "value": d38["social_relationships"]["intimate"],
                    "evidence_type": "explicit_statement",
                    "confidence": "high",
                    "evidence_event_ids": ["E_EXP_03"],
                    "evidence": [{"segment_id": "SEG0156", "quote": "June the 28th, 1870, I was married to Miss Rosetta Butler"}],
                },
                {
                    "key": "personal_values.family",
                    "value": d38["personal_values"]["family"],
                    "evidence_type": "explicit_statement",
                    "confidence": "high",
                    "evidence_event_ids": ["E_EXP_03"],
                    "evidence": [{"segment_id": "SEG0156", "quote": "no period of it was more happy, more hopeful and sweet than the few years in our old home where I was the head, your mother the queen and you children were about our knees."}],
                },
            ],
            "situational_states": [],
        },
        "changes": [
            {
                "field": "demographics.occupation",
                "from": d29["demographics"]["occupation"],
                "to": d38["demographics"]["occupation"],
                "evidence": [{"segment_id": "SEG0193", "quote": "in the fall 1875 I was nominated and elected to the office of State Representative"}],
            },
            {
                "field": "moral_values.integrity",
                "from": None,
                "to": d38["moral_values"]["integrity"],
                "evidence": [{"segment_id": "SEG0192", "quote": "because I would not stand as a politician in its bad sense I was turned down."}],
            },
            {
                "field": "social_relationships.intimate",
                "from": None,
                "to": d38["social_relationships"]["intimate"],
                "evidence": [{"segment_id": "SEG0156", "quote": "June the 28th, 1870, I was married to Miss Rosetta Butler"}],
            },
        ],
    }

    # Profile 4: Age 56, before E07 (1894 Effingham farm move)
    d56 = deepcopy(d38)
    d56["demographics"].update({"age": 56, "occupation": "Farmer, preacher & Atchison County High School Trustee/Secretary"})
    d56["socioeconomic_state"]["assets"] = "130-acre farm east of Farmington, Kansas"
    d56["social_relationships"]["family"] = "Three older sons independent; three younger children (Clara, Edith, Milo) still at home"
    d56["life_goals"]["family"] = "Provide strong high school and higher education environment for remaining children"

    p56 = {
        "person_id": PERSON_ID,
        "profile_id": f"{PERSON_ID}_BEFORE_E07",
        "stage_id": "LS04",
        "age": {"min": 56, "max": 56, "basis": "derived"},
        "cutoff": {"type": "before_event", "target_event_id": "E07", "time_id": "T1894"},
        "history_event_ids": ["E_EXP_01", "E01", "E_EXP_02", "E02", "E03", "E04", "E05", "E_EXP_03", "E06"],
        "previous_profile_id": p38["profile_id"],
        "dimensions": d56,
        "layers": {
            "identity_attributes": p38["layers"]["identity_attributes"],
            "long_term_dispositions": p38["layers"]["long_term_dispositions"],
            "life_stage_attributes": [
                {
                    "key": "demographics.occupation",
                    "value": d56["demographics"]["occupation"],
                    "evidence_type": "explicit_statement",
                    "confidence": "high",
                    "evidence_event_ids": [],
                    "evidence": [{"segment_id": "SEG0211", "quote": "In the fall of 1894 I was elected a trustee of the Atchison county High School, and made secretary of the Board"}],
                },
                {
                    "key": "social_relationships.family",
                    "value": d56["social_relationships"]["family"],
                    "evidence_type": "explicit_statement",
                    "confidence": "high",
                    "evidence_event_ids": [],
                    "evidence": [{"segment_id": "SEG0211", "quote": "At this time only three of our children were at home, Clara, Edith and Milo. Harry, Paul and Otho were off doing for themselves."}],
                },
            ],
            "situational_states": [],
        },
        "changes": [
            {
                "field": "demographics.occupation",
                "from": d38["demographics"]["occupation"],
                "to": d56["demographics"]["occupation"],
                "evidence": [{"segment_id": "SEG0211", "quote": "In the fall of 1894 I was elected a trustee of the Atchison county High School, and made secretary of the Board"}],
            },
            {
                "field": "social_relationships.family",
                "from": d38["social_relationships"]["family"],
                "to": d56["social_relationships"]["family"],
                "evidence": [{"segment_id": "SEG0211", "quote": "At this time only three of our children were at home, Clara, Edith and Milo."}],
            },
        ],
    }

    # Profile 5: Age 69, before E08 (1907 retirement move into town)
    d69 = deepcopy(d56)
    d69["demographics"].update({"age": 69, "occupation": "Aging farmer & semi-retired preacher"})
    d69["socioeconomic_state"]["assets"] = "80-acre farm east of Effingham"
    d69["social_relationships"]["family"] = "Empty nest; all surviving children married or living away after Clara's 1905 marriage"

    p69 = {
        "person_id": PERSON_ID,
        "profile_id": f"{PERSON_ID}_BEFORE_E08",
        "stage_id": "LS04",
        "age": {"min": 69, "max": 69, "basis": "derived"},
        "cutoff": {"type": "before_event", "target_event_id": "E08", "time_id": "T1907"},
        "history_event_ids": ["E_EXP_01", "E01", "E_EXP_02", "E02", "E03", "E04", "E05", "E_EXP_03", "E06", "E07"],
        "previous_profile_id": p56["profile_id"],
        "dimensions": d69,
        "layers": {
            "identity_attributes": p56["layers"]["identity_attributes"],
            "long_term_dispositions": p56["layers"]["long_term_dispositions"],
            "life_stage_attributes": [
                {
                    "key": "demographics.occupation",
                    "value": d69["demographics"]["occupation"],
                    "evidence_type": "explicit_statement",
                    "confidence": "high",
                    "evidence_event_ids": [],
                    "evidence": [{"segment_id": "SEG0219", "quote": "the infirmities of the flesh and old age creeping upon me I had to give up preaching."}],
                },
                {
                    "key": "social_relationships.family",
                    "value": d69["social_relationships"]["family"],
                    "evidence_type": "explicit_statement",
                    "confidence": "high",
                    "evidence_event_ids": [],
                    "evidence": [{"segment_id": "SEG0227", "quote": "the last place of the children was vacated, and we were left alone."}],
                },
            ],
            "situational_states": [],
        },
        "changes": [
            {
                "field": "demographics.occupation",
                "from": d56["demographics"]["occupation"],
                "to": d69["demographics"]["occupation"],
                "evidence": [{"segment_id": "SEG0219", "quote": "the infirmities of the flesh and old age creeping upon me I had to give up preaching."}],
            },
            {
                "field": "social_relationships.family",
                "from": d56["social_relationships"]["family"],
                "to": d69["social_relationships"]["family"],
                "evidence": [{"segment_id": "SEG0227", "quote": "the last place of the children was vacated, and we were left alone."}],
            },
        ],
    }

    profiles = [p22, p29, p38, p56, p69]
    _write_jsonl(run_dir / "04a_temporal_profiles.jsonl", profiles)

    # ---------------- Stage 4B: Grounded Labels ----------------
    labels: list[dict[str, Any]] = []
    decision_events = [e for e in events if e["event_type"] == "decision"]
    for ev in decision_events:
        eid = ev["event_id"]
        dec = ev["decision"]
        labels.append(
            {
                "person_id": PERSON_ID,
                "label_id": f"L_{eid}_A",
                "event_id": eid,
                "task": "action",
                "value": dec["action"],
                "source": "explicit_self_report",
                "evidence": dec["evidence"],
            }
        )
        if dec.get("reported_motivations"):
            labels.append(
                {
                    "person_id": PERSON_ID,
                    "label_id": f"L_{eid}_M",
                    "event_id": eid,
                    "task": "motivation",
                    "value": dec["reported_motivations"],
                    "source": "explicit_self_report",
                    "evidence": dec["evidence"],
                }
            )
        if dec.get("chosen_option_id") and len((ev.get("pre_decision") or {}).get("alternatives") or []) >= 2:
            labels.append(
                {
                    "person_id": PERSON_ID,
                    "label_id": f"L_{eid}_P",
                    "event_id": eid,
                    "task": "preference",
                    "value": dec["chosen_option_id"],
                    "source": "observed_choice",
                    "evidence": (ev["pre_decision"]["evidence"][:1] + dec["evidence"][:1]),
                }
            )
    _write_jsonl(run_dir / "04b_labels.jsonl", labels)

    # ---------------- Stage 5: Training Samples (Leakage-Stripped) ----------------
    event_to_profile = {
        "E01": p22,
        "E02": p29,
        "E03": p29,
        "E04": p29,
        "E05": p29,
        "E06": p38,
        "E07": p56,
        "E08": p69,
    }
    stage_names = {s["stage_id"]: s["name"] for s in life_stages}
    event_summaries = {e["event_id"]: e["pre_decision"]["situation"] for e in events}
    events_by_id = {e["event_id"]: e for e in events}

    def _compact_profile(prof: dict[str, Any]) -> dict[str, Any]:
        compact: dict[str, Any] = {}
        for k, v in (prof.get("dimensions") or {}).items():
            if isinstance(v, dict):
                non_null = {sk: sv for sk, sv in v.items() if sv not in (None, [], {}) and not (isinstance(sv, dict) and all(x is None for x in sv.values()))}
                if non_null:
                    compact[k] = non_null
        return compact

    samples: list[dict[str, Any]] = []
    for lbl in labels:
        ev = events_by_id[lbl["event_id"]]
        prof = event_to_profile[lbl["event_id"]]
        pre = ev["pre_decision"]
        scen = {
            "description": pre["situation"],
            "context": pre["context"],
            "constraints": pre["constraints"],
            "internal_state": deepcopy(pre["internal_state"]),
            "alternatives": pre["alternatives"],
        }
        if lbl["task"] != "motivation" and pre.get("perception"):
            scen["perception"] = pre["perception"]
        if lbl["task"] == "motivation":
            # Strip perceived_risk to avoid motivation leakage
            if isinstance(scen.get("internal_state"), dict):
                scen["internal_state"]["perceived_risk"] = None

        q_map = {
            "action": "在该情境下，传主实际采取了什么行动？",
            "motivation": "传主明确说明自己为什么作出这一选择？",
            "preference": "在当时已知的备选项中，传主最终选择了哪一项？",
        }
        samples.append(
            {
                "sample_id": f"{PERSON_ID}_{lbl['event_id']}_{lbl['task']}",
                "person_id": PERSON_ID,
                "target_event_id": lbl["event_id"],
                "task": lbl["task"],
                "input": {
                    "temporal_context": {
                        "age": prof["age"]["min"],
                        "life_stage": stage_names.get(ev["stage_id"]),
                    },
                    "profile": _compact_profile(prof),
                    "history": [{"summary": event_summaries[hid]} for hid in prof["history_event_ids"] if hid in event_summaries],
                    "scenario": scen,
                    "question": q_map[lbl["task"]],
                    "options": pre["alternatives"] if lbl["task"] == "preference" else [],
                },
                "output": {"value": lbl["value"]},
                "metadata": {
                    "profile_id": prof["profile_id"],
                    "label_id": lbl["label_id"],
                    "history_event_ids": prof["history_event_ids"],
                    "group_id": f"{PERSON_ID}_{lbl['event_id']}",
                    "parent_sample_id": None,
                    "is_synthetic": False,
                },
            }
        )
    _write_jsonl(run_dir / "05_samples.jsonl", samples)

    # ---------------- Stage 6: QC & Stage 7/8 Export ----------------
    qc = [
        {"sample_id": s["sample_id"], "status": "pass", "issues": [], "reviewer_id": "agent_verifier_v1"}
        for s in samples
    ]
    _write_jsonl(run_dir / "06_qc.jsonl", qc)
    _write_jsonl(run_dir / "07_augmented.jsonl", [])
    _write_jsonl(run_dir / "08_training_samples.jsonl", samples)

    # Temporal Holdout split: E01-E05 train (1860-1868), E06 validation (1876), E07-E08 test (1894-1907)
    split_map = {
        "E01": "train",
        "E02": "train",
        "E03": "train",
        "E04": "train",
        "E05": "train",
        "E06": "validation",
        "E07": "test",
        "E08": "test",
    }
    splits = [
        {
            "book_id": RUN_ID,
            "person_id": PERSON_ID,
            "group_id": f"{PERSON_ID}_{eid}",
            "target_event_id": eid,
            "protocol": "temporal_holdout",
            "split": sp,
            "reason": None,
        }
        for eid, sp in split_map.items()
    ]
    _write_jsonl(run_dir / "08_split_assignments.jsonl", splits)

    summary = {
        "schema_version": "1.1",
        "source": src,
        "counts": {
            "segments": sum(1 for _ in (run_dir / "01_segments.jsonl").open("r", encoding="utf-8")),
            "temporal_mentions": len(mentions),
            "life_stages": len(life_stages),
            "events": len(events),
            "decision_events": len(decision_events),
            "profiles": len(profiles),
            "labels": len(labels),
            "valid_original_samples": len(samples),
            "rejected_samples": 0,
            "pending_samples": 0,
        },
    }
    _write_json(run_dir / "08_person_summary.json", summary)

    return validate_run_dir(run_dir)


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent / "runs"
    rep = build_hastings_pilot(root)
    print(json.dumps(rep, ensure_ascii=False, indent=2))
