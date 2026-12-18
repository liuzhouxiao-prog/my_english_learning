#!/usr/bin/env python3
"""User-sovereign Persona Card confirmation, compiled guide tracking, and 3-channel update engine.

Provides 6 deterministic CLI subcommands (Python 3.12 stdlib only):
  - check-guides : Audit profile/guides/<user_id>/{visual_guide,pedagogy_guide}.md
                   against user_profile.json card_sha256 and card_confirmed.
  - confirm      : Confirm initial/updated Persona Card & compiled guides, stamping
                   card_confirmed=true, confirmed_by_user=true, and changelog entry.
  - propose      : Enqueue a passive LLM-inferred persona update into
                   profile/pending_persona_updates.json (deduplicated; NEVER edits card).
  - list-pending : List pending (or --all) persona proposals for the active user.
  - review       : Approve (with optional --edited-value) or reject a pending proposal
                   idempotently, updating card + profile + changelog only on approval.
  - apply-direct : Apply an explicit user-requested update directly to the active
                   .md or .json Persona Card, re-sync profile preserving SRS/stats,
                   and append an audit line to profile/persona_changelog.jsonl.

Usage:
    python3 manage_persona_updates.py <subcommand> --repo-root <path> [options]
"""

from __future__ import annotations

import argparse
from datetime import date, datetime, timezone
import json
from pathlib import Path
import re
import sys
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import sync_persona_card  # noqa: E402

SCHEMA_VERSION = "1.0.0"

SCALAR_FIELDS = {
    "display_name",
    "native_language",
    "baseline_exam",
    "estimated_cefr",
    "target_cefr",
    "work_role",
    "art_style",
    "panel_count",
    "preferred_etymology_depth",
}
LIST_FIELDS = {
    "vocabulary_focus",
    "work_domains",
    "work_contexts",
    "life_members",
    "life_contexts",
    "tone",
    "favorite_themes",
    "avoid_themes",
}
NESTED_MAP_PARENTS = {
    "work_life_ratio": ("work", "life", "crossover"),
    "daily_quotas": ("words", "phrases", "patterns", "review_callbacks"),
}
SECTION_MAP_PREFIXES = ("cast_visual_anchors.", "comedic_metaphors.")
SECTION_LIST_FIELDS = {"scenario_hooks"}
SECTION_TEXT_FIELDS = {"extra_notes"}

VALID_OPERATIONS = ("set", "add", "remove")
VALID_SOURCES = ("daily_feedback", "user_sentence", "agent_memory")

TIER1_AUTO_FIELDS = {
    "favorite_themes",
    "avoid_themes",
    "tone",
    "work_life_ratio",
    "work_life_ratio.work",
    "work_life_ratio.life",
    "work_life_ratio.crossover",
    "daily_quotas",
    "daily_quotas.words",
    "daily_quotas.phrases",
    "daily_quotas.patterns",
    "daily_quotas.review_callbacks",
    "scenario_hooks",
    "extra_notes",
    "preferred_etymology_depth",
}
TIER2_APPROVAL_FIELDS = {
    "display_name",
    "native_language",
    "baseline_exam",
    "estimated_cefr",
    "target_cefr",
    "vocabulary_focus",
    "work_role",
    "work_domains",
    "work_contexts",
    "life_members",
    "life_contexts",
    "art_style",
    "panel_count",
}
TIER2_PREFIXES = ("cast_visual_anchors.", "comedic_metaphors.")

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
JPEG_MAGIC = b"\xff\xd8\xff"
MIN_IMAGE_BYTES = 101


