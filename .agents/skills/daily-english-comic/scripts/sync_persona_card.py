#!/usr/bin/env python3
"""Parse, validate, and sync a Pluggable Persona Card (.md or .json) into user_profile.json.

Supports Markdown Persona Cards with YAML frontmatter (stdlib-only parser: scalars,
quoted/unquoted strings, ints/floats, inline [...] lists, block - lists, 1-level
nested maps, inline {...} maps, comments, UTF-8 Chinese/English) plus structured
Markdown body sections:
  - ## Cast Visual Anchors
  - ## Comedic Metaphors & Spirits
  - ## Scenario Ideas & Personal Hooks
  - ## Extra Notes

Also supports .json Persona Cards. Preserves dynamic learning state (difficulty_offset,
weak_patterns, frequent_mistakes, stats) when user_id is unchanged; resets dynamic
learning state cleanly when switching user_id or passing --reset-learning-state.

Uses Python 3.12 stdlib only.

Usage:
    python3 sync_persona_card.py --repo-root <path> [--card <path>] \
        [--reset-learning-state] [--json]
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys
from typing import Any

SCHEMA_VERSION = "1.0.0"
RATIO_CATEGORIES = ("work", "life", "crossover")
QUOTA_KEYS = ("words", "phrases", "patterns", "review_callbacks")

INT_RE = re.compile(r"^[+-]?\d+$")
FLOAT_RE = re.compile(r"^[+-]?(?:\d+\.\d*|\.\d+)(?:[eE][+-]?\d+)?$")
HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)


def utc_now_iso() -> str:
    return (
        datetime.now(timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


def compute_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def _strip_inline_comment(text: str) -> str:
    """Remove trailing # comments outside single/double-quoted strings."""
    in_single = False
    in_double = False
    escaped = False
    for idx, ch in enumerate(text):
        if escaped:
            escaped = False
            continue
        if in_double and ch == "\\":
            escaped = True
            continue
        if ch == '"' and not in_single:
            in_double = not in_double
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
            continue
        if ch == "#" and not in_single and not in_double:
            if idx == 0 or text[idx - 1].isspace():
                return text[:idx].rstrip()
    return text.rstrip()


def _split_top_level(text: str, sep: str = ",") -> list[str]:
    """Split a comma-separated inline YAML collection respecting quotes and nesting."""
    items: list[str] = []
    buf: list[str] = []
    in_single = False
    in_double = False
    escaped = False
    depth = 0
    for ch in text:
        if escaped:
            buf.append(ch)
            escaped = False
            continue
        if in_double and ch == "\\":
            buf.append(ch)
            escaped = True
            continue
        if ch == '"' and not in_single:
            in_double = not in_double
            buf.append(ch)
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
            buf.append(ch)
            continue
        if not in_single and not in_double:
            if ch in "[{":
                depth += 1
            elif ch in "]}":
                depth = max(0, depth - 1)
            elif ch == sep and depth == 0:
                items.append("".join(buf).strip())
                buf = []
                continue
        buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        items.append(tail)
    return items


def _parse_yaml_scalar(raw: str) -> Any:
    """Parse a YAML scalar, inline list [...], or inline map {...}."""
    cleaned = _strip_inline_comment(raw).strip()
    if not cleaned:
        return ""

    if cleaned.startswith("[") and cleaned.endswith("]"):
        inner = cleaned[1:-1].strip()
        if not inner:
            return []
        return [_parse_yaml_scalar(part) for part in _split_top_level(inner, ",")]

    if cleaned.startswith("{") and cleaned.endswith("}"):
        inner = cleaned[1:-1].strip()
        if not inner:
            return {}
        result: dict[str, Any] = {}
        for entry in _split_top_level(inner, ","):
            if ":" not in entry:
                raise ValueError(f"Invalid inline map entry in frontmatter: {entry!r}")
            k_raw, v_raw = entry.split(":", 1)
            k = str(_parse_yaml_scalar(k_raw.strip()))
            result[k] = _parse_yaml_scalar(v_raw.strip())
        return result

    if cleaned.startswith('"') and cleaned.endswith('"') and len(cleaned) >= 2:
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            return cleaned[1:-1]

    if cleaned.startswith("'") and cleaned.endswith("'") and len(cleaned) >= 2:
        return cleaned[1:-1].replace("''", "'")

    lower = cleaned.lower()
    if lower in ("null", "~"):
        return None
    if lower == "true":
        return True
    if lower == "false":
        return False
    if INT_RE.match(cleaned):
        return int(cleaned)
    if FLOAT_RE.match(cleaned):
        return float(cleaned)
    return cleaned


