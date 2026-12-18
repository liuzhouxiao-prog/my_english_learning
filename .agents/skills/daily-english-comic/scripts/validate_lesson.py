#!/usr/bin/env python3
"""Deterministic hard quality gate and idempotent ledger registrar for daily-english-comic.

Validates a lesson directory (lesson.json, lesson.md, notes.md, interaction_template.json,
and 8 Studio Ghibli panel images) against all structural, visual, pedagogical, coverage,
and anti-duplication rules. When --register is supplied and validation passes,
idempotently upserts data/lessons_index.json, data/vocab_bank.json, and
profile/user_profile.json.

Uses Python 3.12 stdlib only.

Usage:
    python3 validate_lesson.py --repo-root <path> --lesson-dir <path> \
        [--allow-missing-images] [--register] [--json]
"""

from __future__ import annotations

import argparse
from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
import re
import sys
from typing import Any

SCHEMA_VERSION = "1.0.0"
VALID_CATEGORIES = {"work", "life", "crossover"}
VALID_PROMPT_TYPES = {"comprehension", "sentence_making", "self_rating"}
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
JPEG_MAGIC = b"\xff\xd8\xff"
PLACEHOLDER_RE = re.compile(r"\b(?:TODO|TBD|FIXME)\b|\[insert", re.IGNORECASE)
MIN_IMAGE_BYTES = 101  # Must be strictly > 100 bytes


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


