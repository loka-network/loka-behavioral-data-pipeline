"""Zero-cost Stage 0 screening for local autobiographies and interviews."""

from __future__ import annotations

import csv
import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

DEFAULT_DATASETS_ROOT = Path("/Users/liudongqi/datasets")

_FIRST_PERSON_RE = re.compile(r"\b(I|my|me|myself)\b")
_THIRD_PERSON_RE = re.compile(r"\b(he|his|him|himself|she|her|herself)\b", re.I)
_YEAR_AGE_RE = re.compile(
    r"\b(1[6-9]\d{2}|20[0-2]\d)\b|\b(at the age of|when I was \d+|\d+ years old|in my \w+ year)\b",
    re.I,
)
_DECISION_RE = re.compile(
    r"\b(?:I|he|she)\s+(?:decided|refused|chose|resolved|determined|accepted|declined|"
    r"resigned|left|agreed|insisted|regretted|realized)\b|\b(?:because I|my reason|his reason|her reason)\b",
    re.I,
)
_CHAPTER_RE = re.compile(
    r"(?m)^\s*(CHAPTER|Chapter|BOOK|PART)\s+([IVXLCDM]+|\d+)\b"
)
_PG_START_RE = re.compile(r"\*\*\*\s*START OF (THE|THIS) PROJECT GUTENBERG EBOOK.*?\*\*\*", re.I | re.S)
_PG_END_RE = re.compile(r"\*\*\*\s*END OF (THE|THIS) PROJECT GUTENBERG EBOOK.*", re.I | re.S)

_NON_BIO_EXCLUDE_RE = re.compile(r"\b(poems|works of|collected works|dictionary|encyclopedia)\b", re.I)
_BIO_EXCLUDE_TITLE_RE = re.compile(
    r"\b(a biography of|biography of|life of|the life of|letters of|correspondence|"
    r"a memoir of|memoir of|memoirs of|reminiscences of|life, letters|his love story|designated successor|"
    r"a memoir\b|memoir and correspondence|adventures and letters|life and speeches of|life and times of|"
    r"life and letters of|life and romances of)\b",
    re.I,
)
_SUBJECT_FROM_TITLE_RE = re.compile(
    r"(?:a\s+memoir\s+of|memoirs?\s+of|a\s+biography\s+of|biography\s+of|"
    r"the\s+life\s+(?:and\s+(?:letters|times|speeches|writings|romances|adventures|correspondence)\s+)?of|"
    r"life\s+(?:and\s+(?:letters|times|speeches|writings|romances|adventures|correspondence)\s+)?of|"
    r"reminiscences\s+of|recollections\s+of|letters\s+of)\s+([^:;(\n]+)",
    re.I,
)
_AUTO_INCLUDE_TITLE_RE = re.compile(
    r"\b(autobiography|my life|personal memoirs|my own story|story of my life|about myself|as i remember|"
    r"my larger education|my literary passions|years of my youth|confessions of|memories of my life|"
    r"sketches from my life|recollections of my|diary|i'd like to do it again)\b",
    re.I,
)


def _author_matches_title_subject(title: str, author: str) -> bool:
    """Return True if the author's surname appears in the title (e.g. Personal Memoirs of P. H. Sheridan)."""
    if not author or author.lower() == "unknown":
        return False
    # Ignore multi-author editorial compilations like 'Louisa Brooks and Alice Drummond-Hay'
    if " and " in author.lower() or ";" in author:
        return False
    words = [w.lower() for w in re.findall(r"[A-Za-z]{3,}", author)]
    if not words:
        return False
    surname = words[-1]
    title_low = title.lower()
    return bool(re.search(rf"\b{re.escape(surname)}\b", title_low))


