#!/usr/bin/env python3
"""Prepare the deterministic daily learning brief for daily-english-comic.

Resolves and auto-syncs the active Pluggable Persona Card (via --card,
user_profile.json["active_card"], or profile/cards/default.md) whenever its
SHA-256 changes, then recommends today's balanced category (work/life/crossover),
rotates under-represented work & life domains dynamically from the active profile,
selects due SRS review callbacks, lists terms to avoid duplicating, and includes
persona_extensions (cast_visual_anchors, comedic_metaphors, scenario_hooks, extra_notes).

Uses Python 3.12 stdlib only.

Usage:
    python3 prepare_daily_brief.py --repo-root <path> --date YYYY-MM-DD \
        [--category work|life|crossover] [--card <path>] [--out <path>]
"""

from __future__ import annotations

import argparse
from datetime import date, datetime, timezone
import json
from pathlib import Path
import sys
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import manage_persona_updates  # noqa: E402
import sync_persona_card  # noqa: E402

SCHEMA_VERSION = "1.0.0"
CATEGORIES = ("work", "life", "crossover")


def utc_now_iso() -> str:
    return (
        datetime.now(timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


def load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(
            f"Required file not found: {path}. Run init_workspace.py first."
        )
    return json.loads(path.read_text(encoding="utf-8"))


def parse_iso_date(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"Invalid YYYY-MM-DD date: {value!r}") from exc


def choose_category(
    prior_lessons: list[dict[str, Any]],
    target_ratio: dict[str, float],
    override: str | None = None,
) -> tuple[str, str, dict[str, Any]]:
    """Compute balanced category avoiding 3 consecutive identical categories."""
    ratios = {
        c: float(target_ratio.get(c, 0.4 if c != "crossover" else 0.2))
        for c in CATEGORIES
    }
    ratio_sum = sum(ratios.values())
    if ratio_sum > 0:
        ratios = {c: round(v / ratio_sum, 4) for c, v in ratios.items()}
    else:
        ratios = {"work": 0.4, "life": 0.4, "crossover": 0.2}

    counts = {c: 0 for c in CATEGORIES}
    last_used: dict[str, str] = {c: "" for c in CATEGORIES}
    for lesson in prior_lessons:
        cat = lesson.get("category")
        if cat in counts:
            counts[cat] += 1
            lesson_date = str(lesson.get("date", ""))
            if lesson_date > last_used[cat]:
                last_used[cat] = lesson_date

    total = sum(counts.values())
    actual_ratio = {
        c: round(counts[c] / total, 4) if total > 0 else 0.0 for c in CATEGORIES
    }

    nonzero_categories = [c for c in CATEGORIES if ratios[c] > 0.0]
    if not nonzero_categories:
        nonzero_categories = list(CATEGORIES)

    blocked: list[str] = []
    max_streak_by_cat = {
        c: min(6, max(2, int(round(ratios[c] / max(0.05, 1.0 - ratios[c])))))
        for c in CATEGORIES
    }
    if prior_lessons and len(nonzero_categories) > 1:
        last_cat = prior_lessons[-1].get("category")
        if last_cat in nonzero_categories:
            streak_len = 0
            for prev in reversed(prior_lessons):
                if prev.get("category") == last_cat:
                    streak_len += 1
                else:
                    break
            if streak_len >= max_streak_by_cat[str(last_cat)]:
                blocked.append(str(last_cat))

    distribution = {
        "target_ratio": ratios,
        "actual_counts": counts,
        "actual_ratio": actual_ratio,
        "max_consecutive_by_category": max_streak_by_cat,
        "blocked_for_streak": blocked,
    }

    if override:
        return override, "explicit_cli_override", distribution

    eligible = [c for c in nonzero_categories if c not in blocked]
    if not eligible:
        eligible = list(nonzero_categories)

    next_total = total + 1

    def sort_key(cat: str) -> tuple[float, str, int]:
        deficit = ratios[cat] * next_total - counts[cat]
        return (-round(deficit, 9), last_used[cat], CATEGORIES.index(cat))

    eligible.sort(key=sort_key)
    chosen = eligible[0]

    if blocked:
        cap = max_streak_by_cat[blocked[0]]
        reason = (
            f"balanced_ratio_avoiding_{cap + 1}day_streak_of_{blocked[0]} "
            f"(actual={actual_ratio[chosen]:.2f}, target={ratios[chosen]:.2f})"
        )
    else:
        reason = (
            f"balanced_ratio_deficit "
            f"(actual={actual_ratio[chosen]:.2f}, target={ratios[chosen]:.2f})"
        )
    return chosen, reason, distribution


def rank_domains(
    candidates: list[str], prior_lessons: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Rank domains from least-represented & least-recently-used to most."""
    stats: list[dict[str, Any]] = []
    for idx, domain in enumerate(candidates):
        norm = domain.strip().lower()
        count = 0
        last_used: str | None = None
        for lesson in prior_lessons:
            lesson_domains = [
                str(d).strip().lower() for d in lesson.get("domains", [])
            ]
            if any(norm == ld or norm in ld or ld in norm for ld in lesson_domains if ld):
                count += 1
                l_date = str(lesson.get("date", ""))
                if last_used is None or l_date > last_used:
                    last_used = l_date
        stats.append(
            {
                "domain": domain,
                "count": count,
                "last_used": last_used,
                "_idx": idx,
            }
        )

    stats.sort(key=lambda s: (s["count"], s["last_used"] or "", s["_idx"]))
    for entry in stats:
        entry.pop("_idx", None)
    return stats


def select_review_callbacks(
    vocab_items: list[dict[str, Any]],
    target_date_str: str,
    limit: int,
) -> tuple[list[dict[str, Any]], int]:
    """Select due non-mastered SRS items, prioritizing fuzzy then earliest due date."""
    due: list[dict[str, Any]] = []
    for item in vocab_items:
        status = str(item.get("status", "new"))
        if status == "mastered":
            continue
        next_review = item.get("next_review_date")
        if not next_review:
            continue
        lesson_dates = item.get("lesson_dates", [])
        if lesson_dates == [target_date_str]:
            continue
        if str(next_review) <= target_date_str:
            due.append(item)

    due.sort(
        key=lambda x: (
            0 if x.get("status") == "fuzzy" else 1,
            str(x.get("next_review_date", "")),
            float(x.get("ease_factor", 2.5)),
            int(x.get("repetitions", 0)),
            str(x.get("first_seen", "")),
            str(x.get("id", "")),
        )
    )

    selected = due[: max(0, limit)]
    formatted = [
        {
            "id": item.get("id", ""),
            "type": item.get("type", "word"),
            "term": item.get("term", ""),
            "phonetic": item.get("phonetic", ""),
            "pos": item.get("pos", ""),
            "meaning_zh": item.get("meaning_zh", ""),
            "status": item.get("status", "new"),
            "ease_factor": item.get("ease_factor", 2.5),
            "interval_days": item.get("interval_days", 1),
            "repetitions": item.get("repetitions", 0),
            "next_review_date": item.get("next_review_date", ""),
            "last_seen": item.get("last_seen", ""),
            "domain_tags": item.get("domain_tags", []),
        }
        for item in selected
    ]
    return formatted, len(due)


def difficulty_guidance(
    offset: float,
    estimated_cefr: str,
    target_cefr: str,
    baseline_exam: str = "",
) -> str:
    """Translate numeric difficulty_offset (-1.0..+1.0) into persona-agnostic guidance."""
    baseline_note = f"; baseline: {baseline_exam}" if baseline_exam else ""
    if offset <= -0.35:
        return (
            f"Ease slightly below midpoint (offset={offset:+.2f}, {estimated_cefr} -> {target_cefr}{baseline_note}): "
            "favor high-frequency active expressions, transparent context clues, and concise dialogue turns."
        )
    if offset >= 0.35:
        return (
            f"Push challenge higher (offset={offset:+.2f}, {estimated_cefr} -> {target_cefr}{baseline_note}): "
            "introduce crisper idiomatic verbs/collocations, richer register contrast, and punchier native banter."
        )
    return (
        f"Balanced calibration (offset={offset:+.2f}, {estimated_cefr} -> {target_cefr}{baseline_note}): "
        "target practical workplace & lively everyday expressions bridging current level to target CEFR; "
        "skip overly trivial basics and archaic low-frequency words."
    )


def _auto_sync_persona_card(
    repo_root: Path,
    profile: dict[str, Any],
    card_override: str | None = None,
) -> tuple[dict[str, Any], bool, bool]:
    """Auto-sync active persona card into user_profile.json if SHA-256 or card path changed."""
    card_path = sync_persona_card.resolve_active_card_path(
        repo_root=repo_root,
        card_arg=card_override,
        profile=profile,
    )
    if card_override is not None and (card_path is None or not card_path.exists()):
        raise FileNotFoundError(f"Specified persona card not found: {card_override}")

    if card_path is None or not card_path.exists():
        return profile, False, False

    current_sha = sync_persona_card.compute_sha256(card_path)
    expected_ref = sync_persona_card._format_card_ref(repo_root, card_path)
    needs_sync = (
        current_sha != profile.get("card_sha256")
        or expected_ref != profile.get("active_card")
    )
    if not needs_sync:
        return profile, False, False

    sync_res = sync_persona_card.sync_card_to_profile(
        repo_root=repo_root,
        card_path=card_path,
        reset_learning_state=False,
    )
    updated_profile = load_json(repo_root / "profile" / "user_profile.json")
    return updated_profile, True, bool(sync_res.get("learning_state_reset", False))


def prepare_daily_brief(
    repo_root: Path,
    target_date_str: str,
    category_override: str | None = None,
    card_override: str | None = None,
) -> dict[str, Any]:
    """Assemble the complete daily authoring brief from repo state and active Persona Card."""
    parse_iso_date(target_date_str)
    repo_root = repo_root.resolve()

    profile = load_json(repo_root / "profile" / "user_profile.json")
    profile, card_synced, learning_state_reset = _auto_sync_persona_card(
        repo_root=repo_root,
        profile=profile,
        card_override=card_override,
    )

    vocab_bank = load_json(repo_root / "data" / "vocab_bank.json")
    lessons_index = load_json(repo_root / "data" / "lessons_index.json")

    all_lessons = lessons_index.get("lessons", [])
    existing_for_date = any(l.get("date") == target_date_str for l in all_lessons)
    prior_lessons = sorted(
        [l for l in all_lessons if str(l.get("date", "")) < target_date_str],
        key=lambda l: str(l.get("date", "")),
    )

    prefs = profile.get("content_preferences", {})
    quotas = prefs.get(
        "daily_quotas",
        {"words": 5, "phrases": 3, "patterns": 2, "review_callbacks": 2},
    )
    work_profile = profile.get("work_profile", {})
    life_profile = profile.get("life_profile", {})

    recommended_category, category_reason, category_dist = choose_category(
        prior_lessons=prior_lessons,
        target_ratio=prefs.get(
            "work_life_ratio", {"work": 0.4, "life": 0.4, "crossover": 0.2}
        ),
        override=category_override,
    )

    work_ranked = rank_domains(work_profile.get("domains", []), prior_lessons)
    life_ranked = rank_domains(life_profile.get("family", []), prior_lessons)

    recommended_domains: list[str] = []
    if recommended_category == "work":
        if work_ranked:
            recommended_domains.append(work_ranked[0]["domain"])
    elif recommended_category == "life":
        if life_ranked:
            recommended_domains.append(life_ranked[0]["domain"])
    else:  # crossover
        if work_ranked:
            recommended_domains.append(work_ranked[0]["domain"])
        if life_ranked:
            recommended_domains.append(life_ranked[0]["domain"])

    vocab_items = vocab_bank.get("items", [])
    review_limit = int(quotas.get("review_callbacks", 2))
    review_callbacks, due_total = select_review_callbacks(
        vocab_items=vocab_items,
        target_date_str=target_date_str,
        limit=review_limit,
    )
    selected_review_ids = {item["id"] for item in review_callbacks}
    selected_review_terms = {
        str(item["term"]).strip().lower() for item in review_callbacks
    }

    avoid_terms_set: set[str] = set()
    avoid_ids: list[str] = []
    for item in vocab_items:
        item_id = str(item.get("id", ""))
        term = str(item.get("term", "")).strip()
        if not term:
            continue
        if item_id in selected_review_ids or term.lower() in selected_review_terms:
            continue
        avoid_terms_set.add(term)
        if item_id:
            avoid_ids.append(item_id)

    english_level = profile.get("english_level", {})
    offset = float(english_level.get("difficulty_offset", 0.0))
    estimated_cefr = str(english_level.get("estimated_cefr", "B2-rusty"))
    target_cefr = str(english_level.get("target_cefr", "B2+/C1-active"))
    baseline_exam = str(english_level.get("baseline_exam", ""))

    diagnostics = profile.get("learning_diagnostics", {})
    raw_ext = profile.get("persona_extensions", {})
    persona_extensions = {
        "display_name": str(raw_ext.get("display_name", "")),
        "native_language": str(raw_ext.get("native_language", "zh-CN")),
        "cast_visual_anchors": dict(raw_ext.get("cast_visual_anchors", {})),
        "comedic_metaphors": dict(raw_ext.get("comedic_metaphors", {})),
        "scenario_hooks": list(raw_ext.get("scenario_hooks", [])),
        "extra_notes": str(raw_ext.get("extra_notes", "")),
    }

    recent_lessons = [
        {
            "date": l.get("date"),
            "lesson_id": l.get("lesson_id"),
            "title_en": l.get("title_en"),
            "title_zh": l.get("title_zh"),
            "category": l.get("category"),
            "domains": l.get("domains", []),
            "difficulty_rating": l.get("difficulty_rating"),
        }
        for l in prior_lessons[-5:]
    ]

    guide_info = manage_persona_updates.check_guides_status(repo_root)
    active_user_id = str(profile.get("user_id", "default_user"))
    pending_proposals = manage_persona_updates.load_pending_proposals(
        repo_root=repo_root,
        user_id=active_user_id,
        include_all=False,
    )

    return {
        "schema_version": SCHEMA_VERSION,
        "generated_at": utc_now_iso(),
        "date": target_date_str,
        "lesson_id": f"lesson-{target_date_str}",
        "user_id": active_user_id,
        "active_card": profile.get("active_card"),
        "card_sha256": profile.get("card_sha256"),
        "card_synced": card_synced,
        "card_confirmed": guide_info["card_confirmed"],
        "guides_status": guide_info["guides_status"],
        "needs_guide_compilation": guide_info["needs_guide_compilation"],
        "needs_user_confirmation": guide_info["needs_user_confirmation"],
        "guide_paths": guide_info["guide_paths"],
        "cast_sheet_path": guide_info["cast_sheet_path"],
        "cast_sheet_exists": guide_info["cast_sheet_exists"],
        "cast_sheet_locked": guide_info["cast_sheet_locked"],
        "needs_cast_sheet": guide_info["needs_cast_sheet"],
        "pending_persona_proposals": pending_proposals,
        "learning_state_reset": learning_state_reset,
        "existing_lesson_for_date": existing_for_date,
        "recommended_category": recommended_category,
        "category_reason": category_reason,
        "category_distribution": category_dist,
        "recommended_domains": recommended_domains,
        "domain_rotation": {
            "work": work_ranked,
            "life": life_ranked,
        },
        "daily_quotas": quotas,
        "content_preferences": {
            "art_style": prefs.get("art_style", "Studio Ghibli"),
            "panel_count": int(prefs.get("panel_count", 8)),
            "tone": prefs.get("tone", []),
            "favorite_themes": prefs.get("favorite_themes", []),
            "avoid_themes": prefs.get("avoid_themes", []),
        },
        "work_profile": {
            "role": work_profile.get("role", ""),
            "domains": work_profile.get("domains", []),
            "typical_contexts": work_profile.get("typical_contexts", []),
        },
        "life_profile": {
            "family": life_profile.get("family", []),
            "typical_contexts": life_profile.get("typical_contexts", []),
        },
        "persona_extensions": persona_extensions,
        "review_callbacks": review_callbacks,
        "due_review_total": due_total,
        "avoid_duplicate_terms": sorted(avoid_terms_set, key=str.lower),
        "avoid_duplicate_ids": sorted(set(avoid_ids)),
        "difficulty_profile": {
            "baseline_exam": baseline_exam,
            "estimated_cefr": estimated_cefr,
            "target_cefr": target_cefr,
            "difficulty_offset": offset,
            "vocabulary_focus": english_level.get("vocabulary_focus", []),
            "guidance": difficulty_guidance(
                offset, estimated_cefr, target_cefr, baseline_exam
            ),
        },
        "diagnostics": {
            "weak_patterns": diagnostics.get("weak_patterns", []),
            "frequent_mistakes": diagnostics.get("frequent_mistakes", []),
            "preferred_etymology_depth": diagnostics.get(
                "preferred_etymology_depth", "root_origin_and_cognates"
            ),
        },
        "recent_lessons": recent_lessons,
        "stats": profile.get("stats", {}),
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Prepare a deterministic daily comic lesson brief from workspace ledgers and active Persona Card."
    )
    parser.add_argument(
        "--repo-root",
        required=True,
        help="Path to the my_english_learning repository root.",
    )
    parser.add_argument(
        "--date",
        required=True,
        help="Target lesson date in YYYY-MM-DD format.",
    )
    parser.add_argument(
        "--category",
        choices=CATEGORIES,
        default=None,
        help="Optional override for lesson category (work, life, or crossover).",
    )
    parser.add_argument(
        "--card",
        default=None,
        help="Optional path to a Persona Card (.md or .json) to sync before preparing the brief.",
    )
    parser.add_argument(
        "--out",
        default=None,
        help="Optional output path to write the brief JSON.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        brief = prepare_daily_brief(
            repo_root=Path(args.repo_root),
            target_date_str=args.date,
            category_override=args.category,
            card_override=args.card,
        )
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
        print(f"Error preparing daily brief: {exc}", file=sys.stderr)
        return 1

    serialized = json.dumps(brief, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(serialized, encoding="utf-8")

    sys.stdout.write(serialized)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
