"""Strict zero-dependency schema and cross-stage integrity validators."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .constants import (
    BEHAVIOR_TAXONOMY,
    CONFIDENCE_LEVELS,
    EVENT_TYPES,
    LABEL_SOURCES,
    PERMISSION_STATUSES,
    PROFILE_CUTOFF_TYPES,
    PROFILE_DIMENSION_KEYS,
    PROFILE_EVIDENCE_TYPES,
    PROTOCOLS,
    QC_ERROR_CODES,
    QC_STATUSES,
    SOURCE_TYPES,
    SPEAKER_ROLES,
    SPLITS,
    STAGE_FILES,
    TASKS,
    TIER1_CORE_FIELDS,
    TIME_PRECISIONS,
    TIME_SOURCES,
)


@dataclass
class ValidationIssue:
    file: str
    line: int | None
    field: str
    message: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "file": self.file,
            "line": self.line,
            "field": self.field,
            "message": self.message,
        }


def _check_evidence_list(
    ev_list: Any,
    file: str,
    line: int | None,
    field: str,
    segments_map: dict[str, str] | None = None,
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    if not isinstance(ev_list, list):
        return [ValidationIssue(file, line, field, "must be a list of {segment_id, quote}")]
    for idx, item in enumerate(ev_list):
        sub = f"{field}[{idx}]"
        if not isinstance(item, dict):
            issues.append(ValidationIssue(file, line, sub, "must be an object"))
            continue
        seg_id = item.get("segment_id")
        quote = item.get("quote")
        if not isinstance(seg_id, str) or not seg_id:
            issues.append(ValidationIssue(file, line, f"{sub}.segment_id", "must be non-empty string"))
        if not isinstance(quote, str) or not quote:
            issues.append(ValidationIssue(file, line, f"{sub}.quote", "must be non-empty string"))
        if segments_map is not None and isinstance(seg_id, str) and isinstance(quote, str):
            if seg_id not in segments_map:
                issues.append(ValidationIssue(file, line, f"{sub}.segment_id", f"unknown segment_id '{seg_id}'"))
            elif quote not in segments_map[seg_id]:
                issues.append(
                    ValidationIssue(
                        file,
                        line,
                        f"{sub}.quote",
                        f"quote not found verbatim in segment '{seg_id}'",
                    )
                )
    return issues


def validate_source(obj: dict[str, Any], file: str = "00_source.json") -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    for k in ("schema_version", "book_id", "subject", "source", "permission"):
        if k not in obj:
            issues.append(ValidationIssue(file, None, k, "missing required field"))
    if issues:
        return issues
    subj = obj.get("subject")
    if not isinstance(subj, dict) or not isinstance(subj.get("person_id"), str) or not subj["person_id"]:
        issues.append(ValidationIssue(file, None, "subject.person_id", "must be non-empty string"))
    src = obj.get("source")
    if not isinstance(src, dict) or src.get("type") not in SOURCE_TYPES:
        issues.append(ValidationIssue(file, None, "source.type", f"must be one of {SOURCE_TYPES}"))
    perm = obj.get("permission")
    if not isinstance(perm, dict) or perm.get("status") not in PERMISSION_STATUSES:
        issues.append(ValidationIssue(file, None, "permission.status", f"must be one of {PERMISSION_STATUSES}"))
    return issues


def validate_segment(obj: dict[str, Any], line: int | None = None, file: str = "01_segments.jsonl") -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    for k in ("book_id", "person_id", "segment_id", "text"):
        if not isinstance(obj.get(k), str) or not obj.get(k):
            issues.append(ValidationIssue(file, line, k, "must be non-empty string"))
    if "char_start" in obj and "char_end" in obj:
        cs, ce = obj["char_start"], obj["char_end"]
        if not isinstance(cs, int) or not isinstance(ce, int) or cs < 0 or ce < cs:
            issues.append(ValidationIssue(file, line, "char_start/char_end", "must satisfy 0 <= char_start <= char_end"))
    if "speaker_role" in obj and obj["speaker_role"] is not None:
        if obj["speaker_role"] not in SPEAKER_ROLES:
            issues.append(ValidationIssue(file, line, "speaker_role", f"must be one of {SPEAKER_ROLES}"))
    return issues


def validate_temporal_mention(
    obj: dict[str, Any],
    line: int | None = None,
    segments_map: dict[str, str] | None = None,
    file: str = "02_temporal_mentions.jsonl",
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    for k in ("person_id", "time_id"):
        if not isinstance(obj.get(k), str) or not obj.get(k):
            issues.append(ValidationIssue(file, line, k, "must be non-empty string"))
    et = obj.get("event_time")
    if not isinstance(et, dict) or et.get("precision") not in TIME_PRECISIONS:
        issues.append(ValidationIssue(file, line, "event_time.precision", f"must be one of {TIME_PRECISIONS}"))
    if obj.get("time_source") not in TIME_SOURCES:
        issues.append(ValidationIssue(file, line, "time_source", f"must be one of {TIME_SOURCES}"))
    issues.extend(_check_evidence_list(obj.get("evidence"), file, line, "evidence", segments_map))
    return issues


def validate_life_stage(
    obj: dict[str, Any],
    line: int | None = None,
    segments_map: dict[str, str] | None = None,
    file: str = "02_life_stages.jsonl",
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    for k in ("person_id", "stage_id", "name"):
        if not isinstance(obj.get(k), str) or not obj.get(k):
            issues.append(ValidationIssue(file, line, k, "must be non-empty string"))
    issues.extend(_check_evidence_list(obj.get("evidence"), file, line, "evidence", segments_map))
    return issues


def validate_event(
    obj: dict[str, Any],
    line: int | None = None,
    segments_map: dict[str, str] | None = None,
    file: str = "03_events.jsonl",
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    for k in ("person_id", "event_id", "time_id"):
        if not isinstance(obj.get(k), str) or not obj.get(k):
            issues.append(ValidationIssue(file, line, k, "must be non-empty string"))
    if obj.get("event_type") not in EVENT_TYPES:
        issues.append(ValidationIssue(file, line, "event_type", f"must be one of {EVENT_TYPES}"))
    cats = obj.get("behavior_categories", [])
    if not isinstance(cats, list):
        issues.append(ValidationIssue(file, line, "behavior_categories", "must be list"))
    else:
        for c in cats:
            if c not in BEHAVIOR_TAXONOMY:
                issues.append(ValidationIssue(file, line, "behavior_categories", f"unknown category '{c}'"))
    subcats = obj.get("behavior_subcategories", {})
    if isinstance(subcats, dict):
        for c, subs in subcats.items():
            allowed = BEHAVIOR_TAXONOMY.get(c, [])
            if isinstance(subs, list):
                for s in subs:
                    if s not in allowed:
                        issues.append(ValidationIssue(file, line, f"behavior_subcategories.{c}", f"unknown subcategory '{s}'"))
    for block in ("pre_decision", "decision", "post_decision"):
        b = obj.get(block)
        if b is not None:
            if not isinstance(b, dict):
                issues.append(ValidationIssue(file, line, block, "must be object or null"))
            elif "evidence" in b:
                issues.extend(_check_evidence_list(b["evidence"], file, line, f"{block}.evidence", segments_map))
    return issues


def validate_profile(
    obj: dict[str, Any],
    line: int | None = None,
    segments_map: dict[str, str] | None = None,
    file: str = "04a_temporal_profiles.jsonl",
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    for k in ("person_id", "profile_id"):
        if not isinstance(obj.get(k), str) or not obj.get(k):
            issues.append(ValidationIssue(file, line, k, "must be non-empty string"))
    cutoff = obj.get("cutoff")
    if not isinstance(cutoff, dict) or cutoff.get("type") not in PROFILE_CUTOFF_TYPES:
        issues.append(ValidationIssue(file, line, "cutoff.type", f"must be one of {PROFILE_CUTOFF_TYPES}"))
    else:
        target_eid = cutoff.get("target_event_id")
        hist = obj.get("history_event_ids", [])
        if target_eid and isinstance(hist, list) and target_eid in hist:
            issues.append(
                ValidationIssue(
                    file,
                    line,
                    "history_event_ids",
                    f"future_leakage: target_event_id '{target_eid}' appears in history_event_ids",
                )
            )
    dims = obj.get("dimensions")
    if not isinstance(dims, dict):
        issues.append(ValidationIssue(file, line, "dimensions", "must be object"))
    else:
        missing = [k for k in PROFILE_DIMENSION_KEYS if k not in dims]
        if missing:
            issues.append(ValidationIssue(file, line, "dimensions", f"missing dimension keys: {missing}"))
    layers = obj.get("layers")
    if isinstance(layers, dict):
        for lname in ("identity_attributes", "long_term_dispositions", "life_stage_attributes", "situational_states"):
            items = layers.get(lname, [])
            if isinstance(items, list):
                for idx, item in enumerate(items):
                    if not isinstance(item, dict):
                        continue
                    if item.get("evidence_type") not in PROFILE_EVIDENCE_TYPES:
                        issues.append(
                            ValidationIssue(file, line, f"layers.{lname}[{idx}].evidence_type", "invalid evidence_type")
                        )
                    if item.get("confidence") not in CONFIDENCE_LEVELS:
                        issues.append(
                            ValidationIssue(file, line, f"layers.{lname}[{idx}].confidence", "invalid confidence")
                        )
                    issues.extend(
                        _check_evidence_list(
                            item.get("evidence"),
                            file,
                            line,
                            f"layers.{lname}[{idx}].evidence",
                            segments_map,
                        )
                    )
    return issues


def validate_label(
    obj: dict[str, Any],
    line: int | None = None,
    segments_map: dict[str, str] | None = None,
    file: str = "04b_labels.jsonl",
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    for k in ("person_id", "label_id", "event_id"):
        if not isinstance(obj.get(k), str) or not obj.get(k):
            issues.append(ValidationIssue(file, line, k, "must be non-empty string"))
    if obj.get("task") not in TASKS:
        issues.append(ValidationIssue(file, line, "task", f"must be one of {TASKS}"))
    if obj.get("source") not in LABEL_SOURCES:
        issues.append(ValidationIssue(file, line, "source", f"must be one of {LABEL_SOURCES}"))
    issues.extend(_check_evidence_list(obj.get("evidence"), file, line, "evidence", segments_map))
    return issues


def validate_sample(
    obj: dict[str, Any],
    line: int | None = None,
    file: str = "05_samples.jsonl",
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    for k in ("sample_id", "person_id", "target_event_id"):
        if not isinstance(obj.get(k), str) or not obj.get(k):
            issues.append(ValidationIssue(file, line, k, "must be non-empty string"))
    if obj.get("task") not in TASKS:
        issues.append(ValidationIssue(file, line, "task", f"must be one of {TASKS}"))
    inp = obj.get("input")
    if not isinstance(inp, dict) or "scenario" not in inp or "question" not in inp:
        issues.append(ValidationIssue(file, line, "input", "must contain scenario and question"))
    elif obj.get("task") == "motivation":
        # Guard against motivation label leakage via perception/perceived_risk
        scen = inp.get("scenario") or {}
        if scen.get("perception") is not None:
            issues.append(
                ValidationIssue(
                    file,
                    line,
                    "input.scenario.perception",
                    "label_leakage risk: motivation task should omit perception unless verified non-leaking",
                )
            )
    out = obj.get("output")
    if not isinstance(out, dict) or "value" not in out:
        issues.append(ValidationIssue(file, line, "output", "must contain value"))
    meta = obj.get("metadata")
    if not isinstance(meta, dict) or not meta.get("group_id"):
        issues.append(ValidationIssue(file, line, "metadata.group_id", "must be non-empty string"))
    return issues


def validate_qc(obj: dict[str, Any], line: int | None = None, file: str = "06_qc.jsonl") -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    if not isinstance(obj.get("sample_id"), str) or not obj.get("sample_id"):
        issues.append(ValidationIssue(file, line, "sample_id", "must be non-empty string"))
    if obj.get("status") not in QC_STATUSES:
        issues.append(ValidationIssue(file, line, "status", f"must be one of {QC_STATUSES}"))
    qc_issues = obj.get("issues", [])
    if not isinstance(qc_issues, list):
        issues.append(ValidationIssue(file, line, "issues", "must be list"))
    else:
        for idx, qi in enumerate(qc_issues):
            if not isinstance(qi, dict) or qi.get("code") not in QC_ERROR_CODES:
                issues.append(ValidationIssue(file, line, f"issues[{idx}].code", f"must be one of {QC_ERROR_CODES}"))
    return issues


def validate_split_assignment(
    obj: dict[str, Any],
    line: int | None = None,
    file: str = "08_split_assignments.jsonl",
) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    for k in ("book_id", "person_id", "group_id", "target_event_id"):
        if not isinstance(obj.get(k), str) or not obj.get(k):
            issues.append(ValidationIssue(file, line, k, "must be non-empty string"))
    if obj.get("protocol") not in PROTOCOLS:
        issues.append(ValidationIssue(file, line, "protocol", f"must be one of {PROTOCOLS}"))
    if obj.get("split") not in SPLITS:
        issues.append(ValidationIssue(file, line, "split", f"must be one of {SPLITS}"))
    return issues


def _get_nested(d: dict[str, Any], dotted_path: str) -> Any:
    cur: Any = d
    for part in dotted_path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


def _is_filled(val: Any) -> bool:
    if val is None:
        return False
    if isinstance(val, (list, dict, str)) and len(val) == 0:
        return False
    return True


def compute_profile_fill_stats(profiles: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute Tier-1 18-field fill rate across temporal profiles."""
    if not profiles:
        return {
            "profile_count": 0,
            "tier1_total_fields": len(TIER1_CORE_FIELDS),
            "tier1_avg_filled": 0.0,
            "tier1_avg_rate": 0.0,
            "field_rates": [
                {"path": p, "label": lbl, "filled_count": 0, "rate": 0.0}
                for p, lbl in TIER1_CORE_FIELDS
            ],
        }
    field_counts = {p: 0 for p, _ in TIER1_CORE_FIELDS}
    per_profile_filled: list[int] = []
    for prof in profiles:
        dims = prof.get("dimensions") or {}
        filled = 0
        for path, _ in TIER1_CORE_FIELDS:
            if _is_filled(_get_nested(dims, path)):
                field_counts[path] += 1
                filled += 1
        per_profile_filled.append(filled)
    n = len(profiles)
    avg_filled = sum(per_profile_filled) / n
    return {
        "profile_count": n,
        "tier1_total_fields": len(TIER1_CORE_FIELDS),
        "tier1_avg_filled": round(avg_filled, 2),
        "tier1_avg_rate": round(avg_filled / len(TIER1_CORE_FIELDS), 4),
        "field_rates": [
            {
                "path": p,
                "label": lbl,
                "filled_count": field_counts[p],
                "rate": round(field_counts[p] / n, 4),
            }
            for p, lbl in TIER1_CORE_FIELDS
        ],
    }


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def validate_run_dir(run_dir: Path) -> dict[str, Any]:
    """Validate all present Stage 0-8 files in a run directory with cross-file evidence checks."""
    issues: list[ValidationIssue] = []
    stage_status: dict[str, dict[str, Any]] = {}
    segments_map: dict[str, str] = {}

    # Stage 0
    p0 = run_dir / STAGE_FILES["stage_0"]
    if p0.exists():
        obj = json.loads(p0.read_text(encoding="utf-8"))
        s_issues = validate_source(obj)
        issues.extend(s_issues)
        stage_status["stage_0"] = {"present": True, "count": 1, "errors": len(s_issues)}
    else:
        stage_status["stage_0"] = {"present": False, "count": 0, "errors": 0}

    # Stage 1
    p1 = run_dir / STAGE_FILES["stage_1"]
    if p1.exists():
        rows = _read_jsonl(p1)
        s_issues = []
        for idx, r in enumerate(rows, 1):
            s_issues.extend(validate_segment(r, idx))
            if isinstance(r.get("segment_id"), str) and isinstance(r.get("text"), str):
                segments_map[r["segment_id"]] = r["text"]
        issues.extend(s_issues)
        stage_status["stage_1"] = {"present": True, "count": len(rows), "errors": len(s_issues)}
    else:
        stage_status["stage_1"] = {"present": False, "count": 0, "errors": 0}

    seg_lookup = segments_map if segments_map else None

    jsonl_validators = [
        ("stage_2_mentions", lambda r, i: validate_temporal_mention(r, i, seg_lookup)),
        ("stage_2_stages", lambda r, i: validate_life_stage(r, i, seg_lookup)),
        ("stage_3", lambda r, i: validate_event(r, i, seg_lookup)),
        ("stage_4a", lambda r, i: validate_profile(r, i, seg_lookup)),
        ("stage_4b", lambda r, i: validate_label(r, i, seg_lookup)),
        ("stage_5", lambda r, i: validate_sample(r, i, STAGE_FILES["stage_5"])),
        ("stage_6", lambda r, i: validate_qc(r, i)),
        ("stage_8_samples", lambda r, i: validate_sample(r, i, STAGE_FILES["stage_8_samples"])),
        ("stage_8_splits", lambda r, i: validate_split_assignment(r, i)),
    ]

    profiles: list[dict[str, Any]] = []
    for key, fn in jsonl_validators:
        p = run_dir / STAGE_FILES[key]
        if p.exists():
            rows = _read_jsonl(p)
            if key == "stage_4a":
                profiles = rows
            s_issues = []
            for idx, r in enumerate(rows, 1):
                s_issues.extend(fn(r, idx))
            issues.extend(s_issues)
            stage_status[key] = {"present": True, "count": len(rows), "errors": len(s_issues)}
        else:
            stage_status[key] = {"present": False, "count": 0, "errors": 0}

    p8sum = run_dir / STAGE_FILES["stage_8_summary"]
    stage_status["stage_8_summary"] = {
        "present": p8sum.exists(),
        "count": 1 if p8sum.exists() else 0,
        "errors": 0,
    }

    return {
        "run_dir": str(run_dir),
        "valid": len(issues) == 0,
        "total_errors": len(issues),
        "stage_status": stage_status,
        "profile_fill_stats": compute_profile_fill_stats(profiles),
        "issues": [i.to_dict() for i in issues],
    }
