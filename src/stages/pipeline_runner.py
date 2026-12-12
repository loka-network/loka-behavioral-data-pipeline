"""Automated Stage 2 -> Stage 8 pipeline runner powered by hot-reloadable LLM config."""

from __future__ import annotations

import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from copy import deepcopy
from pathlib import Path
from typing import Any, Callable

from src.llm.client import LLMClient, load_llm_config
from src.schemas.constants import BEHAVIOR_TAXONOMY, STAGE_FILES
from src.schemas.validators import validate_run_dir
from src.screener.scanner import resolve_book_subject_and_mode
from src.stages.stage0_1 import _CHAPTER_LINE_RE, _FRONTMATTER_HEADING_RE, _FRONTMATTER_TEXT_RE

ProgressCallback = Callable[[str, int, str], None]

_POSTHUMOUS_LEAK_RE = re.compile(
    r"\b(at the time of his death|at the time of her death|after his death|after her death|"
    r"after burr'?s death|compiled this memoir|co-compiler|editor of the memorial volume|"
    r"frontispiece|table of contents|her body was opened|autopsy|manuscript at death|"
    r"the author of this autobiography is|the autobiography which this book contains)\b",
    re.I,
)


def _is_seg_frontmatter(seg: dict[str, Any], has_real_chapters: bool) -> bool:
    if seg.get("is_frontmatter") is True:
        return True
    chap = str(seg.get("chapter") or "")
    text = str(seg.get("text") or "")
    p_idx = int(seg.get("paragraph") or 999)
    if chap == "Preface / Opening":
        if has_real_chapters and p_idx <= 15:
            return True
        if _FRONTMATTER_TEXT_RE.search(text):
            return True
        if text.count("...") >= 2 or re.search(r"\bCHAPTER\s+[IVXLCDM\d]+\b.*\b\d{1,3}\s*$", text, re.I):
            return True
        return False
    if _FRONTMATTER_HEADING_RE.match(chap):
        return True
    if p_idx <= 3 and _FRONTMATTER_TEXT_RE.search(text):
        return True
    return False


def _count_profile_fields(profile: dict[str, Any]) -> int:
    """Count non-empty leaf attributes in a compact sample input.profile."""
    cnt = 0
    for _k, v in (profile or {}).items():
        if isinstance(v, dict):
            for _sk, sv in v.items():
                if sv not in (None, [], {}):
                    cnt += 1
        elif v not in (None, [], {}):
            cnt += 1
    return cnt


def _is_cold_start_sample(sample: dict[str, Any]) -> bool:
    """Return True if a sample has no prior history or fewer than 2 non-empty profile attributes."""
    inp = sample.get("input") or {}
    hist = inp.get("history") or []
    prof = inp.get("profile") or {}
    return len(hist) == 0 or _count_profile_fields(prof) < 2


def _rule_check_sample_leakage(sample: dict[str, Any]) -> list[dict[str, str]]:
    """Deterministic anti-leakage guard for posthumous/editorial/TOC contamination."""
    issues: list[dict[str, str]] = []
    inp = sample.get("input") or {}
    hist_blob = json.dumps(inp.get("history") or [], ensure_ascii=False)
    prof_blob = json.dumps(inp.get("profile") or {}, ensure_ascii=False)
    out_blob = json.dumps(sample.get("output") or {}, ensure_ascii=False)

    m_h = _POSTHUMOUS_LEAK_RE.search(hist_blob)
    if m_h:
        issues.append(
            {
                "code": "future_leakage",
                "field": "input.history",
                "detail": f"Posthumous/editorial frontmatter phrase detected in history: '{m_h.group(0)}'",
            }
        )
    m_p = _POSTHUMOUS_LEAK_RE.search(prof_blob)
    if m_p:
        issues.append(
            {
                "code": "future_leakage",
                "field": "input.profile",
                "detail": f"Posthumous/editorial frontmatter phrase detected in profile: '{m_p.group(0)}'",
            }
        )
    if re.search(r"\b(autopsy|body was opened|compiled this memoir)\b", out_blob, re.I):
        issues.append(
            {
                "code": "wrong_subject",
                "field": "output.value",
                "detail": "Output models posthumous event or editorial compilation rather than subject's living decision.",
            }
        )
    return issues

_PUNCT_TRANS = str.maketrans(
    {
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2013": "-",
        "\u2014": "-",
        "\u00a0": " ",
    }
)

