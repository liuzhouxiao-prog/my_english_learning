#!/usr/bin/env python3
"""Initialize the daily-english-comic learning workspace with Pluggable Persona Cards.

Creates required directories (including profile/cards/), .gitkeep placeholders,
copies resources/persona-card-template.md to profile/cards/_template.md, seeds
profile/cards/default.md (or syncs from a custom --card), and writes starter
profile/user_profile.json, data/vocab_bank.json, and data/lessons_index.json
using Python 3.12 stdlib only.

Usage:
    python3 init_workspace.py --repo-root <path> [--card <path>] [--force]
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import sync_persona_card  # noqa: E402

SCHEMA_VERSION = "1.0.0"

FALLBACK_TEMPLATE_CARD = """---
schema_version: "1.0.0"
card_id: "my_persona"
user_id: "my_user"
display_name: "Your Name"
native_language: "zh-CN"
baseline_exam: "CET-6 ~480 (or IELTS / TOEIC / self-assessed)"
estimated_cefr: "B2-rusty"
target_cefr: "B2+/C1-active"
vocabulary_focus:
  - "idiomatic_spoken"
  - "workplace_communication"
  - "daily_life_expression"
work_role: "Product Manager"
work_domains:
  - "Product Strategy"
  - "User Research"
work_contexts:
  - "roadmap prioritization meetings"
  - "sprint demos and retrospective banter"
life_members:
  - "partner"
  - "energetic orange cat"
life_contexts:
  - "morning coffee rituals"
  - "work-life balance humor"
art_style: "Studio Ghibli"
panel_count: 8
tone:
  - "humorous"
  - "lively"
  - "slightly_exaggerated"
  - "uplifting"
work_life_ratio:
  work: 0.4
  life: 0.4
  crossover: 0.2
daily_quotas:
  words: 5
  phrases: 3
  patterns: 2
  review_callbacks: 2
favorite_themes: []
avoid_themes: []
preferred_etymology_depth: "root_origin_and_cognates"
---

## Cast Visual Anchors
- protagonist: Friendly East Asian professional in a smart-casual sweater with warm optimistic eyes

## Comedic Metaphors & Spirits
- coffee_sprite: Cheerful translucent amber steam spirit swirling out of a ceramic mug

## Scenario Ideas & Personal Hooks
- Turning a chaotic weekday afternoon into a cozy, uplifting evening victory

## Extra Notes
Keep dialogues crisp, natural, and idiomatic rather than textbook-stiff.
"""

DEFAULT_PERSONA_CARD = """---
# Active Persona Card (Default User) | 默认用户人物信息卡片
# Edit this card anytime; prepare_daily_brief.py auto-syncs changes via SHA-256
# while preserving your SRS history, difficulty_offset, and streak as long as
# user_id stays unchanged.

schema_version: "1.0.0"
card_id: "default"
user_id: "default_user"
display_name: "IC Verification Dad"
native_language: "zh-CN"

# English Proficiency Calibration
baseline_exam: "CET-6 ~480 (5 years ago)"
estimated_cefr: "B2-rusty"
target_cefr: "B2+/C1-active"
vocabulary_focus:
  - "semiconductor_daily_english"
  - "ic_verification_workplace"
  - "idiomatic_spoken"
  - "daily_family_expression"

# Work Profile
work_role: "Digital IC Frontend Verification Engineer"
work_domains:
  - "DMA"
  - "Video"
  - "Ethernet"
work_contexts:
  - "daily standups & status updates"
  - "bug triage & root-cause walkthroughs"
  - "waveform debugging"
  - "RTL-vs-DV spec negotiations"
  - "testplan & code reviews"
  - "regression escalations & triage"
  - "coverage closure"
  - "tape-out sprints & milestones"
  - "cross-team DMA/Video/Ethernet interface syncs"

# Life Profile
life_members:
  - "3-year-old son"
  - "wife (PhD candidate)"
  - "mother (primary childcare helper)"
life_contexts:
  - "toddler chaos & bedtime"
  - "PhD spouse research & thesis talks"
  - "grandma childcare & family meals"
  - "work-life balance humor"

# Comic & Curriculum Preferences
art_style: "Studio Ghibli"
panel_count: 8
tone:
  - "humorous"
  - "lively"
  - "slightly_exaggerated"
  - "uplifting"
work_life_ratio:
  work: 0.75
  life: 0.15
  crossover: 0.1
daily_quotas:
  words: 5
  phrases: 3
  patterns: 2
  review_callbacks: 2
favorite_themes: []
avoid_themes: []
preferred_etymology_depth: "root_origin_and_cognates"
---