def resolve_book_subject_and_mode(
    title: str,
    author: str,
    fp_ratio: float | None = None,
) -> tuple[str, str, str | None]:
    """Identify (subject_name, narrative_mode, compiler_or_author) for a book.

    Supports both first-person autobiographies and third-person / family-compiled biographies
    so we preserve valuable biographical corpora while preventing narrator/subject confusion.
    """
    t = (title or "").strip()
    a = (author or "").strip()
    t_low = t.lower()
    is_self_title = (
        "my " in t_low
        or "myself" in t_low
        or "autobiography" in t_low
        or _author_matches_title_subject(t, a)
    )
    has_bio_title = bool(_BIO_EXCLUDE_TITLE_RE.search(t))
    is_compiled_or_third = (has_bio_title and not is_self_title) or (
        fp_ratio is not None and fp_ratio < 0.35 and not is_self_title
    )

    if is_compiled_or_third:
        m = _SUBJECT_FROM_TITLE_RE.search(t)
        subj = m.group(1).strip(" ,.-—") if m else ""
        # Strip trailing editorial phrases like "by his daughter" or "Volume I"
        subj = re.sub(r"\s*,?\s*\b(vol\.?\s*\d+|volume\s+[ivxlcdm\d]+|by\s+.*|k\.?c\.?b\.?.*)$", "", subj, flags=re.I).strip(" ,.-—")
        if len(subj) < 3 or subj.lower().startswith("my "):
            subj = a or t
        compiler = a if (a and a.lower() != "unknown" and a.lower() != subj.lower()) else None
        return subj, "third_person_or_compiled", compiler

    subj = a if (a and a.lower() != "unknown") else t
    return subj, "first_person", None

_CHANGELOG_HOSTS = {
    "adam stacoviak",
    "jerod santo",
    "andrew thorp",
    "wynn netherland",
    "gerhard lazu",
    "nick nisi",
    "kevin ball",
    "amelia wattenberger",
    "chris benson",
    "daniel whitenack",
    "break",
    "sponsor",
    "ad",
    "mat ryer",
    "johnny boursiquot",
    "angelica hill",
    "kris brandow",
    "ian lopshire",
}
_CHANGELOG_SPEAKER_RE = re.compile(r"(?m)^\*\*([^*\n]{1,60}?):\*\*\s*")
_PLAIN_SPEAKER_RE = re.compile(r"(?m)^([A-Za-z\u4e00-\u9fff][A-Za-z0-9\u4e00-\u9fff ._\-]{0,40})[:：]\s+")


def strip_gutenberg_boilerplate(text: str) -> str:
    m_start = _PG_START_RE.search(text)
    if m_start:
        text = text[m_start.end() :]
    m_end = _PG_END_RE.search(text)
    if m_end:
        text = text[: m_end.start()]
    return text.strip()