def _split_key_value(line: str) -> tuple[str, str]:
    """Split a YAML key: value line on the first unquoted colon."""
    in_single = False
    in_double = False
    escaped = False
    for idx, ch in enumerate(line):
        if escaped:
            escaped = False
            continue
        if in_double and ch == "\\":
            escaped = True
            continue
        if ch == '"' and not in_single:
            in_double = not in_double
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
            continue
        if ch == ":" and not in_single and not in_double:
            if idx + 1 == len(line) or line[idx + 1].isspace():
                key = line[:idx].strip().strip('"').strip("'")
                val = line[idx + 1 :].strip()
                return key, val
    raise ValueError(f"Invalid YAML frontmatter line (missing ':'): {line!r}")


def parse_yaml_frontmatter(yaml_text: str) -> dict[str, Any]:
    """Parse a clean subset of YAML frontmatter using Python stdlib only."""
    lines = yaml_text.splitlines()
    data: dict[str, Any] = {}
    i = 0
    n = len(lines)

    while i < n:
        raw_line = lines[i]
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            i += 1
            continue

        indent = len(raw_line) - len(raw_line.lstrip(" "))
        if indent != 0:
            raise ValueError(
                f"Unexpected indentation at frontmatter line {i + 1}: {raw_line!r}"
            )

        key, val_part = _split_key_value(stripped)
        if not key:
            raise ValueError(f"Empty key at frontmatter line {i + 1}: {raw_line!r}")

        val_clean = _strip_inline_comment(val_part).strip()
        if val_clean in ("|", ">", "|-", ">-"):
            # Multiline block scalar
            i += 1
            block_lines: list[str] = []
            block_indent: int | None = None
            while i < n:
                sub = lines[i]
                if not sub.strip():
                    block_lines.append("")
                    i += 1
                    continue
                sub_indent = len(sub) - len(sub.lstrip(" "))
                if sub_indent == 0:
                    break
                if block_indent is None:
                    block_indent = sub_indent
                block_lines.append(sub[min(block_indent, sub_indent) :])
                i += 1
            joiner = "\n" if val_clean.startswith("|") else " "
            data[key] = joiner.join(block_lines).strip()
            continue

        if val_clean != "":
            data[key] = _parse_yaml_scalar(val_part)
            i += 1
            continue

        # Empty inline value: peek ahead for a block list or 1-level nested map
        i += 1
        nested_items: list[Any] = []
        nested_map: dict[str, Any] = {}
        mode: str | None = None

        while i < n:
            sub_raw = lines[i]
            sub_stripped = sub_raw.strip()
            if not sub_stripped or sub_stripped.startswith("#"):
                i += 1
                continue
            sub_indent = len(sub_raw) - len(sub_raw.lstrip(" "))

            # Allow 0-indented block list items directly under key:
            if sub_stripped.startswith("- ") or sub_stripped == "-":
                if mode == "map":
                    break
                mode = "list"
                item_str = sub_stripped[1:].strip()
                nested_items.append(_parse_yaml_scalar(item_str))
                i += 1
                continue

            if sub_indent == 0:
                # Next top-level key
                break

            if mode == "list":
                raise ValueError(
                    f"Mixed list and mapping under key {key!r} at line {i + 1}: {sub_raw!r}"
                )
            mode = "map"
            sub_key, sub_val = _split_key_value(sub_stripped)
            nested_map[sub_key] = _parse_yaml_scalar(sub_val)
            i += 1

        if mode == "list":
            data[key] = nested_items
        elif mode == "map":
            data[key] = nested_map
        else:
            data[key] = ""

    return data


def _clean_anchor_key(raw_key: str) -> str:
    """Strip Markdown inline formatting (`code`, **bold**) around a cast/spirit ID."""
    cleaned = raw_key.strip()
    cleaned = re.sub(r"^\*\*(.+)\*\*$", r"\1", cleaned).strip()
    cleaned = re.sub(r"^`(.+)`$", r"\1", cleaned).strip()
    cleaned = re.sub(r"^\*\*(.+)\*\*$", r"\1", cleaned).strip()
    return cleaned


