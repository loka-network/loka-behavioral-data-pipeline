"""Stage 8 Prompt Formatter: export clean, minimal, model-ready training samples (no audit metadata)."""

from __future__ import annotations

import json
from typing import Any


def _prune_empty(obj: Any) -> Any:
    """Recursively remove None, empty string, empty list, and empty dict values."""
    if isinstance(obj, dict):
        cleaned = {}
        for k, v in obj.items():
            pv = _prune_empty(v)
            if pv not in (None, "", [], {}):
                cleaned[k] = pv
        return cleaned
    if isinstance(obj, list):
        cleaned_list = [_prune_empty(x) for x in obj]
        return [x for x in cleaned_list if x not in (None, "", [], {})]
    return obj


def to_clean_training_record(sample: dict[str, Any]) -> dict[str, Any]:
    """Convert an internal Stage 5/8 sample into a clean, minimal model-ready record.

    Drops all audit metadata, internal IDs, and null/empty fields; consolidates
    temporal_context + history + scenario into a single rich `context` object.
    """
    inp = sample.get("input") or {}
    tc = inp.get("temporal_context") or {}
    prof = _prune_empty(inp.get("profile") or {})
    hist_raw = inp.get("history") or []
    hist_list = [
        (h.get("summary") if isinstance(h, dict) else str(h)).strip()
        for h in hist_raw
        if (h.get("summary") if isinstance(h, dict) else str(h)).strip()
    ]
    scen = inp.get("scenario") or {}

    context_obj: dict[str, Any] = {}
    if tc.get("age") is not None:
        context_obj["age"] = tc["age"]
    if tc.get("life_stage"):
        context_obj["life_stage"] = tc["life_stage"]
    if hist_list:
        context_obj["history"] = hist_list
    if scen.get("description"):
        context_obj["situation"] = scen["description"]

    scen_ctx = _prune_empty(scen.get("context") or {})
    if isinstance(scen_ctx, dict):
        for k, v in scen_ctx.items():
            context_obj[k] = v

    constraints = _prune_empty(scen.get("constraints") or {})
    if constraints:
        context_obj["constraints"] = constraints

    internal_state = _prune_empty(scen.get("internal_state") or {})
    if internal_state:
        context_obj["internal_state"] = internal_state

    if scen.get("perception"):
        context_obj["perception"] = scen["perception"]

    out_val = (sample.get("output") or {}).get("value")
    rec: dict[str, Any] = {
        "task": sample.get("task", "action"),
        "profile": prof,
        "context": context_obj,
        "question": inp.get("question", ""),
    }
    opts = inp.get("options") or []
    if opts:
        rec["options"] = opts
    rec["output"] = out_val
    return rec


def _format_user_prompt(clean_rec: dict[str, Any]) -> str:
    lines = [
        f"TASK: {clean_rec.get('task', 'action')}",
        "PROFILE:",
        json.dumps(clean_rec.get("profile") or {}, ensure_ascii=False, indent=2),
        "CONTEXT:",
        json.dumps(clean_rec.get("context") or {}, ensure_ascii=False, indent=2),
        f"QUESTION: {clean_rec.get('question', '')}",
    ]
    opts = clean_rec.get("options") or []
    if opts:
        lines.append("OPTIONS:")
        for o in opts:
            lines.append(f"- {o.get('option_id')}: {o.get('text')}")
    lines.append('Return ONLY a valid JSON object matching {"output": ...}.')
    return "\n".join(lines)


def format_samples_for_training(
    samples: list[dict[str, Any]],
    fmt: str = "raw",
) -> list[dict[str, Any]]:
    """Export 08_training_samples rows into clean 'raw', 'messages', or 'paper_prompt' format (no metadata)."""
    clean_records = [to_clean_training_record(s) for s in samples]
    if fmt == "raw":
        return clean_records

    out: list[dict[str, Any]] = []
    sys_msg = (
        "You are a behavioral prediction model. Given the subject's profile and pre-decision context, "
        "predict the subject's decision output as JSON."
    )
    for rec in clean_records:
        user_text = _format_user_prompt(rec)
        completion_text = json.dumps({"output": rec.get("output")}, ensure_ascii=False)
        if fmt == "messages":
            out.append(
                {
                    "messages": [
                        {"role": "system", "content": sys_msg},
                        {"role": "user", "content": user_text},
                        {"role": "assistant", "content": completion_text},
                    ]
                }
            )
        elif fmt == "paper_prompt":
            out.append(
                {
                    "prompt": f"{sys_msg}\n\n{user_text}",
                    "completion": completion_text,
                }
            )
        else:
            raise ValueError(f"Unsupported export format: {fmt}")
    return out