def _score_book_text(
    item_id: str,
    title: str,
    author: str,
    language: str,
    collection: str,
    file_path: Path,
    license_note: str,
) -> dict[str, Any]:
    raw = file_path.read_text(encoding="utf-8", errors="ignore")
    clean = strip_gutenberg_boilerplate(raw)
    words_total = len(clean.split())

    # Sample up to 120k chars from middle/body to stay fast and avoid prefaces
    start_idx = min(len(clean) // 10, 8000)
    sample = clean[start_idx : start_idx + 120_000]
    sample_words = max(len(sample.split()), 1)

    fp_count = len(_FIRST_PERSON_RE.findall(sample))
    tp_count = len(_THIRD_PERSON_RE.findall(sample))
    fp_ratio = fp_count / max(fp_count + tp_count, 1)

    year_age_hits = len(_YEAR_AGE_RE.findall(sample))
    year_age_per_10k = year_age_hits * 10_000.0 / sample_words

    decision_hits = len(_DECISION_RE.findall(sample))
    decision_per_10k = decision_hits * 10_000.0 / sample_words

    chapter_count = len(_CHAPTER_RE.findall(clean))

    reasons: list[str] = []
    score = 0.0

    # Language check
    is_en = language.lower().startswith("en")
    if not is_en:
        reasons.append(f"非英文({language})")

    # Title & narrative perspective detection (support BOTH first-person and third-person/compiled biographies)
    is_non_bio = bool(_NON_BIO_EXCLUDE_RE.search(title))
    title_auto_include = bool(_AUTO_INCLUDE_TITLE_RE.search(title))
    subject_name, narrative_mode, compiler_or_author = resolve_book_subject_and_mode(title, author, fp_ratio=fp_ratio)
    is_third_person_memoir = narrative_mode == "third_person_or_compiled"

    if title_auto_include and not is_third_person_memoir:
        score += 18
        reasons.append("书名明确自传/回忆录")
    elif is_third_person_memoir:
        score += 12
        reasons.append(f"第三人称/他人整理传记（传主：{subject_name}）")
    if is_non_bio:
        score -= 45
        reasons.append("排除：非传记类作品集/诗集")

    # Narrative perspective clarity (up to 35 pts)
    if is_en:
        if not is_third_person_memoir:
            if fp_ratio >= 0.55:
                score += 35
                reasons.append(f"第一人称占比高({fp_ratio:.0%})")
            elif fp_ratio >= 0.40:
                score += 20
                reasons.append(f"第一人称占比中({fp_ratio:.0%})")
            else:
                score += 15
                reasons.append(f"第三人称叙述为主({1 - fp_ratio:.0%})")
        else:
            score += 28
            reasons.append("已启用第三人称传主隔离模式")

    # Timeline anchor density (up to 20 pts)
    if year_age_per_10k >= 25:
        score += 20
        reasons.append("时间锚点丰富")
    elif year_age_per_10k >= 10:
        score += 12
    else:
        reasons.append("时间锚点较少")

    # Decision density (up to 20 pts)
    if decision_per_10k >= 12:
        score += 20
        reasons.append("决策/行动叙述密集")
    elif decision_per_10k >= 5:
        score += 12
    else:
        reasons.append("决策叙述偏少")

    # Length & chapter structure (up to 15 pts)
    if 15_000 <= words_total <= 150_000:
        score += 10
    elif words_total < 5_000:
        score -= 15
        reasons.append("篇幅过短")
    if chapter_count >= 5:
        score += 5
        reasons.append(f"章节清晰({chapter_count}章)")

    score = max(0.0, min(100.0, round(score, 1)))
    if is_non_bio or words_total < 3_000:
        tier = "C_exclude"
    elif score >= 75:
        tier = "A_recommended"
    elif score >= 45:
        tier = "B_candidate"
    else:
        tier = "C_exclude"

    return {
        "item_id": item_id,
        "source_type": "autobiography",
        "collection": collection,
        "title": title,
        "author": author,
        "subject_name": subject_name,
        "narrative_mode": narrative_mode,
        "compiler_or_author": compiler_or_author,
        "language": language,
        "license": license_note,
        "file_path": str(file_path),
        "word_count": words_total,
        "chapter_count": chapter_count,
        "first_person_ratio": round(fp_ratio, 4),
        "year_age_per_10k": round(year_age_per_10k, 2),
        "decision_per_10k": round(decision_per_10k, 2),
        "score": score,
        "tier": tier,
        "reasons": reasons,
    }


def screen_all_books(datasets_root: Path = DEFAULT_DATASETS_ROOT) -> list[dict[str, Any]]:
    """Screen all books in bettergutenberg_autobiography_txt and gutenberg_bio."""
    results: list[dict[str, Any]] = []

    # 1. bettergutenberg_autobiography_txt
    bg_dir = datasets_root / "bettergutenberg_autobiography_txt"
    if bg_dir.exists():
        for txt in sorted(bg_dir.glob("*.txt")):
            stem = txt.stem
            if " — " in stem:
                title, author = stem.split(" — ", 1)
            else:
                title, author = stem, "Unknown"
            item_id = f"bg_{re.sub(r'[^a-z0-9]+', '_', stem.lower()).strip('_')[:48]}"
            results.append(
                _score_book_text(
                    item_id=item_id,
                    title=title.strip(),
                    author=author.strip(),
                    language="en",
                    collection="bettergutenberg_autobiography_txt",
                    file_path=txt,
                    license_note="Public Domain / Internal Research",
                )
            )

    # 2. gutenberg_bio
    gb_meta = datasets_root / "gutenberg_bio" / "metadata.csv"
    gb_books = datasets_root / "gutenberg_bio" / "books"
    if gb_meta.exists() and gb_books.exists():
        with gb_meta.open("r", encoding="utf-8", errors="ignore") as f:
            reader = csv.DictReader(f)
            for row in reader:
                tid = (row.get("Text#") or "").strip()
                if not tid:
                    continue
                txt = gb_books / f"{tid}.txt"
                if not txt.exists():
                    continue
                results.append(
                    _score_book_text(
                        item_id=f"pg_{tid}",
                        title=(row.get("Title") or tid).strip().replace("\n", " "),
                        author=(row.get("Authors") or "Unknown").strip().replace("\n", " "),
                        language=(row.get("Language") or "en").strip(),
                        collection="gutenberg_bio",
                        file_path=txt,
                        license_note="Public Domain (USA)",
                    )
                )

    # 3. uploaded_books (uploaded via Web UI)
    up_books = datasets_root / "uploaded_books"
    if up_books.exists():
        for txt in sorted(up_books.rglob("*")):
            if not txt.is_file() or txt.suffix.lower() not in (".txt", ".md"):
                continue
            stem = txt.stem
            if " — " in stem:
                title, author = stem.split(" — ", 1)
            elif " - " in stem:
                title, author = stem.split(" - ", 1)
            else:
                title, author = stem, "Unknown"
            item_id = f"upb_{re.sub(r'[^a-z0-9]+', '_', stem.lower()).strip('_')[:48]}"
            results.append(
                _score_book_text(
                    item_id=item_id,
                    title=title.strip(),
                    author=author.strip(),
                    language="en",
                    collection="uploaded_books",
                    file_path=txt,
                    license_note="Uploaded (Internal)",
                )
            )

    results.sort(key=lambda x: (-x["score"], -x["decision_per_10k"], x["title"]))
    return results


def _parse_changelog_turns(text: str) -> list[tuple[str, str]]:
    matches = list(_CHANGELOG_SPEAKER_RE.finditer(text))
    if not matches:
        matches = list(_PLAIN_SPEAKER_RE.finditer(text))
    turns: list[tuple[str, str]] = []
    for idx, m in enumerate(matches):
        speaker = m.group(1).strip()
        start = m.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
        body = " ".join(text[start:end].split())
        if body:
            turns.append((speaker, body))
    return turns


def screen_all_interviews(datasets_root: Path = DEFAULT_DATASETS_ROOT) -> list[dict[str, Any]]:
    """Screen interviews in changelog_interviews_en and convokit_news_interview_en."""
    results: list[dict[str, Any]] = []

    # 1. Changelog podcast interviews
    cl_dir = datasets_root / "changelog_interviews_en"
    if cl_dir.exists():
        for txt in sorted(cl_dir.glob("*/*_transcript.txt")):
            year = txt.parent.name
            title = txt.stem.replace("_transcript", "").strip()
            raw = txt.read_text(encoding="utf-8", errors="ignore")
            turns = _parse_changelog_turns(raw)
            if not turns:
                continue
            guest_words: dict[str, int] = defaultdict(int)
            guest_turns: dict[str, int] = defaultdict(int)
            guest_texts: dict[str, list[str]] = defaultdict(list)
            for spk, body in turns:
                if spk.lower() in _CHANGELOG_HOSTS:
                    continue
                wc = len(body.split())
                guest_words[spk] += wc
                guest_turns[spk] += 1
                guest_texts[spk].append(body)

            if not guest_words:
                continue
            main_guest = max(guest_words, key=lambda k: guest_words[k])
            subj_words = guest_words[main_guest]
            subj_turns = guest_turns[main_guest]
            subj_blob = " ".join(guest_texts[main_guest])
            dec_hits = len(_DECISION_RE.findall(subj_blob))
            dec_per_10k = dec_hits * 10_000.0 / max(subj_words, 1)
            ya_hits = len(_YEAR_AGE_RE.findall(subj_blob))
            ya_per_10k = ya_hits * 10_000.0 / max(subj_words, 1)

            score = 0.0
            reasons: list[str] = []
            if subj_words >= 3000:
                score += 35
                reasons.append(f"受访者发言充分({subj_words}词)")
            elif subj_words >= 1500:
                score += 22
            else:
                reasons.append("发言偏短")
            if subj_turns >= 25:
                score += 20
                reasons.append(f"多轮深度问答({subj_turns}轮)")
            elif subj_turns >= 10:
                score += 10
            if dec_per_10k >= 10:
                score += 25
                reasons.append("决策/动机表达密集")
            elif dec_per_10k >= 4:
                score += 15
            if len(guest_words) == 1:
                score += 20
                reasons.append("单一核心受访者")
            elif len(guest_words) <= 2:
                score += 10

            score = max(0.0, min(100.0, round(score, 1)))
            tier = "A_recommended" if score >= 75 else ("B_candidate" if score >= 45 else "C_exclude")
            slug = re.sub(r"[^a-z0-9]+", "_", f"{year}_{title}".lower()).strip("_")[:56]
            results.append(
                {
                    "item_id": f"cl_{slug}",
                    "source_type": "interview",
                    "collection": "changelog_interviews_en",
                    "title": f"[{year}] {title}",
                    "subject_name": main_guest,
                    "guest_count": len(guest_words),
                    "language": "en",
                    "license": "MIT",
                    "file_path": str(txt),
                    "total_turns": len(turns),
                    "subject_turns": subj_turns,
                    "subject_word_count": subj_words,
                    "year_age_per_10k": round(ya_per_10k, 2),
                    "decision_per_10k": round(dec_per_10k, 2),
                    "score": score,
                    "tier": tier,
                    "reasons": reasons,
                }
            )

    # 2. ConvoKit NewsInterview
    ck_file = datasets_root / "convokit_news_interview_en" / "utterances.jsonl"
    if ck_file.exists():
        convs: dict[str, list[dict[str, Any]]] = defaultdict(list)
        with ck_file.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                u = json.loads(line)
                convs[u["conversation_id"]].append(u)
        for cid, utts in convs.items():
            utts.sort(key=lambda x: (x.get("meta") or {}).get("turn_order", 0))
            guest_words = defaultdict(int)
            guest_turns = defaultdict(int)
            guest_texts = defaultdict(list)
            program = ""
            date = ""
            for u in utts:
                spk = u.get("speaker") or "UNKNOWN"
                meta = u.get("meta") or {}
                if not program:
                    program = meta.get("program") or ""
                    date = meta.get("date") or ""
                if spk.upper().endswith("_HOST") or spk.upper() == "HOST":
                    continue
                txt = u.get("text") or ""
                guest_words[spk] += len(txt.split())
                guest_turns[spk] += 1
                guest_texts[spk].append(txt)
            if not guest_words:
                continue
            main_guest = max(guest_words, key=lambda k: guest_words[k])
            subj_words = guest_words[main_guest]
            subj_turns = guest_turns[main_guest]
            subj_blob = " ".join(guest_texts[main_guest])
            dec_per_10k = len(_DECISION_RE.findall(subj_blob)) * 10_000.0 / max(subj_words, 1)
            ya_per_10k = len(_YEAR_AGE_RE.findall(subj_blob)) * 10_000.0 / max(subj_words, 1)

            score = 0.0
            reasons = []
            if subj_words >= 1200:
                score += 35
                reasons.append(f"发言较充分({subj_words}词)")
            elif subj_words >= 600:
                score += 20
            else:
                reasons.append("新闻短访谈")
            if subj_turns >= 12:
                score += 20
            elif subj_turns >= 6:
                score += 10
            if dec_per_10k >= 10:
                score += 25
                reasons.append("决策/动机表达密集")
            elif dec_per_10k >= 4:
                score += 15
            if len(guest_words) == 1:
                score += 20
                reasons.append("单一核心受访者")

            score = max(0.0, min(100.0, round(score, 1)))
            tier = "A_recommended" if score >= 75 else ("B_candidate" if score >= 45 else "C_exclude")
            results.append(
                {
                    "item_id": f"ck_{cid}",
                    "source_type": "interview",
                    "collection": "convokit_news_interview_en",
                    "title": f"[{date}] {program} - {main_guest}" if date else f"{cid} - {main_guest}",
                    "subject_name": main_guest,
                    "guest_count": len(guest_words),
                    "language": "en",
                    "license": "CC BY 4.0",
                    "file_path": str(ck_file),
                    "conversation_id": cid,
                    "total_turns": len(utts),
                    "subject_turns": subj_turns,
                    "subject_word_count": subj_words,
                    "year_age_per_10k": round(ya_per_10k, 2),
                    "decision_per_10k": round(dec_per_10k, 2),
                    "score": score,
                    "tier": tier,
                    "reasons": reasons,
                }
            )

    # 3. uploaded_interviews (uploaded via Web UI)
    up_iv_dir = datasets_root / "uploaded_interviews"
    if up_iv_dir.exists():
        for txt in sorted(up_iv_dir.rglob("*")):
            if not txt.is_file() or txt.suffix.lower() not in (".txt", ".md"):
                continue
            raw = txt.read_text(encoding="utf-8", errors="ignore")
            turns = _parse_changelog_turns(raw)
            if not turns:
                turns = [("Subject", " ".join(raw.split()))]
            guest_words = defaultdict(int)
            guest_turns = defaultdict(int)
            guest_texts = defaultdict(list)
            for spk, body in turns:
                low = spk.lower()
                if low in _CHANGELOG_HOSTS or low in ("host", "interviewer", "主持人", "记者"):
                    continue
                guest_words[spk] += len(body.split())
                guest_turns[spk] += 1
                guest_texts[spk].append(body)
            if not guest_words:
                guest_words["Subject"] = len(raw.split())
                guest_turns["Subject"] = len(turns)
                guest_texts["Subject"] = [raw]
            main_guest = max(guest_words, key=lambda k: guest_words[k])
            subj_words = guest_words[main_guest]
            subj_turns = guest_turns[main_guest]
            subj_blob = " ".join(guest_texts[main_guest])
            dec_per_10k = len(_DECISION_RE.findall(subj_blob)) * 10_000.0 / max(subj_words, 1)
            ya_per_10k = len(_YEAR_AGE_RE.findall(subj_blob)) * 10_000.0 / max(subj_words, 1)
            score = min(100.0, round(40.0 + min(30.0, subj_words / 100.0) + min(30.0, dec_per_10k * 2.0), 1))
            tier = "A_recommended" if score >= 75 else ("B_candidate" if score >= 45 else "C_exclude")
            slug = re.sub(r"[^a-z0-9]+", "_", txt.stem.lower()).strip("_")[:52] or "item"
            results.append(
                {
                    "item_id": f"upi_{slug}",
                    "source_type": "interview",
                    "collection": "uploaded_interviews",
                    "title": txt.stem,
                    "subject_name": main_guest,
                    "guest_count": len(guest_words),
                    "language": "en",
                    "license": "Uploaded (Internal)",
                    "file_path": str(txt),
                    "total_turns": len(turns),
                    "subject_turns": subj_turns,
                    "subject_word_count": subj_words,
                    "year_age_per_10k": round(ya_per_10k, 2),
                    "decision_per_10k": round(dec_per_10k, 2),
                    "score": score,
                    "tier": tier,
                    "reasons": ["网页上传访谈"],
                }
            )

    results.sort(key=lambda x: (-x["score"], -x["subject_word_count"], x["title"]))
    return results


def write_screening_catalog(
    runs_root: Path,
    datasets_root: Path = DEFAULT_DATASETS_ROOT,
) -> dict[str, Any]:
    """Run full book & interview screening and persist JSONL catalogs under runs/_catalog/."""
    cat_dir = runs_root / "_catalog"
    cat_dir.mkdir(parents=True, exist_ok=True)

    books = screen_all_books(datasets_root)
    interviews = screen_all_interviews(datasets_root)

    with (cat_dir / "books_screening.jsonl").open("w", encoding="utf-8") as f:
        for b in books:
            f.write(json.dumps(b, ensure_ascii=False) + "\n")
    with (cat_dir / "interviews_screening.jsonl").open("w", encoding="utf-8") as f:
        for iv in interviews:
            f.write(json.dumps(iv, ensure_ascii=False) + "\n")

    summary = {
        "books_total": len(books),
        "books_recommended": sum(1 for b in books if b["tier"] == "A_recommended"),
        "books_candidate": sum(1 for b in books if b["tier"] == "B_candidate"),
        "books_excluded": sum(1 for b in books if b["tier"] == "C_exclude"),
        "interviews_total": len(interviews),
        "interviews_recommended": sum(1 for i in interviews if i["tier"] == "A_recommended"),
        "interviews_candidate": sum(1 for i in interviews if i["tier"] == "B_candidate"),
        "interviews_excluded": sum(1 for i in interviews if i["tier"] == "C_exclude"),
    }
    (cat_dir / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return summary