def utc_now_iso() -> str:
    return (
        datetime.now(timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


def utc_today_iso() -> str:
    return datetime.now(timezone.utc).date().isoformat()


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def load_profile(repo_root: Path) -> dict[str, Any]:
    profile_path = repo_root / "profile" / "user_profile.json"
    if not profile_path.exists():
        raise FileNotFoundError(
            f"profile/user_profile.json not found under {repo_root}. Run init_workspace.py first."
        )
    return json.loads(profile_path.read_text(encoding="utf-8"))


def parse_cli_value(raw: Any) -> Any:
    """Parse CLI string values as JSON primitives/collections when appropriate, else string."""
    if not isinstance(raw, str):
        return raw
    stripped = raw.strip()
    if not stripped:
        return ""
    if (
        stripped[0] in '[{"'
        or stripped in ("true", "false", "null")
        or sync_persona_card.INT_RE.match(stripped)
        or sync_persona_card.FLOAT_RE.match(stripped)
    ):
        try:
            return json.loads(stripped)
        except json.JSONDecodeError:
            return raw
    return raw


def classify_field_tier(field_path: str) -> str:
    """Return 'tier1_soft' for auto-tunable soft preferences or 'tier2_core' for approval-required core facts."""
    if field_path in TIER1_AUTO_FIELDS:
        return "tier1_soft"
    if field_path in TIER2_APPROVAL_FIELDS or field_path.startswith(TIER2_PREFIXES):
        return "tier2_core"
    raise ValueError(f"Unsupported persona card field_path: {field_path!r}")


def _validate_cast_sheet_image(path: Path) -> tuple[bool, list[str]]:
    """Verify cast_sheet.png exists, is > 100 bytes, and has valid PNG or JPEG magic bytes."""
    if not path.exists():
        return False, [f"Missing cast reference sheet: {path.name}"]
    raw = path.read_bytes()
    if len(raw) < MIN_IMAGE_BYTES:
        return False, [
            f"Cast reference sheet too small ({len(raw)} bytes; must be > 100 bytes)"
        ]
    if not (raw.startswith(PNG_MAGIC) or raw.startswith(JPEG_MAGIC)):
        return False, [
            "Cast reference sheet has invalid magic bytes (expected PNG or JPEG)"
        ]
    return True, []


def is_structural_field(field_path: str) -> bool:
    """Return True if changing field_path invalidates compiled visual/pedagogy guides."""
    if field_path in (
        "work_role",
        "work_domains",
        "work_contexts",
        "life_members",
        "life_contexts",
        "estimated_cefr",
        "target_cefr",
        "art_style",
        "panel_count",
        "scenario_hooks",
    ):
        return True
    if field_path.startswith("cast_visual_anchors.") or field_path.startswith(
        "comedic_metaphors."
    ):
        return True
    return False


def validate_field_path_and_op(field_path: str, operation: str) -> str:
    """Validate field_path & operation against contract and return field kind."""
    if operation not in VALID_OPERATIONS:
        raise ValueError(
            f"Invalid operation {operation!r}; must be one of {VALID_OPERATIONS}"
        )

    if field_path in SCALAR_FIELDS:
        if operation != "set":
            raise ValueError(
                f"Scalar field {field_path!r} only supports operation 'set', got {operation!r}"
            )
        return "scalar"

    if field_path in LIST_FIELDS:
        return "list"

    if field_path in NESTED_MAP_PARENTS:
        if operation != "set":
            raise ValueError(
                f"Map field {field_path!r} only supports operation 'set', got {operation!r}"
            )
        return "map_whole"

    if "." in field_path:
        parent, child = field_path.split(".", 1)
        if parent in NESTED_MAP_PARENTS:
            if child not in NESTED_MAP_PARENTS[parent]:
                raise ValueError(
                    f"Unsupported subkey {child!r} for {parent!r}; "
                    f"allowed: {NESTED_MAP_PARENTS[parent]}"
                )
            if operation != "set":
                raise ValueError(
                    f"Nested map field {field_path!r} only supports operation 'set', got {operation!r}"
                )
            return "map_key"
        if parent in ("cast_visual_anchors", "comedic_metaphors"):
            if not child.strip() or not re.fullmatch(r"[A-Za-z0-9_-]+", child.strip()):
                raise ValueError(
                    f"Invalid anchor/spirit identifier in {field_path!r}; use alphanumeric/underscore/hyphen slug"
                )
            return "section_map"

    if field_path in SECTION_LIST_FIELDS:
        return "section_list"

    if field_path in SECTION_TEXT_FIELDS:
        return "section_text"

    raise ValueError(f"Unsupported persona card field_path: {field_path!r}")


def _extract_frontmatter_and_body(md_text: str) -> tuple[list[str], str, int, int]:
    """Split a Markdown file with YAML frontmatter into (lines, body_text, fm_start, fm_end)."""
    raw_lines = md_text.lstrip("\ufeff").splitlines()
    start_idx = 0
    while start_idx < len(raw_lines) and not raw_lines[start_idx].strip():
        start_idx += 1
    if start_idx >= len(raw_lines) or raw_lines[start_idx].strip() != "---":
        raise ValueError("Markdown file is missing opening '---' YAML frontmatter delimiter")
    end_idx = None
    for idx in range(start_idx + 1, len(raw_lines)):
        if raw_lines[idx].strip() in ("---", "..."):
            end_idx = idx
            break
    if end_idx is None:
        raise ValueError("Markdown file is missing closing '---' YAML frontmatter delimiter")
    body_text = "\n".join(raw_lines[end_idx + 1 :])
    return raw_lines, body_text, start_idx, end_idx


def _parse_guide_frontmatter(guide_path: Path) -> tuple[dict[str, Any] | None, list[str]]:
    """Parse YAML frontmatter from a compiled guide file."""
    if not guide_path.exists():
        return None, [f"Missing compiled guide: {guide_path.name}"]
    text = guide_path.read_text(encoding="utf-8")
    if not text.strip():
        return None, [f"Empty compiled guide: {guide_path.name}"]
    try:
        lines, _body, fm_start, fm_end = _extract_frontmatter_and_body(text)
        fm_text = "\n".join(lines[fm_start + 1 : fm_end])
        fm = sync_persona_card.parse_yaml_frontmatter(fm_text)
        return fm, []
    except ValueError as exc:
        return None, [f"Invalid YAML frontmatter in {guide_path.name}: {exc}"]


def _set_frontmatter_scalar_in_file(path: Path, key: str, value: Any) -> None:
    """Cleanly update (or insert) a top-level scalar key inside a Markdown file's YAML frontmatter."""
    text = path.read_text(encoding="utf-8")
    lines, _body, fm_start, fm_end = _extract_frontmatter_and_body(text)
    fm_lines = lines[fm_start + 1 : fm_end]
    formatted = _format_yaml_scalar(value)
    updated_fm = _replace_frontmatter_scalar(fm_lines, key, formatted)
    new_lines = lines[: fm_start + 1] + updated_fm + lines[fm_end:]
    path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")


def check_guides_status(repo_root: Path) -> dict[str, Any]:
    """Audit compiled per-user visual_guide.md & pedagogy_guide.md against active user_profile.json."""
    repo_root = repo_root.resolve()
    profile = load_profile(repo_root)
    user_id = str(profile.get("user_id", "default_user"))
    card_sha = str(profile.get("card_sha256", "") or "")
    card_confirmed = bool(profile.get("card_confirmed", False))
    confirmed_at = profile.get("confirmed_at", None)

    guides_cfg = profile.get("guides") if isinstance(profile.get("guides"), dict) else {}
    rel_paths = {
        "visual_guide": str(
            guides_cfg.get("visual_guide")
            or f"profile/guides/{user_id}/visual_guide.md"
        ),
        "pedagogy_guide": str(
            guides_cfg.get("pedagogy_guide")
            or f"profile/guides/{user_id}/pedagogy_guide.md"
        ),
    }
    cast_sheet_rel = str(
        guides_cfg.get("cast_sheet") or f"assets/characters/{user_id}/cast_sheet.png"
    )
    cast_sheet_valid, cast_sheet_issues = _validate_cast_sheet_image(
        (repo_root / cast_sheet_rel).resolve()
    )
    cast_sheet_locked = bool(profile.get("cast_sheet_locked", False))

    per_guide: dict[str, dict[str, Any]] = {}
    any_missing = False
    any_stale = False
    any_unconfirmed = False

    for gkey, rel in rel_paths.items():
        gpath = (repo_root / rel).resolve()
        exists = gpath.exists()
        fm, issues = _parse_guide_frontmatter(gpath) if exists else (None, [f"Missing file: {rel}"])

        g_sha: str | None = None
        g_confirmed = False
        g_compiled_at: str | None = None
        g_user_id: str | None = None

        if not exists:
            g_status = "missing"
            any_missing = True
        elif fm is None:
            g_status = "stale"
            any_stale = True
        else:
            g_sha = str(fm.get("source_card_sha256", "") or "") or None
            g_confirmed = fm.get("confirmed_by_user") is True
            g_compiled_at = str(fm.get("compiled_at", "") or "") or None
            g_user_id = str(fm.get("user_id", "") or "") or None

            if fm.get("guide_type") and fm.get("guide_type") != gkey:
                issues.append(
                    f"guide_type mismatch: expected {gkey!r}, got {fm.get('guide_type')!r}"
                )
            if g_user_id and g_user_id != user_id:
                issues.append(
                    f"user_id mismatch: expected {user_id!r}, got {g_user_id!r}"
                )
            if not card_sha or g_sha != card_sha:
                issues.append(
                    f"source_card_sha256 mismatch: guide={g_sha!r} vs active card={card_sha!r}"
                )
                g_status = "stale"
                any_stale = True
            elif not g_confirmed:
                issues.append("Guide frontmatter has confirmed_by_user != true")
                g_status = "unconfirmed"
                any_unconfirmed = True
            else:
                g_status = "ready"

        per_guide[gkey] = {
            "path": rel,
            "exists": exists,
            "status": g_status,
            "user_id": g_user_id,
            "source_card_sha256": g_sha,
            "confirmed_by_user": g_confirmed,
            "compiled_at": g_compiled_at,
            "issues": issues,
        }

    if any_missing:
        overall = "missing"
    elif any_stale:
        overall = "stale"
    elif not card_confirmed or any_unconfirmed:
        overall = "unconfirmed"
    else:
        overall = "ready"

    needs_compilation = overall in ("missing", "stale")
    needs_confirmation = overall != "ready"
    guide_paths_out = {
        **rel_paths,
        "cast_sheet": cast_sheet_rel,
    }

    return {
        "schema_version": SCHEMA_VERSION,
        "user_id": user_id,
        "active_card": profile.get("active_card"),
        "card_sha256": card_sha,
        "card_confirmed": card_confirmed,
        "confirmed_at": confirmed_at,
        "guides_status": overall,
        "needs_guide_compilation": needs_compilation,
        "needs_user_confirmation": needs_confirmation,
        "guide_paths": guide_paths_out,
        "cast_sheet_path": cast_sheet_rel,
        "cast_sheet_exists": cast_sheet_valid,
        "cast_sheet_locked": cast_sheet_locked,
        "needs_cast_sheet": not cast_sheet_valid,
        "cast_sheet_issues": cast_sheet_issues,
        "guides": per_guide,
    }


def append_changelog(repo_root: Path, entry: dict[str, Any]) -> None:
    """Append a single compact JSON line to profile/persona_changelog.jsonl."""
    changelog_path = repo_root / "profile" / "persona_changelog.jsonl"
    changelog_path.parent.mkdir(parents=True, exist_ok=True)
    with changelog_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


def confirm_persona_and_guides(
    repo_root: Path, allow_missing_cast_sheet: bool = False
) -> dict[str, Any]:
    """Confirm active Persona Card, compiled guides, and cast_sheet lock-in."""
    repo_root = repo_root.resolve()
    status = check_guides_status(repo_root)
    if status["guides_status"] in ("missing", "stale"):
        details = {
            k: v["issues"] for k, v in status["guides"].items() if v["issues"]
        }
        raise ValueError(
            f"Cannot confirm persona while guides_status is {status['guides_status']!r}. "
            f"Compile/refresh both guides first. Details: {json.dumps(details, ensure_ascii=False)}"
        )

    if not status["cast_sheet_exists"] and not allow_missing_cast_sheet:
        raise ValueError(
            f"Master Cast Reference Sheet missing or invalid at {status['cast_sheet_path']!r} "
            f"({'; '.join(status['cast_sheet_issues'])}). "
            "Generate the Studio Ghibli Master Cast Reference Sheet first or pass --allow-missing-cast-sheet."
        )

    timestamp = utc_now_iso()
    profile_path = repo_root / "profile" / "user_profile.json"
    profile = load_profile(repo_root)
    was_confirmed = bool(profile.get("card_confirmed", False))
    cast_sheet_locked = bool(status["cast_sheet_exists"])

    profile["card_confirmed"] = True
    profile["confirmed_at"] = timestamp
    profile["cast_sheet_locked"] = cast_sheet_locked
    profile["updated_at"] = timestamp
    write_json(profile_path, profile)

    for gkey in ("visual_guide", "pedagogy_guide"):
        gpath = (repo_root / status["guide_paths"][gkey]).resolve()
        _set_frontmatter_scalar_in_file(gpath, "confirmed_by_user", True)

    append_changelog(
        repo_root,
        {
            "timestamp": timestamp,
            "user_id": profile.get("user_id", "default_user"),
            "card_path": profile.get("active_card", ""),
            "action": "confirm",
            "tier": "tier2_core",
            "source": "user_confirmation",
            "proposal_id": None,
            "field_path": "card_confirmed",
            "operation": "set",
            "before": was_confirmed,
            "after": True,
            "cast_sheet_locked": cast_sheet_locked,
            "reason_zh": "用户确认人物信息卡片、专属 Visual/Pedagogy 指南与角色定妆表",
            "card_sha256_after": profile.get("card_sha256", ""),
        },
    )

    refreshed = check_guides_status(repo_root)
    return {
        "schema_version": SCHEMA_VERSION,
        "confirmed": True,
        "confirmed_at": timestamp,
        "user_id": profile.get("user_id"),
        "active_card": profile.get("active_card"),
        "card_sha256": profile.get("card_sha256"),
        "cast_sheet_path": refreshed["cast_sheet_path"],
        "cast_sheet_exists": refreshed["cast_sheet_exists"],
        "cast_sheet_locked": cast_sheet_locked,
        "guides_status": refreshed["guides_status"],
        "guide_paths": refreshed["guide_paths"],
    }


def _pending_file_path(repo_root: Path) -> Path:
    return repo_root / "profile" / "pending_persona_updates.json"


def _load_pending_store(repo_root: Path) -> dict[str, Any]:
    path = _pending_file_path(repo_root)
    if not path.exists():
        return {
            "schema_version": SCHEMA_VERSION,
            "updated_at": utc_now_iso(),
            "proposals": [],
        }
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        return {
            "schema_version": SCHEMA_VERSION,
            "updated_at": utc_now_iso(),
            "proposals": [],
        }
    data.setdefault("schema_version", SCHEMA_VERSION)
    data.setdefault("proposals", [])
    return data


def load_pending_proposals(
    repo_root: Path,
    user_id: str | None = None,
    include_all: bool = False,
) -> list[dict[str, Any]]:
    """Return pending (or all) proposals scoped to user_id."""
    store = _load_pending_store(repo_root)
    proposals = store.get("proposals", [])
    result: list[dict[str, Any]] = []
    for p in proposals:
        if user_id:
            p_uid = p.get("user_id")
            if p_uid and p_uid != user_id:
                continue
        if not include_all and p.get("status") != "pending":
            continue
        result.append(p)
    return result


def _normalize_for_dedup(value: Any) -> str:
    if isinstance(value, str):
        return re.sub(r"\s+", " ", value.strip().lower())
    if isinstance(value, list):
        return json.dumps(
            [re.sub(r"\s+", " ", str(x).strip().lower()) for x in value],
            ensure_ascii=False,
        )
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def _get_current_field_value(card: dict[str, Any], field_path: str) -> Any:
    if field_path in SCALAR_FIELDS or field_path in LIST_FIELDS or field_path in NESTED_MAP_PARENTS:
        return card.get(field_path)
    if field_path in SECTION_LIST_FIELDS or field_path in SECTION_TEXT_FIELDS:
        return card.get(field_path)
    if "." in field_path:
        parent, child = field_path.split(".", 1)
        container = card.get(parent)
        if isinstance(container, dict):
            return container.get(child)
    return None


def _next_proposal_id(proposals: list[dict[str, Any]]) -> str:
    max_num = 0
    for p in proposals:
        m = re.fullmatch(r"P-(\d+)", str(p.get("proposal_id", "")))
        if m:
            max_num = max(max_num, int(m.group(1)))
    return f"P-{max_num + 1:04d}"


def propose_persona_update(
    repo_root: Path,
    field_path: str,
    operation: str,
    value: Any,
    source: str,
    evidence_quote: str,
    reason_zh: str,
    detected_date: str | None = None,
) -> dict[str, Any]:
    """Enqueue a passive LLM-inferred persona update into pending_persona_updates.json."""
    repo_root = repo_root.resolve()
    validate_field_path_and_op(field_path, operation)
    if source not in VALID_SOURCES:
        raise ValueError(f"Invalid source {source!r}; must be one of {VALID_SOURCES}")
    if not str(evidence_quote).strip():
        raise ValueError("evidence_quote must be non-empty")
    if not str(reason_zh).strip():
        raise ValueError("reason_zh must be non-empty")

    date_str = detected_date or utc_today_iso()
    date.fromisoformat(date_str)  # validate YYYY-MM-DD

    profile = load_profile(repo_root)
    card_path = sync_persona_card.resolve_active_card_path(repo_root, profile=profile)
    if card_path is None or not card_path.exists():
        raise FileNotFoundError("Active persona card not found; run init_workspace.py first.")
    card = sync_persona_card.parse_persona_card(card_path)
    user_id = card["user_id"]

    parsed_val = parse_cli_value(value)
    norm_val = _normalize_for_dedup(parsed_val)

    store = _load_pending_store(repo_root)
    proposals: list[dict[str, Any]] = store["proposals"]

    for existing in proposals:
        if (
            existing.get("user_id", user_id) == user_id
            and existing.get("field_path") == field_path
            and existing.get("operation") == operation
            and _normalize_for_dedup(existing.get("proposed_value")) == norm_val
            and existing.get("status") in ("pending", "rejected")
        ):
            reason = (
                "already_pending"
                if existing.get("status") == "pending"
                else "previously_rejected"
            )
            return {
                "schema_version": SCHEMA_VERSION,
                "skipped": True,
                "reason": reason,
                "existing_proposal_id": existing["proposal_id"],
                "proposal": existing,
            }

    timestamp = utc_now_iso()
    tier = classify_field_tier(field_path)
    proposal = {
        "proposal_id": _next_proposal_id(proposals),
        "user_id": user_id,
        "tier": tier,
        "detected_date": date_str,
        "created_at": timestamp,
        "source": source,
        "evidence_quote": str(evidence_quote).strip(),
        "field_path": field_path,
        "operation": operation,
        "current_value": _get_current_field_value(card, field_path),
        "proposed_value": parsed_val,
        "reason_zh": str(reason_zh).strip(),
        "status": "pending",
        "reviewed_at": None,
        "review_note": "",
    }
    proposals.append(proposal)
    store["updated_at"] = timestamp
    write_json(_pending_file_path(repo_root), store)

    return {
        "schema_version": SCHEMA_VERSION,
        "skipped": False,
        "tier": tier,
        "proposal": proposal,
    }


def _format_yaml_scalar(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return str(round(value, 4)).rstrip("0").rstrip(".") if "." in f"{value:.4f}" else str(value)
    if value is None:
        return "null"
    return json.dumps(str(value), ensure_ascii=False)


def _find_frontmatter_key_span(fm_lines: list[str], key: str) -> tuple[int, int] | None:
    """Find [start, end) line span of a top-level YAML key (including its block list/map lines)."""
    prefix = f"{key}:"
    for idx, raw in enumerate(fm_lines):
        if raw.startswith(" ") or raw.startswith("\t"):
            continue
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped == prefix or stripped.startswith(prefix + " "):
            end = idx + 1
            # Consume indented lines or 0-indented '- ' list items belonging to this key
            while end < len(fm_lines):
                nxt = fm_lines[end]
                nxt_stripped = nxt.strip()
                if not nxt_stripped:
                    # Blank line ends the block cleanly
                    break
                if nxt_stripped.startswith("#"):
                    break
                indent = len(nxt) - len(nxt.lstrip(" "))
                if indent > 0 or nxt_stripped.startswith("- "):
                    end += 1
                    continue
                break
            return idx, end
    return None


def _replace_frontmatter_scalar(fm_lines: list[str], key: str, formatted_val: str) -> list[str]:
    span = _find_frontmatter_key_span(fm_lines, key)
    new_line = f"{key}: {formatted_val}"
    if span is None:
        return fm_lines + [new_line]
    start, end = span
    return fm_lines[:start] + [new_line] + fm_lines[end:]


def _replace_frontmatter_list(fm_lines: list[str], key: str, items: list[str]) -> list[str]:
    if not items:
        replacement = [f"{key}: []"]
    else:
        replacement = [f"{key}:"] + [
            f"  - {json.dumps(str(item), ensure_ascii=False)}" for item in items
        ]
    span = _find_frontmatter_key_span(fm_lines, key)
    if span is None:
        return fm_lines + replacement
    start, end = span
    return fm_lines[:start] + replacement + fm_lines[end:]


def _replace_frontmatter_map(
    fm_lines: list[str], key: str, mapping: dict[str, Any], ordered_keys: tuple[str, ...]
) -> list[str]:
    replacement = [f"{key}:"]
    for subk in ordered_keys:
        if subk in mapping:
            replacement.append(f"  {subk}: {_format_yaml_scalar(mapping[subk])}")
    span = _find_frontmatter_key_span(fm_lines, key)
    if span is None:
        return fm_lines + replacement
    start, end = span
    return fm_lines[:start] + replacement + fm_lines[end:]


def _compute_list_update(
    current: list[str], operation: str, value: Any
) -> list[str]:
    new_items = sync_persona_card._as_str_list(value)
    if operation == "set":
        return new_items
    if operation == "add":
        updated = list(current)
        existing_lower = {x.strip().lower() for x in updated}
        for item in new_items:
            if item.strip().lower() not in existing_lower:
                updated.append(item)
                existing_lower.add(item.strip().lower())
        return updated
    if operation == "remove":
        remove_lower = {x.strip().lower() for x in new_items}
        return [x for x in current if x.strip().lower() not in remove_lower]
    raise ValueError(f"Unsupported list operation: {operation!r}")


def _rebalance_work_life_ratio(
    current_ratio: dict[str, Any], target_key: str, new_val: float
) -> dict[str, float]:
    """Update one work_life_ratio component and rebalance siblings so sum stays 1.0."""
    if new_val < 0.0 or new_val > 1.0:
        raise ValueError(
            f"work_life_ratio.{target_key} must be between 0.0 and 1.0, got {new_val}"
        )
    ratio = {
        k: float(current_ratio.get(k, 0.0))
        for k in NESTED_MAP_PARENTS["work_life_ratio"]
    }
    ratio[target_key] = round(new_val, 4)
    total = sum(ratio.values())
    if abs(total - 1.0) <= 0.02:
        return ratio

    others = [k for k in NESTED_MAP_PARENTS["work_life_ratio"] if k != target_key]
    remainder = max(0.0, round(1.0 - ratio[target_key], 4))
    others_sum = sum(ratio[k] for k in others)
    if others_sum <= 0.0:
        half = round(remainder / len(others), 2)
        ratio[others[0]] = half
        ratio[others[1]] = round(remainder - half, 2)
    else:
        first_share = round(remainder * (ratio[others[0]] / others_sum), 2)
        ratio[others[0]] = first_share
        ratio[others[1]] = round(max(0.0, remainder - first_share), 2)
    return ratio


def _split_markdown_sections(body_text: str) -> tuple[list[str], list[tuple[str, list[str]]]]:
    """Split Markdown body into (preamble_lines, [(heading_line, content_lines), ...])."""
    preamble: list[str] = []
    sections: list[tuple[str, list[str]]] = []
    in_fence = False
    for line in body_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            if sections:
                sections[-1][1].append(line)
            else:
                preamble.append(line)
            continue
        if not in_fence and re.match(r"^##\s+", stripped):
            sections.append((line, []))
            continue
        if sections:
            sections[-1][1].append(line)
        else:
            preamble.append(line)
    return preamble, sections


def _rejoin_markdown_sections(
    preamble: list[str], sections: list[tuple[str, list[str]]]
) -> str:
    out: list[str] = list(preamble)
    for heading, content_lines in sections:
        if out and out[-1].strip() != "":
            out.append("")
        out.append(heading)
        out.extend(content_lines)
    return "\n".join(out)


def _match_section_index(
    sections: list[tuple[str, list[str]]], kind: str
) -> int | None:
    for idx, (heading, _lines) in enumerate(sections):
        h = re.sub(r"^##\s+", "", heading.strip()).lower()
        if kind == "cast_visual_anchors" and "cast" in h and "anchor" in h:
            return idx
        if kind == "comedic_metaphors" and (
            "comedic" in h or "metaphor" in h or "spirit" in h
        ):
            return idx
        if kind == "scenario_hooks" and ("scenario" in h or "hook" in h):
            return idx
        if kind == "extra_notes" and ("extra" in h or "note" in h):
            return idx
    return None


def _preserve_leading_html_comments(lines: list[str]) -> tuple[list[str], list[str]]:
    """Separate any leading HTML comment block(s) from section content lines."""
    comment_lines: list[str] = []
    rest_start = 0
    in_comment = False
    idx = 0
    while idx < len(lines):
        stripped = lines[idx].strip()
        if not in_comment:
            if not stripped:
                comment_lines.append(lines[idx])
                idx += 1
                rest_start = idx
                continue
            if stripped.startswith("<!--"):
                comment_lines.append(lines[idx])
                if "-->" not in stripped:
                    in_comment = True
                idx += 1
                rest_start = idx
                continue
            break
        else:
            comment_lines.append(lines[idx])
            if "-->" in stripped:
                in_comment = False
            idx += 1
            rest_start = idx
    return comment_lines, lines[rest_start:]


def _update_markdown_section_kv(
    body_text: str, section_kind: str, entry_key: str, operation: str, value: Any
) -> str:
    default_headings = {
        "cast_visual_anchors": "## Cast Visual Anchors",
        "comedic_metaphors": "## Comedic Metaphors & Spirits",
    }
    preamble, sections = _split_markdown_sections(body_text)
    sec_idx = _match_section_index(sections, section_kind)

    if sec_idx is None:
        if operation == "remove":
            return body_text
        val_str = str(value).strip()
        if not val_str:
            raise ValueError(f"Value for {section_kind}.{entry_key} must be non-empty")
        sections.append((default_headings[section_kind], [f"- {entry_key}: {val_str}"]))
        return _rejoin_markdown_sections(preamble, sections)

    heading, content_lines = sections[sec_idx]
    new_content: list[str] = []
    found = False
    in_comment = False

    for line in content_lines:
        stripped = line.strip()
        if stripped.startswith("<!--") and "-->" not in stripped:
            in_comment = True
            new_content.append(line)
            continue
        if in_comment:
            new_content.append(line)
            if "-->" in stripped:
                in_comment = False
            continue

        m = re.match(r"^(?:[-*+]|\d+\.)\s+(.*)$", stripped)
        if m:
            colon_m = re.search(r"[:：]", m.group(1))
            if colon_m:
                k = sync_persona_card._clean_anchor_key(m.group(1)[: colon_m.start()])
                if k == entry_key:
                    found = True
                    if operation == "remove":
                        continue
                    val_str = str(value).strip()
                    if not val_str:
                        raise ValueError(
                            f"Value for {section_kind}.{entry_key} must be non-empty"
                        )
                    new_content.append(f"- {entry_key}: {val_str}")
                    continue
        new_content.append(line)

    if not found and operation in ("set", "add"):
        val_str = str(value).strip()
        if not val_str:
            raise ValueError(f"Value for {section_kind}.{entry_key} must be non-empty")
        while new_content and new_content[-1].strip() == "":
            new_content.pop()
        new_content.append(f"- {entry_key}: {val_str}")

    sections[sec_idx] = (heading, new_content)
    return _rejoin_markdown_sections(preamble, sections)


def _update_markdown_section_list(
    body_text: str, current_items: list[str], operation: str, value: Any
) -> tuple[str, list[str]]:
    updated = _compute_list_update(current_items, operation, value)
    preamble, sections = _split_markdown_sections(body_text)
    sec_idx = _match_section_index(sections, "scenario_hooks")
    bullet_lines = [f"- {item}" for item in updated]

    if sec_idx is None:
        if bullet_lines:
            sections.append(("## Scenario Ideas & Personal Hooks", bullet_lines))
        return _rejoin_markdown_sections(preamble, sections), updated

    heading, content_lines = sections[sec_idx]
    leading_comments, _rest = _preserve_leading_html_comments(content_lines)
    sections[sec_idx] = (heading, leading_comments + bullet_lines)
    return _rejoin_markdown_sections(preamble, sections), updated


def _update_markdown_section_text(
    body_text: str, current_text: str, operation: str, value: Any
) -> tuple[str, str]:
    val_str = str(value).strip()
    if operation == "set":
        updated_text = val_str
    elif operation == "add":
        if not val_str:
            updated_text = current_text
        elif not current_text:
            updated_text = val_str
        elif val_str in current_text:
            updated_text = current_text
        else:
            updated_text = f"{current_text}\n{val_str}"
    elif operation == "remove":
        if not val_str or not current_text:
            updated_text = current_text
        else:
            kept = [
                ln for ln in current_text.splitlines() if ln.strip() != val_str
            ]
            updated_text = "\n".join(kept).replace(val_str, "").strip()
    else:
        raise ValueError(f"Unsupported operation for extra_notes: {operation!r}")

    preamble, sections = _split_markdown_sections(body_text)
    sec_idx = _match_section_index(sections, "extra_notes")
    text_lines = updated_text.splitlines() if updated_text else []

    if sec_idx is None:
        if text_lines:
            sections.append(("## Extra Notes", text_lines))
        return _rejoin_markdown_sections(preamble, sections), updated_text

    heading, content_lines = sections[sec_idx]
    leading_comments, _rest = _preserve_leading_html_comments(content_lines)
    sections[sec_idx] = (heading, leading_comments + text_lines)
    return _rejoin_markdown_sections(preamble, sections), updated_text


def _apply_update_to_markdown_card(
    card_path: Path,
    card: dict[str, Any],
    field_path: str,
    kind: str,
    operation: str,
    value: Any,
) -> tuple[Any, Any, str]:
    """Compute updated Markdown card text and validate in-memory before writing."""
    raw_text = card_path.read_text(encoding="utf-8")
    lines, body_text, fm_start, fm_end = _extract_frontmatter_and_body(raw_text)
    fm_lines = lines[fm_start + 1 : fm_end]
    before = _get_current_field_value(card, field_path)
    after: Any = None

    if kind == "scalar":
        if field_path == "panel_count":
            if not isinstance(value, int) or isinstance(value, bool) or value < 1:
                raise ValueError(f"panel_count must be a positive int, got {value!r}")
            after = value
        else:
            after = str(value).strip()
            if not after and field_path in ("estimated_cefr", "target_cefr", "art_style"):
                raise ValueError(f"{field_path} cannot be empty")
        fm_lines = _replace_frontmatter_scalar(
            fm_lines, field_path, _format_yaml_scalar(after)
        )
    elif kind == "list":
        current_list = list(card.get(field_path, []))
        after = _compute_list_update(current_list, operation, value)
        fm_lines = _replace_frontmatter_list(fm_lines, field_path, after)
    elif kind == "map_whole":
        if not isinstance(value, dict):
            raise ValueError(f"{field_path} requires a JSON object mapping, got {value!r}")
        after = dict(value)
        fm_lines = _replace_frontmatter_map(
            fm_lines, field_path, after, NESTED_MAP_PARENTS[field_path]
        )
    elif kind == "map_key":
        parent, child = field_path.split(".", 1)
        current_map = dict(card.get(parent) or {})
        if parent == "work_life_ratio":
            if not isinstance(value, (int, float)) or isinstance(value, bool):
                raise ValueError(f"{field_path} requires a number, got {value!r}")
            updated_map = _rebalance_work_life_ratio(current_map, child, float(value))
            after = updated_map[child]
        else:  # daily_quotas
            if not isinstance(value, int) or isinstance(value, bool):
                raise ValueError(f"{field_path} requires an integer, got {value!r}")
            updated_map = dict(current_map)
            updated_map[child] = value
            after = value
        fm_lines = _replace_frontmatter_map(
            fm_lines, parent, updated_map, NESTED_MAP_PARENTS[parent]
        )
    elif kind == "section_map":
        parent, child = field_path.split(".", 1)
        body_text = _update_markdown_section_kv(
            body_text, parent, child, operation, value
        )
        after = None if operation == "remove" else str(value).strip()
    elif kind == "section_list":
        body_text, after = _update_markdown_section_list(
            body_text, list(card.get("scenario_hooks", [])), operation, value
        )
    elif kind == "section_text":
        body_text, after = _update_markdown_section_text(
            body_text, str(card.get("extra_notes", "")), operation, value
        )
    else:
        raise ValueError(f"Unhandled field kind: {kind!r}")

    new_fm_text = "\n".join(fm_lines)
    new_text = "---\n" + new_fm_text + "\n---\n" + body_text.lstrip("\n")
    if not new_text.endswith("\n"):
        new_text += "\n"

    # Transactional validation before touching disk
    parsed_fm = sync_persona_card.parse_yaml_frontmatter(new_fm_text)
    parsed_body = sync_persona_card.parse_markdown_body(body_text)
    normalized = sync_persona_card._normalize_card_dict(parsed_fm, body_ext=parsed_body)
    validation_errors = sync_persona_card.validate_persona_card(normalized)
    if validation_errors:
        raise ValueError(
            "Updated persona card failed validation:\n- " + "\n- ".join(validation_errors)
        )

    return before, after, new_text


def _apply_update_to_json_card(
    card_path: Path,
    card: dict[str, Any],
    field_path: str,
    kind: str,
    operation: str,
    value: Any,
) -> tuple[Any, Any, str]:
    """Compute updated JSON card text and validate in-memory before writing."""
    raw_data = json.loads(card_path.read_text(encoding="utf-8"))
    if not isinstance(raw_data, dict):
        raise ValueError("JSON persona card root must be an object")

    before = _get_current_field_value(card, field_path)
    after: Any = None

    if kind == "scalar":
        if field_path == "panel_count":
            if not isinstance(value, int) or isinstance(value, bool) or value < 1:
                raise ValueError(f"panel_count must be a positive int, got {value!r}")
            after = value
        else:
            after = str(value).strip()
        raw_data[field_path] = after
    elif kind == "list":
        after = _compute_list_update(list(card.get(field_path, [])), operation, value)
        raw_data[field_path] = after
    elif kind == "map_whole":
        if not isinstance(value, dict):
            raise ValueError(f"{field_path} requires a JSON object mapping, got {value!r}")
        after = dict(value)
        raw_data[field_path] = after
    elif kind == "map_key":
        parent, child = field_path.split(".", 1)
        current_map = dict(card.get(parent) or {})
        if parent == "work_life_ratio":
            if not isinstance(value, (int, float)) or isinstance(value, bool):
                raise ValueError(f"{field_path} requires a number, got {value!r}")
            updated_map = _rebalance_work_life_ratio(current_map, child, float(value))
            raw_data[parent] = updated_map
            after = updated_map[child]
        else:
            if not isinstance(value, int) or isinstance(value, bool):
                raise ValueError(f"{field_path} requires an integer, got {value!r}")
            current_map[child] = value
            raw_data[parent] = current_map
            after = value
    elif kind == "section_map":
        parent, child = field_path.split(".", 1)
        container = (
            raw_data["persona_extensions"].setdefault(parent, {})
            if isinstance(raw_data.get("persona_extensions"), dict)
            else raw_data.setdefault(parent, {})
        )
        if operation == "remove":
            container.pop(child, None)
            after = None
        else:
            val_str = str(value).strip()
            if not val_str:
                raise ValueError(f"Value for {field_path} must be non-empty")
            container[child] = val_str
            after = val_str
    elif kind == "section_list":
        after = _compute_list_update(list(card.get("scenario_hooks", [])), operation, value)
        if isinstance(raw_data.get("persona_extensions"), dict):
            raw_data["persona_extensions"]["scenario_hooks"] = after
        else:
            raw_data["scenario_hooks"] = after
    elif kind == "section_text":
        current_text = str(card.get("extra_notes", ""))
        val_str = str(value).strip()
        if operation == "set":
            after = val_str
        elif operation == "add":
            after = f"{current_text}\n{val_str}".strip() if current_text else val_str
        else:
            after = current_text.replace(val_str, "").strip()
        if isinstance(raw_data.get("persona_extensions"), dict):
            raw_data["persona_extensions"]["extra_notes"] = after
        else:
            raw_data["extra_notes"] = after

    normalized = sync_persona_card._normalize_card_dict(raw_data)
    validation_errors = sync_persona_card.validate_persona_card(normalized)
    if validation_errors:
        raise ValueError(
            "Updated JSON persona card failed validation:\n- "
            + "\n- ".join(validation_errors)
        )

    return before, after, json.dumps(raw_data, ensure_ascii=False, indent=2) + "\n"


def apply_field_update(
    repo_root: Path,
    field_path: str,
    operation: str,
    value: Any,
    reason_zh: str,
    action: str = "apply_direct",
    source: str = "user_direct",
    proposal_id: str | None = None,
    date_str: str | None = None,
    evidence_quote: str = "",
    non_blocking_guides: bool = False,
) -> dict[str, Any]:
    """Apply an explicit, approved, or Tier-1 auto-tuned update to the active Persona Card."""
    repo_root = repo_root.resolve()
    kind = validate_field_path_and_op(field_path, operation)
    tier = classify_field_tier(field_path)
    if date_str:
        date.fromisoformat(date_str)

    profile = load_profile(repo_root)
    old_card_sha = str(profile.get("card_sha256", "") or "")
    pre_guides = check_guides_status(repo_root)

    card_path = sync_persona_card.resolve_active_card_path(repo_root, profile=profile)
    if card_path is None or not card_path.exists():
        raise FileNotFoundError("Active persona card not found; run init_workspace.py first.")

    card = sync_persona_card.parse_persona_card(card_path)
    parsed_val = parse_cli_value(value)

    if card_path.suffix.lower() == ".json":
        before, after, new_text = _apply_update_to_json_card(
            card_path, card, field_path, kind, operation, parsed_val
        )
    else:
        before, after, new_text = _apply_update_to_markdown_card(
            card_path, card, field_path, kind, operation, parsed_val
        )

    card_path.write_text(new_text, encoding="utf-8")

    # Re-sync profile preserving SRS/stats/difficulty_offset/weak_patterns/card_confirmed
    sync_res = sync_persona_card.sync_card_to_profile(
        repo_root=repo_root,
        card_path=card_path,
        reset_learning_state=False,
    )
    new_sha = sync_res["card_sha256"]
    guides_need_refresh = False if non_blocking_guides else is_structural_field(field_path)

    # For non-structural preference tweaks (and Tier-1 soft auto-tuning), keep
    # already-up-to-date guides stamped to the new SHA so daily runs aren't blocked needlessly.
    if (
        not guides_need_refresh
        and pre_guides["guides_status"] in ("ready", "unconfirmed")
        and old_card_sha
    ):
        for ginfo in pre_guides["guides"].values():
            if ginfo["exists"] and ginfo["source_card_sha256"] == old_card_sha:
                gpath = (repo_root / ginfo["path"]).resolve()
                _set_frontmatter_scalar_in_file(gpath, "source_card_sha256", new_sha)

    timestamp = utc_now_iso()
    changelog_entry: dict[str, Any] = {
        "timestamp": timestamp,
        "user_id": sync_res["user_id"],
        "card_path": sync_res["active_card"],
        "action": action,
        "tier": tier,
        "source": source,
        "proposal_id": proposal_id,
        "field_path": field_path,
        "operation": operation,
        "before": before,
        "after": after,
        "reason_zh": str(reason_zh).strip(),
        "card_sha256_after": new_sha,
    }
    if evidence_quote:
        changelog_entry["evidence_quote"] = str(evidence_quote).strip()
    append_changelog(repo_root, changelog_entry)

    post_guides = check_guides_status(repo_root)
    return {
        "schema_version": SCHEMA_VERSION,
        "applied": True,
        "action": action,
        "tier": tier,
        "source": source,
        "proposal_id": proposal_id,
        "user_id": sync_res["user_id"],
        "card_path": sync_res["active_card"],
        "field_path": field_path,
        "operation": operation,
        "before": before,
        "after": after,
        "card_sha256": new_sha,
        "guides_need_refresh": guides_need_refresh,
        "guides_status": post_guides["guides_status"],
    }


def apply_auto_update(
    repo_root: Path,
    field_path: str,
    operation: str,
    value: Any,
    source: str,
    evidence_quote: str,
    reason_zh: str,
    date_str: str | None = None,
) -> dict[str, Any]:
    """Tiered Governance Hard Gate: auto-tune Tier 1 soft preferences ONLY; hard-block Tier 2 core facts."""
    validate_field_path_and_op(field_path, operation)
    tier = classify_field_tier(field_path)
    if tier != "tier1_soft":
        raise ValueError(
            f"Tier 2 core fact '{field_path}' requires user approval via 'propose'; "
            "'apply-auto' is restricted to Tier 1 soft preferences"
        )
    if source not in VALID_SOURCES:
        raise ValueError(f"Invalid source {source!r}; must be one of {VALID_SOURCES}")
    if not str(evidence_quote).strip():
        raise ValueError("evidence_quote must be non-empty for apply-auto")
    if not str(reason_zh).strip():
        raise ValueError("reason_zh must be non-empty for apply-auto")

    res = apply_field_update(
        repo_root=repo_root,
        field_path=field_path,
        operation=operation,
        value=value,
        reason_zh=reason_zh,
        action="auto_tune",
        source=source,
        proposal_id=None,
        date_str=date_str,
        evidence_quote=evidence_quote,
        non_blocking_guides=True,
    )
    res["auto_applied"] = True
    res["evidence_quote"] = str(evidence_quote).strip()
    return res


def review_proposal(
    repo_root: Path,
    proposal_id: str,
    decision: str,
    edited_value: Any = None,
    note: str = "",
) -> dict[str, Any]:
    """Approve or reject a pending proposal idempotently."""
    repo_root = repo_root.resolve()
    if decision not in ("approve", "reject"):
        raise ValueError(f"Invalid decision {decision!r}; must be 'approve' or 'reject'")

    store = _load_pending_store(repo_root)
    proposals: list[dict[str, Any]] = store["proposals"]
    target = next((p for p in proposals if p.get("proposal_id") == proposal_id), None)
    if target is None:
        raise ValueError(f"Proposal not found: {proposal_id!r}")

    tier = target.get("tier") or classify_field_tier(str(target["field_path"]))

    if target.get("status") != "pending":
        return {
            "schema_version": SCHEMA_VERSION,
            "already_reviewed": True,
            "proposal_id": proposal_id,
            "tier": tier,
            "decision": target.get("status"),
            "card_updated": False,
            "guides_need_refresh": False,
            "proposal": target,
        }

    timestamp = utc_now_iso()
    if decision == "reject":
        target["status"] = "rejected"
        target["reviewed_at"] = timestamp
        target["review_note"] = str(note or "").strip()
        store["updated_at"] = timestamp
        write_json(_pending_file_path(repo_root), store)
        return {
            "schema_version": SCHEMA_VERSION,
            "already_reviewed": False,
            "proposal_id": proposal_id,
            "tier": tier,
            "decision": "reject",
            "card_updated": False,
            "guides_need_refresh": False,
            "proposal": target,
        }

    # Approve: apply change to active persona card
    final_value = (
        parse_cli_value(edited_value)
        if edited_value is not None
        else target["proposed_value"]
    )
    apply_res = apply_field_update(
        repo_root=repo_root,
        field_path=str(target["field_path"]),
        operation=str(target["operation"]),
        value=final_value,
        reason_zh=str(target.get("reason_zh", "Approved pending persona proposal")),
        action="approve_proposal",
        source=str(target.get("source", "daily_feedback")),
        proposal_id=proposal_id,
        evidence_quote=str(target.get("evidence_quote", "")),
    )

    target["status"] = "approved"
    target["reviewed_at"] = timestamp
    target["review_note"] = str(note or "").strip()
    if edited_value is not None:
        target["proposed_value"] = final_value
    store["updated_at"] = timestamp
    write_json(_pending_file_path(repo_root), store)

    return {
        "schema_version": SCHEMA_VERSION,
        "already_reviewed": False,
        "proposal_id": proposal_id,
        "tier": apply_res["tier"],
        "decision": "approve",
        "card_updated": True,
        "field_path": apply_res["field_path"],
        "operation": apply_res["operation"],
        "before": apply_res["before"],
        "after": apply_res["after"],
        "card_sha256": apply_res["card_sha256"],
        "guides_need_refresh": apply_res["guides_need_refresh"],
        "guides_status": apply_res["guides_status"],
        "proposal": target,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Manage per-user compiled guides, cast sheet lock-in, and Tiered Governance Persona Card updates."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # 1. check-guides
    p_check = sub.add_parser(
        "check-guides",
        help="Check status of compiled visual_guide.md, pedagogy_guide.md, and cast_sheet.png against active card SHA-256.",
    )
    p_check.add_argument("--repo-root", required=True)
    p_check.add_argument("--json", dest="as_json", action="store_true")

    # 2. confirm
    p_confirm = sub.add_parser(
        "confirm",
        help="Stamp user confirmation on user_profile.json, both compiled guides, and cast_sheet.png lock-in.",
    )
    p_confirm.add_argument("--repo-root", required=True)
    p_confirm.add_argument(
        "--allow-missing-cast-sheet",
        action="store_true",
        help="Allow confirming persona before cast_sheet.png is generated (leaves cast_sheet_locked=false).",
    )
    p_confirm.add_argument("--json", dest="as_json", action="store_true")

    # 3. propose
    p_propose = sub.add_parser(
        "propose",
        help="Enqueue a passive LLM-inferred persona update (especially Tier 2 core facts) into pending_persona_updates.json.",
    )
    p_propose.add_argument("--repo-root", required=True)
    p_propose.add_argument("--field", required=True, dest="field_path")
    p_propose.add_argument("--op", required=True, choices=VALID_OPERATIONS)
    p_propose.add_argument("--value", required=True)
    p_propose.add_argument("--source", required=True, choices=VALID_SOURCES)
    p_propose.add_argument("--evidence", required=True)
    p_propose.add_argument("--reason", required=True)
    p_propose.add_argument("--date", default=None)
    p_propose.add_argument("--json", dest="as_json", action="store_true")

    # 4. list-pending
    p_list = sub.add_parser(
        "list-pending",
        help="List pending (or all) persona update proposals for the active user.",
    )
    p_list.add_argument("--repo-root", required=True)
    p_list.add_argument("--all", dest="show_all", action="store_true")
    p_list.add_argument("--json", dest="as_json", action="store_true")

    # 5. review
    p_review = sub.add_parser(
        "review",
        help="Approve or reject a pending persona update proposal.",
    )
    p_review.add_argument("--repo-root", required=True)
    grp = p_review.add_mutually_exclusive_group(required=True)
    grp.add_argument("--approve", dest="approve_id", default=None)
    grp.add_argument("--reject", dest="reject_id", default=None)
    p_review.add_argument("--edited-value", default=None)
    p_review.add_argument("--note", default="")
    p_review.add_argument("--json", dest="as_json", action="store_true")

    # 6. apply-direct
    p_direct = sub.add_parser(
        "apply-direct",
        help="Apply an explicit user-requested persona change directly to the active card.",
    )
    p_direct.add_argument("--repo-root", required=True)
    p_direct.add_argument("--field", required=True, dest="field_path")
    p_direct.add_argument("--op", required=True, choices=VALID_OPERATIONS)
    p_direct.add_argument("--value", required=True)
    p_direct.add_argument("--reason", required=True)
    p_direct.add_argument("--date", default=None)
    p_direct.add_argument("--json", dest="as_json", action="store_true")

    # 7. apply-auto (Tier 1 Hard Gate)
    p_auto = sub.add_parser(
        "apply-auto",
        help="Auto-tune a Tier 1 soft preference from LLM-detected feedback/memory (hard-blocks Tier 2 core facts).",
    )
    p_auto.add_argument("--repo-root", required=True)
    p_auto.add_argument("--field", required=True, dest="field_path")
    p_auto.add_argument("--op", required=True, choices=VALID_OPERATIONS)
    p_auto.add_argument("--value", required=True)
    p_auto.add_argument("--source", required=True, choices=VALID_SOURCES)
    p_auto.add_argument("--evidence", required=True)
    p_auto.add_argument("--reason", required=True)
    p_auto.add_argument("--date", default=None)
    p_auto.add_argument("--json", dest="as_json", action="store_true")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    repo_root = Path(args.repo_root)

    try:
        if args.command == "check-guides":
            result = check_guides_status(repo_root)
        elif args.command == "confirm":
            result = confirm_persona_and_guides(
                repo_root,
                allow_missing_cast_sheet=bool(args.allow_missing_cast_sheet),
            )
        elif args.command == "propose":
            result = propose_persona_update(
                repo_root=repo_root,
                field_path=args.field_path,
                operation=args.op,
                value=args.value,
                source=args.source,
                evidence_quote=args.evidence,
                reason_zh=args.reason,
                detected_date=args.date,
            )
        elif args.command == "list-pending":
            profile = load_profile(repo_root)
            user_id = str(profile.get("user_id", "default_user"))
            proposals = load_pending_proposals(
                repo_root=repo_root, user_id=user_id, include_all=args.show_all
            )
            result = {
                "schema_version": SCHEMA_VERSION,
                "user_id": user_id,
                "include_all": bool(args.show_all),
                "count": len(proposals),
                "pending_count": sum(1 for p in proposals if p.get("status") == "pending"),
                "proposals": proposals,
            }
        elif args.command == "review":
            decision = "approve" if args.approve_id else "reject"
            pid = args.approve_id or args.reject_id
            result = review_proposal(
                repo_root=repo_root,
                proposal_id=pid,
                decision=decision,
                edited_value=args.edited_value,
                note=args.note,
            )
        elif args.command == "apply-direct":
            result = apply_field_update(
                repo_root=repo_root,
                field_path=args.field_path,
                operation=args.op,
                value=args.value,
                reason_zh=args.reason,
                action="apply_direct",
                source="user_direct",
                proposal_id=None,
                date_str=args.date,
            )
        elif args.command == "apply-auto":
            result = apply_auto_update(
                repo_root=repo_root,
                field_path=args.field_path,
                operation=args.op,
                value=args.value,
                source=args.source,
                evidence_quote=args.evidence,
                reason_zh=args.reason,
                date_str=args.date,
            )
        else:
            raise ValueError(f"Unknown subcommand: {args.command}")
    except (FileNotFoundError, ValueError, json.JSONDecodeError, OSError) as exc:
        if getattr(args, "as_json", False):
            print(
                json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2)
            )
        else:
            print(f"Error ({args.command}): {exc}", file=sys.stderr)
        return 1

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