# Exact schema whitelist for Stage 4A (excluding standardized numeric Big Five scores)
ALLOWED_PROFILE_KEYS: dict[str, str] = {
    "demographics.sex": "explicit sex/gender of subject (e.g. 'male', 'female')",
    "demographics.location": "current residence, region, or birthplace context up to cutoff",
    "demographics.background": "family origin, social class, upbringing, or religious/cultural roots",
    "demographics.education": "education level, schools, teachers, or self-study up to cutoff",
    "demographics.occupation": "current occupation, vocation, or primary role up to cutoff",
    "personality.temperament": "recurring baseline temperament (e.g. calm, earnest, reserved, energetic)",
    "personality.sociability": "recurring social orientation (e.g. reserved, warm, seeks fellowship, solitary)",
    "personality.conscientiousness_style": "recurring habits of diligence, persistence, duty, or discipline",
    "personality.openness_style": "recurring intellectual curiosity, love of reading/learning, or openness to new places",
    "personality.impulsivity": "habitual impulsivity tendency (only if evidenced across patterns or self-generalization)",
    "personality.self_control": "habitual self-control, restraint, or discipline pattern",
    "moral_values.integrity": "honesty, ethical principles, refusal to compromise morals",
    "moral_values.fairness": "standards of fairness or justice",
    "moral_values.loyalty": "loyalty to people, causes, or commitments",
    "moral_values.responsibility": "sense of duty and taking responsibility",
    "moral_values.rule_orientation": "adherence to rules, laws, or religious/moral codes",
    "personal_values.freedom": "value placed on independence or autonomy",
    "personal_values.achievement": "drive for accomplishment, mastery, or self-improvement",
    "personal_values.security": "value placed on safety or stability",
    "personal_values.family": "importance of family in decisions",
    "personal_values.wealth": "attitude toward money or wealth",
    "personal_values.status": "attitude toward prestige, honor, or public standing",
    "cognitive_style.analytical": "habitual analytical, systematic, or logical reasoning",
    "cognitive_style.intuitive": "reliance on intuition, instinct, or gut conviction",
    "cognitive_style.independent_judgment": "forming independent views despite authority or convention",
    "cognitive_style.cognitive_flexibility": "willingness to revise beliefs or adapt plans when circumstances change",
    "risk_preferences.financial": "financial risk tolerance or aversion",
    "risk_preferences.career": "career risk tolerance or willingness to relocate/switch jobs",
    "risk_preferences.social": "willingness to take social/reputational risks",
    "risk_preferences.physical": "attitude toward physical danger or hardship",
    "social_preferences.trust": "tendency to trust or be cautious with others",
    "social_preferences.cooperation": "preference for collaboration or mutual aid",
    "social_preferences.competition": "attitude toward rivalry or standing out against peers",
    "decision_style.decision_speed": "typical pace of making decisions (deliberate vs decisive/quick)",
    "decision_style.information_need": "need for study, advice, or verification before deciding",
    "decision_style.loss_aversion": "sensitivity to losses, setbacks, or giving up security",
    "decision_style.time_preference": "long-term patience vs immediate gratification",
    "conflict_style.avoidance": "tendency to step back or avoid confrontation",
    "conflict_style.compromise": "tendency to seek middle ground in disputes",
    "conflict_style.cooperation": "handling disagreements collaboratively",
    "conflict_style.competition": "standing firm or asserting own position in conflict",
    "conflict_style.submission": "deferring to authority, elders, or social hierarchy",
    "emotional_patterns.stress_sensitivity": "typical reaction to pressure or uncertainty",
    "emotional_patterns.emotion_regulation": "how subject regulates strong emotions",
    "emotional_patterns.coping_with_setbacks": "how subject copes with loss, war, or failure (resilience)",
    "motivations.intrinsic": "persistent internal calling, curiosity, or moral/spiritual drive",
    "motivations.extrinsic": "external incentives (income, recognition, duty to family) that motivate subject",
    "motivations.achievement": "ambition or desire for distinction and competence",
    "life_goals.career": "stated career or vocational goal at this life stage",
    "life_goals.family": "stated family goal at this life stage",
    "life_goals.financial": "stated financial goal at this life stage",
    "socioeconomic_state.income": "stated salary, allowance, or income up to cutoff",
    "socioeconomic_state.assets": "property, farm, inheritance, or assets owned up to cutoff",
    "socioeconomic_state.debt": "debts or financial obligations up to cutoff",
    "socioeconomic_state.financial_pressure": "ongoing financial burden or scarcity up to cutoff",
    "social_relationships.family": "family structure, parents/siblings dynamics, and obligations up to cutoff",
    "social_relationships.intimate": "marital or romantic relationship status up to cutoff",
    "social_relationships.workplace": "mentors, patrons, colleagues, or community support relationships",
    "behavioral_patterns.conditional_rules": "list of {condition, response} habitual rules describing how subject typically responds in recurring situations",
}


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def _empty_dimensions() -> dict[str, Any]:
    return {
        "demographics": {
            "age": None,
            "sex": None,
            "location": None,
            "background": None,
            "education": None,
            "occupation": None,
        },
        "personality": {
            "big_five": {
                "openness": None,
                "conscientiousness": None,
                "extraversion": None,
                "agreeableness": None,
                "neuroticism": None,
            },
            "temperament": None,
            "sociability": None,
            "conscientiousness_style": None,
            "openness_style": None,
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


def _norm_with_index_map(text: str) -> tuple[str, list[int]]:
    norm_chars: list[str] = []
    idx_map: list[int] = []
    prev_space = False
    for idx, ch in enumerate(text.translate(_PUNCT_TRANS)):
        if ch.isspace():
            if not prev_space and norm_chars:
                norm_chars.append(" ")
                idx_map.append(idx)
            prev_space = True
        else:
            norm_chars.append(ch.lower())
            idx_map.append(idx)
            prev_space = False
    return "".join(norm_chars).strip(), idx_map


def _snap_verbatim_quote(quote: str, seg_text: str) -> str | None:
    q = quote.strip()
    if len(q) >= 2 and q[0] == q[-1] and q[0] in ('"', "'"):
        q = q[1:-1].strip()
    if not q:
        return None
    if q in seg_text:
        return q
    norm_seg, idx_map = _norm_with_index_map(seg_text)
    norm_q, _ = _norm_with_index_map(q)
    if not norm_q:
        return None
    pos = norm_seg.find(norm_q)
    if pos >= 0 and pos + len(norm_q) <= len(idx_map):
        orig_start = idx_map[pos]
        orig_end = idx_map[pos + len(norm_q) - 1] + 1
        snapped = seg_text[orig_start:orig_end]
        if snapped and snapped in seg_text:
            return snapped
    return None


def _filter_verbatim_evidence(
    ev_list: Any,
    seg_map: dict[str, str],
    fallback_seg_ids: list[str] | None = None,
) -> list[dict[str, str]]:
    if not isinstance(ev_list, list):
        return []
    out: list[dict[str, str]] = []
    for item in ev_list:
        if not isinstance(item, dict):
            continue
        sid = str(item.get("segment_id") or "").strip()
        quote = str(item.get("quote") or "").strip()
        if not quote:
            continue
        if sid in seg_map:
            snapped = _snap_verbatim_quote(quote, seg_map[sid])
            if snapped:
                out.append({"segment_id": sid, "quote": snapped})
                continue
        for alt_sid in (fallback_seg_ids or []):
            if alt_sid in seg_map:
                snapped = _snap_verbatim_quote(quote, seg_map[alt_sid])
                if snapped:
                    out.append({"segment_id": alt_sid, "quote": snapped})
                    break
    return out


def _set_nested(d: dict[str, Any], dotted_path: str, value: Any) -> bool:
    parts = dotted_path.split(".")
    cur: Any = d
    for p in parts[:-1]:
        if not isinstance(cur, dict) or p not in cur or not isinstance(cur[p], dict):
            return False
        cur = cur[p]
    if isinstance(cur, dict) and parts[-1] in cur:
        cur[parts[-1]] = value
        return True
    return False


def _get_nested(d: dict[str, Any], dotted_path: str) -> Any:
    cur: Any = d
    for p in dotted_path.split("."):
        if not isinstance(cur, dict) or p not in cur:
            return None
        cur = cur[p]
    return cur


def _extract_year(date_str: Any) -> int | None:
    if not isinstance(date_str, str):
        return None
    m = re.search(r"\b(1[6-9]\d{2}|20[0-2]\d)\b", date_str)
    return int(m.group(1)) if m else None


def _derive_age(event_time: dict[str, Any], explicit_age: Any, birth_year: int | None) -> dict[str, Any] | None:
    if isinstance(explicit_age, dict) and isinstance(explicit_age.get("min"), int) and explicit_age["min"] >= 0:
        return {
            "min": explicit_age["min"],
            "max": explicit_age["max"] if isinstance(explicit_age.get("max"), int) else explicit_age["min"],
            "basis": explicit_age.get("basis") if explicit_age.get("basis") in ("explicit", "derived") else "explicit",
        }
    if birth_year:
        y_start = _extract_year(event_time.get("start"))
        y_end = _extract_year(event_time.get("end")) or y_start
        if y_start and 0 <= (y_start - birth_year) <= 110:
            a_min = max(0, y_start - birth_year)
            a_max = max(a_min, (y_end - birth_year) if y_end else a_min)
            return {"min": a_min, "max": a_max, "basis": "derived"}
    return None


_PROFILE_SIGNAL_RE = re.compile(
    r"\b(teach|teacher|preach|preacher|farmer|farm|salary|dollars|married|wife|husband|children|sons|daughter|"
    r"college|school|graduated|ordained|elected|trustee|habit|custom|always|never|principle|honest|politician|"
    r"goal|purpose|regret|hope|bible|church|temperance|home|family|income|sold|bought)\b",
    re.I,
)


def _seg_order(seg_id: str) -> int:
    m = re.search(r"(\d+)", seg_id)
    return int(m.group(1)) if m else 999999


def _format_chunk(segs: list[dict[str, Any]]) -> str:
    lines: list[str] = []
    for s in segs:
        role = f" [{s.get('speaker_name')} / {s.get('speaker_role')}]" if s.get("speaker_name") else ""
        lines.append(f"[{s['segment_id']}]{role}: {s['text'][:1200]}")
    return "\n\n".join(lines)


def run_stages_2_to_8(
    run_id: str,
    runs_root: Path,
    progress_cb: ProgressCallback | None = None,
) -> dict[str, Any]:
    """Run automated Stage 2 -> Stage 8 for an ingested run_id using current LLM config."""

    def report(stage: str, pct: int, msg: str) -> None:
        if progress_cb:
            progress_cb(stage, pct, msg)

    run_dir = runs_root / run_id
    src_path = run_dir / STAGE_FILES["stage_0"]
    seg_path = run_dir / STAGE_FILES["stage_1"]
    if not src_path.exists() or not seg_path.exists():
        raise FileNotFoundError(f"Run '{run_id}' must complete Stage 0-1 before running Stage 2-8.")

    cfg = load_llm_config(runs_root)
    client = LLMClient(cfg)

    source = _read_json(src_path)
    person_id = source["subject"]["person_id"]
    src_meta = source.get("source") or {}
    raw_title = str(source.get("title") or "")
    raw_display = str(source["subject"].get("display_name") or "")
    narrative_mode = src_meta.get("narrative_mode")
    compiler_or_author = src_meta.get("compiler_or_author")
    if not narrative_mode and src_meta.get("type") != "interview":
        r_subj, r_mode, r_comp = resolve_book_subject_and_mode(raw_title, raw_display)
        narrative_mode = r_mode
        compiler_or_author = r_comp
        if r_mode == "third_person_or_compiled" and r_subj and r_subj != raw_display:
            raw_display = r_subj
            source["subject"]["display_name"] = r_subj
        src_meta["narrative_mode"] = narrative_mode
        src_meta["compiler_or_author"] = compiler_or_author
        source["source"] = src_meta
        _write_json(src_path, source)

    subject_name = raw_display or person_id
    lang = src_meta.get("language") or "en"
    lang_rule = (
        "Write ALL extracted descriptions, actions, motivations, and stage names in pure English (matching the source)."
        if lang.lower().startswith("en")
        else "Write ALL extracted descriptions, actions, motivations, and stage names in pure Chinese (matching the source)."
    )
    if narrative_mode == "third_person_or_compiled":
        comp_note = f" by {compiler_or_author}" if compiler_or_author else " by a biographer or family member"
        subject_guard_rule = (
            f" THIRD-PERSON / COMPILED BIOGRAPHY MODE: This book was written or compiled{comp_note} about the MAIN SUBJECT '{subject_name}'. "
            f"Extract ONLY events, decisions, history, and personality/profile traits of '{subject_name}' "
            f"(whether described in third person as 'he/she/my father/{subject_name}' OR in first person 'I' inside quoted diaries/letters written by {subject_name}). "
            f"STRICTLY IGNORE the compiler/biographer's own actions or traits (e.g. compiling/editing the memoir, writing the preface, sibling collaboration). "
            f"NEVER include {subject_name}'s death or posthumous events in any pre-decision history or profile."
        )
    else:
        subject_guard_rule = ""

    all_segments = _read_jsonl(seg_path)
    seg_map = {s["segment_id"]: s["text"] for s in all_segments}
    has_real_chapters = any(bool(_CHAPTER_LINE_RE.match(str(s.get("chapter") or ""))) for s in all_segments)
    body_segments = [s for s in all_segments if not _is_seg_frontmatter(s, has_real_chapters)]
    segments = body_segments if len(body_segments) >= 5 else all_segments

    # ---------------- Stage 2.0: Extract Subject Identity Baseline (birth_year & sex) ----------------
    report("stage_2_0", 8, f"Stage 2.0：提取传主基础身份信息（出生年份、性别，模型：{cfg.extractor_model}）")
    birth_year: int | None = source["subject"].get("birth_year")
    subject_sex: str | None = None
    sex_evidence: list[dict[str, str]] = []
    opening_segs = segments[: min(20, len(segments))]
    opening_sids = [s["segment_id"] for s in opening_segs]
    try:
        id_res = client.chat_json(
            f"Extract the main subject's birth_year (4-digit int or null) and sex ('male'/'female'/null) ONLY if explicitly supported.{subject_guard_rule} {lang_rule} Return ONLY JSON.",
            f"Subject: {subject_name}\nReturn JSON: {{\"birth_year\": int_or_null, \"sex\": \"male|female|null\", \"sex_evidence\": [{{\"segment_id\": \"SEG...\", \"quote\": \"exact substring\"}}]}}\n\nSEGMENTS:\n{_format_chunk(opening_segs)}",
            model=cfg.extractor_model,
            max_tokens=1024,
        )
        if isinstance(id_res, dict):
            if isinstance(id_res.get("birth_year"), int) and 1500 <= id_res["birth_year"] <= 2025:
                birth_year = id_res["birth_year"]
                source["subject"]["birth_year"] = birth_year
                _write_json(src_path, source)
            if id_res.get("sex") in ("male", "female"):
                ev_sex = _filter_verbatim_evidence(id_res.get("sex_evidence"), seg_map, opening_sids)
                if ev_sex:
                    subject_sex = id_res["sex"]
                    sex_evidence = ev_sex
    except Exception:
        pass

    # ---------------- Stage 2 & Stage 3: Chunked Timeline + Event Extraction ----------------
    chunks: list[list[dict[str, Any]]] = [
        segments[i : i + cfg.chunk_size] for i in range(0, len(segments), cfg.chunk_size)
    ]
    if len(chunks) > cfg.max_chunks:
        step = len(chunks) / cfg.max_chunks
        chunks = [chunks[int(i * step)] for i in range(cfg.max_chunks)]

    all_mentions: list[dict[str, Any]] = []
    all_events: list[dict[str, Any]] = []
    chunk_errors: list[str] = []
    time_counter = 0
    event_counter = 0
    allowed_cats = list(BEHAVIOR_TAXONOMY.keys())

    sys_s23 = (
        "You are a strict behavioral data extractor. Extract ONLY significant events where the MAIN SUBJECT "
        "personally experienced a major milestone or made a real personal decision/action while alive. "
        "SKIP book titles, dedications, prefaces, editor introductions, tables of contents, compiling/publishing the memoir, "
        "the subject's own death/autopsy, and events primarily about OTHER people. "
        "Keep decision.action strictly to the choice/action itself (put consequences ONLY in post_decision.outcome). "
        "Write reported_motivations in consistent third-person phrasing. "
        "If a chunk has no qualifying events, return {\"events\": []}. "
        f"{subject_guard_rule} {lang_rule} Return ONLY valid JSON."
    )

    # Parallelize Stage 2-3 chunk extraction (4x faster while preserving deterministic chunk order)
    def _extract_chunk(idx_and_ch: tuple[int, list[dict[str, Any]]]) -> tuple[int, list[dict[str, Any]], str | None]:
        idx, ch = idx_and_ch
        user_prompt = (
            f"Main Subject: {subject_name} (person_id={person_id}, birth_year={birth_year})\n"
            f"Allowed behavior_categories: {json.dumps(allowed_cats)}\n\n"
            "From the segments below, extract ONLY high-signal chronological events (0 to 3 max; return empty list if none qualify):\n"
            "- Prioritize REAL DECISION events where the subject faced a choice/dilemma/request and took an explicit action.\n"
            "- Include major personal milestones (schooling, career start, marriage, relocation) as 'experience' for rolling history.\n"
            "- Every 'quote' MUST be copied verbatim from the matching segment_id.\n"
            "- Strictly separate pre_decision (before acting), decision (actual action & explicit motivation), and post_decision (outcome/reflection).\n"
            "- RICH CONTEXT REQUIREMENT: Write pre_decision.situation as 2-4 concrete, neutral sentences describing who is involved, the setting, what triggered the dilemma, and what is at stake (NEVER mention the subject's choice or outcome). Actively fill context, constraints, and internal_state with concise grounded values whenever supported by the text (only use null when the text truly gives no information).\n"
            "- DIVERSE QUESTIONS & FORMATS: For decision events, create rich, varied training formats strictly grounded in the text (NEVER invent facts or leak outcomes):\n"
            "  * Provide 3-4 plausible pre-decision alternatives (opt_a..opt_d) whenever the subject faced a real choice.\n"
            "  * Vary action question phrasing naturally across 2nd-person roleplay ('You are ... at age X. Facing ..., what do you do?'), 3rd-person prediction, and direct decision framing.\n"
            "  * When a counterparty/social interaction exists, write a realistic 1-turn spoken prompt in questions.dialogue (from the counterparty addressing the subject) AND a concise, grounded 1st-person reply in decision.dialogue_response strictly faithful to decision.action and reported_motivations.\n"
            "  * When competing values/constraints exist (e.g. career vs family, safety vs duty), write questions.tradeoff asking which priority the subject chooses and why, AND a concise grounded decision.tradeoff_answer.\n\n"
            "Return JSON:\n"
            '{"events": [{\n'
            '  "event_time": {"start": "YYYY-MM-DD or YYYY-01-01 or null", "end": "YYYY-MM-DD or null", "precision": "day|month|year|range|unknown"},\n'
            '  "age": {"min": int, "max": int, "basis": "explicit|derived"} or null,\n'
            '  "time_source": "explicit_date|explicit_year|explicit_age|life_stage|relative_order|unknown",\n'
            '  "time_evidence": [{"segment_id": "SEG...", "quote": "exact substring"}],\n'
            '  "event_type": "decision|experience",\n'
            '  "domain": "workplace|family|education|finance|community",\n'
            '  "behavior_categories": ["..."],\n'
            '  "pre_decision": {\n'
            '    "situation": "2-4 rich neutral pre-decision sentences (setting, trigger, stakeholders, stakes; zero spoilers)",\n'
            '    "context": {"setting": "place/circumstance or null", "counterparty_role": "e.g. father/tutor/employer/official or null", "power_asymmetry": "e.g. high (father controls allowance) or null", "social_pressure": "e.g. family expectation / religious disapproval or null"},\n'
            '    "constraints": {"delivery_deadline": "time pressure or null", "career_risk": "career/vocational stake or null", "financial_risk": "money/livelihood stake or null", "safety_risk": "physical/health risk or null", "ethical_violation": "moral/religious/legal tension or null"},\n'
            '    "internal_state": {"emotion": "pre-decision feeling if stated or null", "financial_pressure": "money strain if stated or null", "perceived_risk": "what subject fears losing or null"},\n'
            '    "alternatives": [{"option_id": "opt_a", "text": "..."}, {"option_id": "opt_b", "text": "..."}, {"option_id": "opt_c", "text": "..."}],\n'
            '    "perception": null,\n'
            '    "questions": {\n'
            '      "action": "varied 2nd-person or 3rd-person prospective question for this specific dilemma",\n'
            '      "preference": "varied multiple-choice question (or null if <2 options)",\n'
            '      "dialogue": "realistic 1-turn spoken prompt from counterparty to subject asking how they respond (or null if no counterparty)",\n'
            '      "tradeoff": "question asking how subject weighs competing values/constraints here (or null if no clear tradeoff)",\n'
            '      "motivation": "specific question asking what core reason or concern drives the subject here"\n'
            '    },\n'
            '    "evidence": [{"segment_id": "SEG...", "quote": "exact substring"}]\n'
            '  },\n'
            '  "decision": {\n'
            '    "action": "explicit action taken by subject",\n'
            '    "chosen_option_id": null,\n'
            '    "reported_motivations": ["only if explicitly stated by subject"],\n'
            '    "dialogue_response": "concise 1st-person spoken reply strictly faithful to action & motivations (or null)",\n'
            '    "tradeoff_answer": "concise grounded statement of chosen priority & rationale (or null)",\n'
            '    "evidence": [{"segment_id": "SEG...", "quote": "exact substring"}]\n'
            '  } or null,\n'
            '  "post_decision": {\n'
            '    "outcome": null, "reflection": null,\n'
            '    "evidence": [{"segment_id": "SEG...", "quote": "exact substring"}]\n'
            '  } or null\n'
            "}]}\n\n"
            f"SEGMENTS:\n{_format_chunk(ch)}"
        )
        try:
            res = client.chat_json(sys_s23, user_prompt, model=cfg.extractor_model, max_tokens=8192)
            raw_events = res.get("events", []) if isinstance(res, dict) else []
            return idx, raw_events, None
        except Exception as e:
            return idx, [], f"chunk {idx}: {e}"

    chunk_results: dict[int, list[dict[str, Any]]] = {}
    if chunks:
        done_chunks = 0
        report("stage_2_3", 12, f"Stage 2–3：4 路并发抽取时间锚点与决策事件（0/{len(chunks)}，模型：{cfg.extractor_model}）")
        with ThreadPoolExecutor(max_workers=4) as pool:
            futs = {pool.submit(_extract_chunk, (idx, ch)): idx for idx, ch in enumerate(chunks, 1)}
            for fut in as_completed(futs):
                idx, raw_evs, err = fut.result()
                done_chunks += 1
                pct = 12 + int(36 * done_chunks / len(chunks))
                report("stage_2_3", pct, f"Stage 2–3：4 路并发抽取已完成 {done_chunks}/{len(chunks)} 分段（模型：{cfg.extractor_model}）")
                if err:
                    chunk_errors.append(err)
                else:
                    chunk_results[idx] = raw_evs

    for idx, ch in enumerate(chunks, 1):
        chunk_sids = [s["segment_id"] for s in ch]
        raw_events = chunk_results.get(idx, [])
        for re_ev in raw_events:
            if not isinstance(re_ev, dict):
                continue
            pre = re_ev.get("pre_decision") or {}
            pre_ev = _filter_verbatim_evidence(pre.get("evidence"), seg_map, chunk_sids)
            dec = re_ev.get("decision")
            dec_ev = _filter_verbatim_evidence(dec.get("evidence"), seg_map, chunk_sids) if isinstance(dec, dict) else []
            post = re_ev.get("post_decision")
            post_ev = _filter_verbatim_evidence(post.get("evidence"), seg_map, chunk_sids) if isinstance(post, dict) else []
            time_ev = _filter_verbatim_evidence(re_ev.get("time_evidence"), seg_map, chunk_sids) or pre_ev[:1] or dec_ev[:1]

            if not pre_ev and not dec_ev:
                continue

            time_counter += 1
            event_counter += 1
            tid = f"T{time_counter:03d}"
            eid = f"E{event_counter:03d}"

            et = re_ev.get("event_time") if isinstance(re_ev.get("event_time"), dict) else {}
            precision = et.get("precision") if et.get("precision") in ("day", "month", "year", "range", "unknown") else "unknown"
            tsrc = re_ev.get("time_source") if re_ev.get("time_source") in (
                "explicit_year", "explicit_date", "explicit_age", "life_stage", "relative_order", "unknown"
            ) else "unknown"
            et_start = et.get("start")
            et_end = et.get("end")
            # Regex fallback: if LLM missed an explicit 4-digit year in time_evidence, recover it
            if not _extract_year(et_start):
                for tev in time_ev:
                    y_hit = _extract_year(tev.get("quote"))
                    if y_hit and (birth_year is None or y_hit >= birth_year):
                        et_start = f"{y_hit}-01-01"
                        et_end = et_end or f"{y_hit}-12-31"
                        if precision == "unknown":
                            precision = "year"
                        if tsrc == "unknown":
                            tsrc = "explicit_year"
                        break
            event_time_clean = {"start": et_start, "end": et_end, "precision": precision}
            age_clean = _derive_age(event_time_clean, re_ev.get("age"), birth_year)

            all_mentions.append(
                {
                    "person_id": person_id,
                    "time_id": tid,
                    "event_time": event_time_clean,
                    "age": age_clean,
                    "reflection_time": None,
                    "record_time": None,
                    "time_source": tsrc,
                    "relative_before": [],
                    "evidence": time_ev,
                }
            )

            ev_type = "decision" if (re_ev.get("event_type") == "decision" and isinstance(dec, dict) and dec.get("action") and dec_ev) else "experience"
            cats = [c for c in (re_ev.get("behavior_categories") or []) if c in BEHAVIOR_TAXONOMY]

            alts_raw = pre.get("alternatives") if isinstance(pre.get("alternatives"), list) else []
            alts = [
                {"option_id": str(a.get("option_id")), "text": str(a.get("text"))}
                for a in alts_raw
                if isinstance(a, dict) and a.get("option_id") and a.get("text")
            ]
            chosen_id = dec.get("chosen_option_id") if isinstance(dec, dict) else None
            if chosen_id not in {a["option_id"] for a in alts}:
                chosen_id = None

            dec_clean = None
            if ev_type == "decision":
                mots = [str(m).strip() for m in (dec.get("reported_motivations") or []) if str(m).strip()]
                dlg_resp = str(dec.get("dialogue_response") or "").strip() or None
                trd_ans = str(dec.get("tradeoff_answer") or "").strip() or None
                dec_clean = {
                    "action": str(dec["action"]).strip(),
                    "chosen_option_id": chosen_id,
                    "reported_motivations": mots,
                    "dialogue_response": dlg_resp,
                    "tradeoff_answer": trd_ans,
                    "action_evidence_type": "explicit",
                    "motivation_evidence_type": "self_reported" if mots else None,
                    "evidence": dec_ev,
                }

            post_clean = None
            if isinstance(post, dict) and (post.get("outcome") or post.get("reflection")) and post_ev:
                post_clean = {
                    "outcome": post.get("outcome"),
                    "outcome_time_id": tid,
                    "reflection": post.get("reflection"),
                    "relationship_impact": None,
                    "career_outcome": None,
                    "evidence": post_ev,
                }

            raw_q = pre.get("questions") if isinstance(pre.get("questions"), dict) else {}
            clean_questions = {
                k: str(raw_q[k]).strip()
                for k in ("action", "preference", "motivation", "dialogue", "tradeoff")
                if raw_q.get(k) and str(raw_q[k]).strip()
            }

            all_events.append(
                {
                    "person_id": person_id,
                    "event_id": eid,
                    "time_id": tid,
                    "stage_id": "LS01",
                    "event_type": ev_type,
                    "domain": re_ev.get("domain") or "community",
                    "behavior_categories": cats,
                    "behavior_subcategories": {},
                    "pre_decision": {
                        "situation": str(pre.get("situation") or "").strip() or "Event from source text.",
                        "context": pre.get("context") if isinstance(pre.get("context"), dict) else {},
                        "constraints": pre.get("constraints") if isinstance(pre.get("constraints"), dict) else {},
                        "internal_state": pre.get("internal_state") if isinstance(pre.get("internal_state"), dict) else {},
                        "alternatives": alts,
                        "perception": pre.get("perception"),
                        "questions": clean_questions,
                        "evidence": pre_ev,
                    },
                    "decision": dec_clean,
                    "post_decision": post_clean,
                }
            )

    if not all_events and chunk_errors:
        raise RuntimeError(f"所有分段抽取均失败（{len(chunk_errors)}/{len(chunks)}），首个错误：{chunk_errors[0]}")

    # Chronological sort that keeps undated events anchored near their narrative neighbors
    # instead of pushing them after the final dated event (which caused future leakage!)
    def _effective_year(tm: dict[str, Any]) -> int | None:
        yr = _extract_year((tm.get("event_time") or {}).get("start"))
        if yr is not None:
            return yr
        ag = (tm.get("age") or {}).get("min") if isinstance(tm.get("age"), dict) else None
        if ag is not None and birth_year is not None:
            return birth_year + ag
        return None

    eff_years: list[int | None] = [_effective_year(tm) for tm in all_mentions]
    # Interpolate missing years from nearest preceding known year so undated events stay in place
    interpolated: list[float] = []
    last_known: float | None = None
    first_known = next((float(y) for y in eff_years if y is not None), 1900.0)
    for idx, y in enumerate(eff_years):
        if y is not None:
            last_known = float(y)
            interpolated.append(float(y))
        else:
            base = last_known if last_known is not None else first_known
            interpolated.append(base + 0.001 * (idx + 1))

    paired = sorted(
        [(i, ev, tm, interpolated[i]) for i, (ev, tm) in enumerate(zip(all_events, all_mentions))],
        key=lambda x: (x[3], x[0]),
    )
    all_events = [p[1] for p in paired]
    all_mentions = [p[2] for p in paired]

    for i in range(len(all_mentions) - 1):
        all_mentions[i]["relative_before"] = [all_mentions[i + 1]["time_id"]]

    # ---------------- Stage 2.5: Consolidate into 3-6 Clean Life Stages ----------------
    report("stage_2_consolidate", 50, "Stage 2：将全书事件归并为 3–6 个连续人生阶段")
    mentions_by_id = {m["time_id"]: m for m in all_mentions}
    life_stages: list[dict[str, Any]] = []
    if all_events:
        ev_brief = [
            {
                "event_id": e["event_id"],
                "time_id": e["time_id"],
                "year": _extract_year((mentions_by_id.get(e["time_id"]) or {}).get("event_time", {}).get("start")),
                "age": ((mentions_by_id.get(e["time_id"]) or {}).get("age") or {}).get("min"),
                "situation": e["pre_decision"]["situation"][:160],
            }
            for e in all_events
        ]
        try:
            ls_res = client.chat_json(
                f"Group the subject's chronological events into 3 to 5 broad, non-overlapping Life Stages (e.g. Childhood & Schooling, Early Career, Midlife & Family, Later Life). Do NOT create one stage per event. {lang_rule} Return ONLY JSON.",
                f"Events:\n{json.dumps(ev_brief, ensure_ascii=False)}\n\nReturn JSON: {{\"stages\": [{{\"name\": \"broad stage name\", \"event_ids\": [\"E001\", \"E002\"]}}]}}",
                model=cfg.extractor_model,
                max_tokens=2048,
            )
            raw_stages = (ls_res.get("stages") or []) if isinstance(ls_res, dict) else []
            ev_to_stage: dict[str, str] = {}
            for s_idx, rs in enumerate(raw_stages[:6], 1):
                if not isinstance(rs, dict) or not rs.get("name"):
                    continue
                eids = [eid for eid in (rs.get("event_ids") or []) if any(e["event_id"] == eid for e in all_events)]
                if not eids:
                    continue
                sid = f"LS{s_idx:02d}"
                matched_evs = [e for e in all_events if e["event_id"] in eids]
                tids = [e["time_id"] for e in matched_evs]
                ages = [
                    mentions_by_id[t]["age"]["min"]
                    for t in tids
                    if t in mentions_by_id and mentions_by_id[t].get("age")
                ]
                evs_quotes = []
                for e in matched_evs[:2]:
                    evs_quotes.extend(e["pre_decision"]["evidence"][:1])
                life_stages.append(
                    {
                        "person_id": person_id,
                        "stage_id": sid,
                        "name": str(rs["name"]).strip(),
                        "start_time_id": tids[0],
                        "end_time_id": None,
                        "age_range": {"min": min(ages) if ages else None, "max": max(ages) if ages else None},
                        "evidence": evs_quotes[:2],
                    }
                )
                for eid in eids:
                    ev_to_stage[eid] = sid
            # Link end_time_id of each stage to next stage's start_time_id
            for i in range(len(life_stages) - 1):
                life_stages[i]["end_time_id"] = life_stages[i + 1]["start_time_id"]
            if life_stages:
                default_sid = life_stages[0]["stage_id"]
                for e in all_events:
                    e["stage_id"] = ev_to_stage.get(e["event_id"], default_sid)
        except Exception:
            pass

    if not life_stages and all_events:
        life_stages.append(
            {
                "person_id": person_id,
                "stage_id": "LS01",
                "name": "Main Life Period",
                "start_time_id": all_mentions[0]["time_id"],
                "end_time_id": None,
                "age_range": {"min": None, "max": None},
                "evidence": all_mentions[0]["evidence"][:2],
            }
        )

    _write_jsonl(run_dir / STAGE_FILES["stage_2_mentions"], all_mentions)
    _write_jsonl(run_dir / STAGE_FILES["stage_2_stages"], life_stages)
    _write_jsonl(run_dir / STAGE_FILES["stage_3"], all_events)

    # ---------------- Stage 4A: Rolling Temporal Profiles (Strict Schema Whitelist + Inheritance) ----------------
    report("stage_4a", 55, f"Stage 4A：正在按决策截点滚动构建标准 15 维时序画像（模型：{cfg.extractor_model}）")
    profiles: list[dict[str, Any]] = []
    event_to_profile: dict[str, dict[str, Any]] = {}
    prev_dims = _empty_dimensions()
    prev_layers_by_key: dict[str, tuple[str, dict[str, Any]]] = {}
    prev_profile_id: str | None = None

    if subject_sex:
        prev_dims["demographics"]["sex"] = subject_sex
        prev_layers_by_key["demographics.sex"] = (
            "identity_attributes",
            {
                "key": "demographics.sex",
                "value": subject_sex,
                "evidence_type": "explicit_statement",
                "confidence": "high",
                "evidence_event_ids": [],
                "evidence": sex_evidence,
            },
        )

    # Pass 1: Factual life-stage & background keys (explicit_statement)
    fact_keys_list = [
        "demographics.location",
        "demographics.background",
        "demographics.education",
        "demographics.occupation",
        "social_relationships.family",
        "social_relationships.intimate",
        "social_relationships.workplace",
        "socioeconomic_state.assets",
        "socioeconomic_state.income",
        "socioeconomic_state.debt",
        "socioeconomic_state.financial_pressure",
        "life_goals.career",
        "life_goals.family",
        "life_goals.financial",
    ]
    fact_whitelist = (
        "demographics: location, background, education, occupation\n"
        "social_relationships: family, intimate, workplace\n"
        "socioeconomic_state: assets, income, debt, financial_pressure\n"
        "life_goals: career, family, financial"
    )

    # Pass 2: Behavioral disposition & personality reasoning keys (compact grouped list)
    trait_keys_list = [
        "personality.temperament",
        "personality.sociability",
        "personality.conscientiousness_style",
        "personality.openness_style",
        "personality.impulsivity",
        "personality.self_control",
        "cognitive_style.analytical",
        "cognitive_style.intuitive",
        "cognitive_style.independent_judgment",
        "cognitive_style.cognitive_flexibility",
        "decision_style.decision_speed",
        "decision_style.information_need",
        "decision_style.loss_aversion",
        "decision_style.time_preference",
        "conflict_style.avoidance",
        "conflict_style.compromise",
        "conflict_style.cooperation",
        "conflict_style.competition",
        "conflict_style.submission",
        "social_preferences.trust",
        "social_preferences.cooperation",
        "social_preferences.competition",
        "risk_preferences.career",
        "risk_preferences.financial",
        "risk_preferences.social",
        "risk_preferences.physical",
        "moral_values.integrity",
        "moral_values.fairness",
        "moral_values.loyalty",
        "moral_values.responsibility",
        "moral_values.rule_orientation",
        "personal_values.freedom",
        "personal_values.achievement",
        "personal_values.security",
        "personal_values.family",
        "personal_values.wealth",
        "personal_values.status",
        "emotional_patterns.stress_sensitivity",
        "emotional_patterns.emotion_regulation",
        "emotional_patterns.coping_with_setbacks",
        "motivations.intrinsic",
        "motivations.extrinsic",
        "motivations.achievement",
        "behavioral_patterns.conditional_rules",
    ]
    trait_whitelist = (
        "personality: temperament, sociability, conscientiousness_style, openness_style, impulsivity, self_control\n"
        "cognitive_style: analytical, intuitive, independent_judgment, cognitive_flexibility\n"
        "decision_style: decision_speed, information_need, loss_aversion, time_preference\n"
        "conflict_style: avoidance, compromise, cooperation, competition, submission\n"
        "social_preferences: trust, cooperation, competition\n"
        "risk_preferences: career, financial, social, physical\n"
        "moral_values: integrity, fairness, loyalty, responsibility, rule_orientation\n"
        "personal_values: freedom, achievement, security, family, wealth, status\n"
        "emotional_patterns: stress_sensitivity, emotion_regulation, coping_with_setbacks\n"
        "motivations: intrinsic, extrinsic, achievement\n"
        "behavioral_patterns: conditional_rules (value MUST be [{\"condition\": \"...\", \"response\": \"...\"}])"
    )

    sys_s4a_facts = (
        "You are a temporal profile builder. Extract or update factual life-stage attributes about the main subject "
        "STRICTLY from the provided pre-cutoff source segments using ONLY keys from ALLOWED KEYS. "
        "Every quote MUST be copied verbatim from SOURCE SEGMENTS. "
        f"{subject_guard_rule} {lang_rule} Return ONLY valid JSON."
    )
    sys_s4a_traits = (
        "You are a behavioral psychologist inferring stable personality traits, values, decision/conflict/risk styles, "
        "and conditional behavioral rules (how the subject typically acts in similar situations) STRICTLY from pre-cutoff history. "
        "CRITICAL ANTI-HALLUCINATION RULES:\n"
        "1. NEVER infer a stable personality trait from a single isolated mood or one-off reaction.\n"
        "2. Only emit a trait when supported by EITHER (a) recurring evidence across >= 2 prior events/segments OR "
        "(b) an explicit characterization by the subject or biographer (e.g. 'I always...', 'it was his habit...', 'my father never...', 'his principle was...').\n"
        "3. Use ONLY keys from ALLOWED TRAIT KEYS. Never invent numeric Big Five scores.\n"
        "4. Every quote MUST be copied verbatim from SOURCE SEGMENTS.\n"
        f"{subject_guard_rule} {lang_rule} Return ONLY valid JSON."
    )

    def _apply_profile_attrs(
        raw_attrs: Any,
        default_ev_type: str,
        dims: dict[str, Any],
        cur_layers_by_key: dict[str, tuple[str, dict[str, Any]]],
        changes: list[dict[str, Any]],
        prior_seg_map: dict[str, str],
        prior_seg_ids: list[str],
        hist_ids: list[str],
    ) -> None:
        if not isinstance(raw_attrs, list):
            return
        for attr in raw_attrs:
            if not isinstance(attr, dict):
                continue
            key = str(attr.get("key") or "").strip()
            val = attr.get("value")
            layer = attr.get("layer")
            if key not in ALLOWED_PROFILE_KEYS or val is None:
                continue
            if layer not in ("identity_attributes", "long_term_dispositions", "life_stage_attributes", "situational_states"):
                layer = "long_term_dispositions" if key in trait_keys_list else "life_stage_attributes"
            if key == "behavioral_patterns.conditional_rules":
                if not isinstance(val, list) or not all(isinstance(x, dict) and x.get("condition") and x.get("response") for x in val):
                    continue
            ev_clean = _filter_verbatim_evidence(attr.get("evidence"), prior_seg_map, prior_seg_ids)
            if not ev_clean:
                continue
            ev_type = attr.get("evidence_type")
            if ev_type not in ("explicit_statement", "behavior_inferred", "standardized_measurement", "self_confirmed"):
                ev_type = default_ev_type
            old_val = _get_nested(dims, key)
            if not _set_nested(dims, key, val):
                continue
            if old_val != val:
                changes.append({"field": key, "from": old_val, "to": val, "evidence": ev_clean})
            cur_layers_by_key[key] = (
                layer,
                {
                    "key": key,
                    "value": val,
                    "evidence_type": ev_type,
                    "confidence": attr.get("confidence") if attr.get("confidence") in ("high", "medium", "low") else "medium",
                    "evidence_event_ids": hist_ids[-4:],
                    "evidence": ev_clean,
                },
            )

    stage4a_errors: list[str] = []
    decision_indices = [i for i, e in enumerate(all_events) if e["event_type"] == "decision"]
    for d_idx, ev_pos in enumerate(decision_indices, 1):
        target_ev = all_events[ev_pos]
        tm = mentions_by_id.get(target_ev["time_id"]) or {}
        target_year = _extract_year((tm.get("event_time") or {}).get("start"))
        target_ev_sids = [
            x["segment_id"]
            for x in (target_ev["pre_decision"]["evidence"] + ((target_ev.get("decision") or {}).get("evidence") or []))
        ]
        target_min_ord = min((_seg_order(s) for s in target_ev_sids), default=999999)

        # Hard dual cutoff: prior events must be BOTH chronologically <= target_year AND narratively < target_min_ord
        prior_events = []
        for cand in all_events[:ev_pos]:
            ctm = mentions_by_id.get(cand["time_id"]) or {}
            cyr = _extract_year((ctm.get("event_time") or {}).get("start"))
            if target_year is not None and cyr is not None and cyr > target_year:
                continue
            cand_sids = [
                x["segment_id"]
                for x in (cand["pre_decision"]["evidence"] + ((cand.get("decision") or {}).get("evidence") or []))
            ]
            cand_min_ord = min((_seg_order(s) for s in cand_sids), default=999999)
            if cand_min_ord >= target_min_ord:
                continue
            prior_events.append(cand)
        hist_ids = [e["event_id"] for e in prior_events]

        # Select up to 6 profile-rich background segments strictly before target_min_ord
        bg_segs = [
            s
            for s in segments
            if _seg_order(s["segment_id"]) < target_min_ord and _PROFILE_SIGNAL_RE.search(s["text"])
        ]
        if len(bg_segs) > 6:
            step = len(bg_segs) / 6
            bg_segs = [bg_segs[int(i * step)] for i in range(6)]

        ev_sids_ordered = [
            x["segment_id"]
            for e in prior_events[-6:]
            for x in (e["pre_decision"]["evidence"][:1] + ((e.get("decision") or {}).get("evidence") or [])[:1])
        ]
        seen_sids: set[str] = set()
        source_segs_for_prompt: list[dict[str, str]] = []
        for sid in [s["segment_id"] for s in bg_segs] + ev_sids_ordered:
            if sid in seg_map and sid not in seen_sids and _seg_order(sid) < target_min_ord:
                seen_sids.add(sid)
                source_segs_for_prompt.append({"segment_id": sid, "text": seg_map[sid][:550]})
        source_segs_for_prompt = source_segs_for_prompt[:10]

        prior_seg_ids = [s["segment_id"] for s in source_segs_for_prompt]
        prior_seg_map = {s["segment_id"]: seg_map[s["segment_id"]] for s in source_segs_for_prompt}
        dims = deepcopy(prev_dims)
        cur_layers_by_key = deepcopy(prev_layers_by_key)
        dims["demographics"]["age"] = tm["age"]["min"] if tm.get("age") else None

        changes: list[dict[str, Any]] = []
        if source_segs_for_prompt:
            report(
                "stage_4a",
                55 + int(18 * d_idx / max(len(decision_indices), 1)),
                f"Stage 4A：构建截点事实与性格画像 {d_idx}/{len(decision_indices)}（目标事件 {target_ev['event_id']}）",
            )
            # Pass 1: Factual life-stage attributes
            p_facts = (
                f"Subject: {subject_name}. Cutoff: BEFORE {target_ev['event_id']}.\n"
                f"ALLOWED KEYS (use dot notation category.field):\n{fact_whitelist}\n\n"
                "Extract up to 12 detailed factual attributes from SOURCE SEGMENTS below (each quote must be a verbatim substring of its segment_id).\n"
                'Return JSON: {"attributes": [{"layer": "identity_attributes|life_stage_attributes|situational_states", '
                '"key": "category.field", "value": "concise specific string", "evidence_type": "explicit_statement", "confidence": "high|medium|low", '
                '"evidence": [{"segment_id": "SEG...", "quote": "verbatim substring"}]}]}\n\n'
                f"SOURCE SEGMENTS:\n{json.dumps(source_segs_for_prompt, ensure_ascii=False)}"
            )
            try:
                pres = client.chat_json(sys_s4a_facts, p_facts, model=cfg.extractor_model, max_tokens=8192)
                _apply_profile_attrs(
                    pres.get("attributes") if isinstance(pres, dict) else [],
                    "explicit_statement",
                    dims,
                    cur_layers_by_key,
                    changes,
                    prior_seg_map,
                    prior_seg_ids,
                    hist_ids,
                )
            except Exception as e:
                stage4a_errors.append(f"{target_ev['event_id']}(facts): {e}")

            # Pass 2: Personality, values, decision/conflict/risk style & conditional behavioral rules
            if len(prior_events) >= 1 or len(source_segs_for_prompt) >= 3:
                prior_actions_brief = [
                    {
                        "event_id": e["event_id"],
                        "situation": e["pre_decision"]["situation"][:220],
                        "action": (e.get("decision") or {}).get("action"),
                        "motivations": (e.get("decision") or {}).get("reported_motivations"),
                    }
                    for e in prior_events[-6:]
                ]
                p_traits = (
                    f"Subject: {subject_name}. Cutoff: BEFORE {target_ev['event_id']}.\n"
                    f"ALLOWED TRAIT KEYS (use dot notation category.field):\n{trait_whitelist}\n\n"
                    "Infer up to 12 detailed, well-grounded personality dispositions, cognitive/decision/conflict/risk/social styles, "
                    "values, emotional patterns, motivations, and behavioral_patterns.conditional_rules "
                    '(as [{"condition": "...", "response": "..."}]) that help predict how this person acts in new dilemmas.\n'
                    "Remember: Do NOT infer traits from one-off moods; cite verbatim quotes from SOURCE SEGMENTS.\n"
                    'Return JSON: {"attributes": [{"layer": "long_term_dispositions", '
                    '"key": "category.field", "value": "concise specific string or [{condition,response}]", '
                    '"evidence_type": "behavior_inferred|explicit_statement", "confidence": "high|medium|low", '
                    '"evidence": [{"segment_id": "SEG...", "quote": "verbatim substring"}]}]}\n\n'
                    f"PRIOR DECISIONS & EXPERIENCES (context only):\n{json.dumps(prior_actions_brief, ensure_ascii=False)}\n\n"
                    f"SOURCE SEGMENTS (copy quotes ONLY from here):\n{json.dumps(source_segs_for_prompt, ensure_ascii=False)}"
                )
                try:
                    tres = client.chat_json(sys_s4a_traits, p_traits, model=cfg.verifier_model, max_tokens=16384)
                    _apply_profile_attrs(
                        tres.get("attributes") if isinstance(tres, dict) else [],
                        "behavior_inferred",
                        dims,
                        cur_layers_by_key,
                        changes,
                        prior_seg_map,
                        prior_seg_ids,
                        hist_ids,
                    )
                except Exception as e:
                    stage4a_errors.append(f"{target_ev['event_id']}(traits): {e}")

        layers: dict[str, list[dict[str, Any]]] = {
            "identity_attributes": [],
            "long_term_dispositions": [],
            "life_stage_attributes": [],
            "situational_states": [],
        }
        for _k, (lname, item) in cur_layers_by_key.items():
            layers[lname].append(item)

        prof_obj = {
            "person_id": person_id,
            "profile_id": f"{person_id}_BEFORE_{target_ev['event_id']}",
            "stage_id": target_ev["stage_id"],
            "age": tm.get("age"),
            "cutoff": {"type": "before_event", "target_event_id": target_ev["event_id"], "time_id": target_ev["time_id"]},
            "history_event_ids": hist_ids,
            "previous_profile_id": prev_profile_id,
            "dimensions": dims,
            "layers": layers,
            "changes": changes,
        }
        profiles.append(prof_obj)
        event_to_profile[target_ev["event_id"]] = prof_obj
        prev_dims = deepcopy(dims)
        prev_layers_by_key = deepcopy(cur_layers_by_key)
        prev_profile_id = prof_obj["profile_id"]

    _write_jsonl(run_dir / STAGE_FILES["stage_4a"], profiles)

    # ---------------- Stage 4B & Stage 5: Deterministic Labels + Sample Assembly ----------------
    report("stage_4b_5", 76, "Stage 4B & 5：提取监督标签并组装防泄漏训练样本")
    labels: list[dict[str, Any]] = []
    decision_events = [e for e in all_events if e["event_type"] == "decision"]
    for ev in decision_events:
        eid = ev["event_id"]
        dec = ev["decision"]
        labels.append(
            {
                "person_id": person_id,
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
                    "person_id": person_id,
                    "label_id": f"L_{eid}_M",
                    "event_id": eid,
                    "task": "motivation",
                    "value": dec["reported_motivations"],
                    "source": "explicit_self_report",
                    "evidence": dec["evidence"],
                }
            )
        if dec.get("chosen_option_id") and len(ev["pre_decision"]["alternatives"]) >= 2:
            labels.append(
                {
                    "person_id": person_id,
                    "label_id": f"L_{eid}_P",
                    "event_id": eid,
                    "task": "preference",
                    "value": dec["chosen_option_id"],
                    "source": "observed_choice",
                    "evidence": ev["pre_decision"]["evidence"][:1] + dec["evidence"][:1],
                }
            )
        ev_qs = ev["pre_decision"].get("questions") or {}
        if ev_qs.get("dialogue") and dec.get("dialogue_response"):
            labels.append(
                {
                    "person_id": person_id,
                    "label_id": f"L_{eid}_D",
                    "event_id": eid,
                    "task": "dialogue",
                    "value": dec["dialogue_response"],
                    "source": "explicit_self_report",
                    "evidence": dec["evidence"],
                }
            )
        if ev_qs.get("tradeoff") and dec.get("tradeoff_answer"):
            labels.append(
                {
                    "person_id": person_id,
                    "label_id": f"L_{eid}_T",
                    "event_id": eid,
                    "task": "tradeoff",
                    "value": dec["tradeoff_answer"],
                    "source": "explicit_self_report",
                    "evidence": dec["evidence"],
                }
            )
    _write_jsonl(run_dir / STAGE_FILES["stage_4b"], labels)

    stage_names = {s["stage_id"]: s["name"] for s in life_stages}
    event_summaries = {e["event_id"]: e["pre_decision"]["situation"] for e in all_events}
    events_by_id = {e["event_id"]: e for e in all_events}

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

    q_map = (
        {
            "action": f"Given {subject_name}'s background and this situation, how would {subject_name} respond?",
            "motivation": f"What core reason or principle drives {subject_name}'s decision in this situation?",
            "preference": f"Given {subject_name}'s background and constraints, which option would {subject_name} choose?",
            "dialogue": f"You are {subject_name}. Responding directly in conversation to the other party here, what do you say?",
            "tradeoff": f"Caught between competing priorities in this situation, which side does {subject_name} favor and why?",
        }
        if lang.lower().startswith("en")
        else {
            "action": f"结合{subject_name}的个人画像与当前情境，{subject_name}会如何应对？",
            "motivation": f"在该情境下，驱动{subject_name}作出选择的核心动机是什么？",
            "preference": f"结合{subject_name}的个人画像与当前约束，{subject_name}会选择哪一项？",
            "dialogue": f"假设你是{subject_name}，面对对方的直接表态或施压，你会如何回应？",
            "tradeoff": f"面对当前相互冲突的诉求与约束，{subject_name}会优先顾全哪一边，为什么？",
        }
    )

    samples: list[dict[str, Any]] = []
    for lbl in labels:
        ev = events_by_id[lbl["event_id"]]
        prof = event_to_profile[lbl["event_id"]]
        pre = ev["pre_decision"]
        scen = {
            "description": pre["situation"],
            "context": {k: v for k, v in (pre.get("context") or {}).items() if v not in (None, "", [], {})},
            "constraints": {k: v for k, v in (pre.get("constraints") or {}).items() if v not in (None, "", [], {})},
            "internal_state": {k: v for k, v in deepcopy(pre.get("internal_state") or {}).items() if v not in (None, "", [], {})},
            "alternatives": pre["alternatives"],
        }
        if lbl["task"] != "motivation" and pre.get("perception"):
            scen["perception"] = pre["perception"]
        if lbl["task"] == "motivation" and isinstance(scen.get("internal_state"), dict):
            scen["internal_state"].pop("perceived_risk", None)

        ev_questions = pre.get("questions") if isinstance(pre.get("questions"), dict) else {}
        question_text = ev_questions.get(lbl["task"]) or q_map[lbl["task"]]

        samples.append(
            {
                "sample_id": f"{person_id}_{lbl['event_id']}_{lbl['task']}",
                "person_id": person_id,
                "target_event_id": lbl["event_id"],
                "task": lbl["task"],
                "input": {
                    "temporal_context": {
                        "age": (prof.get("age") or {}).get("min"),
                        "life_stage": stage_names.get(ev["stage_id"]),
                    },
                    "profile": _compact_profile(prof),
                    "history": [{"summary": event_summaries[hid]} for hid in prof["history_event_ids"] if hid in event_summaries],
                    "scenario": scen,
                    "question": question_text,
                    "options": pre["alternatives"] if lbl["task"] == "preference" else [],
                },
                "output": {"value": lbl["value"]},
                "metadata": {
                    "profile_id": prof["profile_id"],
                    "label_id": lbl["label_id"],
                    "history_event_ids": prof["history_event_ids"],
                    "group_id": f"{person_id}_{lbl['event_id']}",
                    "parent_sample_id": None,
                    "is_synthetic": False,
                },
            }
        )
    _write_jsonl(run_dir / STAGE_FILES["stage_5"], samples)

    # ---------------- Stage 6: Independent Verifier Model QC (4x Parallel) ----------------
    report("stage_6", 82, f"Stage 6：独立质检模型（{cfg.verifier_model}）正在并发核验 0/{len(samples)} 条样本")
    sys_s6 = (
        "You are an independent QA & anti-leakage auditor. Sparse profiles or null fields are EXPECTED and VALID for autobiographies. "
        "For 'dialogue' and 'tradeoff' tasks, a natural 1st-person conversational reply or concise value-tradeoff explanation is VALID "
        "as long as the core decision, stance, and rationale are strictly faithful to the original segments without inventing facts or leaking outcomes. "
        "Mark 'reject' for genuine errors: wrong_subject (action done by someone else or editor/compiler), unsupported_fact, unsupported_label, "
        "future_leakage (post-decision outcomes, reflections, preface, or subject's death inside input), or label_leakage (input directly states the answer). "
        "IMPORTANT: Whenever status is NOT 'pass', you MUST include at least one concrete item in 'issues' explaining why. "
        "Otherwise mark 'pass' with issues=[]. Return ONLY valid JSON: "
        '{"status": "pass|needs_review|reject", "issues": [{"code": "...", "field": "...", "detail": "..."}]}'
    )

    def _verify_one(s: dict[str, Any]) -> dict[str, Any]:
        # Deterministic pre-check catches posthumous/editorial leakage immediately
        rule_issues = _rule_check_sample_leakage(s)
        if rule_issues:
            return {"sample_id": s["sample_id"], "status": "reject", "issues": rule_issues, "reviewer_id": "rule_anti_leakage"}
        ev = events_by_id[s["target_event_id"]]
        ev_seg_ids = list({x["segment_id"] for x in (ev["pre_decision"]["evidence"] + (ev["decision"] or {}).get("evidence", []))})
        source_ctx = "\n".join(f"[{sid}]: {seg_map.get(sid, '')[:900]}" for sid in ev_seg_ids[:3])
        v_prompt = (
            f"SAMPLE:\n{json.dumps({'task': s['task'], 'input': s['input'], 'output': s['output']}, ensure_ascii=False)}\n\n"
            f"ORIGINAL SEGMENTS:\n{source_ctx}"
        )
        try:
            vres = client.chat_json(sys_s6, v_prompt, model=cfg.verifier_model, max_tokens=2048)
            st = vres.get("status") if isinstance(vres, dict) and vres.get("status") in ("pass", "needs_review", "reject") else "needs_review"
            v_issues = []
            for qi in (vres.get("issues") or []) if isinstance(vres, dict) else []:
                if isinstance(qi, dict) and qi.get("code") in (
                    "wrong_subject", "unsupported_fact", "unsupported_label", "ambiguous_time",
                    "future_leakage", "label_leakage", "duplicate_event", "invalid_options",
                ):
                    v_issues.append({"code": qi["code"], "field": str(qi.get("field") or "input"), "detail": str(qi.get("detail") or "")})
            if st != "pass" and not v_issues:
                v_issues.append({"code": "unsupported_fact", "field": "input", "detail": "Flagged by verifier without specific code; requires manual check."})
            return {"sample_id": s["sample_id"], "status": st, "issues": v_issues, "reviewer_id": cfg.verifier_model}
        except Exception as e:
            return {
                "sample_id": s["sample_id"],
                "status": "needs_review",
                "issues": [{"code": "unsupported_fact", "field": "verifier", "detail": f"Verifier call error: {e}"}],
                "reviewer_id": cfg.verifier_model,
            }

    qc_by_id: dict[str, dict[str, Any]] = {}
    if samples:
        done_cnt = 0
        with ThreadPoolExecutor(max_workers=4) as pool:
            futs = {pool.submit(_verify_one, s): s["sample_id"] for s in samples}
            for fut in as_completed(futs):
                row = fut.result()
                qc_by_id[row["sample_id"]] = row
                done_cnt += 1
                pct = 82 + int(12 * done_cnt / len(samples))
                report("stage_6", pct, f"Stage 6：独立质检模型（{cfg.verifier_model}）已核验 {done_cnt}/{len(samples)} 条样本")
    qc_rows = [qc_by_id[s["sample_id"]] for s in samples]

    _write_jsonl(run_dir / STAGE_FILES["stage_6"], qc_rows)
    _write_jsonl(run_dir / STAGE_FILES["stage_7"], [])

    # ---------------- Stage 8: Export & Temporal Holdout Split ----------------
    report("stage_8", 95, "Stage 8：导出合格样本（自动过滤冷启动空画像样本）、时间留出划分与单人总览")
    pass_ids = {r["sample_id"] for r in qc_rows if r["status"] == "pass"}
    valid_samples = [
        s for s in samples if s["sample_id"] in pass_ids and not _is_cold_start_sample(s)
    ]
    cold_start_filtered = sum(
        1 for s in samples if s["sample_id"] in pass_ids and _is_cold_start_sample(s)
    )
    _write_jsonl(run_dir / STAGE_FILES["stage_8_samples"], valid_samples)

    n_dec = len(decision_events)
    splits: list[dict[str, Any]] = []
    for idx, ev in enumerate(decision_events):
        if n_dec < 3:
            sp, reason = None, "insufficient_events"
        elif idx < max(1, int(n_dec * 0.6)):
            sp, reason = "train", None
        elif idx < max(2, int(n_dec * 0.8)):
            sp, reason = "validation", None
        else:
            sp, reason = "test", None
        splits.append(
            {
                "book_id": run_id,
                "person_id": person_id,
                "group_id": f"{person_id}_{ev['event_id']}",
                "target_event_id": ev["event_id"],
                "protocol": "temporal_holdout",
                "split": sp,
                "reason": reason,
            }
        )
    _write_jsonl(run_dir / STAGE_FILES["stage_8_splits"], splits)

    summary = {
        "schema_version": "1.1",
        "source": source,
        "models_used": {"extractor": cfg.extractor_model, "verifier": cfg.verifier_model},
        "stage4a_errors": stage4a_errors,
        "counts": {
            "segments": len(segments),
            "temporal_mentions": len(all_mentions),
            "life_stages": len(life_stages),
            "events": len(all_events),
            "decision_events": len(decision_events),
            "profiles": len(profiles),
            "labels": len(labels),
            "valid_original_samples": len(valid_samples),
            "cold_start_filtered_samples": cold_start_filtered,
            "rejected_samples": sum(1 for r in qc_rows if r["status"] == "reject"),
            "pending_samples": sum(1 for r in qc_rows if r["status"] == "needs_review"),
        },
    }
    _write_json(run_dir / STAGE_FILES["stage_8_summary"], summary)

    validation = validate_run_dir(run_dir)
    report("done", 100, f"全部完成！归并 {len(life_stages)} 个人生阶段，抽出 {len(decision_events)} 个决策事件、{len(valid_samples)} 条合格样本。")
    return validation
