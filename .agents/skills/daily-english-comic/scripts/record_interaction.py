#!/usr/bin/env python3
"""Record daily learner interaction, update SM-2 SRS bank, and evolve user profile.

Validates lessons/YYYY-MM-DD/interaction.json, updates data/vocab_bank.json with
deterministic SM-2-style scheduling, adjusts profile/user_profile.json
(difficulty_offset, frequent_mistakes, weak_patterns, streak, stats), writes
profile_adjustments_applied back into interaction.json, renders interaction.md,
and updates data/lessons_index.json.

Uses Python 3.12 stdlib only.

Usage:
    python3 record_interaction.py --repo-root <path> --interaction-file <path>
"""

from __future__ import annotations

import argparse
from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
import re
import sys
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import manage_persona_updates  # noqa: E402

SCHEMA_VERSION = "1.0.0"
VALID_DIFFICULTY = {"too_easy", "just_right", "too_hard"}
VALID_ITEM_TYPES = {"word", "phrase", "pattern"}
VALID_RATING_STATUS = {"known", "fuzzy", "unfamiliar", "mastered"}
VALID_PROPOSAL_DECISIONS = {"approve", "reject"}


def utc_now_iso() -> str:
    return (
        datetime.now(timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


def normalize_term(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().lower())


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.strip().lower()).strip("-")
    return slug[:48] or "item"


def is_non_empty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def yaml_scalar(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)


def md_cell(text: Any) -> str:
    raw = str(text if text is not None else "").strip()
    return raw.replace("|", "\\|").replace("\r\n", "<br>").replace("\n", "<br>")


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def validate_interaction(data: Any) -> list[str]:
    """Validate interaction.json structure and allowed enum values."""
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["interaction.json root must be a JSON object"]

    for field in ("schema_version", "lesson_id", "date"):
        if not is_non_empty_str(data.get(field)):
            errors.append(f"Missing or empty required string field: {field!r}")

    if (
        is_non_empty_str(data.get("schema_version"))
        and data.get("schema_version") != SCHEMA_VERSION
    ):
        errors.append(
            f"Unsupported schema_version {data.get('schema_version')!r}; expected {SCHEMA_VERSION!r}"
        )

    date_str = str(data.get("date", ""))
    try:
        date.fromisoformat(date_str)
    except ValueError:
        errors.append(f"Invalid date format (expected YYYY-MM-DD): {date_str!r}")
    else:
        expected_lesson_id = f"lesson-{date_str}"
        if (
            is_non_empty_str(data.get("lesson_id"))
            and data.get("lesson_id") != expected_lesson_id
        ):
            errors.append(
                f"lesson_id {data.get('lesson_id')!r} does not match expected {expected_lesson_id!r}"
            )

    diff = data.get("difficulty_rating")
    if diff not in VALID_DIFFICULTY:
        errors.append(
            f"Invalid difficulty_rating {diff!r}; must be one of {sorted(VALID_DIFFICULTY)}"
        )

    enjoy = data.get("enjoyment_rating")
    if (
        not isinstance(enjoy, int)
        or isinstance(enjoy, bool)
        or enjoy < 1
        or enjoy > 5
    ):
        errors.append(
            f"Invalid enjoyment_rating {enjoy!r}; must be an integer between 1 and 5"
        )

    if "humor_feedback" in data and data["humor_feedback"] is not None and not isinstance(
        data["humor_feedback"], str
    ):
        errors.append("humor_feedback must be a string")

    if "free_notes" in data and data["free_notes"] is not None and not isinstance(
        data["free_notes"], str
    ):
        errors.append("free_notes must be a string")

    ratings = data.get("item_ratings")
    if not isinstance(ratings, list):
        errors.append("item_ratings must be a list")
    else:
        for idx, entry in enumerate(ratings, start=1):
            if not isinstance(entry, dict):
                errors.append(f"item_ratings[{idx}] must be an object")
                continue
            if not is_non_empty_str(entry.get("id")):
                errors.append(f"item_ratings[{idx}] missing non-empty 'id'")
            if not is_non_empty_str(entry.get("term")):
                errors.append(f"item_ratings[{idx}] missing non-empty 'term'")
            if entry.get("type") not in VALID_ITEM_TYPES:
                errors.append(
                    f"item_ratings[{idx}] invalid type {entry.get('type')!r}"
                )
            if entry.get("status") not in VALID_RATING_STATUS:
                errors.append(
                    f"item_ratings[{idx}] invalid status {entry.get('status')!r}; "
                    f"must be one of {sorted(VALID_RATING_STATUS)}"
                )

    sentences = data.get("user_sentences")
    if not isinstance(sentences, list):
        errors.append("user_sentences must be a list")
    else:
        for idx, sent in enumerate(sentences, start=1):
            if not isinstance(sent, dict):
                errors.append(f"user_sentences[{idx}] must be an object")
                continue
            if not is_non_empty_str(sent.get("prompt_id")):
                errors.append(f"user_sentences[{idx}] missing non-empty 'prompt_id'")
            tids = sent.get("target_ids")
            if not isinstance(tids, list) or not all(isinstance(t, str) for t in tids):
                errors.append(f"user_sentences[{idx}].target_ids must be a list of strings")
            for str_field in ("user_text", "agent_feedback_zh", "corrected_en"):
                if str_field not in sent or not isinstance(sent.get(str_field), str):
                    errors.append(
                        f"user_sentences[{idx}].{str_field} must be present as a string"
                    )
            etags = sent.get("error_tags")
            if not isinstance(etags, list) or not all(
                is_non_empty_str(t) for t in etags
            ):
                errors.append(
                    f"user_sentences[{idx}].error_tags must be a list of non-empty strings"
                )

    if "persona_update_requests" in data and data["persona_update_requests"] is not None:
        reqs = data["persona_update_requests"]
        if not isinstance(reqs, list):
            errors.append("persona_update_requests must be a list")
        else:
            for idx, req in enumerate(reqs, start=1):
                if not isinstance(req, dict):
                    errors.append(f"persona_update_requests[{idx}] must be an object")
                    continue
                fp = req.get("field_path")
                op = req.get("operation")
                if not is_non_empty_str(fp) or not is_non_empty_str(op):
                    errors.append(
                        f"persona_update_requests[{idx}] requires non-empty 'field_path' and 'operation'"
                    )
                else:
                    try:
                        manage_persona_updates.validate_field_path_and_op(str(fp), str(op))
                    except ValueError as exc:
                        errors.append(f"persona_update_requests[{idx}]: {exc}")
                if "value" not in req:
                    errors.append(f"persona_update_requests[{idx}] missing 'value'")
                if "reason_zh" in req and req["reason_zh"] is not None and not isinstance(
                    req["reason_zh"], str
                ):
                    errors.append(f"persona_update_requests[{idx}].reason_zh must be a string")

    if "proposal_decisions" in data and data["proposal_decisions"] is not None:
        decs = data["proposal_decisions"]
        if not isinstance(decs, list):
            errors.append("proposal_decisions must be a list")
        else:
            for idx, dec in enumerate(decs, start=1):
                if not isinstance(dec, dict):
                    errors.append(f"proposal_decisions[{idx}] must be an object")
                    continue
                if not is_non_empty_str(dec.get("proposal_id")):
                    errors.append(
                        f"proposal_decisions[{idx}] missing non-empty 'proposal_id'"
                    )
                if dec.get("decision") not in VALID_PROPOSAL_DECISIONS:
                    errors.append(
                        f"proposal_decisions[{idx}] invalid decision {dec.get('decision')!r}; "
                        f"must be one of {sorted(VALID_PROPOSAL_DECISIONS)}"
                    )
                if "note" in dec and dec["note"] is not None and not isinstance(
                    dec["note"], str
                ):
                    errors.append(f"proposal_decisions[{idx}].note must be a string")

    if "auto_soft_updates" in data and data["auto_soft_updates"] is not None:
        autos = data["auto_soft_updates"]
        if not isinstance(autos, list):
            errors.append("auto_soft_updates must be a list")
        else:
            for idx, req in enumerate(autos, start=1):
                if not isinstance(req, dict):
                    errors.append(f"auto_soft_updates[{idx}] must be an object")
                    continue
                fp = req.get("field_path")
                op = req.get("operation")
                if not is_non_empty_str(fp) or not is_non_empty_str(op):
                    errors.append(
                        f"auto_soft_updates[{idx}] requires non-empty 'field_path' and 'operation'"
                    )
                else:
                    try:
                        manage_persona_updates.validate_field_path_and_op(str(fp), str(op))
                        tier = manage_persona_updates.classify_field_tier(str(fp))
                        if tier != "tier1_soft":
                            errors.append(
                                f"auto_soft_updates[{idx}]: Tier 2 core fact '{fp}' requires user approval via 'propose'; "
                                "auto_soft_updates is restricted to Tier 1 soft preferences"
                            )
                    except ValueError as exc:
                        errors.append(f"auto_soft_updates[{idx}]: {exc}")
                if "value" not in req:
                    errors.append(f"auto_soft_updates[{idx}] missing 'value'")
                src = req.get("source")
                if src not in manage_persona_updates.VALID_SOURCES:
                    errors.append(
                        f"auto_soft_updates[{idx}] invalid source {src!r}; "
                        f"must be one of {manage_persona_updates.VALID_SOURCES}"
                    )
                if not is_non_empty_str(req.get("evidence_quote")):
                    errors.append(
                        f"auto_soft_updates[{idx}] missing non-empty 'evidence_quote'"
                    )
                if not is_non_empty_str(req.get("reason_zh")):
                    errors.append(
                        f"auto_soft_updates[{idx}] missing non-empty 'reason_zh'"
                    )

    return errors


def apply_sm2_update(
    item: dict[str, Any], rating_status: str, interaction_date: date
) -> dict[str, Any]:
    """Apply deterministic SM-2-style SRS transition in-place and return update summary."""
    prev_status = str(item.get("status", "new"))
    ease_factor = float(item.get("ease_factor", 2.5))
    interval_days = int(item.get("interval_days", 1))
    repetitions = int(item.get("repetitions", 0))

    if rating_status == "mastered":
        repetitions += 1
        interval_days = max(30, int(interval_days * ease_factor))
        ease_factor = round(min(3.0, ease_factor + 0.15), 2)
        new_status = "mastered"
    elif rating_status == "known":
        repetitions += 1
        if repetitions == 1:
            interval_days = 3
        elif repetitions == 2:
            interval_days = 7
        else:
            interval_days = max(1, round(interval_days * ease_factor))
        ease_factor = round(min(3.0, ease_factor + 0.05), 2)
        new_status = "mastered" if repetitions >= 3 else "learning"
    elif rating_status == "fuzzy":
        interval_days = 1
        ease_factor = round(max(1.3, ease_factor - 0.15), 2)
        new_status = "fuzzy"
    else:  # unfamiliar
        repetitions = 0
        interval_days = 1
        ease_factor = round(max(1.3, ease_factor - 0.25), 2)
        new_status = "learning"

    next_review = (interaction_date + timedelta(days=interval_days)).isoformat()
    date_str = interaction_date.isoformat()

    item["status"] = new_status
    item["ease_factor"] = ease_factor
    item["interval_days"] = interval_days
    item["repetitions"] = repetitions
    item["next_review_date"] = next_review
    item["last_seen"] = max(str(item.get("last_seen", "")), date_str)
    lesson_dates = list(item.get("lesson_dates", []))
    if date_str not in lesson_dates:
        lesson_dates.append(date_str)
        lesson_dates.sort()
    item["lesson_dates"] = lesson_dates

    return {
        "id": item.get("id", ""),
        "term": item.get("term", ""),
        "type": item.get("type", ""),
        "rating": rating_status,
        "status_before": prev_status,
        "status_after": new_status,
        "ease_factor": ease_factor,
        "interval_days": interval_days,
        "repetitions": repetitions,
        "next_review_date": next_review,
    }


def compute_difficulty_offset(current_offset: float, rating: str) -> float:
    """Adjust difficulty_offset in [-1.0, +1.0] based on learner difficulty rating."""
    if rating == "too_easy":
        updated = current_offset + 0.15
    elif rating == "too_hard":
        updated = current_offset - 0.15
    else:  # just_right: gentle drift toward 0.0 if offset is non-zero
        if abs(current_offset) <= 0.05:
            updated = 0.0
        elif current_offset > 0:
            updated = current_offset - 0.05
        else:
            updated = current_offset + 0.05
    clamped = max(-1.0, min(1.0, updated))
    return round(clamped, 2)


def update_frequent_mistakes(
    existing: list[Any], new_tags: list[str], date_str: str
) -> list[dict[str, Any]]:
    """Aggregate error_tags into structured count-sorted frequent_mistakes records."""
    by_tag: dict[str, dict[str, Any]] = {}
    for entry in existing:
        if isinstance(entry, dict) and is_non_empty_str(entry.get("tag")):
            tag = str(entry["tag"]).strip()
            by_tag[tag] = {
                "tag": tag,
                "count": int(entry.get("count", 1)),
                "last_seen": str(entry.get("last_seen", date_str)),
            }
        elif isinstance(entry, str) and entry.strip():
            tag = entry.strip()
            by_tag[tag] = {"tag": tag, "count": 1, "last_seen": date_str}

    for raw_tag in new_tags:
        tag = raw_tag.strip()
        if not tag:
            continue
        if tag in by_tag:
            by_tag[tag]["count"] += 1
            by_tag[tag]["last_seen"] = max(by_tag[tag]["last_seen"], date_str)
        else:
            by_tag[tag] = {"tag": tag, "count": 1, "last_seen": date_str}

    result = list(by_tag.values())
    result.sort(key=lambda x: (-x["count"], x["tag"]))
    return result


def compute_streak(
    prev_date_str: str | None, current_streak: int, interaction_date: date
) -> tuple[int, str]:
    """Compute updated daily check-in streak and latest interaction date."""
    curr_str = interaction_date.isoformat()
    if not prev_date_str:
        return 1, curr_str

    prev_date = date.fromisoformat(prev_date_str)
    delta_days = (interaction_date - prev_date).days
    if delta_days == 0:
        return max(1, current_streak), prev_date_str
    if delta_days == 1:
        return current_streak + 1, curr_str
    if delta_days > 1:
        return 1, curr_str
    # Backfilling an older date does not erase a newer streak
    return current_streak, prev_date_str


def render_interaction_markdown(
    interaction: dict[str, Any],
    srs_updates: list[dict[str, Any]],
    adjustments: dict[str, Any],
) -> str:
    """Render standardized interaction.md in the lesson directory."""
    enjoyment = int(interaction.get("enjoyment_rating", 0))
    stars = "★" * enjoyment + "☆" * (5 - enjoyment)
    lines: list[str] = [
        "---",
        f"schema_version: {yaml_scalar(interaction.get('schema_version', SCHEMA_VERSION))}",
        f"lesson_id: {yaml_scalar(interaction.get('lesson_id', ''))}",
        f"date: {yaml_scalar(interaction.get('date', ''))}",
        'type: "interaction_record"',
        f"recorded_at: {yaml_scalar(interaction.get('recorded_at', ''))}",
        f"difficulty_rating: {yaml_scalar(interaction.get('difficulty_rating', ''))}",
        f"enjoyment_rating: {enjoyment}",
        "---",
        "",
        f"# Daily Check-in Record: `{interaction.get('lesson_id', '')}`",
        "",
        f"- **Date**: `{interaction.get('date', '')}` | **Recorded At**: `{interaction.get('recorded_at', '')}`",
        f"- **Difficulty Rating**: `{interaction.get('difficulty_rating', '')}`",
        f"- **Enjoyment**: {stars} ({enjoyment}/5)",
        f"- **Humor Feedback**: {interaction.get('humor_feedback', '') or '_None_'}",
        f"- **Free Notes**: {interaction.get('free_notes', '') or '_None_'}",
        "",
        "## 1. Item Self-Assessment & Updated SRS Schedule",
        "",
        "| ID | Type | Term / Pattern | Rating | SRS Status | Interval (d) | Ease | Next Review |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]

    for upd in srs_updates:
        lines.append(
            f"| `{md_cell(upd['id'])}` | {md_cell(upd['type'])} | **{md_cell(upd['term'])}** | "
            f"`{md_cell(upd['rating'])}` | `{md_cell(upd['status_after'])}` | "
            f"{upd['interval_days']} | {upd['ease_factor']:.2f} | `{upd['next_review_date']}` |"
        )

    lines.extend(
        [
            "",
            "## 2. Sentence Practice & Coach Feedback",
            "",
        ]
    )

    sentences = interaction.get("user_sentences", [])
    if not sentences:
        lines.append("_No sentence practice submitted._")
        lines.append("")
    else:
        for idx, sent in enumerate(sentences, start=1):
            pid = sent.get("prompt_id", f"q{idx}")
            tids = sent.get("target_ids", [])
            tags = sent.get("error_tags", [])
            lines.append(f"### {idx}. Prompt `{pid}`")
            lines.append("")
            if tids:
                lines.append(
                    "- **Target IDs**: " + ", ".join(f"`{t}`" for t in tids)
                )
            lines.append(f"- **Your Answer**: {sent.get('user_text', '') or '_Empty_'}")
            lines.append(
                f"- **Polished / Corrected**: {sent.get('corrected_en', '') or '_N/A_'}"
            )
            lines.append(
                f"- **Coach Feedback**: {sent.get('agent_feedback_zh', '') or '_N/A_'}"
            )
            lines.append(
                "- **Error Tags**: "
                + (", ".join(f"`{t}`" for t in tags) if tags else "`none`")
            )
            lines.append("")

    lines.extend(
        [
            "## 3. Profile Adjustments Applied",
            "",
            (
                f"- **Difficulty Offset**: `{adjustments['difficulty_offset_before']:+.2f}` "
                f"→ `{adjustments['difficulty_offset_after']:+.2f}` "
                f"(`{adjustments['difficulty_offset_delta']:+.2f}`)"
            ),
            (
                f"- **Check-in Streak**: `{adjustments['streak_before']}` "
                f"→ `{adjustments['streak_after']}` day(s)"
            ),
            f"- **SRS Items Updated**: `{adjustments['srs_items_updated']}`",
            (
                "- **Error Tags Recorded**: "
                + (
                    ", ".join(f"`{t}`" for t in adjustments["error_tags_recorded"])
                    if adjustments["error_tags_recorded"]
                    else "`none`"
                )
            ),
            (
                "- **Weak Patterns Added**: "
                + (
                    ", ".join(f"`{p}`" for p in adjustments["weak_patterns_added"])
                    if adjustments["weak_patterns_added"]
                    else "`none`"
                )
            ),
            (
                "- **Weak Patterns Resolved**: "
                + (
                    ", ".join(f"`{p}`" for p in adjustments["weak_patterns_resolved"])
                    if adjustments["weak_patterns_resolved"]
                    else "`none`"
                )
            ),
            "",
        ]
    )

    persona_updates = adjustments.get("persona_updates_applied", [])
    proposals_reviewed = adjustments.get("proposals_reviewed", [])
    auto_soft_updates = adjustments.get("auto_soft_updates_applied", [])
    if persona_updates or proposals_reviewed or auto_soft_updates:
        lines.extend(["## 4. Persona Card Updates", ""])
        for upd in persona_updates:
            refresh_note = " *(guides refresh needed)*" if upd.get("guides_need_refresh") else ""
            lines.append(
                f"- **Direct Update**: `{upd.get('field_path', '')}` (`{upd.get('operation', '')}`) "
                f"→ `{upd.get('after')}`{refresh_note}"
            )
            if upd.get("reason_zh"):
                lines.append(f"  - Reason: {upd['reason_zh']}")
        for auto in auto_soft_updates:
            lines.append(
                f"- **Tier-1 Auto-Tune**: `{auto.get('field_path', '')}` (`{auto.get('operation', '')}`) "
                f"→ `{auto.get('after')}` *(reversible via changelog)*"
            )
            if auto.get("reason_zh"):
                lines.append(f"  - Reason: {auto['reason_zh']}")
        for rev in proposals_reviewed:
            pid = rev.get("proposal_id", "")
            dec = rev.get("decision", "")
            refresh_note = " *(guides refresh needed)*" if rev.get("guides_need_refresh") else ""
            lines.append(
                f"- **Proposal `{pid}`**: `{dec}`{refresh_note}"
            )
        lines.append("")

    lines.extend(
        [
            "---",
            "",
            "- Back to Comic Lesson: [lesson.md](./lesson.md) | Study Notes: [notes.md](./notes.md)",
            "",
        ]
    )

    return "\n".join(lines)


def record_interaction(repo_root: Path, interaction_file: Path) -> dict[str, Any]:
    """Process interaction.json, update SRS bank + user profile + index, and render interaction.md."""
    repo_root = repo_root.resolve()
    interaction_file = interaction_file.resolve()

    if not interaction_file.exists():
        raise FileNotFoundError(f"Interaction file not found: {interaction_file}")

    profile_path = repo_root / "profile" / "user_profile.json"
    vocab_bank_path = repo_root / "data" / "vocab_bank.json"
    lessons_index_path = repo_root / "data" / "lessons_index.json"
    for req in (profile_path, vocab_bank_path, lessons_index_path):
        if not req.exists():
            raise FileNotFoundError(
                f"Required workspace file not found: {req}. Run init_workspace.py first."
            )

    interaction = json.loads(interaction_file.read_text(encoding="utf-8"))
    errors = validate_interaction(interaction)
    if errors:
        raise ValueError("Invalid interaction.json:\n- " + "\n- ".join(errors))

    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    vocab_bank = json.loads(vocab_bank_path.read_text(encoding="utf-8"))
    lessons_index = json.loads(lessons_index_path.read_text(encoding="utf-8"))

    timestamp = utc_now_iso()
    if not is_non_empty_str(interaction.get("recorded_at")):
        interaction["recorded_at"] = timestamp

    date_str = str(interaction["date"])
    interaction_date = date.fromisoformat(date_str)
    lesson_id = str(interaction["lesson_id"])

    # Check whether this lesson/interaction was already recorded (idempotency guard)
    lessons_entries: list[dict[str, Any]] = lessons_index.setdefault("lessons", [])
    index_entry = next(
        (
            e
            for e in lessons_entries
            if e.get("lesson_id") == lesson_id or e.get("date") == date_str
        ),
        None,
    )
    existing_adj = interaction.get("profile_adjustments_applied")
    already_applied_in_file = isinstance(existing_adj, dict) and is_non_empty_str(
        existing_adj.get("applied_at")
    )
    already_recorded_in_index = bool(
        index_entry and index_entry.get("interaction_recorded")
    )
    already_recorded = already_recorded_in_index or already_applied_in_file

    bank_items: list[dict[str, Any]] = vocab_bank.setdefault("items", [])
    by_type_term: dict[tuple[str, str], dict[str, Any]] = {}
    by_id: dict[str, dict[str, Any]] = {}
    for item in bank_items:
        key = (str(item.get("type", "")), normalize_term(str(item.get("term", ""))))
        by_type_term[key] = item
        if item.get("id"):
            by_id[str(item["id"])] = item

    stats = profile.setdefault("stats", {})
    english_level = profile.setdefault("english_level", {})

    if already_recorded:
        # Read-only SRS snapshot from current vocab_bank state; zero duplicate mutations
        srs_updates: list[dict[str, Any]] = []
        rating_counts = {"mastered": 0, "known": 0, "fuzzy": 0, "unfamiliar": 0}
        for rating in interaction.get("item_ratings", []):
            r_id = str(rating["id"])
            r_term = str(rating["term"])
            r_type = str(rating["type"])
            r_status = str(rating["status"])
            rating_counts[r_status] += 1
            key = (r_type, normalize_term(r_term))
            bank_item = by_type_term.get(key) or by_id.get(r_id)
            if bank_item is not None:
                srs_updates.append(
                    {
                        "id": bank_item.get("id", r_id),
                        "term": bank_item.get("term", r_term),
                        "type": bank_item.get("type", r_type),
                        "rating": r_status,
                        "status_before": bank_item.get("status", "new"),
                        "status_after": bank_item.get("status", "new"),
                        "ease_factor": float(bank_item.get("ease_factor", 2.5)),
                        "interval_days": int(bank_item.get("interval_days", 1)),
                        "repetitions": int(bank_item.get("repetitions", 0)),
                        "next_review_date": str(
                            bank_item.get("next_review_date", date_str)
                        ),
                    }
                )
            else:
                srs_updates.append(
                    {
                        "id": r_id,
                        "term": r_term,
                        "type": r_type,
                        "rating": r_status,
                        "status_before": "new",
                        "status_after": "new",
                        "ease_factor": 2.5,
                        "interval_days": 1,
                        "repetitions": 0,
                        "next_review_date": date_str,
                    }
                )

        current_offset = float(english_level.get("difficulty_offset", 0.0))
        current_streak = int(stats.get("current_streak", 0))
        all_error_tags = [
            str(t).strip()
            for sent in interaction.get("user_sentences", [])
            for t in sent.get("error_tags", [])
            if str(t).strip()
        ]
        if already_applied_in_file and isinstance(existing_adj, dict):
            adjustments = {
                "applied_at": str(existing_adj.get("applied_at", timestamp)),
                "difficulty_offset_before": float(
                    existing_adj.get("difficulty_offset_before", current_offset)
                ),
                "difficulty_offset_after": float(
                    existing_adj.get("difficulty_offset_after", current_offset)
                ),
                "difficulty_offset_delta": float(
                    existing_adj.get("difficulty_offset_delta", 0.0)
                ),
                "srs_items_updated": int(
                    existing_adj.get("srs_items_updated", len(srs_updates))
                ),
                "srs_summary": dict(
                    existing_adj.get("srs_summary", rating_counts)
                ),
                "error_tags_recorded": list(
                    existing_adj.get("error_tags_recorded", all_error_tags)
                ),
                "weak_patterns_added": list(
                    existing_adj.get("weak_patterns_added", [])
                ),
                "weak_patterns_resolved": list(
                    existing_adj.get("weak_patterns_resolved", [])
                ),
                "streak_before": int(
                    existing_adj.get("streak_before", current_streak)
                ),
                "streak_after": int(
                    existing_adj.get("streak_after", current_streak)
                ),
                "persona_updates_applied": list(
                    existing_adj.get("persona_updates_applied", [])
                ),
                "proposals_reviewed": list(
                    existing_adj.get("proposals_reviewed", [])
                ),
                "auto_soft_updates_applied": list(
                    existing_adj.get("auto_soft_updates_applied", [])
                ),
            }
        else:
            adjustments = {
                "applied_at": timestamp,
                "difficulty_offset_before": current_offset,
                "difficulty_offset_after": current_offset,
                "difficulty_offset_delta": 0.0,
                "srs_items_updated": 0,
                "srs_summary": rating_counts,
                "error_tags_recorded": [],
                "weak_patterns_added": [],
                "weak_patterns_resolved": [],
                "streak_before": current_streak,
                "streak_after": current_streak,
                "persona_updates_applied": [],
                "proposals_reviewed": [],
                "auto_soft_updates_applied": [],
            }

        interaction_md_path = interaction_file.parent / "interaction.md"
        interaction_md_path.write_text(
            render_interaction_markdown(interaction, srs_updates, adjustments),
            encoding="utf-8",
        )

        return {
            "lesson_id": lesson_id,
            "date": date_str,
            "already_recorded": True,
            "skipped_duplicate_mutation": True,
            "interaction_file": str(interaction_file),
            "interaction_md": str(interaction_md_path),
            "profile_adjustments_applied": adjustments,
            "srs_updates": srs_updates,
            "stats": stats,
        }

    # 1. Update vocab_bank.json using SM-2-style SRS
    srs_updates = []
    rating_counts = {"mastered": 0, "known": 0, "fuzzy": 0, "unfamiliar": 0}
    pattern_by_id: dict[str, str] = {}

    for rating in interaction.get("item_ratings", []):
        r_id = str(rating["id"])
        r_term = str(rating["term"])
        r_type = str(rating["type"])
        r_status = str(rating["status"])
        rating_counts[r_status] += 1
        if r_type == "pattern":
            pattern_by_id[r_id] = r_term

        key = (r_type, normalize_term(r_term))
        bank_item = by_type_term.get(key) or by_id.get(r_id)
        if bank_item is None:
            canonical_id = r_id if r_id not in by_id else f"{r_type}-{slugify(r_term)}"
            bank_item = {
                "id": canonical_id,
                "type": r_type,
                "term": r_term,
                "phonetic": "",
                "pos": r_type if r_type != "word" else "",
                "meaning_zh": "",
                "first_seen": date_str,
                "last_seen": date_str,
                "lesson_dates": [date_str],
                "status": "new",
                "ease_factor": 2.5,
                "interval_days": 1,
                "repetitions": 0,
                "next_review_date": date_str,
                "domain_tags": [],
            }
            bank_items.append(bank_item)
            by_type_term[key] = bank_item
            by_id[canonical_id] = bank_item

        upd = apply_sm2_update(bank_item, r_status, interaction_date)
        srs_updates.append(upd)

    vocab_bank["updated_at"] = timestamp

    # 2. Update profile/user_profile.json
    offset_before = float(english_level.get("difficulty_offset", 0.0))
    diff_rating = str(interaction["difficulty_rating"])
    offset_after = compute_difficulty_offset(offset_before, diff_rating)
    english_level["difficulty_offset"] = offset_after

    diagnostics = profile.setdefault("learning_diagnostics", {})
    all_error_tags = []
    errored_pattern_terms: set[str] = set()
    for sent in interaction.get("user_sentences", []):
        tags = [str(t).strip() for t in sent.get("error_tags", []) if str(t).strip()]
        all_error_tags.extend(tags)
        if tags:
            for tid in sent.get("target_ids", []):
                if tid in pattern_by_id:
                    errored_pattern_terms.add(pattern_by_id[tid])

    diagnostics["frequent_mistakes"] = update_frequent_mistakes(
        existing=list(diagnostics.get("frequent_mistakes", [])),
        new_tags=all_error_tags,
        date_str=date_str,
    )

    weak_patterns: list[str] = list(diagnostics.get("weak_patterns", []))
    weak_added: list[str] = []
    weak_resolved: list[str] = []

    for upd in srs_updates:
        if upd["type"] != "pattern":
            continue
        term = str(upd["term"])
        if upd["rating"] in ("fuzzy", "unfamiliar") or term in errored_pattern_terms:
            if term not in weak_patterns:
                weak_patterns.append(term)
                weak_added.append(term)
        elif upd["status_after"] == "mastered":
            if term in weak_patterns:
                weak_patterns.remove(term)
                weak_resolved.append(term)

    diagnostics["weak_patterns"] = weak_patterns

    streak_before = int(stats.get("current_streak", 0))
    streak_after, latest_interaction_date = compute_streak(
        prev_date_str=stats.get("last_interaction_date"),
        current_streak=streak_before,
        interaction_date=interaction_date,
    )
    stats["current_streak"] = streak_after
    stats["last_interaction_date"] = latest_interaction_date

    if index_entry is not None:
        index_entry["interaction_recorded"] = True
        index_entry["difficulty_rating"] = diff_rating
        lessons_index["updated_at"] = timestamp

    recorded_in_index = sum(
        1 for e in lessons_entries if e.get("interaction_recorded")
    )
    stats["total_interactions"] = max(
        int(stats.get("total_interactions", 0)) + 1, recorded_in_index
    )

    profile["updated_at"] = timestamp

    # Persist SRS + profile stats + index first so any persona card sync preserves today's learning state
    write_json(vocab_bank_path, vocab_bank)
    write_json(profile_path, profile)
    write_json(lessons_index_path, lessons_index)

    # 3. Execute optional explicit persona_update_requests and proposal_decisions
    persona_updates_applied: list[dict[str, Any]] = []
    for req in interaction.get("persona_update_requests") or []:
        res_upd = manage_persona_updates.apply_field_update(
            repo_root=repo_root,
            field_path=str(req["field_path"]),
            operation=str(req["operation"]),
            value=req["value"],
            reason_zh=str(req.get("reason_zh") or "每日互动显式更新人物卡片"),
            action="apply_direct",
            source="daily_interaction",
            proposal_id=None,
            date_str=date_str,
        )
        persona_updates_applied.append(
            {
                "field_path": res_upd["field_path"],
                "operation": res_upd["operation"],
                "before": res_upd["before"],
                "after": res_upd["after"],
                "reason_zh": str(req.get("reason_zh") or ""),
                "card_sha256": res_upd["card_sha256"],
                "guides_need_refresh": res_upd["guides_need_refresh"],
                "guides_status": res_upd["guides_status"],
            }
        )

    proposals_reviewed: list[dict[str, Any]] = []
    for dec in interaction.get("proposal_decisions") or []:
        res_rev = manage_persona_updates.review_proposal(
            repo_root=repo_root,
            proposal_id=str(dec["proposal_id"]),
            decision=str(dec["decision"]),
            edited_value=dec.get("edited_value"),
            note=str(dec.get("note") or ""),
        )
        proposals_reviewed.append(
            {
                "proposal_id": res_rev["proposal_id"],
                "decision": res_rev["decision"],
                "already_reviewed": res_rev["already_reviewed"],
                "card_updated": res_rev["card_updated"],
                "guides_need_refresh": res_rev.get("guides_need_refresh", False),
            }
        )

    auto_soft_updates_applied: list[dict[str, Any]] = []
    for req in interaction.get("auto_soft_updates") or []:
        res_auto = manage_persona_updates.apply_auto_update(
            repo_root=repo_root,
            field_path=str(req["field_path"]),
            operation=str(req["operation"]),
            value=req["value"],
            source=str(req["source"]),
            evidence_quote=str(req["evidence_quote"]),
            reason_zh=str(req["reason_zh"]),
            date_str=date_str,
        )
        auto_soft_updates_applied.append(
            {
                "field_path": res_auto["field_path"],
                "operation": res_auto["operation"],
                "tier": res_auto["tier"],
                "before": res_auto["before"],
                "after": res_auto["after"],
                "source": res_auto["source"],
                "evidence_quote": res_auto["evidence_quote"],
                "reason_zh": str(req["reason_zh"]),
                "card_sha256": res_auto["card_sha256"],
                "guides_need_refresh": res_auto["guides_need_refresh"],
            }
        )

    adjustments = {
        "applied_at": timestamp,
        "difficulty_offset_before": offset_before,
        "difficulty_offset_after": offset_after,
        "difficulty_offset_delta": round(offset_after - offset_before, 2),
        "srs_items_updated": len(srs_updates),
        "srs_summary": rating_counts,
        "error_tags_recorded": all_error_tags,
        "weak_patterns_added": weak_added,
        "weak_patterns_resolved": weak_resolved,
        "streak_before": streak_before,
        "streak_after": streak_after,
        "persona_updates_applied": persona_updates_applied,
        "proposals_reviewed": proposals_reviewed,
        "auto_soft_updates_applied": auto_soft_updates_applied,
    }
    interaction["profile_adjustments_applied"] = adjustments

    write_json(interaction_file, interaction)

    interaction_md_path = interaction_file.parent / "interaction.md"
    interaction_md_path.write_text(
        render_interaction_markdown(interaction, srs_updates, adjustments),
        encoding="utf-8",
    )

    return {
        "lesson_id": lesson_id,
        "date": date_str,
        "already_recorded": False,
        "skipped_duplicate_mutation": False,
        "interaction_file": str(interaction_file),
        "interaction_md": str(interaction_md_path),
        "profile_adjustments_applied": adjustments,
        "srs_updates": srs_updates,
        "stats": stats,
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Record a daily lesson interaction, update SM-2 SRS bank, and evolve user profile."
    )
    parser.add_argument(
        "--repo-root",
        required=True,
        help="Path to the my_english_learning repository root.",
    )
    parser.add_argument(
        "--interaction-file",
        required=True,
        help="Path to lessons/YYYY-MM-DD/interaction.json.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        result = record_interaction(
            repo_root=Path(args.repo_root),
            interaction_file=Path(args.interaction_file),
        )
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
        print(f"Error recording interaction: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
