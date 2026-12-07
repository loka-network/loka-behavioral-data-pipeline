"""Automated Stage 2 -> Stage 8 pipeline runner powered by hot-reloadable LLM config."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any, Callable

from src.llm.client import LLMClient, load_llm_config
from src.schemas.constants import BEHAVIOR_TAXONOMY, STAGE_FILES
from src.schemas.validators import validate_run_dir

ProgressCallback = Callable[[str, int, str], None]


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
        "demographics": {"age": None, "sex": None, "education": None, "occupation": None},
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


def _norm_with_index_map(text: str) -> tuple[str, list[int]]:
    """Normalize typography & whitespace while keeping a map back to original indices."""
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
    """Return the exact verbatim substring in seg_text matching quote (tolerant of curly quotes/case/spaces)."""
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
        # Fallback: check other segments in the same chunk in case LLM shifted segment_id by 1
        for alt_sid in (fallback_seg_ids or []):
            if alt_sid in seg_map:
                snapped = _snap_verbatim_quote(quote, seg_map[alt_sid])
                if snapped:
                    out.append({"segment_id": alt_sid, "quote": snapped})
                    break
    return out


def _set_nested(d: dict[str, Any], dotted_path: str, value: Any) -> None:
    parts = dotted_path.split(".")
    cur: Any = d
    for p in parts[:-1]:
        if not isinstance(cur, dict) or p not in cur or not isinstance(cur[p], dict):
            return
        cur = cur[p]
    if isinstance(cur, dict) and parts[-1] in cur:
        cur[parts[-1]] = value


def _get_nested(d: dict[str, Any], dotted_path: str) -> Any:
    cur: Any = d
    for p in dotted_path.split("."):
        if not isinstance(cur, dict) or p not in cur:
            return None
        cur = cur[p]
    return cur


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
    subject_name = source["subject"].get("display_name") or person_id
    lang = (source.get("source") or {}).get("language") or "en"
    lang_rule = (
        "Write ALL extracted descriptions, actions, motivations, and stage names in pure English (matching the source)."
        if lang.lower().startswith("en")
        else "Write ALL extracted descriptions, actions, motivations, and stage names in pure Chinese (matching the source)."
    )

    segments = _read_jsonl(seg_path)
    seg_map = {s["segment_id"]: s["text"] for s in segments}

    # Evenly sample or slice chunks according to cfg.chunk_size & cfg.max_chunks
    chunks: list[list[dict[str, Any]]] = [
        segments[i : i + cfg.chunk_size] for i in range(0, len(segments), cfg.chunk_size)
    ]
    if len(chunks) > cfg.max_chunks:
        step = len(chunks) / cfg.max_chunks
        chunks = [chunks[int(i * step)] for i in range(cfg.max_chunks)]

    # ---------------- Stage 2 & Stage 3: Chunked Timeline + Event Extraction ----------------
    all_mentions: list[dict[str, Any]] = []
    all_events: list[dict[str, Any]] = []
    chunk_errors: list[str] = []
    time_counter = 0
    event_counter = 0
    allowed_cats = list(BEHAVIOR_TAXONOMY.keys())

    sys_s23 = (
        "You are a strict behavioral data extractor. Extract ONLY facts explicitly supported by verbatim quotes "
        "from the provided segments about the main subject. Never invent facts, dates, or Big Five scores. "
        f"{lang_rule} Return ONLY valid JSON."
    )

    for idx, ch in enumerate(chunks, 1):
        pct = 10 + int(40 * (idx - 1) / max(len(chunks), 1))
        report("stage_2_3", pct, f"Stage 2–3：正在抽取时间锚点与决策事件（分段 {idx}/{len(chunks)}，模型：{cfg.extractor_model}）")
        user_prompt = (
            f"Subject: {subject_name} (person_id={person_id})\n"
            f"Allowed behavior_categories: {json.dumps(allowed_cats)}\n\n"
            "From the segments below, extract up to 3 significant chronological events (prioritize real DECISION events "
            "where the subject faced a choice and took an action; also include major life milestones as 'experience').\n"
            "Every 'quote' MUST be copied EXACTLY character-for-character from the matching segment_id.\n"
            "Strictly separate pre_decision (known BEFORE acting), decision (actual action & explicit reported motivation), "
            "and post_decision (outcome/reflection AFTER acting).\n\n"
            "Return JSON with shape:\n"
            '{"events": [{\n'
            '  "event_time": {"start": "YYYY-MM-DD or null", "end": "YYYY-MM-DD or null", "precision": "day|month|year|range|unknown"},\n'
            '  "age": {"min": int_or_null, "max": int_or_null, "basis": "explicit|derived"} or null,\n'
            '  "time_source": "explicit_date|explicit_year|explicit_age|life_stage|relative_order|unknown",\n'
            '  "time_evidence": [{"segment_id": "SEG...", "quote": "exact substring"}],\n'
            '  "life_stage_name": "short stage label",\n'
            '  "event_type": "decision|experience",\n'
            '  "domain": "workplace|family|education|finance|community",\n'
            '  "behavior_categories": ["..."],\n'
            '  "pre_decision": {\n'
            '    "situation": "neutral pre-decision description",\n'
            '    "context": {"counterparty_role": null, "power_asymmetry": null, "social_pressure": null},\n'
            '    "constraints": {"delivery_deadline": null, "career_risk": null, "safety_risk": null, "ethical_violation": null},\n'
            '    "internal_state": {"emotion": null, "financial_pressure": null, "perceived_risk": null},\n'
            '    "alternatives": [{"option_id": "opt_a", "text": "..."}],\n'
            '    "perception": null,\n'
            '    "evidence": [{"segment_id": "SEG...", "quote": "exact substring"}]\n'
            '  },\n'
            '  "decision": {\n'
            '    "action": "explicit action taken",\n'
            '    "chosen_option_id": null,\n'
            '    "reported_motivations": ["only if explicitly stated by subject"],\n'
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
        except Exception as e:
            chunk_errors.append(f"chunk {idx}: {e}")
            continue

        chunk_sids = [s["segment_id"] for s in ch]
        raw_events = res.get("events", []) if isinstance(res, dict) else []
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
            age_obj = re_ev.get("age")
            if isinstance(age_obj, dict) and isinstance(age_obj.get("min"), int):
                age_clean = {
                    "min": age_obj["min"],
                    "max": age_obj["max"] if isinstance(age_obj.get("max"), int) else age_obj["min"],
                    "basis": age_obj.get("basis") if age_obj.get("basis") in ("explicit", "derived") else "derived",
                }
            else:
                age_clean = None

            all_mentions.append(
                {
                    "person_id": person_id,
                    "time_id": tid,
                    "event_time": {"start": et.get("start"), "end": et.get("end"), "precision": precision},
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
                dec_clean = {
                    "action": str(dec["action"]).strip(),
                    "chosen_option_id": chosen_id,
                    "reported_motivations": mots,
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

            all_events.append(
                {
                    "person_id": person_id,
                    "event_id": eid,
                    "time_id": tid,
                    "stage_id": "LS01",
                    "_stage_name_hint": str(re_ev.get("life_stage_name") or "Main Period").strip(),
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
                        "evidence": pre_ev,
                    },
                    "decision": dec_clean,
                    "post_decision": post_clean,
                }
            )

    if not all_events and chunk_errors:
        raise RuntimeError(f"所有分段抽取均失败（{len(chunk_errors)}/{len(chunks)}），首个错误：{chunk_errors[0]}")

    # Link relative_before sequentially and synthesize life_stages
    for i in range(len(all_mentions) - 1):
        all_mentions[i]["relative_before"] = [all_mentions[i + 1]["time_id"]]

    life_stages: list[dict[str, Any]] = []
    stage_by_name: dict[str, dict[str, Any]] = {}
    for ev, tm in zip(all_events, all_mentions):
        sname = ev.pop("_stage_name_hint", "Main Period")
        if sname not in stage_by_name:
            sid = f"LS{len(life_stages) + 1:02d}"
            st_obj = {
                "person_id": person_id,
                "stage_id": sid,
                "name": sname,
                "start_time_id": tm["time_id"],
                "end_time_id": None,
                "age_range": {"min": tm["age"]["min"] if tm["age"] else None, "max": tm["age"]["max"] if tm["age"] else None},
                "evidence": tm["evidence"][:2],
            }
            life_stages.append(st_obj)
            stage_by_name[sname] = st_obj
        else:
            st_obj = stage_by_name[sname]
            if tm["age"]:
                if st_obj["age_range"]["min"] is None or tm["age"]["min"] < st_obj["age_range"]["min"]:
                    st_obj["age_range"]["min"] = tm["age"]["min"]
                if st_obj["age_range"]["max"] is None or tm["age"]["max"] > st_obj["age_range"]["max"]:
                    st_obj["age_range"]["max"] = tm["age"]["max"]
        ev["stage_id"] = stage_by_name[sname]["stage_id"]

    _write_jsonl(run_dir / STAGE_FILES["stage_2_mentions"], all_mentions)
    _write_jsonl(run_dir / STAGE_FILES["stage_2_stages"], life_stages)
    _write_jsonl(run_dir / STAGE_FILES["stage_3"], all_events)

    # ---------------- Stage 4A: Rolling Temporal Profiles (Strict Pre-Cutoff Only) ----------------
    report("stage_4a", 55, f"Stage 4A：正在按决策截点滚动构建时序画像（模型：{cfg.extractor_model}）")
    mentions_by_id = {m["time_id"]: m for m in all_mentions}
    profiles: list[dict[str, Any]] = []
    event_to_profile: dict[str, dict[str, Any]] = {}
    prev_dims = _empty_dimensions()
    prev_profile_id: str | None = None

    sys_s4a = (
        "You are a temporal profile builder. Given ONLY historical events strictly BEFORE the target decision, "
        "extract observed profile attributes with verbatim evidence quotes. Never invent Big Five numeric scores "
        "without standardized tests. Never include future information. "
        f"{lang_rule} Return ONLY valid JSON."
    )

    decision_indices = [i for i, e in enumerate(all_events) if e["event_type"] == "decision"]
    for d_idx, ev_pos in enumerate(decision_indices, 1):
        target_ev = all_events[ev_pos]
        prior_events = all_events[:ev_pos]
        hist_ids = [e["event_id"] for e in prior_events]
        tm = mentions_by_id.get(target_ev["time_id"]) or {}
        dims = deepcopy(prev_dims)
        if tm.get("age"):
            dims["demographics"]["age"] = tm["age"]["min"]

        layers: dict[str, list[dict[str, Any]]] = {
            "identity_attributes": [],
            "long_term_dispositions": [],
            "life_stage_attributes": [],
            "situational_states": [],
        }
        changes: list[dict[str, Any]] = []

        if prior_events:
            report("stage_4a", 55 + int(15 * d_idx / max(len(decision_indices), 1)), f"Stage 4A：构建截点画像 {d_idx}/{len(decision_indices)}（目标事件 {target_ev['event_id']}）")
            hist_brief = [
                {
                    "event_id": e["event_id"],
                    "situation": e["pre_decision"]["situation"],
                    "action": (e.get("decision") or {}).get("action"),
                    "evidence": e["pre_decision"]["evidence"][:2] + ((e.get("decision") or {}).get("evidence") or [])[:1],
                }
                for e in prior_events[-6:]
            ]
            p_prompt = (
                f"Target cutoff: BEFORE {target_ev['event_id']}. ONLY use the prior events below.\n"
                "Extract any clearly supported attributes into JSON:\n"
                '{"attributes": [{"layer": "identity_attributes|long_term_dispositions|life_stage_attributes|situational_states", '
                '"key": "dotted path e.g. demographics.occupation or moral_values.integrity or life_goals.career or emotional_patterns.coping_with_setbacks or social_relationships.workplace", '
                '"value": "string value", "confidence": "high|medium|low", "evidence_event_ids": ["E..."], '
                '"evidence": [{"segment_id": "SEG...", "quote": "exact substring from prior evidence"}]}]}\n\n'
                f"PRIOR EVENTS:\n{json.dumps(hist_brief, ensure_ascii=False)}"
            )
            try:
                pres = client.chat_json(sys_s4a, p_prompt, model=cfg.extractor_model, max_tokens=4096)
                for attr in (pres.get("attributes") or []) if isinstance(pres, dict) else []:
                    if not isinstance(attr, dict):
                        continue
                    key = str(attr.get("key") or "").strip()
                    val = attr.get("value")
                    layer = attr.get("layer")
                    if layer not in layers or not key or val is None:
                        continue
                    # Never allow hallucinated numeric big_five scores from text
                    if key.startswith("personality.big_five."):
                        continue
                    ev_clean = _filter_verbatim_evidence(attr.get("evidence"), seg_map)
                    if not ev_clean:
                        continue
                    old_val = _get_nested(dims, key)
                    _set_nested(dims, key, val)
                    if old_val != val:
                        changes.append({"field": key, "from": old_val, "to": val, "evidence": ev_clean})
                    layers[layer].append(
                        {
                            "key": key,
                            "value": val,
                            "evidence_type": "explicit_statement",
                            "confidence": attr.get("confidence") if attr.get("confidence") in ("high", "medium", "low") else "medium",
                            "evidence_event_ids": [h for h in (attr.get("evidence_event_ids") or []) if h in hist_ids],
                            "evidence": ev_clean,
                        }
                    )
            except Exception:
                pass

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
        prev_profile_id = prof_obj["profile_id"]

    _write_jsonl(run_dir / STAGE_FILES["stage_4a"], profiles)

    # ---------------- Stage 4B & Stage 5: Deterministic Labels + Sample Assembly ----------------
    report("stage_4b_5", 75, "Stage 4B & 5：提取监督标签并组装防泄漏训练样本")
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
            "action": "What action did the subject actually take in this situation?",
            "motivation": "What motivation did the subject explicitly report for this choice?",
            "preference": "Which of the available options did the subject choose?",
        }
        if lang.lower().startswith("en")
        else {
            "action": "在该情境下，传主实际采取了什么行动？",
            "motivation": "传主明确说明自己为什么作出这一选择？",
            "preference": "在当时已知的备选项中，传主最终选择了哪一项？",
        }
    )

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
        if lbl["task"] == "motivation" and isinstance(scen.get("internal_state"), dict):
            scen["internal_state"]["perceived_risk"] = None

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
                    "question": q_map[lbl["task"]],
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

    # ---------------- Stage 6: Independent Verifier Model QC ----------------
    report("stage_6", 85, f"Stage 6：独立质检模型（{cfg.verifier_model}）正在核验原文证据与防泄漏")
    qc_rows: list[dict[str, Any]] = []
    sys_s6 = (
        "You are an independent QA & anti-leakage auditor. Check each candidate behavioral prediction sample "
        "against the original source segment text for: wrong_subject, unsupported_fact, unsupported_label, "
        "future_leakage, label_leakage. Return ONLY valid JSON: "
        '{"status": "pass|needs_review|reject", "issues": [{"code": "...", "field": "...", "detail": "..."}]}'
    )
    for s in samples:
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
            qc_rows.append({"sample_id": s["sample_id"], "status": st, "issues": v_issues, "reviewer_id": cfg.verifier_model})
        except Exception:
            qc_rows.append({"sample_id": s["sample_id"], "status": "needs_review", "issues": [], "reviewer_id": cfg.verifier_model})

    _write_jsonl(run_dir / STAGE_FILES["stage_6"], qc_rows)
    _write_jsonl(run_dir / STAGE_FILES["stage_7"], [])

    # ---------------- Stage 8: Export & Temporal Holdout Split ----------------
    report("stage_8", 95, "Stage 8：导出合格样本、时间留出划分与单人总览")
    pass_ids = {r["sample_id"] for r in qc_rows if r["status"] == "pass"}
    valid_samples = [s for s in samples if s["sample_id"] in pass_ids]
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
        "counts": {
            "segments": len(segments),
            "temporal_mentions": len(all_mentions),
            "life_stages": len(life_stages),
            "events": len(all_events),
            "decision_events": len(decision_events),
            "profiles": len(profiles),
            "labels": len(labels),
            "valid_original_samples": len(valid_samples),
            "rejected_samples": sum(1 for r in qc_rows if r["status"] == "reject"),
            "pending_samples": sum(1 for r in qc_rows if r["status"] == "needs_review"),
        },
    }
    _write_json(run_dir / STAGE_FILES["stage_8_summary"], summary)

    validation = validate_run_dir(run_dir)
    report("done", 100, f"全部完成！共抽出 {len(decision_events)} 个决策事件、{len(valid_samples)} 条通过质检的训练样本。")
    return validation