def is_valid_iso_date(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        date.fromisoformat(value)
        return True
    except ValueError:
        return False


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def check_lexical_presence(term: str, text: str) -> bool:
    """Check case-insensitive substring or stem presence of a word/phrase in text."""
    norm_term = normalize_term(term)
    norm_text = text.lower()
    if not norm_term:
        return False
    if norm_term in norm_text:
        return True

    tokens = [
        re.sub(r"^[^a-z0-9']+|[^a-z0-9']+$", "", tok)
        for tok in norm_term.split()
    ]
    tokens = [t for t in tokens if t]
    if not tokens:
        return False

    # Filter out generic placeholder tokens in phrases like "one's", "sb", "sth"
    placeholders = {"one's", "someone", "something", "sb", "sth", "a", "an", "the"}
    content_tokens = [t for t in tokens if t not in placeholders]
    if not content_tokens:
        content_tokens = tokens

    def token_matches(tok: str) -> bool:
        if re.search(rf"\b{re.escape(tok)}", norm_text):
            return True
        if len(tok) >= 5 and tok[-1] in ("e", "y", "s"):
            stem = tok[:-1]
            if re.search(rf"\b{re.escape(stem)}", norm_text):
                return True
        if len(tok) >= 6 and tok.endswith("ed"):
            if re.search(rf"\b{re.escape(tok[:-2])}", norm_text):
                return True
        return False

    if len(content_tokens) == 1:
        return token_matches(content_tokens[0])

    # For phrases, require at least half (and >= 2 if >= 2 tokens) of content tokens
    matched = sum(1 for tok in content_tokens if token_matches(tok))
    required = max(1, (len(content_tokens) + 1) // 2)
    return matched >= required


def validate_lesson(
    repo_root: Path,
    lesson_dir: Path,
    allow_missing_images: bool = False,
) -> tuple[bool, list[str], list[str], dict[str, Any] | None]:
    """Run all deterministic hard quality checks. Returns (valid, errors, warnings, context)."""
    repo_root = repo_root.resolve()
    lesson_dir = lesson_dir.resolve()
    errors: list[str] = []
    warnings: list[str] = []

    # 1. Workspace ledgers must exist
    profile_path = repo_root / "profile" / "user_profile.json"
    vocab_bank_path = repo_root / "data" / "vocab_bank.json"
    lessons_index_path = repo_root / "data" / "lessons_index.json"

    for ledger_path in (profile_path, vocab_bank_path, lessons_index_path):
        if not ledger_path.exists():
            errors.append(
                f"Missing workspace file: {ledger_path}. Run init_workspace.py first."
            )
    if errors:
        return False, errors, warnings, None

    try:
        profile = json.loads(profile_path.read_text(encoding="utf-8"))
        vocab_bank = json.loads(vocab_bank_path.read_text(encoding="utf-8"))
        lessons_index = json.loads(lessons_index_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"Invalid JSON in workspace ledger: {exc}")
        return False, errors, warnings, None

    # 2. Required files in lesson_dir must exist and be non-empty
    required_lesson_files = (
        "lesson.json",
        "lesson.md",
        "lesson.html",
        "notes.md",
        "interaction_template.json",
    )
    for fname in required_lesson_files:
        fpath = lesson_dir / fname
        if not fpath.exists():
            errors.append(f"Missing required lesson file: {fname}")
        elif fpath.stat().st_size == 0 or not fpath.read_text(encoding="utf-8").strip():
            errors.append(f"Required lesson file is empty: {fname}")

    lesson_json_path = lesson_dir / "lesson.json"
    if not lesson_json_path.exists():
        return False, errors, warnings, None

    try:
        lesson = json.loads(lesson_json_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"Invalid JSON in lesson.json: {exc}")
        return False, errors, warnings, None

    if not isinstance(lesson, dict):
        errors.append("lesson.json root must be a JSON object.")
        return False, errors, warnings, None

    # Validate lesson.html structural integrity & panel image references
    lesson_html_path = lesson_dir / "lesson.html"
    if lesson_html_path.exists() and lesson_html_path.stat().st_size > 0:
        html_text = lesson_html_path.read_text(encoding="utf-8")
        if not html_text.lstrip().lower().startswith("<!doctype html>"):
            errors.append("lesson.html must start with '<!DOCTYPE html>'")
        if "</html>" not in html_text.lower():
            errors.append("lesson.html appears truncated (missing closing '</html>')")
        raw_panels = lesson.get("panels")
        if isinstance(raw_panels, list):
            for idx_p, p_obj in enumerate(raw_panels, start=1):
                img_ref = (
                    str(p_obj.get("image_file", f"images/panel_{idx_p:02d}.png"))
                    if isinstance(p_obj, dict)
                    else f"images/panel_{idx_p:02d}.png"
                )
                if img_ref and img_ref not in html_text:
                    errors.append(
                        f"lesson.html is missing reference to panel image path {img_ref!r}"
                    )

    # Also ensure interaction_template.json parses as valid JSON if present
    template_path = lesson_dir / "interaction_template.json"
    if template_path.exists() and template_path.stat().st_size > 0:
        try:
            tpl = json.loads(template_path.read_text(encoding="utf-8"))
            if not isinstance(tpl, dict):
                errors.append("interaction_template.json root must be a JSON object.")
        except json.JSONDecodeError as exc:
            errors.append(f"Invalid JSON in interaction_template.json: {exc}")

    # 3. Top-level fields & types
    required_str_fields = (
        "schema_version",
        "lesson_id",
        "date",
        "title_en",
        "title_zh",
        "difficulty_cefr",
        "art_style",
        "scenario_summary_zh",
    )
    for field in required_str_fields:
        if not is_non_empty_str(lesson.get(field)):
            errors.append(f"lesson.json missing or empty string field: {field}")

    if (
        is_non_empty_str(lesson.get("schema_version"))
        and lesson.get("schema_version") != SCHEMA_VERSION
    ):
        errors.append(
            f"Unsupported schema_version {lesson.get('schema_version')!r}; expected {SCHEMA_VERSION!r}"
        )

    lesson_date = str(lesson.get("date", ""))
    if not is_valid_iso_date(lesson_date):
        errors.append(f"Invalid date format (expected YYYY-MM-DD): {lesson_date!r}")
    else:
        expected_id = f"lesson-{lesson_date}"
        if lesson.get("lesson_id") != expected_id:
            errors.append(
                f"lesson_id {lesson.get('lesson_id')!r} does not match expected {expected_id!r}"
            )

    category = lesson.get("category")
    if category not in VALID_CATEGORIES:
        errors.append(
            f"Invalid category {category!r}; must be one of {sorted(VALID_CATEGORIES)}"
        )

    expected_art_style = (
        str(
            profile.get("content_preferences", {}).get("art_style", "Studio Ghibli")
        ).strip()
        or "Studio Ghibli"
    )
    required_style_token = (
        "ghibli" if "ghibli" in expected_art_style.lower() else expected_art_style.lower()
    )
    style_display = "Ghibli" if required_style_token == "ghibli" else expected_art_style

    art_style = str(lesson.get("art_style", ""))
    if required_style_token not in art_style.lower():
        errors.append(
            f"art_style must contain {style_display!r} (matching profile art_style {expected_art_style!r}, case-insensitive); got {art_style!r}"
        )

    for list_field in ("domains", "tone_tags", "cast"):
        val = lesson.get(list_field)
        if not isinstance(val, list) or not val or not all(is_non_empty_str(x) for x in val):
            errors.append(
                f"lesson.json field {list_field!r} must be a non-empty list of non-empty strings"
            )

    # 4. Panel checks (count, numbering, image files, art style prompts, dialogues)
    expected_panel_count = int(
        profile.get("content_preferences", {}).get("panel_count", 8)
    )
    panels = lesson.get("panels")
    panel_dialogues_text: dict[int, str] = {}
    referenced_panels_by_tid: dict[str, set[int]] = {}
    all_dialogue_tids: list[tuple[int, str]] = []

    if not isinstance(panels, list):
        errors.append("lesson.json field 'panels' must be a list")
    else:
        if len(panels) != expected_panel_count:
            errors.append(
                f"panels count mismatch: expected {expected_panel_count}, got {len(panels)}"
            )

        seen_panel_numbers: set[int] = set()
        for idx, panel in enumerate(panels, start=1):
            if not isinstance(panel, dict):
                errors.append(f"Panel at index {idx - 1} must be an object")
                continue

            pnum = panel.get("panel_number")
            if not isinstance(pnum, int) or isinstance(pnum, bool):
                errors.append(f"Panel index {idx - 1} has non-integer panel_number: {pnum!r}")
                continue

            if pnum < 1 or pnum > expected_panel_count:
                errors.append(
                    f"Panel number {pnum} out of range 1..{expected_panel_count}"
                )
            if pnum in seen_panel_numbers:
                errors.append(f"Duplicate panel_number: {pnum}")
            seen_panel_numbers.add(pnum)

            expected_img = f"images/panel_{pnum:02d}.png"
            img_file = panel.get("image_file")
            if img_file != expected_img:
                errors.append(
                    f"Panel {pnum}: image_file must be {expected_img!r}, got {img_file!r}"
                )

            if not allow_missing_images and is_non_empty_str(img_file):
                img_path = lesson_dir / str(img_file)
                if not img_path.exists():
                    errors.append(f"Panel {pnum}: missing image file {img_file}")
                else:
                    raw_bytes = img_path.read_bytes()
                    if len(raw_bytes) < MIN_IMAGE_BYTES:
                        errors.append(
                            f"Panel {pnum}: image file {img_file} too small ({len(raw_bytes)} bytes; must be > 100 bytes)"
                        )
                    elif not (
                        raw_bytes.startswith(PNG_MAGIC)
                        or raw_bytes.startswith(JPEG_MAGIC)
                    ):
                        errors.append(
                            f"Panel {pnum}: image file {img_file} has invalid magic bytes (expected PNG or JPEG)"
                        )

            if not is_non_empty_str(panel.get("scene_description_en")):
                errors.append(f"Panel {pnum}: missing or empty scene_description_en")

            prompt = panel.get("image_prompt")
            if not is_non_empty_str(prompt):
                errors.append(f"Panel {pnum}: missing or empty image_prompt")
            else:
                if required_style_token not in str(prompt).lower():
                    errors.append(
                        f"Panel {pnum}: image_prompt must include active art_style keyword ({style_display!r})"
                    )
                if PLACEHOLDER_RE.search(str(prompt)):
                    errors.append(
                        f"Panel {pnum}: image_prompt contains forbidden placeholder marker (TODO/TBD/[insert)"
                    )

            for narr_field in ("narration_en", "narration_zh"):
                if narr_field not in panel or not isinstance(panel.get(narr_field), str):
                    errors.append(
                        f"Panel {pnum}: {narr_field} must be present as a string"
                    )

            dialogues = panel.get("dialogues")
            texts_for_panel: list[str] = [str(panel.get("narration_en", ""))]
            if not isinstance(dialogues, list) or not dialogues:
                errors.append(f"Panel {pnum}: dialogues must be a non-empty list")
            else:
                for d_idx, dlg in enumerate(dialogues, start=1):
                    if not isinstance(dlg, dict):
                        errors.append(
                            f"Panel {pnum} dialogue {d_idx}: must be an object"
                        )
                        continue
                    for df in ("speaker", "en", "zh"):
                        if not is_non_empty_str(dlg.get(df)):
                            errors.append(
                                f"Panel {pnum} dialogue {d_idx}: missing or empty {df!r}"
                            )
                    texts_for_panel.append(str(dlg.get("en", "")))
                    tids = dlg.get("target_ids")
                    if not isinstance(tids, list) or not all(
                        is_non_empty_str(t) for t in tids
                    ):
                        errors.append(
                            f"Panel {pnum} dialogue {d_idx}: target_ids must be a list of non-empty strings"
                        )
                    else:
                        for tid in tids:
                            referenced_panels_by_tid.setdefault(tid, set()).add(pnum)
                            all_dialogue_tids.append((pnum, tid))

            panel_dialogues_text[pnum] = " ".join(texts_for_panel)

        expected_set = set(range(1, expected_panel_count + 1))
        if seen_panel_numbers != expected_set:
            missing_nums = sorted(expected_set - seen_panel_numbers)
            if missing_nums:
                errors.append(f"Missing panel numbers: {missing_nums}")

    # 5. Target items pedagogical validation (vocabulary, phrases, sentence_patterns)
    vocabulary = lesson.get("vocabulary")
    phrases = lesson.get("phrases")
    patterns = lesson.get("sentence_patterns")

    all_targets: dict[str, dict[str, Any]] = {}
    seen_lesson_terms: dict[tuple[str, str], str] = {}

    def register_target(
        item_id: str, item_type: str, term: str, item: dict[str, Any]
    ) -> None:
        if item_id in all_targets:
            errors.append(f"Duplicate target id across lesson targets: {item_id!r}")
        else:
            all_targets[item_id] = {
                "id": item_id,
                "type": item_type,
                "term": term,
                "raw": item,
            }
        norm_key = (item_type, normalize_term(term))
        if norm_key in seen_lesson_terms:
            errors.append(
                f"Duplicate {item_type} term within lesson.json: {term!r} "
                f"(ids {seen_lesson_terms[norm_key]!r} and {item_id!r})"
            )
        else:
            seen_lesson_terms[norm_key] = item_id

    def validate_panel_numbers(item_label: str, pnums: Any) -> list[int]:
        if (
            not isinstance(pnums, list)
            or not pnums
            or not all(isinstance(n, int) and not isinstance(n, bool) for n in pnums)
        ):
            errors.append(f"{item_label}: panel_numbers must be a non-empty list of ints")
            return []
        for n in pnums:
            if n < 1 or n > expected_panel_count:
                errors.append(
                    f"{item_label}: panel number {n} out of range 1..{expected_panel_count}"
                )
        return list(pnums)

    def validate_extra_examples(item_label: str, examples: Any) -> None:
        if not isinstance(examples, list) or not examples:
            errors.append(f"{item_label}: extra_examples must be a non-empty list")
            return
        for ex_idx, ex in enumerate(examples, start=1):
            if not isinstance(ex, dict):
                errors.append(f"{item_label}: extra_examples[{ex_idx}] must be an object")
                continue
            for ef in ("en", "zh", "context"):
                if not is_non_empty_str(ex.get(ef)):
                    errors.append(
                        f"{item_label}: extra_examples[{ex_idx}] missing or empty {ef!r}"
                    )

    if not isinstance(vocabulary, list) or not vocabulary:
        errors.append("lesson.json 'vocabulary' must be a non-empty list")
    else:
        for idx, w in enumerate(vocabulary, start=1):
            label = f"vocabulary[{idx}]"
            if not isinstance(w, dict):
                errors.append(f"{label} must be an object")
                continue
            wid = str(w.get("id", "")).strip()
            term = str(w.get("term", "")).strip()
            label = f"vocabulary[{wid or idx}] ({term or 'unnamed'})"

            for field in (
                "id",
                "term",
                "phonetic",
                "pos",
                "cefr",
                "meaning_zh",
                "meaning_en",
                "etymology",
                "memory_hook",
                "nuance_compare",
            ):
                if not is_non_empty_str(w.get(field)):
                    errors.append(f"{label}: missing or empty required field {field!r}")
            if not isinstance(w.get("is_review"), bool):
                errors.append(f"{label}: is_review must be a boolean")

            roots = w.get("roots")
            if not isinstance(roots, list) or not roots:
                errors.append(f"{label}: roots must be a non-empty list")
            else:
                for r_idx, root in enumerate(roots, start=1):
                    if not isinstance(root, dict) or not is_non_empty_str(
                        root.get("part")
                    ) or not is_non_empty_str(root.get("meaning")):
                        errors.append(
                            f"{label}: roots[{r_idx}] must have non-empty 'part' and 'meaning'"
                        )

            derivatives = w.get("derivatives")
            if not isinstance(derivatives, list) or not derivatives:
                errors.append(f"{label}: derivatives must be a non-empty list")
            else:
                for d_idx, deriv in enumerate(derivatives, start=1):
                    if (
                        not isinstance(deriv, dict)
                        or not is_non_empty_str(deriv.get("word"))
                        or not is_non_empty_str(deriv.get("pos"))
                        or not is_non_empty_str(deriv.get("meaning_zh"))
                    ):
                        errors.append(
                            f"{label}: derivatives[{d_idx}] must have non-empty 'word', 'pos', 'meaning_zh'"
                        )

            validate_panel_numbers(label, w.get("panel_numbers"))
            validate_extra_examples(label, w.get("extra_examples"))
            if wid and term:
                register_target(wid, "word", term, w)

    if not isinstance(phrases, list) or not phrases:
        errors.append("lesson.json 'phrases' must be a non-empty list")
    else:
        for idx, p in enumerate(phrases, start=1):
            label = f"phrases[{idx}]"
            if not isinstance(p, dict):
                errors.append(f"{label} must be an object")
                continue
            pid = str(p.get("id", "")).strip()
            term = str(p.get("term", "")).strip()
            label = f"phrases[{pid or idx}] ({term or 'unnamed'})"

            for field in (
                "id",
                "term",
                "meaning_zh",
                "literal_vs_idiomatic",
                "etymology_or_origin",
                "memory_hook",
                "register",
            ):
                if not is_non_empty_str(p.get(field)):
                    errors.append(f"{label}: missing or empty required field {field!r}")
            if not isinstance(p.get("is_review"), bool):
                errors.append(f"{label}: is_review must be a boolean")

            variants = p.get("synonyms_or_variants")
            if not isinstance(variants, list) or not all(
                is_non_empty_str(v) for v in variants
            ):
                errors.append(
                    f"{label}: synonyms_or_variants must be a list of non-empty strings"
                )
            elif not variants:
                warnings.append(f"{label}: synonyms_or_variants is empty")

            validate_panel_numbers(label, p.get("panel_numbers"))
            validate_extra_examples(label, p.get("extra_examples"))
            if pid and term:
                register_target(pid, "phrase", term, p)

    if not isinstance(patterns, list) or not patterns:
        errors.append("lesson.json 'sentence_patterns' must be a non-empty list")
    else:
        for idx, s in enumerate(patterns, start=1):
            label = f"sentence_patterns[{idx}]"
            if not isinstance(s, dict):
                errors.append(f"{label} must be an object")
                continue
            sid = str(s.get("id", "")).strip()
            pattern_text = str(s.get("pattern", "")).strip()
            label = f"sentence_patterns[{sid or idx}] ({pattern_text or 'unnamed'})"

            for field in (
                "id",
                "pattern",
                "function_zh",
                "structure_breakdown",
                "usage_notes",
                "common_pitfalls_zh",
            ):
                if not is_non_empty_str(s.get(field)):
                    errors.append(f"{label}: missing or empty required field {field!r}")
            if not isinstance(s.get("is_review"), bool):
                errors.append(f"{label}: is_review must be a boolean")

            validate_panel_numbers(label, s.get("panel_numbers"))
            validate_extra_examples(label, s.get("extra_examples"))
            if sid and pattern_text:
                register_target(sid, "pattern", pattern_text, s)

    # 6. Check-in prompts validation
    prompts = lesson.get("daily_checkin_prompts")
    if not isinstance(prompts, list) or not prompts:
        errors.append("lesson.json 'daily_checkin_prompts' must be a non-empty list")
    else:
        seen_prompt_ids: set[str] = set()
        for idx, pr in enumerate(prompts, start=1):
            if not isinstance(pr, dict):
                errors.append(f"daily_checkin_prompts[{idx}] must be an object")
                continue
            pr_id = pr.get("prompt_id")
            if not is_non_empty_str(pr_id):
                errors.append(f"daily_checkin_prompts[{idx}]: missing prompt_id")
            elif pr_id in seen_prompt_ids:
                errors.append(f"Duplicate prompt_id: {pr_id!r}")
            else:
                seen_prompt_ids.add(str(pr_id))
            if pr.get("type") not in VALID_PROMPT_TYPES:
                errors.append(
                    f"daily_checkin_prompts[{idx}]: invalid type {pr.get('type')!r}"
                )
            if not is_non_empty_str(pr.get("prompt_zh")):
                errors.append(f"daily_checkin_prompts[{idx}]: missing prompt_zh")
            if not is_non_empty_str(pr.get("prompt_en")):
                errors.append(f"daily_checkin_prompts[{idx}]: missing prompt_en")
            tids = pr.get("target_ids")
            if not isinstance(tids, list):
                errors.append(f"daily_checkin_prompts[{idx}]: target_ids must be a list")
            else:
                for tid in tids:
                    if tid not in all_targets:
                        errors.append(
                            f"daily_checkin_prompts[{idx}]: unknown target_id {tid!r}"
                        )

    # 7. Coverage checks (target_ids references, panel_numbers alignment, lexical presence)
    for pnum, tid in all_dialogue_tids:
        if tid not in all_targets:
            errors.append(
                f"Panel {pnum}: dialogue references unknown target_id {tid!r}"
            )

    for tid, target in all_targets.items():
        actual_panels = referenced_panels_by_tid.get(tid, set())
        declared_raw = target["raw"].get("panel_numbers", [])
        declared_panels = (
            set(declared_raw)
            if isinstance(declared_raw, list)
            and all(isinstance(n, int) for n in declared_raw)
            else set()
        )
        if not actual_panels:
            errors.append(
                f"Coverage error: target {target['type']} {tid!r} ({target['term']!r}) "
                "is not referenced in any panel dialogue's target_ids"
            )
            continue

        if declared_panels != actual_panels:
            errors.append(
                f"Coverage mismatch for {target['type']} {tid!r} ({target['term']!r}): "
                f"declared panel_numbers={sorted(declared_panels)} != "
                f"dialogue-referenced panels={sorted(actual_panels)}"
            )

        if target["type"] in ("word", "phrase"):
            combined_text = " ".join(
                panel_dialogues_text.get(p, "") for p in sorted(actual_panels)
            )
            if not check_lexical_presence(target["term"], combined_text):
                warnings.append(
                    f"Lexical check: {target['type']} {tid!r} ({target['term']!r}) "
                    f"was not literally/stem-detected in panel(s) {sorted(actual_panels)} dialogue text"
                )

    # 8. Anti-duplication check against data/vocab_bank.json
    bank_by_type_term: dict[tuple[str, str], dict[str, Any]] = {}
    bank_by_term: dict[str, dict[str, Any]] = {}
    for b_item in vocab_bank.get("items", []):
        b_type = str(b_item.get("type", ""))
        b_norm = normalize_term(str(b_item.get("term", "")))
        if b_norm:
            bank_by_type_term[(b_type, b_norm)] = b_item
            bank_by_term[b_norm] = b_item

    for tid, target in all_targets.items():
        t_type = target["type"]
        t_norm = normalize_term(target["term"])
        is_review = bool(target["raw"].get("is_review", False))

        existing = bank_by_type_term.get((t_type, t_norm)) or bank_by_term.get(t_norm)
        if existing is None:
            if is_review:
                warnings.append(
                    f"Review item {tid!r} ({target['term']!r}) marked is_review=true "
                    "was not previously found in vocab_bank.json"
                )
            continue

        existing_dates = [str(d) for d in existing.get("lesson_dates", [])]
        # Allow idempotent re-validation of the same lesson date
        if lesson_date and existing_dates == [lesson_date]:
            continue
        other_dates = [d for d in existing_dates if d != lesson_date]
        if not other_dates:
            continue

        if not is_review:
            errors.append(
                f"Duplicate non-review {t_type} {target['term']!r} ({tid}): "
                f"already in vocab_bank.json (status={existing.get('status')!r}, "
                f"first_seen={existing.get('first_seen')!r}). "
                "Set is_review=true for a review callback or choose a fresh item."
            )
        elif existing.get("status") == "mastered":
            warnings.append(
                f"Review item {target['term']!r} ({tid}) is already marked 'mastered' in vocab_bank.json"
            )

    # Quota advisory warnings (non-blocking if customized, helpful signal)
    quotas = profile.get("content_preferences", {}).get("daily_quotas", {})
    if isinstance(vocabulary, list) and isinstance(phrases, list) and isinstance(patterns, list):
        new_words = sum(1 for w in vocabulary if isinstance(w, dict) and not w.get("is_review"))
        new_phrases = sum(1 for p in phrases if isinstance(p, dict) and not p.get("is_review"))
        new_patterns = sum(1 for s in patterns if isinstance(s, dict) and not s.get("is_review"))
        if new_words < int(quotas.get("words", 5)):
            warnings.append(
                f"New words count ({new_words}) is below daily quota ({quotas.get('words', 5)})"
            )
        if new_phrases < int(quotas.get("phrases", 3)):
            warnings.append(
                f"New phrases count ({new_phrases}) is below daily quota ({quotas.get('phrases', 3)})"
            )
        if new_patterns < int(quotas.get("patterns", 2)):
            warnings.append(
                f"New patterns count ({new_patterns}) is below daily quota ({quotas.get('patterns', 2)})"
            )

    context = {
        "profile": profile,
        "vocab_bank": vocab_bank,
        "lessons_index": lessons_index,
        "lesson": lesson,
        "all_targets": all_targets,
    }
    return len(errors) == 0, errors, warnings, context


def register_lesson(
    repo_root: Path,
    lesson_dir: Path,
    context: dict[str, Any],
) -> dict[str, Any]:
    """Idempotently register a validated lesson into index, vocab bank, and profile."""
    repo_root = repo_root.resolve()
    lesson_dir = lesson_dir.resolve()
    timestamp = utc_now_iso()

    profile = context["profile"]
    vocab_bank = context["vocab_bank"]
    lessons_index = context["lessons_index"]
    lesson = context["lesson"]

    lesson_date = str(lesson["date"])
    lesson_id = str(lesson["lesson_id"])
    domains = list(lesson.get("domains", []))
    vocab_list = list(lesson.get("vocabulary", []))
    phrase_list = list(lesson.get("phrases", []))
    pattern_list = list(lesson.get("sentence_patterns", []))

    try:
        rel_path = str(lesson_dir.relative_to(repo_root)).replace("\\", "/")
    except ValueError:
        rel_path = str(lesson_dir)

    review_count = (
        sum(1 for x in vocab_list if x.get("is_review"))
        + sum(1 for x in phrase_list if x.get("is_review"))
        + sum(1 for x in pattern_list if x.get("is_review"))
    )

    # 1. Idempotently upsert lessons_index.json
    lessons_entries: list[dict[str, Any]] = lessons_index.setdefault("lessons", [])
    existing_idx = next(
        (
            i
            for i, entry in enumerate(lessons_entries)
            if entry.get("lesson_id") == lesson_id or entry.get("date") == lesson_date
        ),
        None,
    )
    prev_entry = lessons_entries[existing_idx] if existing_idx is not None else {}

    new_index_entry = {
        "date": lesson_date,
        "lesson_id": lesson_id,
        "title_en": lesson["title_en"],
        "title_zh": lesson["title_zh"],
        "category": lesson["category"],
        "domains": domains,
        "panel_count": len(lesson["panels"]),
        "target_counts": {
            "words": len(vocab_list),
            "phrases": len(phrase_list),
            "patterns": len(pattern_list),
            "reviews": review_count,
        },
        "interaction_recorded": bool(prev_entry.get("interaction_recorded", False)),
        "difficulty_rating": prev_entry.get("difficulty_rating", None),
        "path": rel_path,
    }
    if existing_idx is not None:
        lessons_entries[existing_idx] = new_index_entry
    else:
        lessons_entries.append(new_index_entry)

    lessons_entries.sort(key=lambda e: str(e.get("date", "")))
    lessons_index["schema_version"] = lessons_index.get("schema_version", SCHEMA_VERSION)
    lessons_index["updated_at"] = timestamp

    # 2. Idempotently upsert vocab_bank.json
    bank_items: list[dict[str, Any]] = vocab_bank.setdefault("items", [])
    by_type_term: dict[tuple[str, str], dict[str, Any]] = {}
    used_ids: set[str] = set()
    for item in bank_items:
        key = (str(item.get("type", "")), normalize_term(str(item.get("term", ""))))
        by_type_term[key] = item
        if item.get("id"):
            used_ids.add(str(item["id"]))

    next_day_str = (date.fromisoformat(lesson_date) + timedelta(days=1)).isoformat()
    added_count = 0
    updated_count = 0

    def upsert_item(
        item_type: str,
        raw_id: str,
        term: str,
        phonetic: str,
        pos: str,
        meaning_zh: str,
    ) -> None:
        nonlocal added_count, updated_count
        key = (item_type, normalize_term(term))
        existing = by_type_term.get(key)
        if existing is not None:
            lesson_dates = list(existing.get("lesson_dates", []))
            if lesson_date not in lesson_dates:
                lesson_dates.append(lesson_date)
                lesson_dates.sort()
            existing["lesson_dates"] = lesson_dates
            existing["last_seen"] = max(str(existing.get("last_seen", "")), lesson_date)
            if not existing.get("first_seen"):
                existing["first_seen"] = lesson_date
            if phonetic and not existing.get("phonetic"):
                existing["phonetic"] = phonetic
            if pos and not existing.get("pos"):
                existing["pos"] = pos
            if meaning_zh and not existing.get("meaning_zh"):
                existing["meaning_zh"] = meaning_zh
            tags = list(existing.get("domain_tags", []))
            for dom in domains:
                if dom not in tags:
                    tags.append(dom)
            existing["domain_tags"] = tags
            updated_count += 1
            return

        canonical_id = raw_id
        if not canonical_id or canonical_id in used_ids:
            base = f"{item_type}-{slugify(term)}"
            canonical_id = base
            suffix = 2
            while canonical_id in used_ids:
                canonical_id = f"{base}-{suffix}"
                suffix += 1
        used_ids.add(canonical_id)

        new_bank_item = {
            "id": canonical_id,
            "type": item_type,
            "term": term,
            "phonetic": phonetic,
            "pos": pos,
            "meaning_zh": meaning_zh,
            "first_seen": lesson_date,
            "last_seen": lesson_date,
            "lesson_dates": [lesson_date],
            "status": "new",
            "ease_factor": 2.5,
            "interval_days": 1,
            "repetitions": 0,
            "next_review_date": next_day_str,
            "domain_tags": list(domains),
        }
        bank_items.append(new_bank_item)
        by_type_term[key] = new_bank_item
        added_count += 1

    for w in vocab_list:
        upsert_item(
            item_type="word",
            raw_id=str(w["id"]),
            term=str(w["term"]),
            phonetic=str(w.get("phonetic", "")),
            pos=str(w.get("pos", "")),
            meaning_zh=str(w.get("meaning_zh", "")),
        )
    for p in phrase_list:
        upsert_item(
            item_type="phrase",
            raw_id=str(p["id"]),
            term=str(p["term"]),
            phonetic="",
            pos="phrase",
            meaning_zh=str(p.get("meaning_zh", "")),
        )
    for s in pattern_list:
        upsert_item(
            item_type="pattern",
            raw_id=str(s["id"]),
            term=str(s["pattern"]),
            phonetic="",
            pos="pattern",
            meaning_zh=str(s.get("function_zh", "")),
        )

    vocab_bank["schema_version"] = vocab_bank.get("schema_version", SCHEMA_VERSION)
    vocab_bank["updated_at"] = timestamp

    # 3. Update profile stats idempotently
    stats = profile.setdefault("stats", {})
    stats["total_lessons"] = len(lessons_entries)
    stats["last_lesson_date"] = (
        max(str(e["date"]) for e in lessons_entries) if lessons_entries else None
    )
    profile["updated_at"] = timestamp

    write_json(repo_root / "data" / "lessons_index.json", lessons_index)
    write_json(repo_root / "data" / "vocab_bank.json", vocab_bank)
    write_json(repo_root / "profile" / "user_profile.json", profile)

    return {
        "lesson_id": lesson_id,
        "date": lesson_date,
        "vocab_added": added_count,
        "vocab_updated": updated_count,
        "total_lessons": stats["total_lessons"],
        "total_vocab_items": len(bank_items),
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate a daily comic lesson and optionally register it into workspace ledgers."
    )
    parser.add_argument(
        "--repo-root",
        required=True,
        help="Path to the my_english_learning repository root.",
    )
    parser.add_argument(
        "--lesson-dir",
        required=True,
        help="Path to lessons/YYYY-MM-DD directory.",
    )
    parser.add_argument(
        "--allow-missing-images",
        action="store_true",
        help="Skip image existence and PNG/JPEG binary checks (useful for text-only dry runs).",
    )
    parser.add_argument(
        "--register",
        action="store_true",
        help="When validation passes, idempotently upsert lessons_index, vocab_bank, and user_profile stats.",
    )
    parser.add_argument(
        "--json",
        dest="as_json",
        action="store_true",
        help="Emit structured JSON output.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    repo_root = Path(args.repo_root)
    lesson_dir = Path(args.lesson_dir)

    valid, errors, warnings, context = validate_lesson(
        repo_root=repo_root,
        lesson_dir=lesson_dir,
        allow_missing_images=args.allow_missing_images,
    )

    registration_info: dict[str, Any] | None = None
    registered = False
    if valid and args.register and context is not None:
        registration_info = register_lesson(
            repo_root=repo_root,
            lesson_dir=lesson_dir,
            context=context,
        )
        registered = True

    result = {
        "valid": valid,
        "lesson_dir": str(lesson_dir.resolve()),
        "registered": registered,
        "errors": errors,
        "warnings": warnings,
        "registration": registration_info,
    }

    if args.as_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        status_label = "PASS" if valid else "FAIL"
        print(f"Lesson validation: {status_label} ({lesson_dir})")
        if errors:
            print(f"Errors ({len(errors)}):")
            for err in errors:
                print(f"  - [ERROR] {err}")
        if warnings:
            print(f"Warnings ({len(warnings)}):")
            for warn in warnings:
                print(f"  - [WARN] {warn}")
        if registered and registration_info:
            print(
                f"Registered {registration_info['lesson_id']}: "
                f"+{registration_info['vocab_added']} new vocab, "
                f"{registration_info['vocab_updated']} updated, "
                f"total lessons={registration_info['total_lessons']}."
            )

    return 0 if valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