def _parse_kv_bullets(section_text: str) -> dict[str, str]:
    """Parse `- key: description` bullets inside a Markdown section."""
    result: dict[str, str] = {}
    for line in section_text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        match = re.match(r"^(?:[-*+]|\d+\.)\s+(.*)$", stripped)
        if not match:
            continue
        content = match.group(1).strip()
        if not content:
            continue
        # Support ASCII ':' or fullwidth '：'
        colon_match = re.search(r"[:：]", content)
        if not colon_match:
            continue
        idx = colon_match.start()
        k = _clean_anchor_key(content[:idx])
        v = content[idx + 1 :].strip()
        if k and v:
            result[k] = v
    return result


def _parse_list_bullets(section_text: str) -> list[str]:
    """Parse bullet/numbered list items inside a Markdown section."""
    items: list[str] = []
    for line in section_text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        match = re.match(r"^(?:[-*+]|\d+\.)\s+(.*)$", stripped)
        if match:
            text = match.group(1).strip()
            if text:
                items.append(text)
    return items


def parse_markdown_body(body_text: str) -> dict[str, Any]:
    """Parse optional H2 sections from the Markdown body of a Persona Card."""
    no_comments = HTML_COMMENT_RE.sub("", body_text)
    sections: dict[str, list[str]] = {}
    current_heading: str | None = None
    in_fence = False

    for line in no_comments.splitlines():
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            if current_heading is not None:
                sections[current_heading].append(line)
            continue
        if not in_fence and re.match(r"^##\s+", stripped):
            heading = re.sub(r"^##\s+", "", stripped).strip()
            current_heading = heading
            sections.setdefault(heading, [])
            continue
        if current_heading is not None:
            sections[current_heading].append(line)

    cast_anchors: dict[str, str] = {}
    comedic_metaphors: dict[str, str] = {}
    scenario_hooks: list[str] = []
    extra_notes_parts: list[str] = []

    for heading, content_lines in sections.items():
        h_lower = heading.lower()
        content = "\n".join(content_lines).strip()
        if not content:
            continue
        if "cast" in h_lower and "anchor" in h_lower:
            cast_anchors.update(_parse_kv_bullets(content))
        elif "comedic" in h_lower or "metaphor" in h_lower or "spirit" in h_lower:
            comedic_metaphors.update(_parse_kv_bullets(content))
        elif "scenario" in h_lower or "hook" in h_lower:
            scenario_hooks.extend(_parse_list_bullets(content))
        elif "extra" in h_lower or "note" in h_lower:
            extra_notes_parts.append(content)

    return {
        "cast_visual_anchors": cast_anchors,
        "comedic_metaphors": comedic_metaphors,
        "scenario_hooks": scenario_hooks,
        "extra_notes": "\n\n".join(extra_notes_parts).strip(),
    }


def _as_str_list(value: Any) -> list[str]:
    if value is None or value == "":
        return []
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    if isinstance(value, str):
        return [value.strip()] if value.strip() else []
    return [str(value).strip()]


