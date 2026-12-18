#!/usr/bin/env python3
"""Aggregate accumulated lessons, vocabulary bank, and profile stats into review exports.

Scans lessons/* (sorted chronologically), data/vocab_bank.json, and
profile/user_profile.json to emit 6 machine-parsable & study-ready artifacts
into <out-dir> (default: <repo-root>/exports):
  - all_vocab.json
  - all_vocab.csv
  - anki_cards.tsv
  - all_lessons_summary.json
  - review_handbook.md
  - learning_stats.json

Uses Python 3.12 stdlib only.

Usage:
    python3 aggregate_corpus.py --repo-root <path> [--out-dir <path>]
"""

from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import html
import json
from pathlib import Path
import re
import sys
from typing import Any

SCHEMA_VERSION = "1.0.0"
CATEGORIES = ("work", "life", "crossover")


def utc_now_iso() -> str:
    return (
        datetime.now(timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


def normalize_term(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().lower())


def clean_tsv_field(value: str) -> str:
    """Remove raw tabs and newlines so TSV rows stay strictly 3-column valid."""
    return re.sub(r"\s+", " ", value.replace("\t", " ").replace("\r", " ").replace("\n", " ")).strip()


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def load_json_optional(path: Path, default: dict[str, Any]) -> dict[str, Any]:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def scan_lessons(repo_root: Path) -> list[tuple[dict[str, Any], dict[str, Any] | None, Path]]:
    """Scan lessons/*/lesson.json and optional interaction.json, sorted by date."""
    lessons_dir = repo_root / "lessons"
    if not lessons_dir.exists():
        return []

    records: list[tuple[dict[str, Any], dict[str, Any] | None, Path]] = []
    for child in sorted(lessons_dir.iterdir()):
        if not child.is_dir():
            continue
        lesson_path = child / "lesson.json"
        if not lesson_path.exists():
            continue
        lesson = json.loads(lesson_path.read_text(encoding="utf-8"))
        interaction_path = child / "interaction.json"
        interaction = (
            json.loads(interaction_path.read_text(encoding="utf-8"))
            if interaction_path.exists()
            else None
        )
        records.append((lesson, interaction, child))

    records.sort(key=lambda r: (str(r[0].get("date", "")), str(r[0].get("lesson_id", ""))))
    return records


def extract_dialogue_quotes(lesson: dict[str, Any], target_id: str) -> list[dict[str, Any]]:
    """Collect comic panel dialogue lines referencing target_id."""
    quotes: list[dict[str, Any]] = []
    for panel in sorted(lesson.get("panels", []), key=lambda p: int(p.get("panel_number", 0))):
        pnum = int(panel.get("panel_number", 0))
        for dlg in panel.get("dialogues", []):
            if target_id in dlg.get("target_ids", []):
                quotes.append(
                    {
                        "panel_number": pnum,
                        "speaker": dlg.get("speaker", ""),
                        "en": dlg.get("en", ""),
                        "zh": dlg.get("zh", ""),
                    }
                )
    return quotes


def merge_vocab_corpus(
    vocab_bank: dict[str, Any],
    lesson_records: list[tuple[dict[str, Any], dict[str, Any] | None, Path]],
) -> list[dict[str, Any]]:
    """Merge SRS state from vocab_bank.json with rich etymology/examples from lessons."""
    entries: list[dict[str, Any]] = []
    merged_by_key: dict[tuple[str, str], dict[str, Any]] = {}
    merged_by_type_id: dict[tuple[str, str], dict[str, Any]] = {}

    # Seed from vocab_bank first
    for b_item in vocab_bank.get("items", []):
        itype = str(b_item.get("type", "word"))
        term = str(b_item.get("term", ""))
        item_id = str(b_item.get("id", "")).strip()
        key = (itype, normalize_term(term))
        entry = {
            "id": item_id,
            "type": itype,
            "term": term,
            "phonetic": str(b_item.get("phonetic", "")),
            "pos": str(b_item.get("pos", "")),
            "cefr": "",
            "meaning_zh": str(b_item.get("meaning_zh", "")),
            "meaning_en": "",
            "roots": [],
            "etymology": "",
            "memory_hook": "",
            "derivatives": [],
            "nuance_compare": "",
            "literal_vs_idiomatic": "",
            "etymology_or_origin": "",
            "register": "",
            "synonyms_or_variants": [],
            "function_zh": "",
            "structure_breakdown": "",
            "usage_notes": "",
            "common_pitfalls_zh": "",
            "extra_examples": [],
            "status": str(b_item.get("status", "new")),
            "ease_factor": float(b_item.get("ease_factor", 2.5)),
            "interval_days": int(b_item.get("interval_days", 1)),
            "repetitions": int(b_item.get("repetitions", 0)),
            "next_review_date": b_item.get("next_review_date", ""),
            "first_seen": b_item.get("first_seen", ""),
            "last_seen": b_item.get("last_seen", ""),
            "lesson_dates": list(b_item.get("lesson_dates", [])),
            "domain_tags": list(b_item.get("domain_tags", [])),
            "lesson_appearances": [],
        }
        entries.append(entry)
        merged_by_key[key] = entry
        if item_id:
            merged_by_type_id[(itype, item_id)] = entry

    # Enrich from every lesson's rich pedagogical fields
    for lesson, _interaction, _path in lesson_records:
        ldate = str(lesson.get("date", ""))
        lid = str(lesson.get("lesson_id", ""))
        ltitle = str(lesson.get("title_en", ""))
        ldomains = list(lesson.get("domains", []))

        def merge_entry(itype: str, raw: dict[str, Any], term_field: str) -> None:
            term = str(raw.get(term_field, "")).strip()
            if not term:
                return
            raw_id = str(raw.get("id", "")).strip()
            key = (itype, normalize_term(term))
            entry = merged_by_key.get(key)
            if entry is None and raw_id:
                entry = merged_by_type_id.get((itype, raw_id))
            if entry is None:
                entry = {
                    "id": raw_id,
                    "type": itype,
                    "term": term,
                    "phonetic": "",
                    "pos": itype if itype != "word" else "",
                    "cefr": "",
                    "meaning_zh": "",
                    "meaning_en": "",
                    "roots": [],
                    "etymology": "",
                    "memory_hook": "",
                    "derivatives": [],
                    "nuance_compare": "",
                    "literal_vs_idiomatic": "",
                    "etymology_or_origin": "",
                    "register": "",
                    "synonyms_or_variants": [],
                    "function_zh": "",
                    "structure_breakdown": "",
                    "usage_notes": "",
                    "common_pitfalls_zh": "",
                    "extra_examples": [],
                    "status": "new",
                    "ease_factor": 2.5,
                    "interval_days": 1,
                    "repetitions": 0,
                    "next_review_date": "",
                    "first_seen": ldate,
                    "last_seen": ldate,
                    "lesson_dates": [ldate] if ldate else [],
                    "domain_tags": list(ldomains),
                    "lesson_appearances": [],
                }
                entries.append(entry)
                merged_by_key[key] = entry
                if raw_id and (itype, raw_id) not in merged_by_type_id:
                    merged_by_type_id[(itype, raw_id)] = entry
            elif key not in merged_by_key:
                merged_by_key[key] = entry

            # Update scalar & structured details (latest non-empty wins)
            if itype == "word":
                for field in (
                    "phonetic",
                    "pos",
                    "cefr",
                    "meaning_zh",
                    "meaning_en",
                    "etymology",
                    "memory_hook",
                    "nuance_compare",
                ):
                    if raw.get(field):
                        entry[field] = raw[field]
                if raw.get("roots"):
                    entry["roots"] = list(raw["roots"])
                if raw.get("derivatives"):
                    entry["derivatives"] = list(raw["derivatives"])
            elif itype == "phrase":
                for field in (
                    "meaning_zh",
                    "literal_vs_idiomatic",
                    "etymology_or_origin",
                    "memory_hook",
                    "register",
                ):
                    if raw.get(field):
                        entry[field] = raw[field]
                if raw.get("synonyms_or_variants"):
                    entry["synonyms_or_variants"] = list(raw["synonyms_or_variants"])
            else:  # pattern
                if raw.get("function_zh"):
                    entry["function_zh"] = raw["function_zh"]
                    entry["meaning_zh"] = raw["function_zh"]
                for field in (
                    "structure_breakdown",
                    "usage_notes",
                    "common_pitfalls_zh",
                ):
                    if raw.get(field):
                        entry[field] = raw[field]

            # Deduplicate extra examples
            existing_ex = {ex.get("en", "") for ex in entry["extra_examples"]}
            for ex in raw.get("extra_examples", []):
                if ex.get("en") and ex["en"] not in existing_ex:
                    entry["extra_examples"].append(ex)
                    existing_ex.add(ex["en"])

            if ldate and ldate not in entry["lesson_dates"]:
                entry["lesson_dates"].append(ldate)
                entry["lesson_dates"].sort()
            if ldate:
                entry["first_seen"] = (
                    min(entry["first_seen"], ldate) if entry["first_seen"] else ldate
                )
                entry["last_seen"] = (
                    max(entry["last_seen"], ldate) if entry["last_seen"] else ldate
                )
            for d in ldomains:
                if d not in entry["domain_tags"]:
                    entry["domain_tags"].append(d)

            quotes = extract_dialogue_quotes(lesson, str(raw.get("id", "")))
            entry["lesson_appearances"].append(
                {
                    "date": ldate,
                    "lesson_id": lid,
                    "title_en": ltitle,
                    "is_review": bool(raw.get("is_review", False)),
                    "panel_numbers": list(raw.get("panel_numbers", [])),
                    "dialogue_quotes": quotes,
                }
            )

        for w in lesson.get("vocabulary", []):
            merge_entry("word", w, "term")
        for p in lesson.get("phrases", []):
            merge_entry("phrase", p, "term")
        for s in lesson.get("sentence_patterns", []):
            merge_entry("pattern", s, "pattern")

    items = list(entries)
    type_order = {"word": 0, "phrase": 1, "pattern": 2}
    items.sort(
        key=lambda x: (
            str(x.get("first_seen", "")),
            type_order.get(x["type"], 9),
            normalize_term(x["term"]),
        )
    )
    return items


def write_all_vocab_csv(path: Path, items: list[dict[str, Any]]) -> None:
    """Write clean UTF-8 CSV suitable for spreadsheets and Python csv.DictReader."""
    fieldnames = [
        "id",
        "type",
        "term",
        "phonetic",
        "pos",
        "cefr",
        "meaning_zh",
        "meaning_en",
        "roots",
        "etymology_or_origin",
        "memory_hook",
        "status",
        "ease_factor",
        "interval_days",
        "repetitions",
        "next_review_date",
        "first_seen",
        "last_seen",
        "lesson_count",
        "domain_tags",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for item in items:
            roots_str = " + ".join(
                f"{r.get('part', '')}({r.get('meaning', '')})"
                for r in item.get("roots", [])
            )
            origin = (
                item.get("etymology")
                or item.get("etymology_or_origin")
                or item.get("structure_breakdown")
                or ""
            )
            hook = item.get("memory_hook") or item.get("common_pitfalls_zh") or ""
            writer.writerow(
                {
                    "id": item.get("id", ""),
                    "type": item.get("type", ""),
                    "term": item.get("term", ""),
                    "phonetic": item.get("phonetic", ""),
                    "pos": item.get("pos", ""),
                    "cefr": item.get("cefr", ""),
                    "meaning_zh": item.get("meaning_zh", ""),
                    "meaning_en": item.get("meaning_en", ""),
                    "roots": roots_str,
                    "etymology_or_origin": origin,
                    "memory_hook": hook,
                    "status": item.get("status", ""),
                    "ease_factor": item.get("ease_factor", 2.5),
                    "interval_days": item.get("interval_days", 1),
                    "repetitions": item.get("repetitions", 0),
                    "next_review_date": item.get("next_review_date", ""),
                    "first_seen": item.get("first_seen", ""),
                    "last_seen": item.get("last_seen", ""),
                    "lesson_count": len(item.get("lesson_dates", [])),
                    "domain_tags": "; ".join(item.get("domain_tags", [])),
                }
            )


def write_anki_cards_tsv(path: Path, items: list[dict[str, Any]]) -> None:
    """Write 3-column Anki-importable TSV (Front, Back with HTML, Tags)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    lines: list[str] = ["Front\tBack\tTags"]

    for item in items:
        itype = item["type"]
        term = item["term"]
        if itype == "word":
            front_parts = [term]
            if item.get("phonetic"):
                front_parts.append(item["phonetic"])
            if item.get("pos"):
                front_parts.append(f"({item['pos']})")
            front = " ".join(front_parts)
        elif itype == "phrase":
            front = f"{term} [phrase]"
        else:
            front = f"{term} [pattern]"

        back_sections: list[str] = []
        if item.get("meaning_zh"):
            back_sections.append(f"<b>Meaning:</b> {html.escape(str(item['meaning_zh']))}")
        if item.get("meaning_en"):
            back_sections.append(f"<b>EN:</b> {html.escape(str(item['meaning_en']))}")

        if item.get("roots"):
            roots_html = " + ".join(
                f"<code>{html.escape(str(r.get('part', '')))}</code> ({html.escape(str(r.get('meaning', '')))})"
                for r in item["roots"]
            )
            back_sections.append(f"<b>Roots:</b> {roots_html}")

        origin = item.get("etymology") or item.get("etymology_or_origin")
        if origin:
            back_sections.append(f"<b>Etymology:</b> {html.escape(str(origin))}")

        if item.get("structure_breakdown"):
            back_sections.append(
                f"<b>Structure:</b> {html.escape(str(item['structure_breakdown']))}"
            )
        if item.get("common_pitfalls_zh"):
            back_sections.append(
                f"<b>Pitfall:</b> {html.escape(str(item['common_pitfalls_zh']))}"
            )
        if item.get("memory_hook"):
            back_sections.append(
                f"<b>Hook:</b> {html.escape(str(item['memory_hook']))}"
            )

        # Pick best example (comic quote first, then extra_examples)
        example_en = ""
        example_zh = ""
        for app in item.get("lesson_appearances", []):
            if app.get("dialogue_quotes"):
                q = app["dialogue_quotes"][0]
                example_en = str(q.get("en", ""))
                example_zh = str(q.get("zh", ""))
                break
        if not example_en and item.get("extra_examples"):
            ex = item["extra_examples"][0]
            example_en = str(ex.get("en", ""))
            example_zh = str(ex.get("zh", ""))
        if example_en:
            ex_html = f"<b>Example:</b> {html.escape(example_en)}"
            if example_zh:
                ex_html += f" — {html.escape(example_zh)}"
            back_sections.append(ex_html)

        back = "<br>".join(back_sections)

        raw_tags = ["daily-english-comic", itype, f"status::{item.get('status', 'new')}"]
        if item.get("cefr"):
            raw_tags.append(f"cefr::{item['cefr']}")
        for dom in item.get("domain_tags", []):
            raw_tags.append(re.sub(r"\s+", "_", str(dom).strip()))
        # Deduplicate tags preserving order
        seen_tags: set[str] = set()
        clean_tags: list[str] = []
        for t in raw_tags:
            sanitized = re.sub(r"[^A-Za-z0-9_:+-]+", "_", t)
            sanitized = re.sub(r"_+", "_", sanitized).strip("_")
            if sanitized and sanitized not in seen_tags:
                clean_tags.append(sanitized)
                seen_tags.add(sanitized)

        lines.append(
            f"{clean_tsv_field(front)}\t{clean_tsv_field(back)}\t{clean_tsv_field(' '.join(clean_tags))}"
        )

    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_lessons_summary(
    lesson_records: list[tuple[dict[str, Any], dict[str, Any] | None, Path]],
    timestamp: str,
) -> dict[str, Any]:
    """Build chronological all_lessons_summary.json payload."""
    summaries: list[dict[str, Any]] = []
    for lesson, interaction, _path in lesson_records:
        vocab = lesson.get("vocabulary", [])
        phrases = lesson.get("phrases", [])
        patterns = lesson.get("sentence_patterns", [])
        reviews = (
            sum(1 for x in vocab if x.get("is_review"))
            + sum(1 for x in phrases if x.get("is_review"))
            + sum(1 for x in patterns if x.get("is_review"))
        )

        inter_summary: dict[str, Any] = {"recorded": False}
        if interaction is not None:
            err_tags: list[str] = []
            for s in interaction.get("user_sentences", []):
                err_tags.extend(s.get("error_tags", []))
            inter_summary = {
                "recorded": True,
                "recorded_at": interaction.get("recorded_at", ""),
                "difficulty_rating": interaction.get("difficulty_rating"),
                "enjoyment_rating": interaction.get("enjoyment_rating"),
                "humor_feedback": interaction.get("humor_feedback", ""),
                "user_sentences_count": len(interaction.get("user_sentences", [])),
                "error_tags": err_tags,
            }

        summaries.append(
            {
                "date": lesson.get("date", ""),
                "lesson_id": lesson.get("lesson_id", ""),
                "title_en": lesson.get("title_en", ""),
                "title_zh": lesson.get("title_zh", ""),
                "category": lesson.get("category", ""),
                "domains": lesson.get("domains", []),
                "difficulty_cefr": lesson.get("difficulty_cefr", ""),
                "art_style": lesson.get("art_style", ""),
                "cast": lesson.get("cast", []),
                "scenario_summary_zh": lesson.get("scenario_summary_zh", ""),
                "panel_count": len(lesson.get("panels", [])),
                "target_counts": {
                    "words": len(vocab),
                    "phrases": len(phrases),
                    "patterns": len(patterns),
                    "reviews": reviews,
                },
                "target_terms": {
                    "words": [w.get("term", "") for w in vocab],
                    "phrases": [p.get("term", "") for p in phrases],
                    "patterns": [s.get("pattern", "") for s in patterns],
                },
                "interaction": inter_summary,
            }
        )

    return {
        "schema_version": SCHEMA_VERSION,
        "generated_at": timestamp,
        "total_lessons": len(summaries),
        "lessons": summaries,
    }


def build_learning_stats(
    profile: dict[str, Any],
    merged_items: list[dict[str, Any]],
    lessons_summary: dict[str, Any],
    timestamp: str,
) -> dict[str, Any]:
    """Compute cumulative metrics across lessons, vocabulary SRS, and diagnostics."""
    lessons = lessons_summary["lessons"]
    total_lessons = len(lessons)

    cat_counts = {c: 0 for c in CATEGORIES}
    domain_counts: dict[str, int] = {}
    diff_dist: dict[str, int] = {"too_easy": 0, "just_right": 0, "too_hard": 0}
    enjoyments: list[int] = []
    interactions_recorded = 0

    for l in lessons:
        cat = l.get("category")
        if cat in cat_counts:
            cat_counts[cat] += 1
        for d in l.get("domains", []):
            domain_counts[d] = domain_counts.get(d, 0) + 1
        inter = l.get("interaction", {})
        if inter.get("recorded"):
            interactions_recorded += 1
            dr = inter.get("difficulty_rating")
            if dr in diff_dist:
                diff_dist[dr] += 1
            er = inter.get("enjoyment_rating")
            if isinstance(er, int):
                enjoyments.append(er)

    cat_actual_ratio = {
        c: round(cat_counts[c] / total_lessons, 4) if total_lessons > 0 else 0.0
        for c in CATEGORIES
    }
    target_ratio = profile.get("content_preferences", {}).get(
        "work_life_ratio", {"work": 0.4, "life": 0.4, "crossover": 0.2}
    )

    counts_by_type = {"word": 0, "phrase": 0, "pattern": 0}
    counts_by_status = {"new": 0, "learning": 0, "fuzzy": 0, "mastered": 0}
    ease_values: list[float] = []
    for item in merged_items:
        itype = item.get("type", "word")
        counts_by_type[itype] = counts_by_type.get(itype, 0) + 1
        status = item.get("status", "new")
        counts_by_status[status] = counts_by_status.get(status, 0) + 1
        ease_values.append(float(item.get("ease_factor", 2.5)))

    total_items = len(merged_items)
    mastered = counts_by_status.get("mastered", 0)
    mastery_rate = round(mastered / total_items, 4) if total_items > 0 else 0.0
    avg_ease = (
        round(sum(ease_values) / len(ease_values), 2) if ease_values else 0.0
    )
    avg_enjoyment = (
        round(sum(enjoyments) / len(enjoyments), 2) if enjoyments else None
    )

    diagnostics = profile.get("learning_diagnostics", {})
    english_level = profile.get("english_level", {})
    stats = profile.get("stats", {})

    return {
        "schema_version": SCHEMA_VERSION,
        "generated_at": timestamp,
        "lessons": {
            "total_lessons": total_lessons,
            "interactions_recorded": interactions_recorded,
            "interaction_rate": (
                round(interactions_recorded / total_lessons, 4)
                if total_lessons > 0
                else 0.0
            ),
            "category_counts": cat_counts,
            "category_actual_ratio": cat_actual_ratio,
            "category_target_ratio": target_ratio,
            "domain_counts": dict(
                sorted(domain_counts.items(), key=lambda kv: (-kv[1], kv[0]))
            ),
            "difficulty_ratings_distribution": diff_dist,
            "average_enjoyment_rating": avg_enjoyment,
        },
        "vocabulary": {
            "total_items": total_items,
            "counts_by_type": counts_by_type,
            "counts_by_status": counts_by_status,
            "mastery_rate": mastery_rate,
            "fuzzy_count": counts_by_status.get("fuzzy", 0),
            "average_ease_factor": avg_ease,
        },
        "profile": {
            "estimated_cefr": english_level.get("estimated_cefr", ""),
            "target_cefr": english_level.get("target_cefr", ""),
            "difficulty_offset": float(english_level.get("difficulty_offset", 0.0)),
            "current_streak": int(stats.get("current_streak", 0)),
            "last_lesson_date": stats.get("last_lesson_date"),
            "last_interaction_date": stats.get("last_interaction_date"),
        },
        "diagnostics": {
            "weak_patterns": diagnostics.get("weak_patterns", []),
            "top_mistake_tags": diagnostics.get("frequent_mistakes", []),
        },
    }


def render_review_handbook(
    learning_stats: dict[str, Any],
    merged_items: list[dict[str, Any]],
    lesson_records: list[tuple[dict[str, Any], dict[str, Any] | None, Path]],
) -> str:
    """Render cumulative Markdown review booklet with fuzzy spotlight and lesson index."""
    vstats = learning_stats["vocabulary"]
    lstats = learning_stats["lessons"]
    pstats = learning_stats["profile"]
    dstats = learning_stats["diagnostics"]

    lines: list[str] = [
        "# Daily English Comic — Cumulative Review Handbook",
        "",
        f"> Generated at `{learning_stats['generated_at']}`",
        "",
        "## Learning Snapshot (学习进度总览)",
        "",
        f"- **Total Lessons**: {lstats['total_lessons']} (Check-ins recorded: {lstats['interactions_recorded']})",
        f"- **Total Vocabulary / Phrases / Patterns**: {vstats['total_items']} "
        f"(Words: {vstats['counts_by_type'].get('word', 0)}, "
        f"Phrases: {vstats['counts_by_type'].get('phrase', 0)}, "
        f"Patterns: {vstats['counts_by_type'].get('pattern', 0)})",
        f"- **Mastery Rate**: {vstats['mastery_rate'] * 100:.1f}% "
        f"(Mastered: {vstats['counts_by_status'].get('mastered', 0)}, "
        f"Learning: {vstats['counts_by_status'].get('learning', 0)}, "
        f"Fuzzy: {vstats['counts_by_status'].get('fuzzy', 0)}, "
        f"New: {vstats['counts_by_status'].get('new', 0)})",
        f"- **Current Streak**: {pstats['current_streak']} day(s) | "
        f"**Difficulty Offset**: `{pstats['difficulty_offset']:+.2f}`",
        "",
        "---",
        "",
        "## Weak & Fuzzy Items Spotlight (重点复习清单)",
        "",
    ]

    spotlight = [
        item
        for item in merged_items
        if item.get("status") == "fuzzy"
        or (item.get("status") == "learning" and float(item.get("ease_factor", 2.5)) < 2.4)
    ]
    if not spotlight:
        lines.append("_No fuzzy or low-ease items right now. Great momentum!_")
        lines.append("")
    else:
        for item in spotlight:
            hook = item.get("memory_hook") or item.get("common_pitfalls_zh") or ""
            lines.append(
                f"- **[{item['type']}] {item['term']}** (`status={item['status']}`, "
                f"`ease={item['ease_factor']:.2f}`, `next_review={item.get('next_review_date', '')}`): "
                f"{item.get('meaning_zh', '')}"
            )
            if hook:
                lines.append(f"  - *Hook / Tip*: {hook}")
        lines.append("")

    weak_patterns = dstats.get("weak_patterns", [])
    top_mistakes = dstats.get("top_mistake_tags", [])
    if weak_patterns:
        lines.append(
            "- **Weak Patterns**: " + ", ".join(f"`{p}`" for p in weak_patterns)
        )
    if top_mistakes:
        mistake_bits = [
            f"`{m['tag']}` ({m['count']}x)"
            if isinstance(m, dict)
            else f"`{m}`"
            for m in top_mistakes[:8]
        ]
        lines.append("- **Top Mistake Tags**: " + ", ".join(mistake_bits))
    if weak_patterns or top_mistakes:
        lines.append("")

    lines.extend(
        [
            "---",
            "",
            "## Lesson-by-Lesson Archive (按日期回顾)",
            "",
        ]
    )

    if not lesson_records:
        lines.append("_No lessons generated yet._")
        lines.append("")
    else:
        for lesson, interaction, _path in lesson_records:
            ldate = lesson.get("date", "")
            lines.append(
                f"### {ldate} — {lesson.get('title_en', '')} ({lesson.get('title_zh', '')})"
            )
            lines.append("")
            lines.append(
                f"- **Category**: `{lesson.get('category', '')}` | "
                f"**Domains**: {', '.join(f'`{d}`' for d in lesson.get('domains', []))} | "
                f"**CEFR**: `{lesson.get('difficulty_cefr', '')}`"
            )
            lines.append(f"- **Story**: {lesson.get('scenario_summary_zh', '')}")
            lines.append("")

            lines.append("#### Vocabulary")
            for w in lesson.get("vocabulary", []):
                roots_s = " + ".join(
                    f"`{r.get('part', '')}` ({r.get('meaning', '')})"
                    for r in w.get("roots", [])
                )
                lines.append(
                    f"- **{w.get('term', '')}** {w.get('phonetic', '')} ({w.get('pos', '')}) — "
                    f"{w.get('meaning_zh', '')} | Roots: {roots_s}"
                )
            lines.append("")

            lines.append("#### Phrases")
            for p in lesson.get("phrases", []):
                lines.append(
                    f"- **{p.get('term', '')}** — {p.get('meaning_zh', '')} "
                    f"(*{p.get('literal_vs_idiomatic', '')}*)"
                )
            lines.append("")

            lines.append("#### Sentence Patterns")
            for s in lesson.get("sentence_patterns", []):
                lines.append(
                    f"- **{s.get('pattern', '')}** — {s.get('function_zh', '')} "
                    f"(Pitfall: {s.get('common_pitfalls_zh', '')})"
                )
            lines.append("")

            if interaction is not None:
                lines.append(
                    f"> **Check-in**: difficulty=`{interaction.get('difficulty_rating', '')}`, "
                    f"enjoyment=`{interaction.get('enjoyment_rating', '')}/5`, "
                    f"notes: {interaction.get('humor_feedback', '') or interaction.get('free_notes', '') or 'N/A'}"
                )
                for sent in interaction.get("user_sentences", []):
                    if sent.get("corrected_en"):
                        lines.append(
                            f"> - Practice (`{sent.get('prompt_id', '')}`): "
                            f"{sent.get('user_text', '')} → **{sent.get('corrected_en', '')}**"
                        )
                lines.append("")

    return "\n".join(lines)


def aggregate_corpus(repo_root: Path, out_dir: Path | None = None) -> dict[str, Any]:
    """Generate all 6 export artifacts into out_dir."""
    repo_root = repo_root.resolve()
    target_out = (out_dir.resolve() if out_dir else (repo_root / "exports").resolve())
    target_out.mkdir(parents=True, exist_ok=True)
    timestamp = utc_now_iso()

    profile = load_json_optional(repo_root / "profile" / "user_profile.json", {})
    vocab_bank = load_json_optional(
        repo_root / "data" / "vocab_bank.json",
        {"schema_version": SCHEMA_VERSION, "items": []},
    )
    lesson_records = scan_lessons(repo_root)

    merged_items = merge_vocab_corpus(vocab_bank, lesson_records)
    lessons_summary = build_lessons_summary(lesson_records, timestamp)
    learning_stats = build_learning_stats(
        profile, merged_items, lessons_summary, timestamp
    )

    all_vocab_payload = {
        "schema_version": SCHEMA_VERSION,
        "generated_at": timestamp,
        "total_items": len(merged_items),
        "counts_by_type": learning_stats["vocabulary"]["counts_by_type"],
        "counts_by_status": learning_stats["vocabulary"]["counts_by_status"],
        "items": merged_items,
    }

    all_vocab_json_path = target_out / "all_vocab.json"
    all_vocab_csv_path = target_out / "all_vocab.csv"
    anki_tsv_path = target_out / "anki_cards.tsv"
    all_lessons_path = target_out / "all_lessons_summary.json"
    handbook_path = target_out / "review_handbook.md"
    stats_path = target_out / "learning_stats.json"

    write_json(all_vocab_json_path, all_vocab_payload)
    write_all_vocab_csv(all_vocab_csv_path, merged_items)
    write_anki_cards_tsv(anki_tsv_path, merged_items)
    write_json(all_lessons_path, lessons_summary)
    handbook_path.write_text(
        render_review_handbook(learning_stats, merged_items, lesson_records),
        encoding="utf-8",
    )
    write_json(stats_path, learning_stats)

    return {
        "schema_version": SCHEMA_VERSION,
        "generated_at": timestamp,
        "out_dir": str(target_out),
        "total_lessons": len(lesson_records),
        "total_vocab_items": len(merged_items),
        "files": [
            str(all_vocab_json_path),
            str(all_vocab_csv_path),
            str(anki_tsv_path),
            str(all_lessons_path),
            str(handbook_path),
            str(stats_path),
        ],
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Aggregate lessons, vocab_bank, and user profile into review exports."
    )
    parser.add_argument(
        "--repo-root",
        required=True,
        help="Path to the my_english_learning repository root.",
    )
    parser.add_argument(
        "--out-dir",
        default=None,
        help="Output directory for exports (defaults to <repo-root>/exports).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        result = aggregate_corpus(
            repo_root=Path(args.repo_root),
            out_dir=Path(args.out_dir) if args.out_dir else None,
        )
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"Error aggregating corpus: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
