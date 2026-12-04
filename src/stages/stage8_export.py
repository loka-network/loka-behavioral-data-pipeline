"""Stage 8 Prompt Formatter (Modification 2): export structured samples to training formats."""

from __future__ import annotations

import json
from typing import Any


def _format_user_prompt(sample: dict[str, Any]) -> str:
    inp = sample.get("input") or {}
    tc = inp.get("temporal_context") or {}
    prof = inp.get("profile") or {}
    hist = inp.get("history") or []
    scen = inp.get("scenario") or {}
    opts = inp.get("options") or []

    lines = [
        f"TASK: {sample.get('task', 'action')}",
        f"TEMPORAL_CONTEXT: age={tc.get('age')}, life_stage={tc.get('life_stage')}",
        "PARTICIPANT_PROFILE:",
        json.dumps(prof, ensure_ascii=False, indent=2),
        "HISTORY:",
    ]
    for h in hist:
        lines.append(f"- {h.get('summary') if isinstance(h, dict) else h}")
    lines.append("SCENARIO:")
    lines.append(json.dumps(scen, ensure_ascii=False, indent=2))
    lines.append(f"QUESTION: {inp.get('question', '')}")
    if opts:
        lines.append("OPTIONS:")
        for o in opts:
            lines.append(f"- {o.get('option_id')}: {o.get('text')}")
    lines.append("Return ONLY a valid JSON object matching {\"value\": ...}.")
    return "\n".join(lines)


def format_samples_for_training(
    samples: list[dict[str, Any]],
    fmt: str = "raw",
) -> list[dict[str, Any]]:
    """Export 08_training_samples rows into 'raw', 'messages', or 'paper_prompt' format."""
    if fmt == "raw":
        return samples
    out: list[dict[str, Any]] = []
    sys_msg = (
        "You are a behavioral prediction model. Given the participant's pre-decision temporal profile, "
        "prior history, and current scenario, predict the participant's actual decision output as JSON."
    )
    for s in samples:
        user_text = _format_user_prompt(s)
        completion_text = json.dumps(s.get("output") or {}, ensure_ascii=False)
        if fmt == "messages":
            out.append(
                {
                    "sample_id": s.get("sample_id"),
                    "messages": [
                        {"role": "system", "content": sys_msg},
                        {"role": "user", "content": user_text},
                        {"role": "assistant", "content": completion_text},
                    ],
                    "metadata": s.get("metadata") or {},
                }
            )
        elif fmt == "paper_prompt":
            out.append(
                {
                    "sample_id": s.get("sample_id"),
                    "prompt": f"{sys_msg}\n\n{user_text}",
                    "completion": completion_text,
                    "metadata": s.get("metadata") or {},
                }
            )
        else:
            raise ValueError(f"Unsupported export format: {fmt}")
    return out
