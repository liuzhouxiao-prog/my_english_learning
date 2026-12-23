#!/usr/bin/env python3
"""Render standardized Markdown, Studio Ghibli interactive HTML reader, and interaction template from lesson.json.

Reads <lesson-dir>/lesson.json and deterministically generates:
  - <lesson-dir>/lesson.md
  - <lesson-dir>/lesson.html (self-contained offline Studio Ghibli comic reader)
  - <lesson-dir>/notes.md
  - <lesson-dir>/interaction_template.json

Uses Python 3.12 stdlib only.

Usage:
    python3 render_lesson_md.py --lesson-dir <path>
"""

from __future__ import annotations

import argparse
import base64
import html
import io
import json
from pathlib import Path
import re
import sys
from typing import Any

SCHEMA_VERSION = "1.0.0"


def yaml_scalar(value: Any) -> str:
    """Serialize a scalar or flat list safely as JSON-compatible YAML 1.2."""
    return json.dumps(value, ensure_ascii=False)


def md_cell(text: Any) -> str:
    """Escape pipe characters and line breaks for Markdown table cells."""
    raw = str(text if text is not None else "").strip()
    return raw.replace("|", "\\|").replace("\r\n", "<br>").replace("\n", "<br>")


def normalize_image_rel(image_file: str) -> str:
    """Return a clean relative Markdown path such as ./images/panel_01.png."""
    cleaned = image_file.strip().replace("\\", "/")
    if cleaned.startswith("./") or cleaned.startswith("../") or cleaned.startswith("/"):
        return cleaned
    return f"./{cleaned}"


def build_inline_image_src(
    lesson_dir: Path | None, image_file: str, fallback_rel: str
) -> str:
    """Return a self-contained data URI for an existing panel image so lesson.html renders in any previewer.

    Uses optional Pillow JPEG downscaling (max 920px wide, quality 80) for large PNG panels to keep
    single-file HTML compact, with pure stdlib base64 fallback when Pillow is unavailable or on small assets.
    Falls back to fallback_rel when images do not yet exist (e.g., pre-image dry-run validation).
    """
    if lesson_dir is None:
        return fallback_rel
    rel_clean = image_file.strip().replace("\\", "/").lstrip("./")
    img_path = (lesson_dir / rel_clean).resolve()
    try:
        if not img_path.is_file():
            return fallback_rel
        raw = img_path.read_bytes()
    except OSError:
        return fallback_rel
    if not raw:
        return fallback_rel

    if raw.startswith(b"\x89PNG\r\n\x1a\n"):
        mime = "image/png"
    elif raw.startswith(b"\xff\xd8\xff"):
        mime = "image/jpeg"
    elif raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        mime = "image/webp"
    else:
        return fallback_rel

    payload = raw
    # Compress large lossless panel PNGs to compact retina-sharp JPEGs when Pillow is available.
    if len(raw) > 80_000:
        try:
            from PIL import Image  # type: ignore[import-not-found]

            with Image.open(io.BytesIO(raw)) as im:
                rgb = im.convert("RGB")
                resample = getattr(
                    getattr(Image, "Resampling", Image), "LANCZOS", Image.BICUBIC
                )
                rgb.thumbnail((920, 690), resample)
                buf = io.BytesIO()
                rgb.save(buf, format="JPEG", quality=80, optimize=True)
                compressed = buf.getvalue()
                if compressed and len(compressed) < len(raw):
                    payload = compressed
                    mime = "image/jpeg"
        except Exception:
            pass

    b64 = base64.b64encode(payload).decode("ascii")
    return f"data:{mime};base64,{b64}"


def build_term_pattern(term: str) -> re.Pattern[str] | None:
    """Build a case-insensitive regex matching a word or phrase (with common inflections)."""
    cleaned = term.strip()
    if not cleaned:
        return None
    words = cleaned.split()
    if len(words) == 1:
        word = words[0]
        escaped = re.escape(word)
        if len(word) >= 4 and word.isalpha():
            stem = word[:-1] if word[-1].lower() in ("e", "y") and len(word) >= 5 else word
            # Match exact word or simple regular inflections (s/es/ed/d/ing/ier/iest)
            return re.compile(
                rf"\b(?:{escaped}|{re.escape(stem)}(?:s|es|ed|d|ing|ies|ied|er|est))\b",
                re.IGNORECASE,
            )
        return re.compile(rf"\b{escaped}\b", re.IGNORECASE)

    # Multi-word phrase: allow flexible whitespace and regular inflections on first token
    token_patterns: list[str] = []
    for idx, tok in enumerate(words):
        esc = re.escape(tok)
        if idx == 0 and len(tok) >= 3 and tok.isalpha():
            stem = tok[:-1] if tok[-1].lower() in ("e", "y") and len(tok) >= 5 else tok
            token_patterns.append(
                rf"(?:{esc}|{re.escape(stem)}(?:s|es|ed|d|ing|ies|ied))"
            )
        else:
            token_patterns.append(esc)
    pattern_text = r"\s+".join(token_patterns)
    return re.compile(rf"(?<!\w){pattern_text}(?!\w)", re.IGNORECASE)


def highlight_dialogue_terms(
    text: str, target_ids: list[str], target_lookup: dict[str, dict[str, Any]]
) -> str:
    """Bold target words and phrases in English dialogue without nested ** markers."""
    if not text or not target_ids:
        return text

    terms: list[str] = []
    for tid in target_ids:
        item = target_lookup.get(tid)
        if not item:
            continue
        if item["type"] in ("word", "phrase"):
            term = str(item.get("term", "")).strip()
            if term:
                terms.append(term)

    if not terms:
        return text

    # Match longer phrases before shorter words to prevent partial overlap.
    terms.sort(key=len, reverse=True)

    # Split text by existing **...** bold spans so we never double-bold.
    segments = re.split(r"(\*\*.*?\*\*)", text)
    for term in terms:
        pattern = build_term_pattern(term)
        if pattern is None:
            continue
        new_segments: list[str] = []
        for seg in segments:
            if seg.startswith("**") and seg.endswith("**"):
                new_segments.append(seg)
                continue
            replaced = pattern.sub(lambda m: f"**{m.group(0)}**", seg)
            new_segments.extend(re.split(r"(\*\*.*?\*\*)", replaced))
        segments = [s for s in new_segments if s]

    return "".join(segments)