def _normalize_card_dict(raw: dict[str, Any], body_ext: dict[str, Any] | None = None) -> dict[str, Any]:
    """Normalize flat frontmatter/JSON or nested JSON persona card into canonical shape."""
    ext = body_ext or {}
    raw_ext = raw.get("persona_extensions") if isinstance(raw.get("persona_extensions"), dict) else {}
    eng = raw.get("english_level") if isinstance(raw.get("english_level"), dict) else {}
    work = raw.get("work_profile") if isinstance(raw.get("work_profile"), dict) else {}
    life = raw.get("life_profile") if isinstance(raw.get("life_profile"), dict) else {}
    prefs = (
        raw.get("content_preferences")
        if isinstance(raw.get("content_preferences"), dict)
        else {}
    )
    diag = (
        raw.get("learning_diagnostics")
        if isinstance(raw.get("learning_diagnostics"), dict)
        else {}
    )

    def pick(flat_key: str, nested: dict[str, Any], nested_key: str, default: Any = "") -> Any:
        if flat_key in raw and raw[flat_key] is not None:
            return raw[flat_key]
        if nested_key in nested and nested[nested_key] is not None:
            return nested[nested_key]
        return default

    cast_anchors: dict[str, str] = {}
    for src in (
        raw_ext.get("cast_visual_anchors"),
        raw.get("cast_visual_anchors"),
        ext.get("cast_visual_anchors"),
    ):
        if isinstance(src, dict):
            for k, v in src.items():
                if str(k).strip() and str(v).strip():
                    cast_anchors[str(k).strip()] = str(v).strip()

    comedic_metaphors: dict[str, str] = {}
    for src in (
        raw_ext.get("comedic_metaphors"),
        raw.get("comedic_metaphors"),
        ext.get("comedic_metaphors"),
    ):
        if isinstance(src, dict):
            for k, v in src.items():
                if str(k).strip() and str(v).strip():
                    comedic_metaphors[str(k).strip()] = str(v).strip()

    scenario_hooks: list[str] = []
    for src in (
        raw_ext.get("scenario_hooks"),
        raw.get("scenario_hooks"),
        ext.get("scenario_hooks"),
    ):
        for item in _as_str_list(src):
            if item not in scenario_hooks:
                scenario_hooks.append(item)

    extra_notes = str(
        ext.get("extra_notes")
        or raw.get("extra_notes")
        or raw_ext.get("extra_notes")
        or ""
    ).strip()

    work_life_ratio = pick("work_life_ratio", prefs, "work_life_ratio", None)
    daily_quotas = pick("daily_quotas", prefs, "daily_quotas", None)

    return {
        "schema_version": raw.get("schema_version", ""),
        "card_id": str(raw.get("card_id", "")).strip(),
        "user_id": str(raw.get("user_id", "")).strip(),
        "display_name": str(
            pick("display_name", raw_ext, "display_name", "")
        ).strip(),
        "native_language": str(
            pick("native_language", raw_ext, "native_language", "zh-CN")
        ).strip()
        or "zh-CN",
        "baseline_exam": str(pick("baseline_exam", eng, "baseline_exam", "")).strip(),
        "estimated_cefr": str(pick("estimated_cefr", eng, "estimated_cefr", "")).strip(),
        "target_cefr": str(pick("target_cefr", eng, "target_cefr", "")).strip(),
        "vocabulary_focus": _as_str_list(
            pick("vocabulary_focus", eng, "vocabulary_focus", [])
        ),
        "work_role": str(pick("work_role", work, "role", "")).strip(),
        "work_domains": _as_str_list(pick("work_domains", work, "domains", [])),
        "work_contexts": _as_str_list(
            pick("work_contexts", work, "typical_contexts", [])
        ),
        "life_members": _as_str_list(pick("life_members", life, "family", [])),
        "life_contexts": _as_str_list(
            pick("life_contexts", life, "typical_contexts", [])
        ),
        "art_style": str(
            pick("art_style", prefs, "art_style", "Studio Ghibli")
        ).strip(),
        "panel_count": pick("panel_count", prefs, "panel_count", None),
        "tone": _as_str_list(pick("tone", prefs, "tone", [])),
        "work_life_ratio": work_life_ratio,
        "daily_quotas": daily_quotas,
        "favorite_themes": _as_str_list(
            pick("favorite_themes", prefs, "favorite_themes", [])
        ),
        "avoid_themes": _as_str_list(pick("avoid_themes", prefs, "avoid_themes", [])),
        "preferred_etymology_depth": str(
            pick(
                "preferred_etymology_depth",
                diag,
                "preferred_etymology_depth",
                "root_origin_and_cognates",
            )
        ).strip()
        or "root_origin_and_cognates",
        "cast_visual_anchors": cast_anchors,
        "comedic_metaphors": comedic_metaphors,
        "scenario_hooks": scenario_hooks,
        "extra_notes": extra_notes,
    }


def parse_persona_card(card_path: Path) -> dict[str, Any]:
    """Parse a .md (YAML frontmatter + H2 sections) or .json Persona Card."""
    card_path = card_path.resolve()
    if not card_path.exists():
        raise FileNotFoundError(f"Persona card file not found: {card_path}")

    raw_text = card_path.read_text(encoding="utf-8").lstrip("\ufeff")
    suffix = card_path.suffix.lower()

    if suffix == ".json":
        parsed_json = json.loads(raw_text)
        if not isinstance(parsed_json, dict):
            raise ValueError("JSON persona card root must be a JSON object")
        return _normalize_card_dict(parsed_json)

    # Markdown persona card with YAML frontmatter
    lines = raw_text.splitlines()
    start_idx = 0
    while start_idx < len(lines) and not lines[start_idx].strip():
        start_idx += 1

    if start_idx >= len(lines) or lines[start_idx].strip() != "---":
        raise ValueError(
            f"Markdown persona card {card_path.name} must start with YAML frontmatter delimited by '---'"
        )

    end_idx = None
    for idx in range(start_idx + 1, len(lines)):
        if lines[idx].strip() in ("---", "..."):
            end_idx = idx
            break

    if end_idx is None:
        raise ValueError(
            f"Markdown persona card {card_path.name} is missing closing '---' for YAML frontmatter"
        )

    frontmatter_text = "\n".join(lines[start_idx + 1 : end_idx])
    body_text = "\n".join(lines[end_idx + 1 :])

    frontmatter = parse_yaml_frontmatter(frontmatter_text)
    body_ext = parse_markdown_body(body_text)
    return _normalize_card_dict(frontmatter, body_ext=body_ext)