## Cast Visual Anchors
- protagonist: [Fixed Core Face] Friendly 32-year-old Chinese male IC verification engineer with slightly tousled short dark-brown hair (one expressive stray tuft), thin round dark-rimmed glasses, warm bright dark eyes, wearing an olive-green zip hoodie over a cream T-shirt (or cozy heather-gray long-sleeve shirt at home)
- rtl_colleague: [Fixed Work Colleague #1] Lively 30-year-old Chinese male RTL designer with neat slightly spiky short black hair, mischievous confident grin, navy-and-white striped polo shirt with a lightweight headset around his neck
- dv_lead: [Fixed Work Colleague #2] Calm seasoned 38-year-old Chinese verification lead with tidy short black hair, slim rectangular glasses, warm zen smile, charcoal quilted vest over a light-blue collared shirt
- wife: [Fixed Family Face] Bright 31-year-old Chinese PhD candidate with dark hair in a relaxed loose low bun, slim tortoiseshell glasses, witty lively eyes, oversized oatmeal-beige knit cardigan, open silver laptop with abstract charts and ceramic coffee mug
- son: [Fixed Family Face] Energetic 3-year-old Chinese toddler boy (waist-high, chubby Ponyo-style rosy cheeks) with fluffy round dark mop-top hair, sparkling curious eyes, sunny-yellow T-shirt with a cute small green dinosaur silhouette under sky-blue denim overalls
- grandma: [Fixed Family Face] Warm practical 60-year-old Chinese grandmother with neat short dark hair showing gentle silver strands at the temples, wise calm laugh lines, cozy indigo-patterned cotton apron over a sage-green knit vest

## Comedic Metaphors & Spirits
- dma_gremlin: Mischievous small Studio Ghibli soot-sprite-like glowing charcoal-and-amber gremlin wearing brass aviator goggles, riding a tiny runaway conveyor belt overflowing with glowing golden cube data packets
- video_imp: Playful translucent iridescent glass prism fox-like spirit juggling misaligned glowing cyan, magenta, and gold film-strip frames
- eth_phantom: Whimsical electric-blue spark sprite with origami paper-airplane wings zipping around while dropping and tangling glowing folded letter-envelopes
- toddler_tornado: Whimsical miniature Studio Ghibli swirling pastel breeze vortex lifting plush green dinosaurs, chunky crayons, and wooden blocks in a joyful zero-gravity halo

## Scenario Ideas & Personal Hooks
- Walking teammates through a gnarly DMA scatter-gather backpressure bug during morning standup in crisp workplace English
- Debating an ambiguous Ethernet MAC or Video pipeline spec detail with rtl_colleague and dv_lead before a tape-out milestone
- Explaining a last-minute regression escalation clearly to cross-team guests (SoC architect, firmware, QA, PM) without jargon overload
- Switching from Friday DMA debug to toddler bedtime negotiations with PhD wife and Grandma acting as the household arbiter
- Keeping a tiny green plush dinosaur perched on top of the left verification monitor as a heartwarming family Easter egg

## Extra Notes
Work scenes heavily favor daily semiconductor/IC verification English communication (work:life ≈ 5:1). Only lock faces for protagonist + 2 fixed work colleagues (rtl_colleague, dv_lead) + core family; all other occasional coworkers (SoC architect, firmware, QA, intern, PM) should be unpinned random guest characters per episode. Skip overly basic CET-4 words and archaic GRE words; focus on high-leverage B2+/C1 idiomatic workplace and spoken expressions with verified Latin/Greek/Old English word roots and cognate extensions.
"""


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format with Z suffix."""
    return (
        datetime.now(timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


def default_vocab_bank(timestamp: str) -> dict[str, Any]:
    """Build empty starter vocabulary bank matching schema v1.0.0."""
    return {
        "schema_version": SCHEMA_VERSION,
        "updated_at": timestamp,
        "items": [],
    }


def default_lessons_index(timestamp: str) -> dict[str, Any]:
    """Build empty starter lessons index matching schema v1.0.0."""
    return {
        "schema_version": SCHEMA_VERSION,
        "updated_at": timestamp,
        "lessons": [],
    }


def write_json(path: Path, payload: dict[str, Any]) -> None:
    """Write UTF-8 formatted JSON with trailing newline."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def load_template_text() -> str:
    """Load bundled persona-card-template.md from skill resources/ with clean fallback."""
    bundled = SCRIPTS_DIR.parent / "resources" / "persona-card-template.md"
    if bundled.exists():
        return bundled.read_text(encoding="utf-8")
    return FALLBACK_TEMPLATE_CARD


def init_workspace(
    repo_root: Path,
    card_path: str | Path | None = None,
    force: bool = False,
) -> dict[str, Any]:
    """Initialize directories, .gitkeep files, persona cards, and starter JSON ledgers."""
    repo_root = repo_root.resolve()
    timestamp = utc_now_iso()

    required_dirs = [
        repo_root / "profile",
        repo_root / "profile" / "cards",
        repo_root / "profile" / "guides",
        repo_root / "data",
        repo_root / "lessons",
        repo_root / "exports",
        repo_root / "assets" / "characters",
    ]
    gitkeep_dirs = [
        repo_root / "lessons",
        repo_root / "exports",
        repo_root / "assets" / "characters",
    ]

    created_dirs: list[str] = []
    for directory in required_dirs:
        if not directory.exists():
            directory.mkdir(parents=True, exist_ok=True)
            created_dirs.append(directory.relative_to(repo_root).as_posix())

    created_files: list[str] = []
    overwritten_files: list[str] = []
    skipped_files: list[str] = []

    for directory in gitkeep_dirs:
        gitkeep = directory / ".gitkeep"
        rel = gitkeep.relative_to(repo_root).as_posix()
        if not gitkeep.exists():
            gitkeep.write_text("", encoding="utf-8")
            created_files.append(rel)
        else:
            skipped_files.append(rel)

    # 1. Copy/seed profile/cards/_template.md
    template_dest = repo_root / "profile" / "cards" / "_template.md"
    template_rel = template_dest.relative_to(repo_root).as_posix()
    template_text = load_template_text()
    if not template_dest.exists():
        template_dest.write_text(template_text, encoding="utf-8")
        created_files.append(template_rel)
    elif force:
        template_dest.write_text(template_text, encoding="utf-8")
        overwritten_files.append(template_rel)
    else:
        skipped_files.append(template_rel)

    # 2. Seed profile/cards/default.md when no custom --card is passed
    default_card_path = repo_root / "profile" / "cards" / "default.md"
    default_card_rel = default_card_path.relative_to(repo_root).as_posix()
    if card_path is None:
        if not default_card_path.exists():
            default_card_path.write_text(DEFAULT_PERSONA_CARD, encoding="utf-8")
            created_files.append(default_card_rel)
        elif force:
            default_card_path.write_text(DEFAULT_PERSONA_CARD, encoding="utf-8")
            overwritten_files.append(default_card_rel)
        else:
            skipped_files.append(default_card_rel)

    # 3. Sync profile/user_profile.json from active card (custom --card or default.md)
    profile_path = repo_root / "profile" / "user_profile.json"
    profile_rel = profile_path.relative_to(repo_root).as_posix()
    card_sync_info: dict[str, Any] | None = None
    target_card: Path | str = card_path if card_path is not None else default_card_path

    if not profile_path.exists():
        card_sync_info = sync_persona_card.sync_card_to_profile(
            repo_root=repo_root,
            card_path=target_card,
            reset_learning_state=True,
        )
        created_files.append(profile_rel)
    elif force or card_path is not None:
        card_sync_info = sync_persona_card.sync_card_to_profile(
            repo_root=repo_root,
            card_path=target_card,
            reset_learning_state=force,
        )
        overwritten_files.append(profile_rel)
    else:
        skipped_files.append(profile_rel)

    # 4. Seed profile/pending_persona_updates.json and profile/persona_changelog.jsonl
    pending_path = repo_root / "profile" / "pending_persona_updates.json"
    pending_rel = pending_path.relative_to(repo_root).as_posix()
    pending_payload = {
        "schema_version": SCHEMA_VERSION,
        "updated_at": timestamp,
        "proposals": [],
    }
    if not pending_path.exists():
        write_json(pending_path, pending_payload)
        created_files.append(pending_rel)
    elif force:
        write_json(pending_path, pending_payload)
        overwritten_files.append(pending_rel)
    else:
        skipped_files.append(pending_rel)

    changelog_path = repo_root / "profile" / "persona_changelog.jsonl"
    changelog_rel = changelog_path.relative_to(repo_root).as_posix()
    if not changelog_path.exists():
        changelog_path.write_text("", encoding="utf-8")
        created_files.append(changelog_rel)
    elif force:
        changelog_path.write_text("", encoding="utf-8")
        overwritten_files.append(changelog_rel)
    else:
        skipped_files.append(changelog_rel)

    # 5. Seed data/vocab_bank.json and data/lessons_index.json
    seed_targets: list[tuple[Path, dict[str, Any]]] = [
        (repo_root / "data" / "vocab_bank.json", default_vocab_bank(timestamp)),
        (repo_root / "data" / "lessons_index.json", default_lessons_index(timestamp)),
    ]
    for file_path, payload in seed_targets:
        rel = file_path.relative_to(repo_root).as_posix()
        if file_path.exists():
            if force:
                write_json(file_path, payload)
                overwritten_files.append(rel)
            else:
                skipped_files.append(rel)
        else:
            write_json(file_path, payload)
            created_files.append(rel)

    return {
        "schema_version": SCHEMA_VERSION,
        "repo_root": str(repo_root),
        "timestamp": timestamp,
        "force": force,
        "created_dirs": created_dirs,
        "created_files": created_files,
        "overwritten_files": overwritten_files,
        "skipped_files": skipped_files,
        "card_sync": card_sync_info,
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Initialize the daily-english-comic workspace directories, persona cards, and starter ledgers."
    )
    parser.add_argument(
        "--repo-root",
        required=True,
        help="Path to the my_english_learning repository root.",
    )
    parser.add_argument(
        "--card",
        default=None,
        help="Optional path to a custom Persona Card (.md or .json) to seed profile/user_profile.json.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite existing starter cards and JSON ledgers (user_profile, vocab_bank, lessons_index).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        result = init_workspace(
            repo_root=Path(args.repo_root),
            card_path=args.card,
            force=args.force,
        )
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"Error initializing workspace: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