def build_target_lookup(lesson: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Index all vocabulary, phrases, and sentence patterns by item id."""
    lookup: dict[str, dict[str, Any]] = {}
    for word in lesson.get("vocabulary", []):
        lookup[str(word["id"])] = {
            "id": str(word["id"]),
            "type": "word",
            "term": str(word.get("term", "")),
            "meaning_zh": str(word.get("meaning_zh", "")),
            "is_review": bool(word.get("is_review", False)),
            "panel_numbers": list(word.get("panel_numbers", [])),
        }
    for phrase in lesson.get("phrases", []):
        lookup[str(phrase["id"])] = {
            "id": str(phrase["id"]),
            "type": "phrase",
            "term": str(phrase.get("term", "")),
            "meaning_zh": str(phrase.get("meaning_zh", "")),
            "is_review": bool(phrase.get("is_review", False)),
            "panel_numbers": list(phrase.get("panel_numbers", [])),
        }
    for pattern in lesson.get("sentence_patterns", []):
        lookup[str(pattern["id"])] = {
            "id": str(pattern["id"]),
            "type": "pattern",
            "term": str(pattern.get("pattern", "")),
            "meaning_zh": str(pattern.get("function_zh", "")),
            "is_review": bool(pattern.get("is_review", False)),
            "panel_numbers": list(pattern.get("panel_numbers", [])),
        }
    return lookup


def render_lesson_markdown(lesson: dict[str, Any]) -> str:
    """Render lesson.md with YAML frontmatter, comic panels, and daily check-in."""
    target_lookup = build_target_lookup(lesson)
    panels = sorted(
        lesson.get("panels", []),
        key=lambda p: int(p.get("panel_number", 0)),
    )

    lines: list[str] = [
        "---",
        f"schema_version: {yaml_scalar(lesson.get('schema_version', SCHEMA_VERSION))}",
        f"lesson_id: {yaml_scalar(lesson.get('lesson_id', ''))}",
        f"date: {yaml_scalar(lesson.get('date', ''))}",
        f"title_en: {yaml_scalar(lesson.get('title_en', ''))}",
        f"title_zh: {yaml_scalar(lesson.get('title_zh', ''))}",
        f"category: {yaml_scalar(lesson.get('category', ''))}",
        f"domains: {yaml_scalar(lesson.get('domains', []))}",
        f"difficulty_cefr: {yaml_scalar(lesson.get('difficulty_cefr', ''))}",
        f"tone_tags: {yaml_scalar(lesson.get('tone_tags', []))}",
        f"art_style: {yaml_scalar(lesson.get('art_style', ''))}",
        f"panel_count: {len(panels)}",
        "---",
        "",
        f"# {lesson.get('title_en', '')}",
        "",
        f"> **{lesson.get('title_zh', '')}**",
        "",
        (
            f"- **Date**: `{lesson.get('date', '')}` | "
            f"**Category**: `{lesson.get('category', '')}` | "
            f"**Domains**: {', '.join(f'`{d}`' for d in lesson.get('domains', []))} | "
            f"**CEFR**: `{lesson.get('difficulty_cefr', '')}`"
        ),
        (
            f"- **Art Style**: {lesson.get('art_style', '')} | "
            f"**Tone**: {', '.join(lesson.get('tone_tags', []))}"
        ),
        f"- **Cast**: {', '.join(f'`{c}`' for c in lesson.get('cast', []))}",
        f"- **Story Summary**: {lesson.get('scenario_summary_zh', '')}",
        "",
        "## Today's Targets (今日学习目标)",
        "",
    ]

    vocab_badges = [
        f"`{w['term']}`" + (" *(Review)*" if w.get("is_review") else "")
        for w in lesson.get("vocabulary", [])
    ]
    phrase_badges = [
        f"`{p['term']}`" + (" *(Review)*" if p.get("is_review") else "")
        for p in lesson.get("phrases", [])
    ]
    pattern_badges = [
        f"`{s['pattern']}`" + (" *(Review)*" if s.get("is_review") else "")
        for s in lesson.get("sentence_patterns", [])
    ]

    lines.append(
        f"- **Words ({len(vocab_badges)})**: "
        + (" · ".join(vocab_badges) if vocab_badges else "_None_")
    )
    lines.append(
        f"- **Phrases ({len(phrase_badges)})**: "
        + (" · ".join(phrase_badges) if phrase_badges else "_None_")
    )
    lines.append(
        f"- **Patterns ({len(pattern_badges)})**: "
        + (" · ".join(pattern_badges) if pattern_badges else "_None_")
    )
    lines.extend(
        [
            "",
            "---",
            "",
        ]
    )

    for panel in panels:
        pnum = int(panel.get("panel_number", 0))
        img_rel = normalize_image_rel(
            str(panel.get("image_file", f"images/panel_{pnum:02d}.png"))
        )
        lines.append(f"## Panel {pnum}")
        lines.append("")
        lines.append(f"![Panel {pnum}]({img_rel})")
        lines.append("")

        narration_en = str(panel.get("narration_en", "")).strip()
        narration_zh = str(panel.get("narration_zh", "")).strip()
        if narration_en or narration_zh:
            if narration_en:
                lines.append(f"> *{narration_en}*")
            if narration_zh:
                lines.append(f"> {narration_zh}")
            lines.append("")

        for dlg in panel.get("dialogues", []):
            speaker = str(dlg.get("speaker", "narrator"))
            en_text = str(dlg.get("en", "")).strip()
            zh_text = str(dlg.get("zh", "")).strip()
            tids = [str(t) for t in dlg.get("target_ids", [])]
            highlighted = highlight_dialogue_terms(en_text, tids, target_lookup)
            tag_suffix = (
                " " + " ".join(f"`{t}`" for t in tids) if tids else ""
            )
            lines.append(f"- **{speaker}**: {highlighted}{tag_suffix}")
            if zh_text:
                lines.append(f"  - {zh_text}")

        lines.append("")

    lines.extend(
        [
            "---",
            "",
            "## Daily Check-in (每日互动打卡)",
            "",
            "完成下面 2~3 分钟的轻松互动后，系统会自动更新你的词汇记忆曲线（SRS）与个人画像：",
            "",
        ]
    )

    for idx, prompt in enumerate(lesson.get("daily_checkin_prompts", []), start=1):
        pid = prompt.get("prompt_id", f"q{idx}")
        ptype = prompt.get("type", "")
        p_zh = prompt.get("prompt_zh", "")
        p_en = prompt.get("prompt_en", "")
        tids = prompt.get("target_ids", [])
        target_terms = [
            f"`{target_lookup[t]['term']}`"
            for t in tids
            if t in target_lookup
        ]
        target_note = (
            f" (Targets: {', '.join(target_terms)})" if target_terms else ""
        )
        lines.append(f"{idx}. **[{ptype}] `{pid}`**{target_note}")
        if p_zh:
            lines.append(f"   - {p_zh}")
        if p_en:
            lines.append(f"   - *{p_en}*")
        lines.append("")

    lines.extend(
        [
            "> *Optional Persona Update / 顺手更新人物卡片*: 如果你的工作模块、生活近况或偏好有变化，或者有待确认的人物卡更新建议，也可以直接回复告诉教练；系统只会在你明确提出或确认后更新人物卡片。",
            "",
            "---",
            "",
            "- Interactive Comic Reader: [lesson.html](./lesson.html)",
            "- Detailed Etymology & Study Notes: [notes.md](./notes.md)",
            "- Interaction Template: [interaction_template.json](./interaction_template.json)",
            "",
        ]
    )

    return "\n".join(lines)


def render_notes_markdown(lesson: dict[str, Any]) -> str:
    """Render standardized notes.md with roots, etymology, cognates, phrases, and patterns."""
    vocab = lesson.get("vocabulary", [])
    phrases = lesson.get("phrases", [])
    patterns = lesson.get("sentence_patterns", [])

    lines: list[str] = [
        "---",
        f"schema_version: {yaml_scalar(lesson.get('schema_version', SCHEMA_VERSION))}",
        f"lesson_id: {yaml_scalar(lesson.get('lesson_id', ''))}",
        f"date: {yaml_scalar(lesson.get('date', ''))}",
        'type: "study_notes"',
        f"title_en: {yaml_scalar(lesson.get('title_en', ''))}",
        f"title_zh: {yaml_scalar(lesson.get('title_zh', ''))}",
        f"category: {yaml_scalar(lesson.get('category', ''))}",
        f"difficulty_cefr: {yaml_scalar(lesson.get('difficulty_cefr', ''))}",
        f"vocabulary_count: {len(vocab)}",
        f"phrases_count: {len(phrases)}",
        f"patterns_count: {len(patterns)}",
        "---",
        "",
        f"# Study Notes: {lesson.get('title_en', '')}",
        "",
        f"> **{lesson.get('title_zh', '')}** (`{lesson.get('date', '')}` · `{lesson.get('category', '')}`)",
        "",
        "## Overview Summary (今日知识清单)",
        "",
        "| ID | Type | Term / Pattern | Meaning (ZH) | Panels | Tag |",
        "| --- | --- | --- | --- | --- | --- |",
    ]

    for w in vocab:
        panels_str = ", ".join(f"P{n}" for n in w.get("panel_numbers", []))
        tag = "Review" if w.get("is_review") else "New"
        lines.append(
            f"| `{md_cell(w.get('id'))}` | Word | **{md_cell(w.get('term'))}** | "
            f"{md_cell(w.get('meaning_zh'))} | {md_cell(panels_str)} | {tag} |"
        )
    for p in phrases:
        panels_str = ", ".join(f"P{n}" for n in p.get("panel_numbers", []))
        tag = "Review" if p.get("is_review") else "New"
        lines.append(
            f"| `{md_cell(p.get('id'))}` | Phrase | **{md_cell(p.get('term'))}** | "
            f"{md_cell(p.get('meaning_zh'))} | {md_cell(panels_str)} | {tag} |"
        )
    for s in patterns:
        panels_str = ", ".join(f"P{n}" for n in s.get("panel_numbers", []))
        tag = "Review" if s.get("is_review") else "New"
        lines.append(
            f"| `{md_cell(s.get('id'))}` | Pattern | **{md_cell(s.get('pattern'))}** | "
            f"{md_cell(s.get('function_zh'))} | {md_cell(panels_str)} | {tag} |"
        )

    lines.extend(
        [
            "",
            "---",
            "",
            "## 1. Core Vocabulary (核心词汇 · 词根词源与派生拓展)",
            "",
        ]
    )

    for w in vocab:
        review_badge = " `[SRS Review]`" if w.get("is_review") else ""
        panels_str = ", ".join(f"Panel {n}" for n in w.get("panel_numbers", []))
        lines.append(
            f"### `{w.get('id', '')}` {w.get('term', '')} {w.get('phonetic', '')} "
            f"({w.get('pos', '')}) — `{w.get('cefr', '')}`{review_badge}"
        )
        lines.append("")
        lines.append(f"- **中文释义**: {w.get('meaning_zh', '')}")
        lines.append(f"- **English Definition**: {w.get('meaning_en', '')}")
        lines.append(f"- **Comic Panels**: {panels_str}")
        lines.append("")

        roots = w.get("roots", [])
        if roots:
            lines.append("#### Word Roots & Affixes (词根词缀拆解)")
            lines.append("")
            lines.append("| Part | Meaning |")
            lines.append("| --- | --- |")
            for root in roots:
                lines.append(
                    f"| `{md_cell(root.get('part'))}` | {md_cell(root.get('meaning'))} |"
                )
            lines.append("")

        lines.append(f"- **Etymology (词源故事)**: {w.get('etymology', '')}")
        lines.append(f"- **Memory Hook (记忆钩子)**: {w.get('memory_hook', '')}")
        lines.append(f"- **Nuance Compare (近义辨析)**: {w.get('nuance_compare', '')}")
        lines.append("")

        derivatives = w.get("derivatives", [])
        if derivatives:
            lines.append("#### Cognate Derivatives (同源派生词家族)")
            lines.append("")
            lines.append("| Word | POS | Meaning (ZH) |")
            lines.append("| --- | --- | --- |")
            for deriv in derivatives:
                lines.append(
                    f"| **{md_cell(deriv.get('word'))}** | `{md_cell(deriv.get('pos'))}` | "
                    f"{md_cell(deriv.get('meaning_zh'))} |"
                )
            lines.append("")

        examples = w.get("extra_examples", [])
        if examples:
            lines.append("#### Extra Examples (工作与生活拓展例句)")
            lines.append("")
            for ex in examples:
                ctx = ex.get("context", "")
                ctx_tag = f"`[{ctx}]` " if ctx else ""
                lines.append(f"- {ctx_tag}{ex.get('en', '')}")
                if ex.get("zh"):
                    lines.append(f"  - {ex.get('zh', '')}")
            lines.append("")

    lines.extend(
        [
            "---",
            "",
            "## 2. Idiomatic Phrases & Collocations (地道短语与习惯搭配)",
            "",
        ]
    )

    for p in phrases:
        review_badge = " `[SRS Review]`" if p.get("is_review") else ""
        panels_str = ", ".join(f"Panel {n}" for n in p.get("panel_numbers", []))
        lines.append(f"### `{p.get('id', '')}` {p.get('term', '')}{review_badge}")
        lines.append("")
        lines.append(
            f"- **中文释义**: {p.get('meaning_zh', '')} | "
            f"**Register (语域)**: `{p.get('register', '')}` | "
            f"**Comic Panels**: {panels_str}"
        )
        lines.append(
            f"- **Literal vs. Idiomatic (字面 vs. 习惯含义)**: {p.get('literal_vs_idiomatic', '')}"
        )
        lines.append(
            f"- **Origin / Etymology (来源典故)**: {p.get('etymology_or_origin', '')}"
        )
        lines.append(f"- **Memory Hook (记忆钩子)**: {p.get('memory_hook', '')}")
        variants = p.get("synonyms_or_variants", [])
        if variants:
            lines.append(
                "- **Synonyms / Variants (近义表达)**: "
                + ", ".join(f"`{v}`" for v in variants)
            )
        lines.append("")

        examples = p.get("extra_examples", [])
        if examples:
            lines.append("#### Extra Examples (拓展例句)")
            lines.append("")
            for ex in examples:
                ctx = ex.get("context", "")
                ctx_tag = f"`[{ctx}]` " if ctx else ""
                lines.append(f"- {ctx_tag}{ex.get('en', '')}")
                if ex.get("zh"):
                    lines.append(f"  - {ex.get('zh', '')}")
            lines.append("")

    lines.extend(
        [
            "---",
            "",
            "## 3. Sentence Patterns (地道句型与中式英语避坑)",
            "",
        ]
    )

    for s in patterns:
        review_badge = " `[SRS Review]`" if s.get("is_review") else ""
        panels_str = ", ".join(f"Panel {n}" for n in s.get("panel_numbers", []))
        lines.append(f"### `{s.get('id', '')}` {s.get('pattern', '')}{review_badge}")
        lines.append("")
        lines.append(
            f"- **语用功能**: {s.get('function_zh', '')} | **Comic Panels**: {panels_str}"
        )
        lines.append(
            f"- **Structure Breakdown (结构拆解)**: {s.get('structure_breakdown', '')}"
        )
        lines.append(f"- **Usage Notes (使用要点)**: {s.get('usage_notes', '')}")
        lines.append(
            f"- **Common Pitfalls (中式英语避坑)**: {s.get('common_pitfalls_zh', '')}"
        )
        lines.append("")

        examples = s.get("extra_examples", [])
        if examples:
            lines.append("#### Extra Examples (拓展例句)")
            lines.append("")
            for ex in examples:
                ctx = ex.get("context", "")
                ctx_tag = f"`[{ctx}]` " if ctx else ""
                lines.append(f"- {ctx_tag}{ex.get('en', '')}")
                if ex.get("zh"):
                    lines.append(f"  - {ex.get('zh', '')}")
            lines.append("")

    lines.extend(
        [
            "---",
            "",
            "- Back to Comic Lesson: [lesson.md](./lesson.md)",
            "",
        ]
    )

    return "\n".join(lines)


def build_interaction_template(lesson: dict[str, Any]) -> dict[str, Any]:
    """Build pre-populated interaction_template.json matching interaction.json schema."""
    item_ratings: list[dict[str, Any]] = []
    for w in lesson.get("vocabulary", []):
        item_ratings.append(
            {
                "id": str(w.get("id", "")),
                "term": str(w.get("term", "")),
                "type": "word",
                "status": "",
            }
        )
    for p in lesson.get("phrases", []):
        item_ratings.append(
            {
                "id": str(p.get("id", "")),
                "term": str(p.get("term", "")),
                "type": "phrase",
                "status": "",
            }
        )
    for s in lesson.get("sentence_patterns", []):
        item_ratings.append(
            {
                "id": str(s.get("id", "")),
                "term": str(s.get("pattern", "")),
                "type": "pattern",
                "status": "",
            }
        )

    prompts = lesson.get("daily_checkin_prompts", [])
    sentence_prompts = [
        pr
        for pr in prompts
        if pr.get("type") in ("sentence_making", "comprehension")
    ]
    if not sentence_prompts:
        sentence_prompts = list(prompts)

    user_sentences = [
        {
            "prompt_id": str(pr.get("prompt_id", "")),
            "target_ids": list(pr.get("target_ids", [])),
            "user_text": "",
            "agent_feedback_zh": "",
            "corrected_en": "",
            "error_tags": [],
        }
        for pr in sentence_prompts
    ]

    return {
        "schema_version": str(lesson.get("schema_version", SCHEMA_VERSION)),
        "lesson_id": str(lesson.get("lesson_id", "")),
        "date": str(lesson.get("date", "")),
        "recorded_at": "",
        "difficulty_rating": "",
        "enjoyment_rating": None,
        "humor_feedback": "",
        "item_ratings": item_ratings,
        "user_sentences": user_sentences,
        "free_notes": "",
        "persona_update_requests": [],
        "proposal_decisions": [],
        "auto_soft_updates": [],
        "profile_adjustments_applied": {},
    }


def safe_embed_json(payload: Any) -> str:
    """Serialize JSON safely for inline <script type='application/json'> embedding."""
    raw = json.dumps(payload, ensure_ascii=False)
    return (
        raw.replace("</", "<\\/")
        .replace("<!--", "<\\!--")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def highlight_dialogue_html(
    text: str, target_ids: list[str], target_lookup: dict[str, dict[str, Any]]
) -> str:
    """Escape dialogue HTML and wrap matched target words/phrases in clickable popover buttons."""
    if not text:
        return ""
    if not target_ids:
        return html.escape(text)

    # Collect (term, tid, type) sorted by descending length so multi-word phrases match first
    matches_spec: list[tuple[str, str, str]] = []
    for tid in target_ids:
        item = target_lookup.get(tid)
        if not item:
            continue
        if item["type"] in ("word", "phrase"):
            term = str(item.get("term", "")).strip()
            if term:
                matches_spec.append((term, tid, item["type"]))
    matches_spec.sort(key=lambda x: len(x[0]), reverse=True)

    if not matches_spec:
        return html.escape(text)

    # Track segments as ("plain", str) or ("btn", matched_text, tid, item_type)
    segments: list[tuple[Any, ...]] = [("plain", text)]
    for term, tid, itype in matches_spec:
        pat = build_term_pattern(term)
        if pat is None:
            continue
        next_segments: list[tuple[Any, ...]] = []
        for seg in segments:
            if seg[0] != "plain":
                next_segments.append(seg)
                continue
            plain_str = seg[1]
            cursor = 0
            for m in pat.finditer(plain_str):
                if m.start() > cursor:
                    next_segments.append(("plain", plain_str[cursor : m.start()]))
                next_segments.append(("btn", m.group(0), tid, itype))
                cursor = m.end()
            if cursor < len(plain_str):
                next_segments.append(("plain", plain_str[cursor:]))
        segments = next_segments

    out_parts: list[str] = []
    for seg in segments:
        if seg[0] == "plain":
            out_parts.append(html.escape(seg[1]))
        else:
            _, matched, tid, itype = seg
            out_parts.append(
                f'<button type="button" class="target-inline type-{html.escape(itype, quote=True)}" '
                f'data-tid="{html.escape(tid, quote=True)}" '
                f'title="点击查看词根词源与例句">{html.escape(matched)}</button>'
            )
    return "".join(out_parts)


def render_lesson_html(
    lesson: dict[str, Any], lesson_dir: Path | None = None
) -> str:
    """Render a 100% self-contained, offline Studio Ghibli parchment interactive comic reader."""
    target_lookup = build_target_lookup(lesson)
    panels = sorted(
        lesson.get("panels", []),
        key=lambda p: int(p.get("panel_number", 0)),
    )
    vocab = list(lesson.get("vocabulary", []))
    phrases = list(lesson.get("phrases", []))
    patterns = list(lesson.get("sentence_patterns", []))
    prompts = list(lesson.get("daily_checkin_prompts", []))

    title_en = str(lesson.get("title_en", "Daily English Comic"))
    title_zh = str(lesson.get("title_zh", ""))
    date_str = str(lesson.get("date", ""))
    category = str(lesson.get("category", ""))
    cefr = str(lesson.get("difficulty_cefr", ""))
    art_style = str(lesson.get("art_style", "Studio Ghibli"))
    summary_zh = str(lesson.get("scenario_summary_zh", ""))
    domains = [str(d) for d in lesson.get("domains", [])]
    cast = [str(c) for c in lesson.get("cast", [])]

    # Build static comic panels HTML
    panel_cards_html: list[str] = []
    total_panels = len(panels)
    for idx, panel in enumerate(panels):
        pnum = int(panel.get("panel_number", idx + 1))
        raw_img_file = str(panel.get("image_file", f"images/panel_{pnum:02d}.png"))
        img_rel = normalize_image_rel(raw_img_file)
        img_src = build_inline_image_src(lesson_dir, raw_img_file, img_rel)
        narr_en = str(panel.get("narration_en", "")).strip()
        narr_zh = str(panel.get("narration_zh", "")).strip()

        narr_block = ""
        if narr_en or narr_zh:
            en_p = f'<p class="narr-en">{html.escape(narr_en)}</p>' if narr_en else ""
            zh_p = f'<p class="narr-zh zh-line">{html.escape(narr_zh)}</p>' if narr_zh else ""
            narr_block = f'<div class="narration-box">{en_p}{zh_p}</div>'

        dlg_items_html: list[str] = []
        for dlg in panel.get("dialogues", []):
            speaker = str(dlg.get("speaker", "narrator"))
            en_text = str(dlg.get("en", "")).strip()
            zh_text = str(dlg.get("zh", "")).strip()
            tids = [str(t) for t in dlg.get("target_ids", [])]
            highlighted_en = highlight_dialogue_html(en_text, tids, target_lookup)

            pills_html: list[str] = []
            for tid in tids:
                tinfo = target_lookup.get(tid)
                if not tinfo:
                    continue
                itype = tinfo["type"]
                label = tinfo["term"]
                rev_tag = " · 复习" if tinfo.get("is_review") else ""
                pills_html.append(
                    f'<button type="button" class="target-pill type-{html.escape(itype, quote=True)}" '
                    f'data-tid="{html.escape(tid, quote=True)}">'
                    f'<span class="pill-kind">{html.escape(itype)}</span> '
                    f'{html.escape(label)}{html.escape(rev_tag)}</button>'
                )
            pills_row = (
                f'<div class="target-pills">{"".join(pills_html)}</div>'
                if pills_html
                else ""
            )
            zh_div = (
                f'<p class="dlg-zh zh-line">{html.escape(zh_text)}</p>'
                if zh_text
                else ""
            )
            dlg_items_html.append(
                f'<div class="dialogue-row">'
                f'  <span class="speaker-badge">{html.escape(speaker)}</span>'
                f'  <div class="dialogue-body">'
                f'    <p class="dlg-en">{highlighted_en}</p>'
                f"    {zh_div}"
                f"    {pills_row}"
                f"  </div>"
                f"</div>"
            )

        active_cls = " is-active-page" if idx == 0 else ""
        panel_cards_html.append(
            f'<article class="panel-card{active_cls}" data-panel-index="{idx}" data-panel-number="{pnum}">'
            f'  <div class="panel-head">'
            f'    <span class="panel-num">Panel {pnum} / {total_panels}</span>'
            f'    <span class="panel-hint">点击高亮词句查看词根词源</span>'
            f"  </div>"
            f'  <div class="panel-frame">'
            f'    <img src="{html.escape(img_src, quote=True)}" data-image-file="{html.escape(img_rel, quote=True)}" alt="Panel {pnum}">'
            f"  </div>"
            f"  {narr_block}"
            f'  <div class="dialogues-wrap">{"".join(dlg_items_html)}</div>'
            f"</article>"
        )

    # Build Study Notes static HTML cards
    vocab_cards: list[str] = []
    for w in vocab:
        wid = str(w.get("id", ""))
        rev_badge = '<span class="badge badge-review">SRS Review</span>' if w.get("is_review") else ""
        roots_rows = "".join(
            f"<tr><td><code>{html.escape(str(r.get('part', '')))}</code></td>"
            f"<td>{html.escape(str(r.get('meaning', '')))}</td></tr>"
            for r in w.get("roots", [])
        )
        deriv_rows = "".join(
            f"<tr><td><strong>{html.escape(str(d.get('word', '')))}</strong></td>"
            f"<td><code>{html.escape(str(d.get('pos', '')))}</code></td>"
            f"<td>{html.escape(str(d.get('meaning_zh', '')))}</td></tr>"
            for d in w.get("derivatives", [])
        )
        ex_items = "".join(
            f'<li><span class="ctx-tag">{html.escape(str(ex.get("context", "")))}</span> '
            f'{html.escape(str(ex.get("en", "")))}'
            f'<div class="ex-zh">{html.escape(str(ex.get("zh", "")))}</div></li>'
            for ex in w.get("extra_examples", [])
        )
        p_refs = ", ".join(f"P{n}" for n in w.get("panel_numbers", []))
        vocab_cards.append(
            f'<div class="note-card" id="note-{html.escape(wid, quote=True)}">'
            f'  <div class="note-card-head">'
            f'    <h3>{html.escape(str(w.get("term", "")))} '
            f'      <span class="ipa">{html.escape(str(w.get("phonetic", "")))}</span> '
            f'      <span class="pos-tag">{html.escape(str(w.get("pos", "")))}</span></h3>'
            f'    <div class="note-badges"><span class="badge badge-cefr">{html.escape(str(w.get("cefr", "")))}</span>'
            f'      <span class="badge badge-panel">{html.escape(p_refs)}</span>{rev_badge}</div>'
            f"  </div>"
            f'  <p class="meaning-main"><strong>{html.escape(str(w.get("meaning_zh", "")))}</strong>'
            f' — <span class="meaning-en">{html.escape(str(w.get("meaning_en", "")))}</span></p>'
            f'  <div class="note-grid">'
            f'    <div><h4>🌱 词根词缀 (Word Roots)</h4><table class="mini-table"><tbody>{roots_rows}</tbody></table></div>'
            f'    <div><h4>🌿 同源派生词 (Cognates)</h4><table class="mini-table"><tbody>{deriv_rows}</tbody></table></div>'
            f"  </div>"
            f'  <p class="note-line"><strong>📖 词源故事:</strong> {html.escape(str(w.get("etymology", "")))}</p>'
            f'  <div class="callout callout-hook"><strong>💡 记忆钩子:</strong> {html.escape(str(w.get("memory_hook", "")))}</div>'
            f'  <p class="note-line"><strong>⚖️ 近义辨析:</strong> {html.escape(str(w.get("nuance_compare", "")))}</p>'
            f'  <ul class="ex-list">{ex_items}</ul>'
            f"</div>"
        )

    phrase_cards: list[str] = []
    for p in phrases:
        pid = str(p.get("id", ""))
        rev_badge = '<span class="badge badge-review">SRS Review</span>' if p.get("is_review") else ""
        p_refs = ", ".join(f"P{n}" for n in p.get("panel_numbers", []))
        variants = "".join(
            f'<span class="chip-muted">{html.escape(str(v))}</span>'
            for v in p.get("synonyms_or_variants", [])
        )
        ex_items = "".join(
            f'<li><span class="ctx-tag">{html.escape(str(ex.get("context", "")))}</span> '
            f'{html.escape(str(ex.get("en", "")))}'
            f'<div class="ex-zh">{html.escape(str(ex.get("zh", "")))}</div></li>'
            for ex in p.get("extra_examples", [])
        )
        phrase_cards.append(
            f'<div class="note-card" id="note-{html.escape(pid, quote=True)}">'
            f'  <div class="note-card-head">'
            f'    <h3>{html.escape(str(p.get("term", "")))}</h3>'
            f'    <div class="note-badges"><span class="badge badge-phrase">{html.escape(str(p.get("register", "")))}</span>'
            f'      <span class="badge badge-panel">{html.escape(p_refs)}</span>{rev_badge}</div>'
            f"  </div>"
            f'  <p class="meaning-main"><strong>{html.escape(str(p.get("meaning_zh", "")))}</strong></p>'
            f'  <p class="note-line"><strong>🔍 字面 vs. 地道:</strong> {html.escape(str(p.get("literal_vs_idiomatic", "")))}</p>'
            f'  <p class="note-line"><strong>📜 来源典故:</strong> {html.escape(str(p.get("etymology_or_origin", "")))}</p>'
            f'  <div class="callout callout-hook"><strong>💡 记忆钩子:</strong> {html.escape(str(p.get("memory_hook", "")))}</div>'
            f'  <div class="variants-row"><strong>近义替换:</strong> {variants}</div>'
            f'  <ul class="ex-list">{ex_items}</ul>'
            f"</div>"
        )

    pattern_cards: list[str] = []
    for s in patterns:
        sid = str(s.get("id", ""))
        rev_badge = '<span class="badge badge-review">SRS Review</span>' if s.get("is_review") else ""
        p_refs = ", ".join(f"P{n}" for n in s.get("panel_numbers", []))
        ex_items = "".join(
            f'<li><span class="ctx-tag">{html.escape(str(ex.get("context", "")))}</span> '
            f'{html.escape(str(ex.get("en", "")))}'
            f'<div class="ex-zh">{html.escape(str(ex.get("zh", "")))}</div></li>'
            for ex in s.get("extra_examples", [])
        )
        pattern_cards.append(
            f'<div class="note-card" id="note-{html.escape(sid, quote=True)}">'
            f'  <div class="note-card-head">'
            f'    <h3>{html.escape(str(s.get("pattern", "")))}</h3>'
            f'    <div class="note-badges"><span class="badge badge-pattern">Pattern</span>'
            f'      <span class="badge badge-panel">{html.escape(p_refs)}</span>{rev_badge}</div>'
            f"  </div>"
            f'  <p class="meaning-main"><strong>{html.escape(str(s.get("function_zh", "")))}</strong></p>'
            f'  <p class="note-line"><strong>🧩 结构拆解:</strong> {html.escape(str(s.get("structure_breakdown", "")))}</p>'
            f'  <p class="note-line"><strong>🎯 使用要点:</strong> {html.escape(str(s.get("usage_notes", "")))}</p>'
            f'  <div class="callout callout-pitfall"><strong>⚠️ 中式英语避坑:</strong> {html.escape(str(s.get("common_pitfalls_zh", "")))}</div>'
            f'  <ul class="ex-list">{ex_items}</ul>'
            f"</div>"
        )

    # Check-in prompts & per-item rating chips
    prompts_html = "".join(
        f'<div class="prompt-item">'
        f'  <span class="badge badge-panel">{html.escape(str(pr.get("type", "")))}</span>'
        f'  <p class="prompt-zh">{html.escape(str(pr.get("prompt_zh", "")))}</p>'
        f'  <p class="prompt-en">{html.escape(str(pr.get("prompt_en", "")))}</p>'
        f"</div>"
        for pr in prompts
    )

    all_rating_items: list[tuple[str, str, str]] = (
        [(str(w["id"]), str(w["term"]), "word") for w in vocab]
        + [(str(p["id"]), str(p["term"]), "phrase") for p in phrases]
        + [(str(s["id"]), str(s["pattern"]), "pattern") for s in patterns]
    )
    rating_rows_html = "".join(
        f'<div class="rate-row" data-tid="{html.escape(tid, quote=True)}" data-term="{html.escape(term, quote=True)}">'
        f'  <div class="rate-term"><span class="pill-kind">{html.escape(itype)}</span> {html.escape(term)}</div>'
        f'  <div class="rate-chips">'
        f'    <button type="button" class="chip-btn" data-status="已掌握">已掌握</button>'
        f'    <button type="button" class="chip-btn is-selected" data-status="熟">熟</button>'
        f'    <button type="button" class="chip-btn" data-status="模糊">模糊</button>'
        f'    <button type="button" class="chip-btn" data-status="不熟">不熟</button>'
        f"  </div>"
        f"</div>"
        for tid, term, itype in all_rating_items
    )

    # Embed sanitized payload for modal lookup + check-in composer
    embedded_payload = {
        "date": date_str,
        "title_en": title_en,
        "title_zh": title_zh,
        "panel_count": total_panels,
        "targets": {
            **{str(w["id"]): {"_type": "word", **w} for w in vocab},
            **{str(p["id"]): {"_type": "phrase", **p} for p in phrases},
            **{str(s["id"]): {"_type": "pattern", **s} for s in patterns},
        },
    }
    embedded_json = safe_embed_json(embedded_payload)

    domain_badges = "".join(
        f'<span class="badge badge-domain">{html.escape(d)}</span>' for d in domains
    )
    cast_badges = "".join(
        f'<span class="chip-muted">{html.escape(c)}</span>' for c in cast
    )

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <link rel="icon" href="data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII=">
  <title>{html.escape(title_en)} | {html.escape(date_str)}</title>
  <style>
    :root {{
      --parchment: #f8f3e6;
      --parchment-deep: #efe6d2;
      --paper: #fffdf7;
      --border: #dfd2b5;
      --ink: #2c2a25;
      --muted: #6c6354;
      --sage: #3b6954;
      --sage-soft: #e6f0ea;
      --amber: #c47427;
      --amber-soft: #fdf0db;
      --sky: #376584;
      --sky-soft: #e5eff6;
      --rose: #b4534a;
      --rose-soft: #fceae7;
      --shadow: 0 8px 24px rgba(56, 44, 24, 0.08);
      --radius: 16px;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: radial-gradient(circle at top, #fdfaf2 0%, var(--parchment) 65%, var(--parchment-deep) 100%);
      color: var(--ink);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
      line-height: 1.65;
      min-height: 100vh;
    }}
    .container {{
      max-width: 960px;
      margin: 0 auto;
      padding: 20px 16px 64px;
    }}
    .hero {{
      background: var(--paper);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 22px 24px;
      box-shadow: var(--shadow);
      margin-bottom: 18px;
    }}
    .hero-top {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      align-items: center;
      margin-bottom: 8px;
    }}
    h1 {{
      margin: 0 0 4px;
      font-family: Georgia, "Times New Roman", "Songti SC", serif;
      font-size: clamp(1.45rem, 2.8vw, 2.05rem);
      color: #233b30;
      line-height: 1.25;
    }}
    .subtitle {{
      margin: 0 0 10px;
      font-size: 1.05rem;
      color: var(--amber);
      font-weight: 600;
    }}
    .summary-zh {{
      margin: 0 0 12px;
      color: var(--muted);
      font-size: 0.95rem;
    }}
    .cast-row {{
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      align-items: center;
      font-size: 0.85rem;
      color: var(--muted);
    }}
    .badge {{
      display: inline-block;
      padding: 2px 10px;
      border-radius: 999px;
      font-size: 0.78rem;
      font-weight: 600;
      border: 1px solid transparent;
    }}
    .badge-date {{ background: var(--sage); color: #fff; }}
    .badge-cat {{ background: var(--amber-soft); color: var(--amber); border-color: #ecd1a4; }}
    .badge-domain {{ background: var(--sage-soft); color: var(--sage); border-color: #c7dfd0; }}
    .badge-cefr {{ background: var(--sky-soft); color: var(--sky); border-color: #c5d9e8; }}
    .badge-style {{ background: #f3ece0; color: var(--muted); border-color: var(--border); }}
    .badge-review {{ background: var(--rose-soft); color: var(--rose); border-color: #ecc5c0; }}
    .badge-panel {{ background: #f3ede0; color: #5b5243; border-color: var(--border); }}
    .badge-phrase {{ background: var(--amber-soft); color: var(--amber); }}
    .badge-pattern {{ background: var(--sky-soft); color: var(--sky); }}
    .chip-muted {{
      display: inline-block;
      background: #f4eee1;
      border: 1px solid var(--border);
      border-radius: 999px;
      padding: 1px 9px;
      font-size: 0.78rem;
      color: var(--muted);
    }}
    .nav-bar {{
      position: sticky;
      top: 0;
      z-index: 20;
      background: rgba(248, 243, 230, 0.94);
      backdrop-filter: blur(8px);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 10px 12px;
      margin-bottom: 18px;
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      justify-content: space-between;
      align-items: center;
      box-shadow: 0 4px 14px rgba(56, 44, 24, 0.06);
    }}
    .tabs, .controls {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      align-items: center;
    }}
    .tab-btn, .ctrl-btn {{
      appearance: none;
      border: 1px solid var(--border);
      background: var(--paper);
      color: var(--ink);
      padding: 7px 14px;
      border-radius: 10px;
      font-size: 0.9rem;
      font-weight: 600;
      cursor: pointer;
      transition: all 0.15s ease;
    }}
    .tab-btn:hover, .ctrl-btn:hover {{
      border-color: var(--sage);
      background: var(--sage-soft);
    }}
    .tab-btn.is-active {{
      background: var(--sage);
      color: #fff;
      border-color: var(--sage);
    }}
    .ctrl-btn.is-active {{
      background: var(--amber-soft);
      color: var(--amber);
      border-color: var(--amber);
    }}
    .tab-panel {{ display: none; }}
    .tab-panel.is-active {{ display: block; }}
    .flip-pager {{
      display: none;
      align-items: center;
      justify-content: space-between;
      background: var(--paper);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 10px 14px;
      margin-bottom: 14px;
    }}
    body.mode-flip .flip-pager {{ display: flex; }}
    body.mode-flip .panel-card {{ display: none; }}
    body.mode-flip .panel-card.is-active-page {{ display: block; }}
    body.hide-zh .zh-line {{ display: none !important; }}
    .panel-card {{
      background: var(--paper);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 16px 18px 18px;
      margin-bottom: 20px;
      box-shadow: var(--shadow);
    }}
    .panel-head {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 10px;
      font-size: 0.84rem;
      color: var(--muted);
    }}
    .panel-num {{
      font-weight: 700;
      color: var(--sage);
      letter-spacing: 0.03em;
    }}
    .panel-frame {{
      width: 100%;
      aspect-ratio: 4 / 3;
      background: #efe7d6;
      border-radius: 12px;
      overflow: hidden;
      border: 1px solid var(--border);
      margin-bottom: 12px;
    }}
    .panel-frame img {{
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
    }}
    .narration-box {{
      background: #f7f0df;
      border-left: 4px solid var(--amber);
      border-radius: 0 10px 10px 0;
      padding: 9px 14px;
      margin-bottom: 12px;
    }}
    .narr-en {{ margin: 0; font-style: italic; font-size: 0.95rem; color: #3c3428; }}
    .narr-zh {{ margin: 3px 0 0; font-size: 0.88rem; color: var(--muted); }}
    .dialogue-row {{
      display: flex;
      gap: 10px;
      align-items: flex-start;
      padding: 10px 12px;
      background: #fcfaf3;
      border: 1px solid #ece2cc;
      border-radius: 12px;
      margin-bottom: 8px;
    }}
    .speaker-badge {{
      flex: 0 0 auto;
      background: var(--sage-soft);
      color: var(--sage);
      border: 1px solid #c7dfd0;
      border-radius: 8px;
      padding: 2px 9px;
      font-size: 0.8rem;
      font-weight: 700;
      margin-top: 2px;
    }}
    .dialogue-body {{ flex: 1; min-width: 0; }}
    .dlg-en {{ margin: 0; font-size: 1.02rem; }}
    .dlg-zh {{ margin: 4px 0 0; font-size: 0.9rem; color: var(--muted); }}
    .target-inline {{
      appearance: none;
      border: none;
      border-bottom: 2px solid var(--amber);
      background: var(--amber-soft);
      color: #6b390c;
      font: inherit;
      font-weight: 700;
      padding: 0 4px;
      border-radius: 4px;
      cursor: pointer;
    }}
    .target-inline.type-phrase {{
      background: var(--sage-soft);
      border-bottom-color: var(--sage);
      color: #1f4c37;
    }}
    .target-inline:hover {{ filter: brightness(0.95); }}
    .target-pills {{
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      margin-top: 8px;
    }}
    .target-pill {{
      appearance: none;
      border: 1px solid var(--border);
      background: var(--paper);
      color: var(--ink);
      border-radius: 999px;
      padding: 3px 10px;
      font-size: 0.78rem;
      cursor: pointer;
      display: inline-flex;
      gap: 5px;
      align-items: center;
    }}
    .target-pill.type-word {{ border-color: #e6c696; background: #fff8eb; }}
    .target-pill.type-phrase {{ border-color: #bed9c9; background: #f3faf5; }}
    .target-pill.type-pattern {{ border-color: #bdd4e5; background: #f2f8fc; }}
    .target-pill:hover {{ transform: translateY(-1px); box-shadow: 0 2px 6px rgba(0,0,0,0.08); }}
    .pill-kind {{
      font-size: 0.68rem;
      text-transform: uppercase;
      font-weight: 700;
      opacity: 0.72;
    }}
    .section-title {{
      font-family: Georgia, "Songti SC", serif;
      color: #233b30;
      margin: 22px 0 12px;
      border-bottom: 2px solid var(--border);
      padding-bottom: 6px;
    }}
    .note-card {{
      background: var(--paper);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 18px 20px;
      margin-bottom: 16px;
      box-shadow: var(--shadow);
    }}
    .note-card-head {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: baseline;
      gap: 8px;
      margin-bottom: 8px;
    }}
    .note-card-head h3 {{ margin: 0; font-size: 1.2rem; color: #22382e; }}
    .ipa {{ font-weight: 400; color: var(--muted); font-size: 0.95rem; }}
    .pos-tag {{ font-size: 0.85rem; color: var(--amber); font-weight: 600; }}
    .note-badges {{ display: flex; flex-wrap: wrap; gap: 6px; }}
    .meaning-main {{ margin: 0 0 10px; font-size: 1rem; }}
    .meaning-en {{ color: var(--muted); font-size: 0.92rem; }}
    .note-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
      gap: 14px;
      margin: 10px 0 12px;
    }}
    .note-grid h4 {{ margin: 0 0 6px; font-size: 0.88rem; color: var(--sage); }}
    .mini-table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 0.86rem;
      background: #faf6eb;
      border-radius: 8px;
      overflow: hidden;
    }}
    .mini-table td {{
      padding: 6px 8px;
      border-bottom: 1px solid #eadfca;
      vertical-align: top;
    }}
    .note-line {{ margin: 8px 0; font-size: 0.93rem; }}
    .callout {{
      border-radius: 10px;
      padding: 10px 14px;
      margin: 10px 0;
      font-size: 0.92rem;
    }}
    .callout-hook {{ background: var(--sage-soft); border-left: 4px solid var(--sage); }}
    .callout-pitfall {{ background: var(--rose-soft); border-left: 4px solid var(--rose); color: #5b221d; }}
    .variants-row {{ display: flex; flex-wrap: wrap; gap: 6px; align-items: center; margin: 8px 0; font-size: 0.88rem; }}
    .ex-list {{ margin: 10px 0 0; padding-left: 18px; font-size: 0.92rem; }}
    .ex-list li {{ margin-bottom: 8px; }}
    .ex-zh {{ color: var(--muted); font-size: 0.86rem; }}
    .ctx-tag {{
      display: inline-block;
      background: #efe7d4;
      color: #5b5243;
      border-radius: 6px;
      padding: 0 6px;
      font-size: 0.76rem;
      font-weight: 600;
      margin-right: 4px;
    }}
    .checkin-card {{
      background: var(--paper);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 20px;
      box-shadow: var(--shadow);
      margin-bottom: 16px;
    }}
    .prompt-item {{
      background: #faf6eb;
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 10px 14px;
      margin-bottom: 10px;
    }}
    .prompt-zh {{ margin: 5px 0 2px; font-weight: 600; font-size: 0.94rem; }}
    .prompt-en {{ margin: 0; font-style: italic; color: var(--muted); font-size: 0.88rem; }}
    .field-group {{ margin: 14px 0; }}
    .field-group label {{ display: block; font-weight: 700; margin-bottom: 6px; font-size: 0.92rem; color: #243b30; }}
    .chip-row {{ display: flex; flex-wrap: wrap; gap: 8px; }}
    .chip-btn {{
      appearance: none;
      border: 1px solid var(--border);
      background: #faf6eb;
      color: var(--ink);
      padding: 5px 12px;
      border-radius: 999px;
      font-size: 0.84rem;
      font-weight: 600;
      cursor: pointer;
    }}
    .chip-btn.is-selected {{
      background: var(--sage);
      color: #fff;
      border-color: var(--sage);
    }}
    .stars-row {{ display: flex; gap: 6px; }}
    .star-btn {{
      appearance: none;
      border: 1px solid var(--border);
      background: #faf6eb;
      color: #cbbda0;
      font-size: 1.35rem;
      width: 40px;
      height: 40px;
      border-radius: 10px;
      cursor: pointer;
    }}
    .star-btn.is-lit {{ color: #d9822b; background: var(--amber-soft); border-color: #e6be85; }}
    .rate-row {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
      padding: 8px 0;
      border-bottom: 1px dashed #e6dac0;
    }}
    .rate-term {{ font-weight: 600; font-size: 0.92rem; }}
    .rate-chips {{ display: flex; gap: 6px; flex-wrap: wrap; }}
    textarea, input[type="text"] {{
      width: 100%;
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 10px 12px;
      font: inherit;
      font-size: 0.93rem;
      background: #fffefb;
      color: var(--ink);
    }}
    .preview-box {{
      background: #f5efe0;
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 14px;
      font-size: 0.95rem;
      white-space: pre-wrap;
      margin: 10px 0 12px;
    }}
    .copy-btn {{
      appearance: none;
      border: none;
      background: var(--sage);
      color: #fff;
      padding: 10px 20px;
      border-radius: 12px;
      font-size: 0.96rem;
      font-weight: 700;
      cursor: pointer;
    }}
    .copy-btn:hover {{ filter: brightness(1.06); }}
    .copy-toast {{ margin-left: 10px; font-size: 0.88rem; color: var(--sage); font-weight: 600; }}
    .modal-backdrop {{
      position: fixed;
      inset: 0;
      background: rgba(34, 28, 18, 0.56);
      display: none;
      align-items: center;
      justify-content: center;
      padding: 16px;
      z-index: 100;
    }}
    .modal-backdrop.is-open {{ display: flex; }}
    .modal-dialog {{
      background: var(--paper);
      border: 1px solid var(--border);
      border-radius: 18px;
      max-width: 660px;
      width: 100%;
      max-height: 86vh;
      overflow-y: auto;
      padding: 20px 22px;
      box-shadow: 0 20px 48px rgba(0, 0, 0, 0.28);
    }}
    .modal-head {{
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 12px;
      border-bottom: 1px solid var(--border);
      padding-bottom: 10px;
      margin-bottom: 12px;
    }}
    .modal-close {{
      appearance: none;
      border: 1px solid var(--border);
      background: #f6efe0;
      border-radius: 8px;
      padding: 4px 10px;
      cursor: pointer;
      font-weight: 700;
    }}
    @media (max-width: 640px) {{
      .dialogue-row {{ flex-direction: column; gap: 4px; }}
      .nav-bar {{ padding: 8px; }}
    }}
  </style>
</head>
<body>
  <div class="container">
    <header class="hero">
      <div class="hero-top">
        <span class="badge badge-date">{html.escape(date_str)}</span>
        <span class="badge badge-cat">{html.escape(category)}</span>
        {domain_badges}
        <span class="badge badge-cefr">{html.escape(cefr)}</span>
        <span class="badge badge-style">{html.escape(art_style)}</span>
      </div>
      <h1>{html.escape(title_en)}</h1>
      <p class="subtitle">{html.escape(title_zh)}</p>
      <p class="summary-zh">{html.escape(summary_zh)}</p>
      <div class="cast-row"><strong>Cast:</strong> {cast_badges}</div>
    </header>

    <nav class="nav-bar" aria-label="Lesson Navigation">
      <div class="tabs">
        <button type="button" class="tab-btn is-active" data-tab="comic">📖 漫画阅读</button>
        <button type="button" class="tab-btn" data-tab="notes">📚 词根词源笔记</button>
        <button type="button" class="tab-btn" data-tab="checkin">⚡ 一句话打卡</button>
      </div>
      <div class="controls" id="comic-controls">
        <button type="button" class="ctrl-btn is-active" id="btn-mode-scroll">连环滚动</button>
        <button type="button" class="ctrl-btn" id="btn-mode-flip">翻页漫画</button>
        <button type="button" class="ctrl-btn" id="btn-toggle-zh">隐藏中文</button>
      </div>
    </nav>

    <section class="tab-panel is-active" id="tab-comic">
      <div class="flip-pager" id="flip-pager">
        <button type="button" class="ctrl-btn" id="btn-prev-panel">← 上一格</button>
        <span id="flip-counter">Panel 1 / {total_panels}</span>
        <button type="button" class="ctrl-btn" id="btn-next-panel">下一格 →</button>
      </div>
      <div id="panels-container">
        {"".join(panel_cards_html)}
      </div>
    </section>

    <section class="tab-panel" id="tab-notes">
      <h2 class="section-title">1. Core Vocabulary (核心词汇 · 词根词源与同源派生)</h2>
      {"".join(vocab_cards)}
      <h2 class="section-title">2. Idiomatic Phrases &amp; Collocations (地道短语与搭配)</h2>
      {"".join(phrase_cards)}
      <h2 class="section-title">3. Sentence Patterns (地道句型与中式英语避坑)</h2>
      {"".join(pattern_cards)}
    </section>

    <section class="tab-panel" id="tab-checkin">
      <div class="checkin-card">
        <h2 class="section-title" style="margin-top:0;">⚡ 今日一句话极简打卡</h2>
        <p style="margin-top:0;color:var(--muted);font-size:0.92rem;">不用写任何 JSON！轻点几下生成一段自然中文打卡消息，复制到 Antigravity 对话即可自动更新记忆曲线（SRS）与个人画像。</p>
        {prompts_html}

        <div class="field-group">
          <label>1. 今日难度感觉</label>
          <div class="chip-row" id="diff-chips">
            <button type="button" class="chip-btn" data-diff="偏简单">偏简单</button>
            <button type="button" class="chip-btn is-selected" data-diff="刚好">刚好</button>
            <button type="button" class="chip-btn" data-diff="偏难">偏难</button>
          </div>
        </div>

        <div class="field-group">
          <label>2. 今日趣味评分 (1–5 星)</label>
          <div class="stars-row" id="enjoy-stars">
            <button type="button" class="star-btn is-lit" data-star="1">★</button>
            <button type="button" class="star-btn is-lit" data-star="2">★</button>
            <button type="button" class="star-btn is-lit" data-star="3">★</button>
            <button type="button" class="star-btn is-lit" data-star="4">★</button>
            <button type="button" class="star-btn is-lit" data-star="5">★</button>
          </div>
        </div>

        <div class="field-group">
          <label>3. 词句掌握度速标（默认“熟”，点选模糊/不熟/已掌握即可）</label>
          <div id="item-ratings-list">{rating_rows_html}</div>
        </div>

        <div class="field-group">
          <label for="practice-input">4. 可选：用今天 1 个词/句型造一句英文</label>
          <textarea id="practice-input" rows="2" placeholder="例如：No sooner had I fixed the bug than my toddler asked for five stories."></textarea>
        </div>

        <div class="field-group">
          <label for="persona-note-input">5. 可选：顺手更新偏好或近况（工作模块、生活趣事、主题偏好等）</label>
          <input type="text" id="persona-note-input" placeholder="例如：最近开始调 PCIe 模块了，以后多来点轻松吐槽梗！">
        </div>

        <div class="field-group">
          <label>预览你的自然语言打卡消息</label>
          <div class="preview-box" id="checkin-preview"></div>
          <button type="button" class="copy-btn" id="btn-copy-checkin">📋 一键复制去对话打卡</button>
          <span class="copy-toast" id="copy-toast"></span>
        </div>
      </div>
    </section>
  </div>

  <div class="modal-backdrop" id="study-modal" role="dialog" aria-modal="true" aria-labelledby="modal-title">
    <div class="modal-dialog">
      <div class="modal-head">
        <div>
          <h3 id="modal-title" style="margin:0;"></h3>
          <div id="modal-sub" style="color:var(--muted);font-size:0.9rem;"></div>
        </div>
        <button type="button" class="modal-close" id="modal-close" aria-label="Close">✕</button>
      </div>
      <div id="modal-body"></div>
    </div>
  </div>

  <script id="lesson-data" type="application/json">{embedded_json}</script>
  <script>
    (function () {{
      const data = JSON.parse(document.getElementById("lesson-data").textContent || "{{}}");
      const targets = data.targets || {{}};
      const totalPanels = Number(data.panel_count || 0);
      let currentPanel = 0;

      function esc(str) {{
        return String(str == null ? "" : str)
          .replace(/&/g, "&amp;")
          .replace(/</g, "&lt;")
          .replace(/>/g, "&gt;")
          .replace(/"/g, "&quot;")
          .replace(/'/g, "&#39;");
      }}

      // Tabs
      const tabBtns = document.querySelectorAll(".tab-btn");
      const tabPanels = document.querySelectorAll(".tab-panel");
      const comicControls = document.getElementById("comic-controls");
      tabBtns.forEach((btn) => {{
        btn.addEventListener("click", () => {{
          const targetTab = btn.dataset.tab;
          tabBtns.forEach((b) => b.classList.toggle("is-active", b === btn));
          tabPanels.forEach((p) => p.classList.toggle("is-active", p.id === "tab-" + targetTab));
          comicControls.style.display = targetTab === "comic" ? "flex" : "none";
        }});
      }});

      // Reading mode toggle (Scroll vs Flip)
      const btnScroll = document.getElementById("btn-mode-scroll");
      const btnFlip = document.getElementById("btn-mode-flip");
      const panelCards = document.querySelectorAll(".panel-card");
      const flipCounter = document.getElementById("flip-counter");

      function showPanel(idx) {{
        if (!totalPanels) return;
        currentPanel = Math.max(0, Math.min(totalPanels - 1, idx));
        panelCards.forEach((card, i) => card.classList.toggle("is-active-page", i === currentPanel));
        flipCounter.textContent = "Panel " + (currentPanel + 1) + " / " + totalPanels;
      }}

      btnScroll.addEventListener("click", () => {{
        document.body.classList.remove("mode-flip");
        btnScroll.classList.add("is-active");
        btnFlip.classList.remove("is-active");
      }});
      btnFlip.addEventListener("click", () => {{
        document.body.classList.add("mode-flip");
        btnFlip.classList.add("is-active");
        btnScroll.classList.remove("is-active");
        showPanel(currentPanel);
      }});
      document.getElementById("btn-prev-panel").addEventListener("click", () => showPanel(currentPanel - 1));
      document.getElementById("btn-next-panel").addEventListener("click", () => showPanel(currentPanel + 1));

      // Hide/Show Chinese toggle
      const btnZh = document.getElementById("btn-toggle-zh");
      btnZh.addEventListener("click", () => {{
        const hidden = document.body.classList.toggle("hide-zh");
        btnZh.textContent = hidden ? "显示中文" : "隐藏中文";
        btnZh.classList.toggle("is-active", hidden);
      }});

      // Study Popover Modal
      const modal = document.getElementById("study-modal");
      const modalTitle = document.getElementById("modal-title");
      const modalSub = document.getElementById("modal-sub");
      const modalBody = document.getElementById("modal-body");

      function openStudyModal(tid) {{
        const item = targets[tid];
        if (!item) return;
        const kind = item._type;
        modalTitle.textContent = kind === "pattern" ? item.pattern : item.term;
        if (kind === "word") {{
          modalSub.textContent = [item.phonetic, item.pos, item.cefr, item.is_review ? "SRS Review" : ""].filter(Boolean).join(" · ");
        }} else if (kind === "phrase") {{
          modalSub.textContent = ["Phrase", item.register, item.is_review ? "SRS Review" : ""].filter(Boolean).join(" · ");
        }} else {{
          modalSub.textContent = ["Sentence Pattern", item.is_review ? "SRS Review" : ""].filter(Boolean).join(" · ");
        }}

        let htmlParts = [];
        if (kind === "word") {{
          htmlParts.push('<p class="meaning-main"><strong>' + esc(item.meaning_zh) + '</strong> — <span class="meaning-en">' + esc(item.meaning_en) + "</span></p>");
          if (Array.isArray(item.roots) && item.roots.length) {{
            const rows = item.roots.map((r) => "<tr><td><code>" + esc(r.part) + "</code></td><td>" + esc(r.meaning) + "</td></tr>").join("");
            htmlParts.push('<h4>🌱 词根词缀</h4><table class="mini-table"><tbody>' + rows + "</tbody></table>");
          }}
          if (item.etymology) htmlParts.push('<p class="note-line"><strong>📖 词源故事:</strong> ' + esc(item.etymology) + "</p>");
          if (item.memory_hook) htmlParts.push('<div class="callout callout-hook"><strong>💡 记忆钩子:</strong> ' + esc(item.memory_hook) + "</div>");
          if (Array.isArray(item.derivatives) && item.derivatives.length) {{
            const rows = item.derivatives.map((d) => "<tr><td><strong>" + esc(d.word) + "</strong></td><td><code>" + esc(d.pos) + "</code></td><td>" + esc(d.meaning_zh) + "</td></tr>").join("");
            htmlParts.push('<h4>🌿 同源派生词</h4><table class="mini-table"><tbody>' + rows + "</tbody></table>");
          }}
          if (item.nuance_compare) htmlParts.push('<p class="note-line"><strong>⚖️ 近义辨析:</strong> ' + esc(item.nuance_compare) + "</p>");
        }} else if (kind === "phrase") {{
          htmlParts.push('<p class="meaning-main"><strong>' + esc(item.meaning_zh) + "</strong></p>");
          if (item.literal_vs_idiomatic) htmlParts.push('<p class="note-line"><strong>🔍 字面 vs. 地道:</strong> ' + esc(item.literal_vs_idiomatic) + "</p>");
          if (item.etymology_or_origin) htmlParts.push('<p class="note-line"><strong>📜 来源典故:</strong> ' + esc(item.etymology_or_origin) + "</p>");
          if (item.memory_hook) htmlParts.push('<div class="callout callout-hook"><strong>💡 记忆钩子:</strong> ' + esc(item.memory_hook) + "</div>");
          if (Array.isArray(item.synonyms_or_variants) && item.synonyms_or_variants.length) {{
            htmlParts.push('<p class="note-line"><strong>近义替换:</strong> ' + item.synonyms_or_variants.map((v) => '<span class="chip-muted">' + esc(v) + "</span>").join(" ") + "</p>");
          }}
        }} else {{
          htmlParts.push('<p class="meaning-main"><strong>' + esc(item.function_zh) + "</strong></p>");
          if (item.structure_breakdown) htmlParts.push('<p class="note-line"><strong>🧩 结构拆解:</strong> ' + esc(item.structure_breakdown) + "</p>");
          if (item.usage_notes) htmlParts.push('<p class="note-line"><strong>🎯 使用要点:</strong> ' + esc(item.usage_notes) + "</p>");
          if (item.common_pitfalls_zh) htmlParts.push('<div class="callout callout-pitfall"><strong>⚠️ 中式英语避坑:</strong> ' + esc(item.common_pitfalls_zh) + "</div>");
        }}
        if (Array.isArray(item.extra_examples) && item.extra_examples.length) {{
          const exs = item.extra_examples.map((ex) => '<li><span class="ctx-tag">' + esc(ex.context) + "</span> " + esc(ex.en) + '<div class="ex-zh">' + esc(ex.zh) + "</div></li>").join("");
          htmlParts.push('<h4>💬 拓展例句</h4><ul class="ex-list">' + exs + "</ul>");
        }}
        modalBody.innerHTML = htmlParts.join("");
        modal.classList.add("is-open");
      }}

      function closeModal() {{ modal.classList.remove("is-open"); }}
      document.getElementById("modal-close").addEventListener("click", closeModal);
      modal.addEventListener("click", (e) => {{ if (e.target === modal) closeModal(); }});
      document.addEventListener("click", (e) => {{
        const trigger = e.target.closest("[data-tid]");
        if (trigger && !trigger.closest("#item-ratings-list")) {{
          openStudyModal(trigger.dataset.tid);
        }}
      }});

      document.addEventListener("keydown", (e) => {{
        if (e.key === "Escape") {{ closeModal(); return; }}
        const tag = (document.activeElement && document.activeElement.tagName || "").toLowerCase();
        if (tag === "input" || tag === "textarea" || modal.classList.contains("is-open")) return;
        if (document.body.classList.contains("mode-flip")) {{
          if (e.key === "ArrowLeft") showPanel(currentPanel - 1);
          if (e.key === "ArrowRight") showPanel(currentPanel + 1);
        }}
      }});

      // Quick Check-in Natural-Language Composer
      let selectedDiff = "刚好";
      let selectedStars = 5;
      const previewEl = document.getElementById("checkin-preview");
      const practiceEl = document.getElementById("practice-input");
      const personaNoteEl = document.getElementById("persona-note-input");

      function updateCheckinMessage() {{
        const groups = {{ "已掌握": [], "模糊": [], "不熟": [] }};
        document.querySelectorAll("#item-ratings-list .rate-row").forEach((row) => {{
          const active = row.querySelector(".chip-btn.is-selected");
          const status = active ? active.dataset.status : "熟";
          if (groups[status]) groups[status].push(row.dataset.term);
        }});
        const parts = [
          "【" + (data.date || "今日") + " 英语漫画打卡】今天难度" + selectedDiff + "，趣味度打 " + selectedStars + "/5 星！"
        ];
        if (groups["已掌握"].length) parts.push("已掌握：" + groups["已掌握"].join("、") + "；");
        if (groups["模糊"].length) parts.push("有点模糊（明天多复现）：" + groups["模糊"].join("、") + "；");
        if (groups["不熟"].length) parts.push("还不熟：" + groups["不熟"].join("、") + "；");
        if (!groups["模糊"].length && !groups["不熟"].length) parts.push("今天词句基本都消化啦！");
        else parts.push("其余词句都熟悉。");
        const sentence = (practiceEl.value || "").trim();
        if (sentence) parts.push("今日造句：" + sentence);
        const note = (personaNoteEl.value || "").trim();
        if (note) parts.push("顺便说一句：" + note);
        previewEl.textContent = parts.join(" ");
      }}

      document.querySelectorAll("#diff-chips .chip-btn").forEach((btn) => {{
        btn.addEventListener("click", () => {{
          document.querySelectorAll("#diff-chips .chip-btn").forEach((b) => b.classList.remove("is-selected"));
          btn.classList.add("is-selected");
          selectedDiff = btn.dataset.diff;
          updateCheckinMessage();
        }});
      }});
      document.querySelectorAll("#enjoy-stars .star-btn").forEach((btn) => {{
        btn.addEventListener("click", () => {{
          selectedStars = Number(btn.dataset.star || 5);
          document.querySelectorAll("#enjoy-stars .star-btn").forEach((b) => {{
            b.classList.toggle("is-lit", Number(b.dataset.star) <= selectedStars);
          }});
          updateCheckinMessage();
        }});
      }});
      document.querySelectorAll("#item-ratings-list .rate-row").forEach((row) => {{
        row.querySelectorAll(".chip-btn").forEach((btn) => {{
          btn.addEventListener("click", () => {{
            row.querySelectorAll(".chip-btn").forEach((b) => b.classList.remove("is-selected"));
            btn.classList.add("is-selected");
            updateCheckinMessage();
          }});
        }});
      }});
      practiceEl.addEventListener("input", updateCheckinMessage);
      personaNoteEl.addEventListener("input", updateCheckinMessage);
      updateCheckinMessage();

      const toast = document.getElementById("copy-toast");
      document.getElementById("btn-copy-checkin").addEventListener("click", async () => {{
        const msg = previewEl.textContent || "";
        try {{
          if (navigator.clipboard && navigator.clipboard.writeText) {{
            await navigator.clipboard.writeText(msg);
          }} else {{
            throw new Error("fallback");
          }}
        }} catch (_err) {{
          const ta = document.createElement("textarea");
          ta.value = msg;
          document.body.appendChild(ta);
          ta.select();
          document.execCommand("copy");
          document.body.removeChild(ta);
        }}
        toast.textContent = "已复制！直接粘贴到 Antigravity 对话即可打卡";
        setTimeout(() => {{ toast.textContent = ""; }}, 3000);
      }});
    }})();
  </script>
</body>
</html>
"""


def render_lesson_dir(lesson_dir: Path) -> dict[str, Any]:
    """Read lesson.json and write lesson.md, lesson.html, notes.md, and interaction_template.json."""
    lesson_dir = lesson_dir.resolve()
    lesson_json_path = lesson_dir / "lesson.json"
    if not lesson_json_path.exists():
        raise FileNotFoundError(f"lesson.json not found in {lesson_dir}")

    lesson = json.loads(lesson_json_path.read_text(encoding="utf-8"))

    lesson_md_path = lesson_dir / "lesson.md"
    lesson_html_path = lesson_dir / "lesson.html"
    notes_md_path = lesson_dir / "notes.md"
    template_path = lesson_dir / "interaction_template.json"

    lesson_md_path.write_text(render_lesson_markdown(lesson), encoding="utf-8")
    lesson_html_path.write_text(
        render_lesson_html(lesson, lesson_dir=lesson_dir), encoding="utf-8"
    )
    notes_md_path.write_text(render_notes_markdown(lesson), encoding="utf-8")
    template_payload = build_interaction_template(lesson)
    template_path.write_text(
        json.dumps(template_payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    return {
        "lesson_id": lesson.get("lesson_id", ""),
        "lesson_dir": str(lesson_dir),
        "generated_files": [
            str(lesson_md_path),
            str(lesson_html_path),
            str(notes_md_path),
            str(template_path),
        ],
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Render lesson.md, lesson.html, notes.md, and interaction_template.json from lesson.json."
    )
    parser.add_argument(
        "--lesson-dir",
        required=True,
        help="Path to lessons/YYYY-MM-DD directory containing lesson.json.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        result = render_lesson_dir(Path(args.lesson_dir))
    except (FileNotFoundError, KeyError, ValueError, json.JSONDecodeError) as exc:
        print(f"Error rendering lesson: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