def validate_persona_card(card: dict[str, Any]) -> list[str]:
    """Validate required fields, numeric bounds, and non-empty persona profile."""
    errors: list[str] = []

    if card.get("schema_version") != SCHEMA_VERSION:
        errors.append(
            f"schema_version must be {SCHEMA_VERSION!r}, got {card.get('schema_version')!r}"
        )

    for req in ("user_id", "estimated_cefr", "target_cefr", "art_style"):
        val = card.get(req)
        if not isinstance(val, str) or not val.strip():
            errors.append(f"Missing or empty required string field: {req!r}")

    panel_count = card.get("panel_count")
    if (
        not isinstance(panel_count, int)
        or isinstance(panel_count, bool)
        or panel_count < 1
    ):
        errors.append(
            f"panel_count must be a positive integer, got {panel_count!r}"
        )

    ratio = card.get("work_life_ratio")
    if not isinstance(ratio, dict) or not ratio:
        errors.append("work_life_ratio must be a mapping with keys work, life, crossover")
    else:
        ratio_sum = 0.0
        for cat in RATIO_CATEGORIES:
            if cat not in ratio:
                errors.append(f"work_life_ratio missing required key: {cat!r}")
                continue
            val = ratio[cat]
            if (
                not isinstance(val, (int, float))
                or isinstance(val, bool)
                or float(val) < 0.0
            ):
                errors.append(
                    f"work_life_ratio.{cat} must be a non-negative number, got {val!r}"
                )
            else:
                ratio_sum += float(val)
        if abs(ratio_sum - 1.0) > 0.02:
            errors.append(
                f"work_life_ratio values must sum to 1.0 ± 0.02 (got {ratio_sum:.4f})"
            )

    quotas = card.get("daily_quotas")
    if not isinstance(quotas, dict) or not quotas:
        errors.append(
            "daily_quotas must be a mapping with positive integers for words, phrases, patterns and non-negative integer for review_callbacks"
        )
    else:
        for qkey in QUOTA_KEYS:
            if qkey not in quotas:
                errors.append(f"daily_quotas missing required key: {qkey!r}")
                continue
            val = quotas[qkey]
            if qkey == "review_callbacks":
                if not isinstance(val, int) or isinstance(val, bool) or val < 0:
                    errors.append(
                        f"daily_quotas.review_callbacks must be a non-negative integer (>= 0), got {val!r}"
                    )
            else:
                if not isinstance(val, int) or isinstance(val, bool) or val <= 0:
                    errors.append(
                        f"daily_quotas.{qkey} must be a positive integer, got {val!r}"
                    )

    has_work = bool(
        card.get("work_role") or card.get("work_domains") or card.get("work_contexts")
    )
    has_life = bool(card.get("life_members") or card.get("life_contexts"))
    if not has_work and not has_life:
        errors.append(
            "Persona card must define a non-empty work profile (work_role/work_domains/work_contexts) "
            "or life profile (life_members/life_contexts)"
        )

    return errors


def _format_card_ref(repo_root: Path, card_path: Path) -> str:
    """Return repo-relative POSIX path when inside repo_root, else absolute POSIX path."""
    repo_root = repo_root.resolve()
    card_path = card_path.resolve()
    try:
        return card_path.relative_to(repo_root).as_posix()
    except ValueError:
        return card_path.as_posix()


