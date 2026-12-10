"""Stage 0-1 ingestion and segmentation for autobiographies and interviews."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from src.schemas.constants import SCHEMA_VERSION
from src.screener.scanner import (
    _CHANGELOG_HOSTS,
    _parse_changelog_turns,
    resolve_book_subject_and_mode,
    strip_gutenberg_boilerplate,
)

_CHAPTER_LINE_RE = re.compile(
    r"^\s*((?:CHAPTER|Chapter|BOOK|PART)\s+(?:[IVXLCDM]+|\d+)(?:[.:—\-\s]+[^\n]{0,80})?)\s*$"
)
_FRONTMATTER_HEADING_RE = re.compile(
    r"^\s*(PREFACE|INTRODUCTION|FOREWORD|DEDICATION|CONTENTS|TABLE OF CONTENTS|LIST OF ILLUSTRATIONS|"
    r"EDITOR'?S?\s+NOTE|INTRODUCTORY\s+NOTE|PUBLISHER'?S?\s+NOTE|PREFATORY\s+NOTE|PROLOGUE)\b",
    re.I,
)
_FRONTMATTER_TEXT_RE = re.compile(
    r"\b(frontispiece|table of contents|i dedicate this book|written for his boys|"
    r"editor'?s? note|prefatory note|at the time of his death|after his death|after her death|"
    r"compiled this memoir|compile this memoir|prepare an autobiography|put together my reminiscences|"
    r"the autobiography which this book contains|the author of this autobiography|published in the outlook|"
    r"these three volumes were printed|taken from his own mouth|copyright,\s*\d{4})\b",
    re.I,
)


def _is_frontmatter_paragraph(chap_title: str, p_text: str, p_idx: int, has_real_chapters: bool) -> bool:
    if chap_title == "Preface / Opening":
        if has_real_chapters and p_idx <= 15:
            return True
        if _FRONTMATTER_TEXT_RE.search(p_text):
            return True
        # Detect Table of Contents lines (many dots or trailing page numbers)
        if p_text.count("...") >= 2 or re.search(r"\bCHAPTER\s+[IVXLCDM\d]+\b.*\b\d{1,3}\s*$", p_text, re.I):
            return True
        return False
    if _FRONTMATTER_HEADING_RE.match(chap_title):
        return True
    if p_idx <= 3 and _FRONTMATTER_TEXT_RE.search(p_text):
        return True
    return False


def _normalize_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return text


def _split_book_into_chapters(clean_text: str) -> list[tuple[str, str]]:
    lines = _normalize_text(clean_text).split("\n")
    chapters: list[tuple[str, list[str]]] = []
    cur_title = "Preface / Opening"
    cur_lines: list[str] = []
    seen_chapter_titles: dict[str, int] = {}

    for line in lines:
        m = _CHAPTER_LINE_RE.match(line)
        fm = _FRONTMATTER_HEADING_RE.match(line) if not m else None
        if m or fm:
            if cur_lines and "".join(cur_lines).strip():
                chapters.append((cur_title, cur_lines))
            raw_title = " ".join((m.group(1) if m else line).split())[:80]
            cnt = seen_chapter_titles.get(raw_title, 0) + 1
            seen_chapter_titles[raw_title] = cnt
            cur_title = raw_title if cnt == 1 else f"{raw_title} ({cnt})"
            cur_lines = []
        else:
            cur_lines.append(line)

    if cur_lines and "".join(cur_lines).strip():
        chapters.append((cur_title, cur_lines))

    if not chapters:
        return [("Body", clean_text)]
    return [(title, "\n".join(body_lines)) for title, body_lines in chapters]


def ingest_autobiography(item: dict[str, Any], runs_root: Path) -> Path:
    """Run Stage 0 & Stage 1 for a single autobiography item from screening catalog."""
    item_id = item["item_id"]
    person_id = f"P_{item_id}"
    run_dir = runs_root / item_id
    run_dir.mkdir(parents=True, exist_ok=True)

    title_str = str(item.get("title") or "")
    author_str = str(item.get("author") or "")
    resolved_subj, resolved_mode, resolved_compiler = resolve_book_subject_and_mode(
        title_str, author_str, fp_ratio=item.get("first_person_ratio")
    )
    display_name = item.get("subject_name") or resolved_subj or author_str or title_str
    narrative_mode = item.get("narrative_mode") or resolved_mode
    compiler_or_author = item.get("compiler_or_author") if "compiler_or_author" in item else resolved_compiler

    source_obj = {
        "schema_version": SCHEMA_VERSION,
        "book_id": item_id,
        "title": item.get("title"),
        "collection": item.get("collection"),
        "file_path": item.get("file_path"),
        "subject": {
            "person_id": person_id,
            "display_name": display_name,
            "birth_year": None,
        },
        "source": {
            "type": "autobiography",
            "narrative_mode": narrative_mode,
            "compiler_or_author": compiler_or_author,
            "language": item.get("language", "en"),
            "publication_date": None,
        },
        "permission": {
            "status": "approved",
            "reference": item.get("license", "Public Domain"),
        },
    }
    (run_dir / "00_source.json").write_text(
        json.dumps(source_obj, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    raw = Path(item["file_path"]).read_text(encoding="utf-8", errors="ignore")
    clean = strip_gutenberg_boilerplate(raw)
    chapters = _split_book_into_chapters(clean)

    segments: list[dict[str, Any]] = []
    seg_idx = 0
    has_real_chapters = any(bool(_CHAPTER_LINE_RE.match(t)) for t, _ in chapters)
    for chap_title, chap_body in chapters:
        # Split into paragraphs separated by blank lines while tracking exact char offsets
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n+", chap_body) if p.strip()]
        normalized_chap = "\n\n".join(" ".join(p.split()) for p in paragraphs)
        cursor = 0
        for p_idx, raw_p in enumerate(paragraphs, 1):
            p_text = " ".join(raw_p.split())
            if len(p_text) < 20:
                cursor += len(p_text) + 2
                continue
            start = normalized_chap.find(p_text, cursor)
            if start < 0:
                start = cursor
            end = start + len(p_text)
            cursor = end
            seg_idx += 1
            segments.append(
                {
                    "book_id": item_id,
                    "person_id": person_id,
                    "segment_id": f"SEG{seg_idx:04d}",
                    "chapter": chap_title,
                    "paragraph": p_idx,
                    "char_start": start,
                    "char_end": end,
                    "is_frontmatter": _is_frontmatter_paragraph(chap_title, p_text, p_idx, has_real_chapters),
                    "text": p_text,
                }
            )

    with (run_dir / "01_segments.jsonl").open("w", encoding="utf-8") as f:
        for seg in segments:
            f.write(json.dumps(seg, ensure_ascii=False) + "\n")

    return run_dir


def ingest_interview(item: dict[str, Any], runs_root: Path) -> Path:
    """Run Stage 0 & Stage 1 for a single interview (Changelog or ConvoKit)."""
    item_id = item["item_id"]
    person_id = f"P_{item_id}"
    subject_name = item.get("subject_name") or "Guest"
    run_dir = runs_root / item_id
    run_dir.mkdir(parents=True, exist_ok=True)

    source_obj = {
        "schema_version": SCHEMA_VERSION,
        "book_id": item_id,
        "title": item.get("title"),
        "collection": item.get("collection"),
        "file_path": item.get("file_path"),
        "subject": {
            "person_id": person_id,
            "display_name": subject_name,
            "birth_year": None,
        },
        "source": {
            "type": "interview",
            "language": item.get("language", "en"),
            "publication_date": None,
        },
        "permission": {
            "status": "approved",
            "reference": item.get("license", "MIT / CC BY 4.0"),
        },
    }
    (run_dir / "00_source.json").write_text(
        json.dumps(source_obj, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    turns_raw: list[tuple[str, str, str]] = []  # (speaker_name, speaker_role, text)
    if item.get("collection") in ("changelog_interviews_en", "uploaded_interviews"):
        raw = Path(item["file_path"]).read_text(encoding="utf-8", errors="ignore")
        parsed_turns = _parse_changelog_turns(raw)
        if not parsed_turns:
            parsed_turns = [(subject_name, " ".join(raw.split()))]
        for spk, body in parsed_turns:
            low = spk.lower()
            if low in _CHANGELOG_HOSTS or low in ("host", "interviewer", "主持人", "记者"):
                role = "interviewer"
            elif spk == subject_name:
                role = "subject"
            else:
                role = "other"
            turns_raw.append((spk, role, body))
    elif item.get("collection") == "convokit_news_interview_en":
        cid = item["conversation_id"]
        utts: list[dict[str, Any]] = []
        with Path(item["file_path"]).open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                u = json.loads(line)
                if u.get("conversation_id") == cid:
                    utts.append(u)
        utts.sort(key=lambda x: (x.get("meta") or {}).get("turn_order", 0))
        for u in utts:
            spk = u.get("speaker") or "UNKNOWN"
            body = " ".join((u.get("text") or "").split())
            if not body:
                continue
            if spk.upper().endswith("_HOST") or spk.upper() == "HOST":
                role = "interviewer"
            elif spk == subject_name:
                role = "subject"
            else:
                role = "other"
            turns_raw.append((spk, role, body))

    segments: list[dict[str, Any]] = []
    cursor = 0
    for idx, (spk, role, body) in enumerate(turns_raw, 1):
        start = cursor
        end = start + len(body)
        cursor = end + 1
        segments.append(
            {
                "book_id": item_id,
                "person_id": person_id,
                "segment_id": f"SEG{idx:04d}",
                "chapter": "Interview Transcript",
                "paragraph": idx,
                "turn_index": idx,
                "speaker_name": spk,
                "speaker_role": role,
                "char_start": start,
                "char_end": end,
                "text": body,
            }
        )

    with (run_dir / "01_segments.jsonl").open("w", encoding="utf-8") as f:
        for seg in segments:
            f.write(json.dumps(seg, ensure_ascii=False) + "\n")

    return run_dir


def ingest_item_by_id(item_id: str, runs_root: Path) -> Path:
    """Look up item_id in screening catalogs and run Stage 0-1."""
    cat_dir = runs_root / "_catalog"
    for fname in ("books_screening.jsonl", "interviews_screening.jsonl"):
        p = cat_dir / fname
        if not p.exists():
            continue
        with p.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                item = json.loads(line)
                if item.get("item_id") == item_id:
                    if item.get("source_type") == "interview":
                        return ingest_interview(item, runs_root)
                    return ingest_autobiography(item, runs_root)
    raise ValueError(f"Item '{item_id}' not found in screening catalog under {cat_dir}")
