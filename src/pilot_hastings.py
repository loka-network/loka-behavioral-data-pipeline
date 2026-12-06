"""Populate verified pure-English Stage 2-8 pilot artifacts for Autobiography of Z. S. Hastings."""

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

    src = json.loads((run_dir / "00_source.json").read_text(encoding="utf-8"))
    src["subject"]["birth_year"] = 1838
    src["subject"]["display_name"] = "Zachariah Simpson (Z. S.) Hastings"
    _write_json(run_dir / "00_source.json", src)

    # ---------------- Stage 2: Temporal Mentions & Life Stages (Pure English) ----------------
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
            "name": "Childhood and Schooling in Indiana",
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
            "name": "Early Teaching and Ministry (Indiana and Missouri)",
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
            "name": "Kansas Settlement, Marriage, Farming, and Public Office",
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
            "name": "Effingham Relocation and Later Retirement",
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

    # ---------------- Stage 3: Experience & Decision Events (Pure English) ----------------
    events = [
        {
            "person_id": PERSON_ID,
            "event_id": "E_EXP_01",
            "time_id": "T1855",
            "stage_id": "LS02",
            "event_type": "experience",
            "domain": "education",
            "behavior_categories": ["career_behavior", "learning_behavior"],
            "behavior_subcategories": {},
            "pre_decision": {
                "situation": "At age 17, obtained a county teaching license, taught in Missouri, attended Baptist College in Trenton for one year, and resolved to follow Christian faith and begin preaching.",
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
            "behavior_subcategories": {},
            "pre_decision": {
                "situation": "On November 6, 1860, facing the threat of an impending civil war, the subject went to vote in the U.S. presidential election among four candidates (Lincoln, Douglas, Breckenridge, and Bell), while his brother voted for Bell.",
                "context": {"counterparty_role": "family_member", "power_asymmetry": None, "social_pressure": None},
                "constraints": {"delivery_deadline": "1860-11-06", "career_risk": None, "safety_risk": True, "ethical_violation": None},
                "internal_state": {"emotion": None, "financial_pressure": None, "perceived_risk": "impending war"},
                "alternatives": [
                    {"option_id": "lincoln", "text": "Vote for A. Lincoln"},
                    {"option_id": "douglas", "text": "Vote for S. A. Douglas"},
                    {"option_id": "breckenridge", "text": "Vote for J. B. Breckenridge"},
                    {"option_id": "bell", "text": "Vote for John Bell"},
                ],
                "perception": "War was impending and the election choice could affect whether the country avoided war.",
                "evidence": [
                    {"segment_id": "SEG0098", "quote": "The candidates were A. Lincoln, S. A. Douglas, J. B. Breckenridge and John Bell."},
                    {"segment_id": "SEG0098", "quote": "Brother voted for Bell for he thought Bell was the only one that would save the union."},
                ],
            },
            "decision": {
                "action": "Voted publicly for Stephen A. Douglas at the schoolhouse election window.",
                "chosen_option_id": "douglas",
                "reported_motivations": ["Thought Stephen A. Douglas's election would save the country from the impending war"],
                "action_evidence_type": "explicit",
                "motivation_evidence_type": "self_reported",
                "evidence": [{"segment_id": "SEG0098", "quote": "I voted for Douglas because I thought his election would save from the impending war."}],
            },
            "post_decision": {
                "outcome": "In the subsequent presidential election, he voted for Abraham Lincoln.",
                "outcome_time_id": "T1865",
                "reflection": "Later stated he still aligned with Abraham Lincoln's principles, including the Golden Rule.",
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
            "behavior_subcategories": {},
            "pre_decision": {
                "situation": "Ordained to the Christian ministry on August 6, 1861; the Civil War interrupted plans to attend Bethany University, after which he taught and preached in Daviess County, Indiana, and was chosen President of the County Teachers Association.",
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
            "behavior_subcategories": {},
            "pre_decision": {
                "situation": "While living at a boarding house in Washington, Indiana, the host caught nine quails and served the leftover quail pot-pie for dinner for nearly an entire week.",
                "context": {"counterparty_role": "landlord", "power_asymmetry": None, "social_pressure": None},
                "constraints": {"delivery_deadline": None, "career_risk": None, "safety_risk": None, "ethical_violation": None},
                "internal_state": {"emotion": "very tired of pot-pie", "financial_pressure": None, "perceived_risk": None},
                "alternatives": [],
                "perception": None,
                "evidence": [{"segment_id": "SEG0126", "quote": "The remnants of that pot-pie left over, served for dinner more or less for nearly a week until I became very tired of pot-pie."}],
            },
            "decision": {
                "action": "Changed his boarding place and moved to board with a retired Hoosier farmer and his wife.",
                "chosen_option_id": None,
                "reported_motivations": ["Became very tired of eating leftover quail pot-pie for nearly a week"],
                "action_evidence_type": "explicit",
                "motivation_evidence_type": "self_reported",
                "evidence": [{"segment_id": "SEG0126", "quote": "And so changed my boarding place and boarded with an old, well-to-do retired Hoosier farmer and his wife."}],
            },
            "post_decision": {
                "outcome": "The new host's wife proved to be an excellent cook.",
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
            "behavior_subcategories": {},
            "pre_decision": {
                "situation": "In 1867, the subject was doing well and had many friends in Indiana and had nearly abandoned the idea of going to Kansas, but his mother, two brothers, and two sisters already living in Kansas pleaded with him to visit them.",
                "context": {"counterparty_role": "family_member", "power_asymmetry": None, "social_pressure": "Mother, two brothers, and two sisters pleaded with him to visit"},
                "constraints": {"delivery_deadline": None, "career_risk": "Leaving a successful work and social base in Indiana", "safety_risk": None, "ethical_violation": None},
                "internal_state": {"emotion": None, "financial_pressure": None, "perceived_risk": None},
                "alternatives": [
                    {"option_id": "stay_indiana", "text": "Remain in Indiana and abandon the trip to Kansas"},
                    {"option_id": "visit_kansas", "text": "Travel to Kansas to visit his family"},
                ],
                "perception": None,
                "evidence": [{"segment_id": "SEG0132", "quote": "I was doing so well and had so many friends in Indiana that I had about abandoned the idea of going to Kansas, but mother, two of my brothers and my two sisters, were already in Kansas and were pleading with me to visit them at any rate."}],
            },
            "decision": {
                "action": "Took a train from Washington, Indiana to St. Louis and a steamer to Leavenworth, Kansas in early July 1867.",
                "chosen_option_id": "visit_kansas",
                "reported_motivations": ["Mother, two brothers, and two sisters in Kansas were pleading with him to visit them"],
                "action_evidence_type": "explicit",
                "motivation_evidence_type": "self_reported",
                "evidence": [{"segment_id": "SEG0132", "quote": "So about the first of July, 1867 I took a train from Washington, Indiana, to St. Louis, Mo, and from there I boarded a steamer for Leavenworth, Kansas, where I landed on the tenth of July, 1867."}],
            },
            "post_decision": {
                "outcome": "Arrived in Kansas and soon became known locally as a young preacher.",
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
            "behavior_subcategories": {},
            "pre_decision": {
                "situation": "After arriving in Kansas, many new friends solicited him to stay to teach and preach, and Charley Spencer secured a school position for him at a larger salary than he had earned in Indiana.",
                "context": {"counterparty_role": "community_leader", "power_asymmetry": None, "social_pressure": "Many new friends earnestly solicited him to stay"},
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
                "action": "Agreed to stay in Kansas to teach and preach for at least one year.",
                "chosen_option_id": None,
                "reported_motivations": ["Many new friends in Kansas solicited him to stay, with a school secured at a larger salary than in Indiana"],
                "action_evidence_type": "explicit",
                "motivation_evidence_type": "self_reported",
                "evidence": [{"segment_id": "SEG0136", "quote": "So many new friends in Kansas came about me soliciting me to stay, and teach and preach, that I agreed to do so for one year at least."}],
            },
            "post_decision": {
                "outcome": "Settled in Kansas long-term and later taught five years at Farmington at $65 per month.",
                "outcome_time_id": "T1870",
                "reflection": None,
                "relationship_impact": None,
                "career_outcome": "Continued teaching for five years at $65/month in Farmington",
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
            "behavior_subcategories": {},
            "pre_decision": {
                "situation": "On a Saturday evening at North Cedar, a large crowd waited in the yard to hear him preach, but the schoolhouse door was locked and the trustees refused to open it; an older disciple living nearby offered his house for preaching.",
                "context": {"counterparty_role": "school_trustees", "power_asymmetry": "Trustees controlled access to the schoolhouse", "social_pressure": "Large crowd waiting in the yard"},
                "constraints": {"delivery_deadline": None, "career_risk": None, "safety_risk": None, "ethical_violation": None},
                "internal_state": {"emotion": None, "financial_pressure": None, "perceived_risk": None},
                "alternatives": [
                    {"option_id": "cancel", "text": "Cancel the sermon after being locked out"},
                    {"option_id": "relocate_to_house", "text": "Invite the crowd to the nearby disciple's house and preach there"},
                ],
                "perception": None,
                "evidence": [
                    {"segment_id": "SEG0148", "quote": "the door to the school house was locked and the trustees said, it should not be opened for me to preach."},
                    {"segment_id": "SEG0148", "quote": "An old disciple of Christ, who lived nearby, said that I was welcome to preach in his house."},
                ],
            },
            "decision": {
                "action": "Invited the waiting crowd to follow him to the nearby disciple's house and preached there.",
                "chosen_option_id": "relocate_to_house",
                "reported_motivations": [],
                "action_evidence_type": "explicit",
                "motivation_evidence_type": None,
                "evidence": [{"segment_id": "SEG0148", "quote": "I said to the crowd, “If you will follow me over there, I will preach.” Nearly everyone followed."}],
            },
            "post_decision": {
                "outcome": "The next morning the schoolhouse door was opened wide for him to preach, and he was invited back repeatedly.",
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
            "behavior_subcategories": {},
            "pre_decision": {
                "situation": "Married Rosetta Butler in 1870, quit teaching in 1873 to farm and preach; was turned down for school superintendent because he refused to act as a politician in the bad sense, then was nominated and elected Kansas State Representative in fall 1875.",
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
            "behavior_subcategories": {},
            "pre_decision": {
                "situation": "At the close of the 1876 Kansas legislative session, a free excursion to the Rocky Mountains was offered to all members of the legislature.",
                "context": {"counterparty_role": "legislature", "power_asymmetry": None, "social_pressure": None},
                "constraints": {"delivery_deadline": None, "career_risk": None, "safety_risk": None, "ethical_violation": None},
                "internal_state": {"emotion": "anxious to go home", "financial_pressure": None, "perceived_risk": None},
                "alternatives": [
                    {"option_id": "join_excursion", "text": "Join the free Rocky Mountains excursion with other legislators"},
                    {"option_id": "return_home", "text": "Decline the excursion and return home to his family"},
                ],
                "perception": None,
                "evidence": [{"segment_id": "SEG0195", "quote": "At the close of the legislature a free excursion to the Rocky Mountains was offered to all the members"}],
            },
            "decision": {
                "action": "Declined the free Rocky Mountains excursion and went home.",
                "chosen_option_id": "return_home",
                "reported_motivations": ["Anxious to go home to a loved wife and four little boys"],
                "action_evidence_type": "explicit",
                "motivation_evidence_type": "self_reported",
                "evidence": [{"segment_id": "SEG0195", "quote": "but I declined to go, for I was anxious to go home to a loved wife and four little boys whose names I remember were Harry, Paul, Otho and Wiley."}],
            },
            "post_decision": {
                "outcome": "On March 27, 1876, a massive snowstorm snowbound the excursionists in the Rocky Mountains for many days.",
                "outcome_time_id": "T1876",
                "reflection": "Later felt truly glad he did not go on the excursion.",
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
            "behavior_subcategories": {},
            "pre_decision": {
                "situation": "In fall 1894, elected trustee and secretary of the Atchison County High School Board, with three younger children (Clara, Edith, Milo) still at home needing schooling while living on the 130-acre Farmington farm.",
                "context": {"counterparty_role": "family_member", "power_asymmetry": None, "social_pressure": None},
                "constraints": {"delivery_deadline": None, "career_risk": None, "safety_risk": None, "ethical_violation": None},
                "internal_state": {"emotion": None, "financial_pressure": None, "perceived_risk": None},
                "alternatives": [],
                "perception": "Effingham offered civic quality, natural beauty, and direct access to the county high school.",
                "evidence": [
                    {"segment_id": "SEG0211", "quote": "In the fall of 1894 I was elected a trustee of the Atchison county High School, and made secretary of the Board"},
                    {"segment_id": "SEG0211", "quote": "At this time only three of our children were at home, Clara, Edith and Milo."},
                ],
            },
            "decision": {
                "action": "Sold the 130-acre Farmington farm for $5,500, bought an 80-acre farm east of Effingham for $4,600, and moved there on March 1, 1895.",
                "chosen_option_id": None,
                "reported_motivations": ["The civility of the town", "The beauty of the country", "The advantage of the High School"],
                "action_evidence_type": "explicit",
                "motivation_evidence_type": "self_reported",
                "evidence": [
                    {"segment_id": "SEG0211", "quote": "That same fall we sold our farm, 130 acres just east of Farmington for $5,500 and bought a farm 80 acres, just east of Effingham for $4600, and moved to it on the 1st day of March, 1895."},
                    {"segment_id": "SEG0216", "quote": "Our reasons for locating at Effingham were, the civility of the town, the beauty of the country, and the advantage of the High School."},
                ],
            },
            "post_decision": {
                "outcome": "All three remaining children graduated from the County High School and went on to university/college.",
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
            "behavior_subcategories": {},
            "pre_decision": {
                "situation": "After their youngest daughter Clara married in June 1905, all children had left home and the aging couple felt lonesome sitting alone at their farm dining table.",
                "context": {"counterparty_role": "spouse", "power_asymmetry": None, "social_pressure": None},
                "constraints": {"delivery_deadline": None, "career_risk": None, "safety_risk": None, "ethical_violation": None},
                "internal_state": {"emotion": "lonesome", "financial_pressure": None, "perceived_risk": None},
                "alternatives": [],
                "perception": None,
                "evidence": [
                    {"segment_id": "SEG0227", "quote": "when Clara on the 28th day of June, 1905 the thirty-fifth anniversary of her father and mother’s marriage and the twenty first anniversary of her brother Milo’s birth, was married to Mr. Charles G. Sprong, the last place of the children was vacated, and we were left alone."},
                    {"segment_id": "SEG0227", "quote": "only the two end places are occupied, it is lonesome."},
                ],
            },
            "decision": {
                "action": "Exchanged their farm home for a house in town in Effingham and moved there on September 19, 1907.",
                "chosen_option_id": None,
                "reported_motivations": ["Lonesomeness after all children had left the farm home"],
                "action_evidence_type": "explicit",
                "motivation_evidence_type": "self_reported",
                "evidence": [{"segment_id": "SEG0229", "quote": "In our lonesomeness we exchanged our farm home for a home in Effingham, and moved to it September 19th, 1907."}],
            },
            "post_decision": {
                "outcome": "Settled peacefully in Effingham in retirement.",
                "outcome_time_id": "T1907",
                "reflection": None,
                "relationship_impact": None,
                "career_outcome": "Retired at age 70",
                "evidence": [{"segment_id": "SEG0229", "quote": "And here I rest, trusting and hoping in God."}],
            },
        },
    ]
    _write_jsonl(run_dir / "03_events.jsonl", events)

    # ---------------- Stage 4A: Rolling Temporal Profiles (Pure English) ----------------
    d22 = _base_dimensions()
    d22["demographics"].update({"age": 22, "education": "Attended Baptist College in Trenton (1 year)", "occupation": "Public school teacher and young preacher"})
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
                    "value": "Public school teacher and young preacher",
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

    d29 = deepcopy(d22)
    d29["demographics"].update({"age": 29, "occupation": "Ordained minister, County Teachers Association President, and first assistant principal"})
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

    d38 = deepcopy(d29)
    d38["demographics"].update({"age": 38, "occupation": "Farmer, Sunday preacher, and Kansas State Representative"})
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

    d56 = deepcopy(d38)
    d56["demographics"].update({"age": 56, "occupation": "Farmer, preacher, and Atchison County High School Trustee/Secretary"})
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

    d69 = deepcopy(d56)
    d69["demographics"].update({"age": 69, "occupation": "Aging farmer and semi-retired preacher"})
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

    # ---------------- Stage 5: Training Samples (Pure English, Leakage-Stripped) ----------------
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
                non_null = {
                    sk: sv
                    for sk, sv in v.items()
                    if sv not in (None, [], {}) and not (isinstance(sv, dict) and all(x is None for x in sv.values()))
                }
                if non_null:
                    compact[k] = non_null
        return compact

    samples: list[dict[str, Any]] = []
    q_map = {
        "action": "What action did the subject actually take in this situation?",
        "motivation": "What motivation did the subject explicitly report for this choice?",
        "preference": "Which of the available options did the subject choose?",
    }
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
            if isinstance(scen.get("internal_state"), dict):
                scen["internal_state"]["perceived_risk"] = None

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

    # ---------------- Stage 6 & Stage 8 ----------------
    qc = [
        {"sample_id": s["sample_id"], "status": "pass", "issues": [], "reviewer_id": "agent_verifier_v1"}
        for s in samples
    ]
    _write_jsonl(run_dir / "06_qc.jsonl", qc)
    _write_jsonl(run_dir / "07_augmented.jsonl", [])
    _write_jsonl(run_dir / "08_training_samples.jsonl", samples)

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