def resolve_active_card_path(
    repo_root: Path,
    card_arg: str | Path | None = None,
    profile: dict[str, Any] | None = None,
) -> Path | None:
    """Resolve active card path by priority: explicit --card > profile.active_card > profile/cards/default.md."""
    repo_root = repo_root.resolve()

    if card_arg is not None and str(card_arg).strip():
        candidate = Path(card_arg)
        if candidate.is_absolute():
            return candidate
        repo_candidate = repo_root / candidate
        if repo_candidate.exists():
            return repo_candidate.resolve()
        cwd_candidate = candidate.resolve()
        if cwd_candidate.exists():
            return cwd_candidate
        # Return repo_candidate for a clear FileNotFoundError downstream
        return repo_candidate.resolve()

    if profile is None:
        profile_path = repo_root / "profile" / "user_profile.json"
        if profile_path.exists():
            try:
                profile = json.loads(profile_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                profile = None

    if isinstance(profile, dict):
        active = str(profile.get("active_card", "") or "").strip()
        if active:
            active_path = Path(active)
            resolved = (
                active_path if active_path.is_absolute() else (repo_root / active_path)
            ).resolve()
            if resolved.exists():
                return resolved

    for default_name in ("default.md", "default.json"):
        default_path = repo_root / "profile" / "cards" / default_name
        if default_path.exists():
            return default_path.resolve()

    return None


def sync_card_to_profile(
    repo_root: Path,
    card_path: Path | str | None = None,
    reset_learning_state: bool = False,
) -> dict[str, Any]:
    """Parse, validate, and sync a Persona Card into profile/user_profile.json."""
    repo_root = repo_root.resolve()
    profile_path = repo_root / "profile" / "user_profile.json"

    existing_profile: dict[str, Any] | None = None
    if profile_path.exists():
        existing_profile = json.loads(profile_path.read_text(encoding="utf-8"))

    resolved_card = resolve_active_card_path(
        repo_root=repo_root,
        card_arg=card_path,
        profile=existing_profile,
    )
    if resolved_card is None or not resolved_card.exists():
        hint = str(card_path) if card_path else str(repo_root / "profile" / "cards" / "default.md")
        raise FileNotFoundError(f"Persona card not found: {hint}")

    card = parse_persona_card(resolved_card)
    errors = validate_persona_card(card)
    if errors:
        raise ValueError(
            f"Invalid persona card ({resolved_card.name}):\n- " + "\n- ".join(errors)
        )

    card_sha256 = compute_sha256(resolved_card)
    active_card_ref = _format_card_ref(repo_root, resolved_card)
    timestamp = utc_now_iso()

    existing_user_id = (
        str(existing_profile.get("user_id", "")).strip()
        if isinstance(existing_profile, dict)
        else ""
    )
    user_switched = bool(
        existing_profile is not None
        and existing_user_id
        and existing_user_id != card["user_id"]
    )
    learning_state_reset = bool(reset_learning_state or user_switched)

    if existing_profile is not None and not learning_state_reset:
        prev_eng = existing_profile.get("english_level", {})
        prev_diag = existing_profile.get("learning_diagnostics", {})
        prev_stats = existing_profile.get("stats", {})
        prev_prefs = existing_profile.get("content_preferences", {})
        prev_ext = existing_profile.get("persona_extensions", {})

        card_confirmed = bool(existing_profile.get("card_confirmed", False))
        confirmed_at = existing_profile.get("confirmed_at", None)
        visual_changed = (
            prev_ext.get("cast_visual_anchors", {}) != card["cast_visual_anchors"]
            or str(prev_prefs.get("art_style", "")).strip() != card["art_style"]
        )
        cast_sheet_locked = (
            False
            if visual_changed
            else bool(existing_profile.get("cast_sheet_locked", False))
        )
        difficulty_offset = float(prev_eng.get("difficulty_offset", 0.0))
        weak_patterns = list(prev_diag.get("weak_patterns", []))
        frequent_mistakes = list(prev_diag.get("frequent_mistakes", []))
        stats = {
            "total_lessons": int(prev_stats.get("total_lessons", 0)),
            "total_interactions": int(prev_stats.get("total_interactions", 0)),
            "current_streak": int(prev_stats.get("current_streak", 0)),
            "last_lesson_date": prev_stats.get("last_lesson_date", None),
            "last_interaction_date": prev_stats.get("last_interaction_date", None),
        }
    else:
        card_confirmed = False
        confirmed_at = None
        cast_sheet_locked = False
        difficulty_offset = 0.0
        weak_patterns = []
        frequent_mistakes = []
        stats = {
            "total_lessons": 0,
            "total_interactions": 0,
            "current_streak": 0,
            "last_lesson_date": None,
            "last_interaction_date": None,
        }

    ratio = {
        cat: round(float(card["work_life_ratio"][cat]), 4)
        for cat in RATIO_CATEGORIES
    }
    quotas = {qkey: int(card["daily_quotas"][qkey]) for qkey in QUOTA_KEYS}
    user_id = card["user_id"]
    guides_paths = {
        "visual_guide": f"profile/guides/{user_id}/visual_guide.md",
        "pedagogy_guide": f"profile/guides/{user_id}/pedagogy_guide.md",
        "cast_sheet": f"assets/characters/{user_id}/cast_sheet.png",
    }

    merged_profile: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "user_id": user_id,
        "active_card": active_card_ref,
        "card_sha256": card_sha256,
        "card_confirmed": card_confirmed,
        "confirmed_at": confirmed_at,
        "cast_sheet_locked": cast_sheet_locked,
        "guides": guides_paths,
        "updated_at": timestamp,
        "english_level": {
            "baseline_exam": card["baseline_exam"],
            "estimated_cefr": card["estimated_cefr"],
            "target_cefr": card["target_cefr"],
            "difficulty_offset": difficulty_offset,
            "vocabulary_focus": card["vocabulary_focus"],
        },
        "work_profile": {
            "role": card["work_role"],
            "domains": card["work_domains"],
            "typical_contexts": card["work_contexts"],
        },
        "life_profile": {
            "family": card["life_members"],
            "typical_contexts": card["life_contexts"],
        },
        "content_preferences": {
            "art_style": card["art_style"],
            "panel_count": int(card["panel_count"]),
            "tone": card["tone"],
            "work_life_ratio": ratio,
            "daily_quotas": quotas,
            "favorite_themes": card["favorite_themes"],
            "avoid_themes": card["avoid_themes"],
        },
        "learning_diagnostics": {
            "weak_patterns": weak_patterns,
            "frequent_mistakes": frequent_mistakes,
            "preferred_etymology_depth": card["preferred_etymology_depth"],
        },
        "persona_extensions": {
            "display_name": card["display_name"],
            "native_language": card["native_language"],
            "cast_visual_anchors": card["cast_visual_anchors"],
            "comedic_metaphors": card["comedic_metaphors"],
            "scenario_hooks": card["scenario_hooks"],
            "extra_notes": card["extra_notes"],
        },
        "stats": stats,
    }

    write_json(profile_path, merged_profile)

    return {
        "schema_version": SCHEMA_VERSION,
        "synced": True,
        "active_card": active_card_ref,
        "card_id": card["card_id"],
        "card_sha256": card_sha256,
        "card_confirmed": card_confirmed,
        "confirmed_at": confirmed_at,
        "cast_sheet_locked": cast_sheet_locked,
        "guides": guides_paths,
        "user_id": user_id,
        "user_switched": user_switched,
        "learning_state_reset": learning_state_reset,
        "profile_path": str(profile_path),
        "updated_at": timestamp,
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Parse, validate, and sync a Pluggable Persona Card (.md or .json) into profile/user_profile.json."
    )
    parser.add_argument(
        "--repo-root",
        required=True,
        help="Path to the my_english_learning repository root.",
    )
    parser.add_argument(
        "--card",
        default=None,
        help="Optional path to a Persona Card (.md or .json). Defaults to active_card or profile/cards/default.md.",
    )
    parser.add_argument(
        "--reset-learning-state",
        action="store_true",
        help="Reset dynamic learning state (difficulty_offset, weak_patterns, frequent_mistakes, stats) even if user_id is unchanged.",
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
    try:
        result = sync_card_to_profile(
            repo_root=Path(args.repo_root),
            card_path=args.card,
            reset_learning_state=args.reset_learning_state,
        )
    except (FileNotFoundError, ValueError, json.JSONDecodeError, OSError) as exc:
        if args.as_json:
            print(json.dumps({"synced": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        else:
            print(f"Error syncing persona card: {exc}", file=sys.stderr)
        return 1

    if args.as_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        reset_note = " (learning state reset)" if result["learning_state_reset"] else " (learning state preserved)"
        print(
            f"Synced persona card '{result['active_card']}' "
            f"for user '{result['user_id']}' [sha256={result['card_sha256'][:12]}]{reset_note}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
