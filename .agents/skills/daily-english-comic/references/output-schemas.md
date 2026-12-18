# Output Schemas & Data Contracts (`daily-english-comic`)

This document defines the canonical machine-parsable JSON schemas, Markdown output conventions, SM-2 spaced-repetition rules, and hard validation invariants for the `daily-english-comic` skill.

All scripts under `scripts/` and all agent-authored files (`lesson.json`, `interaction.json`) **must** strictly conform to `schema_version: "1.0.0"`.

---

## 1. Data Lineage & Global Conventions

### Architecture Flow (Two-Layer v1 — One Repo per Learner, Antigravity + GitHub)
```text
Layer 1 (Skill Meta-Guides): references/ghibli-style-bible.md + pedagogy-etymology-guide.md
                                           │ (Mode 0 compiles per-user guides + 16:9 cast_sheet.png)
                                           ▼
profile/cards/<name>.md|.json ──► sync_persona_card.py ──► profile/guides/<user_id>/{visual,pedagogy}_guide.md
         ▲                                 │                assets/characters/<user_id>/cast_sheet.png
         │ (Explicit apply-direct /        ▼                      │ (checked via manage_persona_updates.py)
         │  Tier-1 apply-auto /            profile/user_profile.json ─┐
         │  Tier-2 review --approve)       data/vocab_bank.json      ─┼─► prepare_daily_brief.py ─► Daily Brief
         │  + persona_changelog.jsonl      data/lessons_index.json   ─┘   (card_synced, guides_status,
         └──────────────────────────────── pending_persona_updates.json    cast_sheet_*, pending_persona_proposals)
                                                                                  │
                                                                                  ▼ (Agent authors + generate_image x8
                                                                                     chaining [cast_sheet.png, panel_01.png])
                                                                  lessons/YYYY-MM-DD/lesson.json (SSOT)
                                                                  lessons/YYYY-MM-DD/images/panel_01..08.png
                                                                                  │
                                                                  ┌───────────────┴───────────────┐
                                                                  ▼                               ▼
                                                        render_lesson_md.py             validate_lesson.py --register
                                                        ├─ lesson.html (offline reader) ├─ validates lesson.html + gates
                                                        ├─ lesson.md                    ├─ updates data/lessons_index.json
                                                        ├─ notes.md                     ├─ updates data/vocab_bank.json
                                                        └─ interaction_template.json    └─ updates profile/user_profile.json
                                                                  │
                                                                  ▼ (1-sentence chat check-in -> Agent writes interaction.json)
                                                        record_interaction.py
                                                        ├─ updates data/vocab_bank.json (SM-2 SRS)
                                                        ├─ evolves profile/user_profile.json
                                                        ├─ applies persona_update_requests, Tier-1 auto_soft_updates
                                                        │  & Tier-2 proposal_decisions
                                                        ├─ updates data/lessons_index.json
                                                        └─ renders lessons/YYYY-MM-DD/interaction.md
                                                                  │
                                                                  ▼ (On demand)
                                                        aggregate_corpus.py ─► exports/* (6 review & Anki artifacts)
```

### Global Conventions
- **Schema Version**: `"1.0.0"` on all top-level JSON documents, Persona Card frontmatter, and compiled guide frontmatter.
- **Encoding & Formatting**: UTF-8 without BOM for JSON (`indent=2`, `ensure_ascii=False`), JSONL (1 JSON object per line), and Markdown files.
- **Timestamps**: ISO-8601 UTC (`"YYYY-MM-DDTHH:MM:SSZ"`).
- **Dates**: ISO calendar date (`"YYYY-MM-DD"`).
- **Canonical Stable IDs**:
  - `lesson_id`: `"lesson-YYYY-MM-DD"` (e.g., `"lesson-2026-12-18"`).
  - Vocabulary word `id`: `"w_<snake_slug>"` (e.g., `"w_throttle"`, `"w_bottleneck"`).
  - Phrase/collocation `id`: `"p_<snake_slug>"` (e.g., `"p_bear_the_brunt"`, `"p_chase_down"`).
  - Sentence pattern `id`: `"s_<snake_slug>"` (e.g., `"s_no_sooner_than"`, `"s_turn_out_to_be"`).
  - Check-in prompt `prompt_id`: unique per lesson (e.g., `"chk_01_comprehension"`, `"chk_02_sentence"`, `"chk_03_rating"`).
  - Persona proposal `proposal_id`: zero-padded sequential ID (`"P-0001"`, `"P-0002"`, ...).
  - *Why stable semantic IDs?* When an item returns in a future lesson with `"is_review": true`, it retains the exact same `id` across `lesson.json`, `interaction.json`, and `vocab_bank.json`.
- **Dynamic Cast IDs**:
  - Resolve character and spirit IDs **first** from the learner's compiled `profile/guides/<user_id>/visual_guide.md` and `persona_extensions.cast_visual_anchors` / `comedic_metaphors` (sourced from the active Persona Card).

---

## 2. Pluggable Persona Card Contract (`profile/cards/*.md` & `*.json`)

Personal learner metadata is cleanly separated into **Pluggable Persona Cards** so any user can customize or swap personas without editing skill instructions or Python scripts.

### Card Locations
- **Bundled Skill Template**: `.agents/skills/daily-english-comic/resources/persona-card-template.md`
- **Repo Blank Template**: `profile/cards/_template.md` (copied on `init_workspace.py`)
- **Default Active Card**: `profile/cards/default.md`
- **Custom User Cards**: `profile/cards/<name>.md` or `profile/cards/<name>.json`

### Markdown Persona Card Format (`.md`)
Parsed using **Python 3.12 stdlib only** (zero PyYAML dependency). Supported YAML frontmatter syntax inside `--- ... ---`:
- Scalars (quoted/unquoted strings, integers, floats), `#` comments, UTF-8 Chinese/English text
- Inline lists (`[a, b, c]` or `[]`) and block lists (`- item`)
- 1-level nested maps (`work_life_ratio`, `daily_quotas`)
- *Keep YAML simple*: avoid anchors (`&`/`*`), folded multiline blocks (`>-`), or 2-level nested maps; quote strings containing colons (`:`).

#### Frontmatter Field Specification

| Key | Type | Required | Constraints / Target in `user_profile.json` |
| --- | --- | --- | --- |
| `schema_version` | `string` | Yes | Must equal `"1.0.0"` |
| `card_id` | `string` | Recommended | Slug matching card filename (e.g., `"default"`, `"alice"`) |
| `user_id` | `string` | Yes | Non-empty learner ID; drives state-preservation vs. reset on sync |
| `display_name` | `string` | Optional | Stored in `persona_extensions.display_name` |
| `native_language` | `string` | Optional | Default `"zh-CN"`; stored in `persona_extensions.native_language` |
| `baseline_exam` | `string` | Optional | Mapped to `english_level.baseline_exam` |
| `estimated_cefr` | `string` | Yes | Non-empty CEFR string -> `english_level.estimated_cefr` |
| `target_cefr` | `string` | Yes | Non-empty CEFR string -> `english_level.target_cefr` |
| `vocabulary_focus` | `string[]` | Optional | Mapped to `english_level.vocabulary_focus` |
| `work_role` | `string` | Conditional* | Mapped to `work_profile.role` |
| `work_domains` | `string[]` | Conditional* | Mapped to `work_profile.domains` |
| `work_contexts` | `string[]` | Optional | Mapped to `work_profile.typical_contexts` |
| `life_members` | `string[]` | Conditional* | Mapped to `life_profile.family` |
| `life_contexts` | `string[]` | Optional | Mapped to `life_profile.typical_contexts` |
| `art_style` | `string` | Optional | Default `"Studio Ghibli"` -> `content_preferences.art_style` |
| `panel_count` | `integer` | Yes | Positive integer (default `8`) -> `content_preferences.panel_count` |
| `tone` | `string[]` | Optional | Mapped to `content_preferences.tone` |
| `work_life_ratio` | `map<str,float>` | Yes | Keys `work`, `life`, `crossover`; non-negative, sum `1.0 ± 0.02` |
| `daily_quotas` | `map<str,int>` | Yes | Keys `words`, `phrases`, `patterns` positive ints (`> 0`), `review_callbacks >= 0` |
| `favorite_themes` | `string[]` | Optional | Mapped to `content_preferences.favorite_themes` |
| `avoid_themes` | `string[]` | Optional | Mapped to `content_preferences.avoid_themes` |
| `preferred_etymology_depth` | `string` | Optional | Default `"root_origin_and_cognates"` -> `learning_diagnostics.preferred_etymology_depth` |

*\*At least one of the work profile (`work_role` / `work_domains`) or life profile (`life_members` / `life_contexts`) must be non-empty.*

#### Optional Markdown Body Sections
Parsed by exact Level-2 (`##`) heading (HTML comments `<!-- ... -->` are stripped cleanly):

| Markdown Heading | Entry Format | Target in `persona_extensions` |
| --- | --- | --- |
| `## Cast Visual Anchors` | `- cast_id: purely visual character description` | `cast_visual_anchors` (`dict[str, str]`) |
| `## Comedic Metaphors & Spirits` | `- spirit_id: playful visual metaphor description` | `comedic_metaphors` (`dict[str, str]`) |
| `## Scenario Ideas & Personal Hooks` | `- concrete work/life quirk or story seed` | `scenario_hooks` (`list[str]`) |
| `## Extra Notes` | Free-form Markdown paragraph(s) | `extra_notes` (`string`) |

### JSON Persona Card Alternative (`.json`)
A `.json` Persona Card uses the exact same frontmatter keys at top level plus optional `cast_visual_anchors` (`object`), `comedic_metaphors` (`object`), `scenario_hooks` (`string[]`), and `extra_notes` (`string`).

#### Concrete Example (`profile/cards/alice.json` — Valid Third-Party Card)
```json
{
  "schema_version": "1.0.0",
  "card_id": "alice",
  "user_id": "alice_pediatrics",
  "display_name": "Dr. Alice",
  "native_language": "zh-CN",
  "baseline_exam": "IELTS 6.0 (3 years ago)",
  "estimated_cefr": "B1+",
  "target_cefr": "B2+/C1-active",
  "vocabulary_focus": [
    "idiomatic_spoken",
    "clinical_communication",
    "everyday_fitness_and_pets"
  ],
  "work_role": "Pediatrician",
  "work_domains": ["Outpatient Clinic", "Vaccination Counseling", "Medical Case Rounds"],
  "work_contexts": [
    "reassuring nervous parents with plain English",
    "morning ward handoffs and case discussions",
    "quick coffee breaks between clinic waves"
  ],
  "life_members": ["stubborn orange tabby cat", "weekend marathon running club"],
  "life_contexts": [
    "5 AM sunrise marathon training",
    "cat knocking stethoscope off the desk",
    "post-run brunch with teammates"
  ],
  "art_style": "Studio Ghibli",
  "panel_count": 8,
  "tone": ["humorous", "lively", "slightly_exaggerated", "uplifting"],
  "work_life_ratio": {
    "work": 0.4,
    "life": 0.4,
    "crossover": 0.2
  },
  "daily_quotas": {
    "words": 5,
    "phrases": 3,
    "patterns": 2,
    "review_callbacks": 2
  },
  "favorite_themes": ["heartwarming clinic moments", "marathon humor"],
  "avoid_themes": [],
  "preferred_etymology_depth": "root_origin_and_cognates",
  "cast_visual_anchors": {
    "protagonist": "29yo Chinese female pediatrician, high ponytail, crisp white lab coat over pastel knit top, warm reassuring smile, stethoscope around neck",
    "cat": "Plump fluffy orange tabby cat with mischievous wide green eyes sitting majestically on a stack of running magazines"
  },
  "comedic_metaphors": {
    "pager_sprite": "Tiny glowing blue bell-shaped spirit darting through hospital hallways ringing softly",
    "lactic_acid_gremlin": "Pudgy purple soot-sprite clinging dramatically to running shoes at kilometer 18"
  },
  "scenario_hooks": [
    "Explaining toddler fever care to anxious parents while feeling like a marathon pacer",
    "Trying to lace up running shoes while an orange cat guards the front door"
  ],
  "extra_notes": "Emphasize natural patient-friendly idioms and crisp spoken phrasing."
}
```

### `sync_persona_card.py` Merge, Auto-Sync & State-Preservation Semantics
1. **Card Resolution Order** (in `prepare_daily_brief.py` and `sync_persona_card.py`):
   - Explicit `--card <path>` CLI argument
   - Existing `profile/user_profile.json["active_card"]`
   - Default fallback `profile/cards/default.md`
2. **Automatic Hash Sync (`card_sha256`)**:
   - `sync_persona_card.py` computes the SHA-256 hex digest of the raw card bytes and stores both `active_card` (repo-relative path when inside `<REPO>`) and `card_sha256` inside `profile/user_profile.json`.
   - Every time `prepare_daily_brief.py` runs, if the resolved card exists and (`card_sha256` differs OR `--card` points to another file), it automatically runs the sync and emits `"card_synced": true` alongside `active_card`, `guides_status`, and `persona_extensions` in the daily brief.
3. **Dynamic Learning State Preservation vs. Reset**:
   - **Same `user_id` (without `--reset-learning-state`)**: Updates static persona/preference fields while **preserving** `card_confirmed`, `confirmed_at`, `english_level.difficulty_offset`, `learning_diagnostics.weak_patterns`, `learning_diagnostics.frequent_mistakes`, and `stats`.
   - **Different `user_id` OR `--reset-learning-state`**: Cleanly resets `card_confirmed: false`, `confirmed_at: null`, `difficulty_offset: 0.0`, empty `weak_patterns`/`frequent_mistakes`, zeroed `stats`, and reports `"learning_state_reset": true`.

---

## 3. Two-Layer Compiled Guides, Cast Sheet & Tiered Governance Contracts

### 3.1 Per-User Compiled Guides (`profile/guides/<user_id>/*.md`) & Master Cast Sheet
The Skill's own `references/ghibli-style-bible.md` and `references/pedagogy-etymology-guide.md` remain **100% user-agnostic meta-recipes**. During **Mode 0** (or whenever `guides_status` becomes `"missing"` / `"stale"`), the agent compiles two bespoke files per learner and generates their first-run **Master Cast Reference Sheet**:
- `profile/guides/<user_id>/visual_guide.md` (includes a ready-to-run `## Master Cast Sheet Prompt`)
- `profile/guides/<user_id>/pedagogy_guide.md`
- `assets/characters/<user_id>/cast_sheet.png` (`AspectRatio: "16:9"`, No-Text Studio Ghibli character lineup; validated for PNG/JPEG magic bytes & size `> 100` bytes)

Both Markdown guides MUST start with valid stdlib-parsable YAML frontmatter:
```yaml
---
schema_version: "1.0.0"
guide_type: "visual_guide"   # or "pedagogy_guide"
user_id: "default_user"
card_id: "default"
source_card_sha256: "<exact 64-char sha256 from profile/user_profile.json>"
confirmed_by_user: false     # stamped true by `manage_persona_updates.py confirm`
compiled_at: "2026-12-18T00:00:00Z"
---
```

#### `guides_status` & Cast Sheet Readiness (`manage_persona_updates.py check-guides`)
| `guides_status` | Meaning | `needs_guide_compilation` | `needs_user_confirmation` |
| --- | --- | --- | --- |
| `"missing"` | Either `visual_guide.md` or `pedagogy_guide.md` is absent | `true` | `true` |
| `"stale"` | Both exist, but at least one `source_card_sha256` != `user_profile.json["card_sha256"]` | `true` | `true` |
| `"unconfirmed"` | Both match `card_sha256`, but `card_confirmed` is `false` or a guide has `confirmed_by_user: false` | `false` | `true` |
| `"ready"` | Both match `card_sha256` AND `card_confirmed: true` AND both guides have `confirmed_by_user: true` | `false` | `false` |

In addition, `check-guides` and `prepare_daily_brief.py` report `cast_sheet_path`, `cast_sheet_exists`, `cast_sheet_locked`, and `needs_cast_sheet` (`not cast_sheet_exists`). `manage_persona_updates.py confirm` requires a valid `cast_sheet.png` by default (setting `cast_sheet_locked: true`) unless `--allow-missing-cast-sheet` is explicitly passed.

### 3.2 Tiered Governance (分级自治派) & Pending Queue (`profile/pending_persona_updates.json`)
Passive LLM inferences from daily feedback, user sentences, or agent memory are governed by a **Python-enforced two-tier boundary**:
- **Tier 1 (`tier1_soft`) — Auto-Tunable Soft Preferences**: `favorite_themes`, `avoid_themes`, `tone`, `work_life_ratio.*`, `daily_quotas.*`, `scenario_hooks`, `extra_notes`, `preferred_etymology_depth`. May be updated directly via `manage_persona_updates.py apply-auto` (or `interaction.json` `auto_soft_updates`), logged as `action: "auto_tune"` (`tier: "tier1_soft"`) in `persona_changelog.jsonl`, and transparently reported to the user (always reversible).
- **Tier 2 (`tier2_core`) — Approval-Required Core Facts**: `display_name`, `native_language`, `baseline_exam`, `estimated_cefr`, `target_cefr`, `vocabulary_focus`, `work_role`, `work_domains`, `work_contexts`, `life_members`, `life_contexts`, `art_style`, `panel_count`, `cast_visual_anchors.*`, `comedic_metaphors.*`. **`apply-auto` is HARD-BLOCKED by Python (exit 1)!** Passive LLM detections MUST call `manage_persona_updates.py propose` -> `profile/pending_persona_updates.json` (`status: "pending"`) and wait for explicit `review --approve` (or `interaction.json` `proposal_decisions`). Identical `(user_id, field_path, operation, normalized_proposed_value)` proposals already `"pending"` or `"rejected"` are deduplicated and skipped.
- *(Explicit user requests in chat or check-in may update either tier immediately via `apply-direct` / `persona_update_requests`.)*

#### Concrete Example (`profile/pending_persona_updates.json`)
```json
{
  "schema_version": "1.0.0",
  "updated_at": "2026-12-18T13:25:00Z",
  "proposals": [
    {
      "proposal_id": "P-0001",
      "user_id": "default_user",
      "detected_date": "2026-12-18",
      "created_at": "2026-12-18T13:25:00Z",
      "source": "user_sentence",
      "evidence_quote": "My team is kicking off a new PCIe Gen5 verification block next month.",
      "field_path": "work_domains",
      "operation": "add",
      "current_value": ["DMA", "Video", "Ethernet"],
      "proposed_value": "PCIe",
      "reason_zh": "用户在造句中提到团队下个月将启动新的 PCIe Gen5 验证模块，建议将 PCIe 加入工作领域。",
      "status": "pending",
      "reviewed_at": null,
      "review_note": ""
    }
  ]
}
```

### 3.3 Immutable Persona Audit Log (`profile/persona_changelog.jsonl`)
Append-only newline-delimited JSON (1 JSON object per line) written by `manage_persona_updates.py` for every `"confirm"`, `"apply_direct"`, `"approve_proposal"`, and `"auto_tune"` event (stamped with `"tier": "tier1_soft" | "tier2_core"` and `"evidence_quote"` on auto-tunes):

```json
{"timestamp": "2026-12-18T13:30:00Z", "user_id": "default_user", "card_path": "profile/cards/default.md", "action": "auto_tune", "tier": "tier1_soft", "source": "daily_feedback", "proposal_id": null, "evidence_quote": "最近想多看点轻松搞笑的带娃桥段", "field_path": "favorite_themes", "operation": "add", "before": [], "after": ["toddler bedtime humor"], "reason_zh": "用户反馈偏好轻松搞笑带娃题材，执行 Tier-1 软偏好自动微调", "card_sha256_after": "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08"}
```

### 3.4 Canonical Supported `field_path` Values & Governance Tiers (`manage_persona_updates.py`)
| Category | Supported `field_path` | Allowed `--op` | Governance Tier | Triggers `guides_need_refresh`? |
| --- | --- | --- | --- | --- |
| Frontmatter scalars (core) | `display_name`, `native_language`, `baseline_exam`, `estimated_cefr`, `target_cefr`, `work_role`, `art_style`, `panel_count` | `set` | `tier2_core` (propose) | Yes for `estimated_cefr`, `target_cefr`, `work_role`, `art_style`, `panel_count` |
| Frontmatter scalar (soft) | `preferred_etymology_depth` | `set` | `tier1_soft` (auto) | No |
| Frontmatter lists (core) | `vocabulary_focus`, `work_domains`, `work_contexts`, `life_members`, `life_contexts` | `set`, `add`, `remove` | `tier2_core` (propose) | Yes for `work_domains`, `work_contexts`, `life_members`, `life_contexts` |
| Frontmatter lists (soft) | `tone`, `favorite_themes`, `avoid_themes` | `set`, `add`, `remove` | `tier1_soft` (auto) | No |
| Frontmatter 1-level maps | `work_life_ratio.work`, `work_life_ratio.life`, `work_life_ratio.crossover`, `daily_quotas.words`, `daily_quotas.phrases`, `daily_quotas.patterns`, `daily_quotas.review_callbacks` | `set` | `tier1_soft` (auto) | No |
| Markdown map sections | `cast_visual_anchors.<cast_id>`, `comedic_metaphors.<spirit_id>` | `set`, `add`, `remove` | `tier2_core` (propose) | Yes |
| Markdown soft sections | `scenario_hooks`, `extra_notes` | `set`, `add`, `remove` | `tier1_soft` (auto) | Yes for `scenario_hooks` |

---

## 4. `profile/user_profile.json`

Runtime learner profile combining static fields synced from the active Persona Card (`active_card`, `card_sha256`, `card_confirmed`, `confirmed_at`, `cast_sheet_locked`, `guides`, `persona_extensions`) with dynamically evolving proficiency, diagnostics, and streaks. Strictly backward-compatible with `schema_version: "1.0.0"`.

### Field Specification

| Field Path | Type | Description / Constraints |
| --- | --- | --- |
| `schema_version` | `string` | `"1.0.0"` |
| `user_id` | `string` | Active learner ID synced from Persona Card (default `"default_user"`) |
| `updated_at` | `string` | ISO-8601 UTC timestamp |
| `active_card` | `string` | Repo-relative (or absolute) path to the synced Persona Card (e.g., `"profile/cards/default.md"`) |
| `card_sha256` | `string` | 64-char SHA-256 hex digest of the synced Persona Card file |
| `card_confirmed` | `boolean` | `false` on fresh init or `user_id` switch; stamped `true` by `manage_persona_updates.py confirm` |
| `confirmed_at` | `string \| null` | ISO-8601 UTC timestamp of latest confirmation (or `null`) |
| `cast_sheet_locked` | `boolean` | `false` initially or when `cast_visual_anchors`/`art_style` change; stamped `true` by `confirm` when `cast_sheet.png` is valid |
| `guides` | `object` | `{"visual_guide": "profile/guides/<user_id>/visual_guide.md", "pedagogy_guide": "profile/guides/<user_id>/pedagogy_guide.md", "cast_sheet": "assets/characters/<user_id>/cast_sheet.png"}` |
| `english_level.baseline_exam` | `string` | Learner's historical baseline (e.g., `"CET-6 ~480 (5 years ago)"`) |
| `english_level.estimated_cefr` | `string` | Current estimated CEFR level (e.g., `"B2-rusty"`) |
| `english_level.target_cefr` | `string` | Target active proficiency (e.g., `"B2+/C1-active"`) |
| `english_level.difficulty_offset` | `number` | Dynamic float in `[-1.0, +1.0]`, starts at `0.0`. Updated by `record_interaction.py`: `too_easy`: `+0.15`; `too_hard`: `-0.15`; `just_right`: gently drifts `0.05` toward `0.0` (snapping to `0.0` when `|offset| <= 0.05`); clamped to `[-1.0, +1.0]`. |
| `english_level.vocabulary_focus` | `string[]` | Priority registers/topics |
| `work_profile.role` | `string` | Learner's job role / study major |
| `work_profile.domains` | `string[]` | Core domains rotated generically by `prepare_daily_brief.py` |
| `work_profile.typical_contexts` | `string[]` | Recurring workplace/study scenarios |
| `life_profile.family` | `string[]` | Life cast members (family/friends/pets) rotated generically by `prepare_daily_brief.py` |
| `life_profile.typical_contexts` | `string[]` | Recurring everyday-life scenarios |
| `content_preferences.art_style` | `string` | Active comic art style (default `"Studio Ghibli"`) |
| `content_preferences.panel_count` | `integer` | Panel count per lesson (default `8`) |
| `content_preferences.tone` | `string[]` | Narrative mood tags |
| `content_preferences.work_life_ratio` | `object` | Target ratios summing to `1.0`: `{"work": 0.4, "life": 0.4, "crossover": 0.2}` |
| `content_preferences.daily_quotas` | `object` | Target counts: `{"words": 5, "phrases": 3, "patterns": 2, "review_callbacks": 2}` |
| `content_preferences.favorite_themes` | `string[]` | User-upvoted themes prioritized in future briefs |
| `content_preferences.avoid_themes` | `string[]` | Themes to exclude from generation |
| `learning_diagnostics.weak_patterns` | `string[]` | Active grammar/usage patterns needing reinforcement |
| `learning_diagnostics.frequent_mistakes` | `array` | Recurring `error_tags` / counts tracked from `interaction.json` |
| `learning_diagnostics.preferred_etymology_depth` | `string` | `"root_origin_and_cognates"` |
| `persona_extensions.display_name` | `string` | Friendly learner handle from card |
| `persona_extensions.native_language` | `string` | Learner L1 locale (e.g., `"zh-CN"`) |
| `persona_extensions.cast_visual_anchors` | `object` | Map of `cast_id -> visual description` from `## Cast Visual Anchors` |
| `persona_extensions.comedic_metaphors` | `object` | Map of `spirit_id -> visual metaphor` from `## Comedic Metaphors & Spirits` |
| `persona_extensions.scenario_hooks` | `string[]` | Personal story hooks from `## Scenario Ideas & Personal Hooks` |
| `persona_extensions.extra_notes` | `string` | Free-form agent guidance from `## Extra Notes` |
| `stats.total_lessons` | `integer` | Total registered lessons |
| `stats.total_interactions` | `integer` | Total recorded user check-ins |
| `stats.current_streak` | `integer` | Consecutive check-in days |
| `stats.last_lesson_date` | `string \| null` | Latest registered lesson `YYYY-MM-DD` |
| `stats.last_interaction_date` | `string \| null` | Latest recorded check-in `YYYY-MM-DD` |

### Concrete Example (`profile/user_profile.json`)
```json
{
  "schema_version": "1.0.0",
  "user_id": "default_user",
  "updated_at": "2026-12-18T00:00:00Z",
  "active_card": "profile/cards/default.md",
  "card_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
  "card_confirmed": false,
  "confirmed_at": null,
  "cast_sheet_locked": false,
  "guides": {
    "visual_guide": "profile/guides/default_user/visual_guide.md",
    "pedagogy_guide": "profile/guides/default_user/pedagogy_guide.md",
    "cast_sheet": "assets/characters/default_user/cast_sheet.png"
  },
  "english_level": {
    "baseline_exam": "CET-6 ~480 (5 years ago)",
    "estimated_cefr": "B2-rusty",
    "target_cefr": "B2+/C1-active",
    "difficulty_offset": 0.0,
    "vocabulary_focus": [
      "idiomatic_spoken",
      "ic_verification_workplace",
      "daily_family_expression"
    ]
  },
  "work_profile": {
    "role": "Digital IC Frontend Verification Engineer",
    "domains": ["DMA", "Video", "Ethernet"],
    "typical_contexts": [
      "UVM verification",
      "waveform debugging",
      "regression triage",
      "RTL designer sync",
      "coverage closure",
      "timing & backpressure issues"
    ]
  },
  "life_profile": {
    "family": [
      "3-year-old son",
      "wife (PhD candidate)",
      "mother (primary childcare helper)"
    ],
    "typical_contexts": [
      "toddler chaos & bedtime",
      "PhD spouse research & thesis talks",
      "grandma childcare & family meals",
      "work-life balance humor"
    ]
  },
  "content_preferences": {
    "art_style": "Studio Ghibli",
    "panel_count": 8,
    "tone": ["humorous", "lively", "slightly_exaggerated", "uplifting"],
    "work_life_ratio": {
      "work": 0.4,
      "life": 0.4,
      "crossover": 0.2
    },
    "daily_quotas": {
      "words": 5,
      "phrases": 3,
      "patterns": 2,
      "review_callbacks": 2
    },
    "favorite_themes": [],
    "avoid_themes": []
  },
  "learning_diagnostics": {
    "weak_patterns": [],
    "frequent_mistakes": [],
    "preferred_etymology_depth": "root_origin_and_cognates"
  },
  "persona_extensions": {
    "display_name": "IC Verification Dad",
    "native_language": "zh-CN",
    "cast_visual_anchors": {
      "protagonist": "32yo Chinese male IC verification engineer, short messy dark hair, olive hoodie, cozy dual-monitor desk",
      "wife": "31yo Chinese PhD candidate, loose bun, round glasses, oversized knit cardigan, ceramic coffee mug",
      "son": "3yo energetic Chinese toddler boy, fluffy round hair, bright curious eyes, yellow dinosaur t-shirt",
      "grandma": "60yo warm practical Chinese grandmother, neat short hair, cozy apron, calm humorous wisdom"
    },
    "comedic_metaphors": {
      "dma_gremlin": "Mischievous soot-sprite-like glowing creature riding a runaway conveyor belt of data orbs",
      "toddler_tornado": "Whimsical swirling mini-cloud of plush dinosaurs and crayons"
    },
    "scenario_hooks": [
      "Debugging toddler bedtime meltdowns like a DMA backpressure deadlock",
      "Comparing PhD wife's Reviewer #2 comments with late-night UVM regression triage"
    ],
    "extra_notes": "Keep stories humorous, lively, slightly exaggerated, and warmly uplifting."
  },
  "stats": {
    "total_lessons": 0,
    "total_interactions": 0,
    "current_streak": 0,
    "last_lesson_date": null,
    "last_interaction_date": null
  }
}
```

---

## 5. `data/vocab_bank.json`

Master spaced-repetition ledger tracking every taught word, phrase, and sentence pattern across all lessons.

### Field Specification (`items[]`)

| Field | Type | Description / Constraints |
| --- | --- | --- |
| `id` | `string` | Unique stable slug (`w_*`, `p_*`, `s_*`) |
| `type` | `string` | Enum: `"word" \| "phrase" \| "pattern"` |
| `term` | `string` | Canonical word, phrase, or pattern string |
| `phonetic` | `string` | IPA transcription for words (e.g., `"/ˈθrɒt.əl/"`); `""` for phrases/patterns |
| `pos` | `string` | Part of speech (`"v./n."`, `"adj."`, `"phrase"`, `"pattern"`) |
| `meaning_zh` | `string` | Concise Chinese gloss |
| `first_seen` | `string` | First lesson date `YYYY-MM-DD` |
| `last_seen` | `string` | Most recent lesson or review date `YYYY-MM-DD` |
| `lesson_dates` | `string[]` | Ordered list of unique lesson dates featuring this item |
| `status` | `string` | Enum: `"new" \| "learning" \| "fuzzy" \| "mastered"` |
| `ease_factor` | `number` | SM-2 ease factor, initialized at `2.5`, bounded `[1.3, 3.0]` |
| `interval_days` | `integer` | Days until next review, initialized at `1` |
| `repetitions` | `integer` | Consecutive successful recall count, initialized at `0` |
| `next_review_date` | `string` | `YYYY-MM-DD` computed as `last_date + interval_days` |
| `domain_tags` | `string[]` | Domain/context tags (e.g., `["DMA", "work", "toddler"]`) |

### Deterministic SM-2 Transition Rules
- **On initial registration (`validate_lesson.py --register`)**:
  - New item: `status="new"`, `ease_factor=2.5`, `interval_days=1`, `repetitions=0`, `next_review_date = lesson_date + 1 day`.
  - Review callback (`is_review: true`): updates `last_seen` and appends `lesson_date` to `lesson_dates` without erasing existing SRS progress.
- **On user interaction (`record_interaction.py`)**:
  - `"mastered"`: `status="mastered"`, `repetitions += 1`, `interval_days = max(30, int(interval_days * ease_factor))`, `ease_factor = min(3.0, ease_factor + 0.15)`.
  - `"known"`: `repetitions += 1`, `status = "mastered"` if `repetitions >= 3` else `"learning"`, `interval_days = 3` (rep 1) / `7` (rep 2) / `round(interval_days * ease_factor)` (rep >= 3), `ease_factor = min(3.0, ease_factor + 0.05)`.
  - `"fuzzy"`: `status="fuzzy"`, `interval_days = 1`, `ease_factor = max(1.3, ease_factor - 0.15)`.
  - `"unfamiliar"`: `status="learning"`, `repetitions = 0`, `interval_days = 1`, `ease_factor = max(1.3, ease_factor - 0.25)`.
  - Recompute `next_review_date = interaction_date + interval_days`.

### Concrete Example (`data/vocab_bank.json` — Post-Interaction Snapshot)
```json
{
  "schema_version": "1.0.0",
  "updated_at": "2026-12-18T13:20:00Z",
  "items": [
    {
      "id": "w_throttle",
      "type": "word",
      "term": "throttle",
      "phonetic": "/ˈθrɒt.əl/",
      "pos": "v./n.",
      "meaning_zh": "限流；节流；抑制（速度/流量）",
      "first_seen": "2026-12-18",
      "last_seen": "2026-12-18",
      "lesson_dates": ["2026-12-18"],
      "status": "learning",
      "ease_factor": 2.55,
      "interval_days": 3,
      "repetitions": 1,
      "next_review_date": "2026-12-21",
      "domain_tags": ["DMA", "3-year-old son", "mother (primary childcare helper)"]
    },
    {
      "id": "p_bear_the_brunt",
      "type": "phrase",
      "term": "bear the brunt of",
      "phonetic": "",
      "pos": "phrase",
      "meaning_zh": "首当其冲；承受……的主要冲击",
      "first_seen": "2026-12-18",
      "last_seen": "2026-12-18",
      "lesson_dates": ["2026-12-18"],
      "status": "fuzzy",
      "ease_factor": 2.35,
      "interval_days": 1,
      "repetitions": 0,
      "next_review_date": "2026-12-19",
      "domain_tags": ["DMA", "3-year-old son", "mother (primary childcare helper)"]
    },
    {
      "id": "s_no_sooner_than",
      "type": "pattern",
      "term": "No sooner had S + V-ed ... than + S2 + V2-ed ...",
      "phonetic": "",
      "pos": "pattern",
      "meaning_zh": "表达“一……就……”，带有“刚松一口气、下一秒就来事儿”的喜剧/戏剧节奏感",
      "first_seen": "2026-12-18",
      "last_seen": "2026-12-18",
      "lesson_dates": ["2026-12-18"],
      "status": "learning",
      "ease_factor": 2.55,
      "interval_days": 3,
      "repetitions": 1,
      "next_review_date": "2026-12-21",
      "domain_tags": ["DMA", "3-year-old son", "mother (primary childcare helper)"]
    }
  ]
}
```

---

## 6. `data/lessons_index.json`

Chronological catalog of all registered lessons, used by `prepare_daily_brief.py` (for category/domain rotation) and `aggregate_corpus.py`.

### Field Specification (`lessons[]`)

| Field | Type | Description |
| --- | --- | --- |
| `date` | `string` | Lesson date `YYYY-MM-DD` (unique primary key) |
| `lesson_id` | `string` | `"lesson-YYYY-MM-DD"` |
| `title_en` | `string` | English comic title |
| `title_zh` | `string` | Chinese comic title |
| `category` | `string` | Enum: `"work" \| "life" \| "crossover"` |
| `domains` | `string[]` | Covered domains (e.g., `["DMA", "3-year-old son"]`) |
| `panel_count` | `integer` | `8` |
| `target_counts` | `object` | `{"words": int, "phrases": int, "patterns": int, "reviews": int}` |
| `interaction_recorded` | `boolean` | `false` on registration; `true` after `record_interaction.py` |
| `difficulty_rating` | `string \| null` | `null` initially; `"too_easy" \| "just_right" \| "too_hard"` after check-in |
| `path` | `string` | Relative path from repo root (e.g., `"lessons/2026-12-18"`) |

### Concrete Example (`data/lessons_index.json`)
*(Matches the minimal 3-target example below; full daily lessons follow `daily_quotas`: 5 words, 3 phrases, 2 patterns.)*
```json
{
  "schema_version": "1.0.0",
  "updated_at": "2026-12-18T13:20:00Z",
  "lessons": [
    {
      "date": "2026-12-18",
      "lesson_id": "lesson-2026-12-18",
      "title_en": "Backpressure at Bedtime",
      "title_zh": "睡前背压危机",
      "category": "crossover",
      "domains": ["DMA", "3-year-old son", "mother (primary childcare helper)"],
      "panel_count": 8,
      "target_counts": {
        "words": 1,
        "phrases": 1,
        "patterns": 1,
        "reviews": 0
      },
      "interaction_recorded": true,
      "difficulty_rating": "just_right",
      "path": "lessons/2026-12-18"
    }
  ]
}
```

---

## 7. `lessons/YYYY-MM-DD/lesson.json` (Single Source of Truth)

Every daily lesson starts as `lesson.json`. `lesson.md`, `notes.md`, and `interaction_template.json` are derived deterministically from this file via `render_lesson_md.py`.

### Top-Level Fields

| Field | Type | Description / Constraints |
| --- | --- | --- |
| `schema_version` | `string` | `"1.0.0"` |
| `lesson_id` | `string` | Must equal `"lesson-" + date` |
| `date` | `string` | `YYYY-MM-DD` matching directory name |
| `title_en` | `string` | Punchy English episode title |
| `title_zh` | `string` | Matching lively Chinese title |
| `category` | `string` | Enum: `"work" \| "life" \| "crossover"` |
| `domains` | `string[]` | Specific work/life domains featured |
| `difficulty_cefr` | `string` | Target level string calibrated to active Persona Card (e.g., `"B2+"`, `"B2+/C1"`) |
| `tone_tags` | `string[]` | e.g., `["humorous", "lively", "slightly_exaggerated", "uplifting"]` |
| `art_style` | `string` | Matches `profile.content_preferences.art_style` (default `"Studio Ghibli"`, validated case-insensitively) |
| `cast` | `string[]` | Cast IDs resolved from `persona_extensions.cast_visual_anchors` / `comedic_metaphors` or `ghibli-style-bible.md` |
| `scenario_summary_zh` | `string` | 1–3 sentence synopsis of the comic story |
| `panels` | `Panel[]` | Exactly `profile.content_preferences.panel_count` items (default `8`), `panel_number` `1..N` |
| `vocabulary` | `VocabItem[]` | Target words (default 5 + optional review callbacks) |
| `phrases` | `PhraseItem[]` | Target phrases/collocations (default 3 + optional review callbacks) |
| `sentence_patterns` | `PatternItem[]` | Target sentence patterns (default 2 + optional review callbacks) |
| `daily_checkin_prompts` | `CheckinPrompt[]` | 3 interactive prompts (`comprehension`, `sentence_making`, `self_rating`) |

### Nested Object Specifications

#### `panels[]` (8 items)
| Field | Type | Constraints |
| --- | --- | --- |
| `panel_number` | `integer` | Strictly `1` through `8` in order |
| `image_file` | `string` | Strictly `"images/panel_01.png"` .. `"images/panel_08.png"` |
| `scene_description_en` | `string` | Brief narrative description of visual action & beat |
| `image_prompt` | `string` | Full Studio Ghibli prompt with explicit No-Text constraint; zero `TODO`/`TBD` placeholders |
| `narration_en` | `string` | Optional scene caption in English (may be `""` if dialogue-only) |
| `narration_zh` | `string` | Chinese translation of `narration_en` |
| `dialogues` | `Dialogue[]` | `[{ "speaker": string, "en": string, "zh": string, "target_ids": string[] }]` |

#### `vocabulary[]`
| Field | Type | Constraints |
| --- | --- | --- |
| `id` | `string` | Unique `w_<slug>` |
| `term` | `string` | Headword / base lemma |
| `phonetic` | `string` | IPA transcription |
| `pos` | `string` | Part of speech (`"v."`, `"n."`, `"adj."`, `"v./n."`, etc.) |
| `cefr` | `string` | `"B2"`, `"B2+"`, or `"C1"` |
| `is_review` | `boolean` | `true` if pulled from SRS `review_callbacks`; `false` if newly introduced |
| `meaning_zh` | `string` | Accurate Chinese meaning(s) in context |
| `meaning_en` | `string` | Clear English learner definition |
| `roots` | `RootPart[]` | Non-empty list: `[{ "part": string, "meaning": string }]` |
| `etymology` | `string` | Verified linguistic/historical origin (never fabricated folk etymology) |
| `memory_hook` | `string` | Vivid mental image connecting root/origin to IC work or family life |
| `derivatives` | `Derivative[]` | Non-empty list (3–4 items): `[{ "word": string, "pos": string, "meaning_zh": string }]` |
| `nuance_compare` | `string` | Contrast against familiar CET-6/CET-4 near-synonyms |
| `panel_numbers` | `integer[]` | Exact panel numbers where `id` appears in `dialogues[].target_ids` |
| `extra_examples` | `Example[]` | Non-empty list (1–2 items): `[{ "en": string, "zh": string, "context": string }]` |

#### `phrases[]`
| Field | Type | Constraints |
| --- | --- | --- |
| `id` | `string` | Unique `p_<slug>` |
| `term` | `string` | Idiomatic phrase or collocation |
| `is_review` | `boolean` | `true` if SRS review callback |
| `meaning_zh` | `string` | Contextual Chinese gloss |
| `literal_vs_idiomatic` | `string` | Contrast between literal word-by-word imagery and idiomatic meaning |
| `etymology_or_origin` | `string` | Historical/metaphorical origin of the phrase |
| `memory_hook` | `string` | Memorable link to learner's world |
| `register` | `string` | e.g., `"spoken / workplace informal"`, `"neutral"`, `"colloquial"` |
| `synonyms_or_variants` | `string[]` | Close native alternatives |
| `panel_numbers` | `integer[]` | Exact panel numbers where `id` appears in `dialogues[].target_ids` |
| `extra_examples` | `Example[]` | `[{ "en": string, "zh": string, "context": string }]` |

#### `sentence_patterns[]`
| Field | Type | Constraints |
| --- | --- | --- |
| `id` | `string` | Unique `s_<slug>` |
| `pattern` | `string` | Reusable syntactic frame (e.g., `"No sooner had S + V-ed ... than ..."`) |
| `is_review` | `boolean` | `true` if SRS review callback |
| `function_zh` | `string` | Pragmatic function in Chinese |
| `structure_breakdown` | `string` | Slot-by-slot grammatical breakdown |
| `usage_notes` | `string` | Register, emphasis, and native usage nuance |
| `common_pitfalls_zh` | `string` | Real Chinglish / CET-6 interference traps to avoid |
| `panel_numbers` | `integer[]` | Exact panel numbers where `id` appears in `dialogues[].target_ids` |
| `extra_examples` | `Example[]` | `[{ "en": string, "zh": string, "context": string }]` |

#### `daily_checkin_prompts[]`
| Field | Type | Constraints |
| --- | --- | --- |
| `prompt_id` | `string` | Unique ID within lesson (e.g., `"chk_01_comprehension"`) |
| `type` | `string` | Enum: `"comprehension" \| "sentence_making" \| "self_rating"` |
| `prompt_zh` | `string` | Friendly Chinese prompt text |
| `prompt_en` | `string` | English prompt / cue |
| `target_ids` | `string[]` | Target item IDs exercised by this prompt |

### Concrete Example (`lessons/2026-12-18/lesson.json` — Complete 8-Panel Valid Example)
*(This concrete example passes `render_lesson_md.py` and `validate_lesson.py --allow-missing-images --register` out of the box. Production daily lessons scale `vocabulary` to 5+, `phrases` to 3+, and `sentence_patterns` to 2+ per `daily_quotas`.)*

```json
{
  "schema_version": "1.0.0",
  "lesson_id": "lesson-2026-12-18",
  "date": "2026-12-18",
  "title_en": "Backpressure at Bedtime",
  "title_zh": "睡前背压危机",
  "category": "crossover",
  "domains": ["DMA", "3-year-old son", "mother (primary childcare helper)"],
  "difficulty_cefr": "B2+",
  "tone_tags": ["humorous", "lively", "slightly_exaggerated", "uplifting"],
  "art_style": "Studio Ghibli",
  "cast": ["protagonist", "son", "grandma", "wife", "dma_gremlin", "toddler_tornado"],
  "scenario_summary_zh": "周五刚解完一个 DMA 背压死锁，回家又撞上三岁儿子花式拖延睡觉；老妈一句话像硬件仲裁器一样化解僵局。",
  "panels": [
    {
      "panel_number": 1,
      "image_file": "images/panel_01.png",
      "scene_description_en": "Wide cozy sunset view of protagonist leaving his dual-monitor IC verification desk feeling triumphant.",
      "image_prompt": "Studio Ghibli hand-painted anime illustration, soft watercolor and gouache background, warm golden-hour office lighting, a 32-year-old Chinese male IC verification engineer in an olive hoodie stretching happily beside dual waveform monitors showing abstract glowing green signal lines and a ceramic coffee mug, lush potted plant on windowsill, cozy desk clutter, fine ink outlines, pure visual illustration with zero text, no speech bubbles, no captions, no watermarks",
      "narration_en": "Friday, 6:15 PM. After five hours of waveform debugging, the DMA regression finally turned green.",
      "narration_zh": "周五傍晚 6:15。盯了五个小时波形后，DMA 回归测试终于全绿。",
      "dialogues": [
        {
          "speaker": "protagonist",
          "en": "I finally managed to throttle the runaway burst before the weekend!",
          "zh": "总算赶在周末前把这个失控的突发传输给限流治住了！",
          "target_ids": ["w_throttle"]
        }
      ]
    },
    {
      "panel_number": 2,
      "image_file": "images/panel_02.png",
      "scene_description_en": "Opening the apartment door to find a whimsical swirling cloud of toy dinosaurs and a beaming toddler.",
      "image_prompt": "Studio Ghibli hand-painted anime illustration, warm indoor evening lighting, same 32-year-old Chinese engineer in olive hoodie stepping through apartment doorway in comedic shock as an energetic 3-year-old Chinese toddler boy in a yellow dinosaur t-shirt sprints forward with plush dinosaurs, warm wooden living room, watercolor textures, zero text, no speech bubbles, no captions, no watermarks",
      "narration_en": "Peace at home, however, has a much shorter latency.",
      "narration_zh": "不过家里的宁静，延迟可短多了。",
      "dialogues": [
        {
          "speaker": "protagonist",
          "en": "No sooner had I kicked off my shoes than the bedtime negotiation began.",
          "zh": "我鞋还没来得及踢掉，睡前谈判就已经开打了。",
          "target_ids": ["s_no_sooner_than"]
        },
        {
          "speaker": "grandma",
          "en": "Welcome back—I've been bearing the brunt of his dinosaur stories since five!",
          "zh": "回来啦——从五点起我就一直首当其冲听他讲恐龙故事呢！",
          "target_ids": ["p_bear_the_brunt"]
        }
      ]
    },
    {
      "panel_number": 3,
      "image_file": "images/panel_03.png",
      "scene_description_en": "The toddler stacks five picture books onto dad's lap while negotiating enthusiastically.",
      "image_prompt": "Studio Ghibli hand-painted anime illustration, cozy sunlit-lamp living room, same 32-year-old Chinese engineer sitting cross-legged on a woven rug while the same 3-year-old boy in yellow dinosaur t-shirt piles colorful picture books onto his lap with sparkling eyes, expressive anime-adjacent humor, gouache brushwork, pure visual art with zero text, no speech bubbles, no watermarks",
      "narration_en": "Every bedtime request arrived in an unthrottled back-to-back burst.",
      "narration_zh": "每一条睡前要求都像不限流的背靠背突发传输一样涌来。",
      "dialogues": [
        {
          "speaker": "son",
          "en": "Daddy, one T-Rex story, one warm milk, and one piggyback tour of the hallway!",
          "zh": "爸爸，要一个霸王龙故事、一杯热牛奶，还要骑大马巡视走廊！",
          "target_ids": []
        },
        {
          "speaker": "protagonist",
          "en": "Whoa, slow down—my evening buffer is already at 99%!",
          "zh": "哇，慢点慢点——我今晚的缓存已经飙到 99% 啦！",
          "target_ids": []
        }
      ]
    },
    {
      "panel_number": 4,
      "image_file": "images/panel_04.png",
      "scene_description_en": "Comedic Ghibli exaggeration: a tiny soot-sprite DMA gremlin rides a glowing toy train while a whimsical toddler tornado swirls crayons and plush dinosaurs around dad.",
      "image_prompt": "Studio Ghibli whimsical comedic fantasy illustration, soft watercolor and glowing pastel particles, exaggerated anime panic expression on the 32-year-old Chinese engineer as a mischievous soot-sprite-like glowing DMA gremlin rides a miniature glowing conveyor belt of light orbs beside a playful swirling mini-cloud of plush dinosaurs and crayons, lively motion lines, zero text, no speech bubbles, no watermarks",
      "narration_en": "In his head, the living room looked suspiciously like a deadlocked AXI bus.",
      "narration_zh": "在他脑海里，客厅怎么看怎么像一条彻底死锁的 AXI 总线。",
      "dialogues": [
        {
          "speaker": "protagonist",
          "en": "Wait—I escaped the DMA gremlin at work just to hit full backpressure at home!",
          "zh": "等等——我刚在公司逃离 DMA 小怪，回家就撞上了全链路背压！",
          "target_ids": []
        }
      ]
    },
    {
      "panel_number": 5,
      "image_file": "images/panel_05.png",
      "scene_description_en": "PhD-candidate wife peeks out from the study doorway holding a ceramic coffee mug and grinning knowingly.",
      "image_prompt": "Studio Ghibli hand-painted anime illustration, warm domestic hallway lighting, a 31-year-old Chinese woman in an oversized knit cardigan with hair in a loose bun and round glasses peeking playfully out of a cozy study lined with bookshelves and a glowing laptop, holding a warm ceramic mug, amused encouraging smile, soft gouache textures, zero text, no speech bubbles, no watermarks",
      "narration_en": "Meanwhile, from the thesis fortress down the hall, reinforcements offered moral commentary.",
      "narration_zh": "与此同时，走廊尽头的论文堡垒里传来了精神支援。",
      "dialogues": [
        {
          "speaker": "wife",
          "en": "Reviewer #2 just gave me three pages of comments—so technically, we're both debugging tonight!",
          "zh": "审稿人二号刚给我发了三页修改意见——严格来说，咱俩今晚都在 debug！",
          "target_ids": []
        }
      ]
    },
    {
      "panel_number": 6,
      "image_file": "images/panel_06.png",
      "scene_description_en": "Grandma steps in calmly with two warm sliced apples and a wooden sand timer, beaming like a serene hardware arbiter.",
      "image_prompt": "Studio Ghibli hand-painted anime illustration, warm amber kitchen-to-living-room glow, a kind 60-year-old Chinese grandmother in a cozy patterned apron with neat short hair stepping forward calmly holding a small wooden sand timer and a plate of sliced apples, gentle confident smile, peaceful comedic aura, lush watercolor detail, zero text, no speech bubbles, no watermarks",
      "narration_en": "Then Grandma stepped forward—the household's undefeated round-robin arbiter.",
      "narration_zh": "就在这时，奶奶稳步登场——全家战无不胜的轮询仲裁器。",
      "dialogues": [
        {
          "speaker": "grandma",
          "en": "Easy fix: one sand-timer story with Daddy, then the little dinosaur parks in his cave!",
          "zh": "好办：跟爸爸听一个沙漏时间的故事，然后小恐龙准时回山洞睡觉！",
          "target_ids": []
        }
      ]
    },
    {
      "panel_number": 7,
      "image_file": "images/panel_07.png",
      "scene_description_en": "The toddler gasps in delight at the sparkling sand timer and happily climbs into bed clutching his plush dinosaur while dad opens one book.",
      "image_prompt": "Studio Ghibli hand-painted anime illustration, soft warm bedside lamp lighting, the 3-year-old Chinese boy in dinosaur pajamas happily climbing under a patchwork quilt hugging a green plush dinosaur while watching the glowing wooden sand timer on the nightstand, his 32-year-old dad smiling warmly holding one picture book, peaceful painterly brushwork, zero text, no speech bubbles, no watermarks",
      "narration_en": "Against Grandma's priority scheduling, resistance collapsed in under ten seconds.",
      "narration_zh": "在奶奶的优先级调度面前，抵抗不到十秒就彻底瓦解了。",
      "dialogues": [
        {
          "speaker": "son",
          "en": "Deal! When the golden sand runs out, even T-Rex goes to sleep!",
          "zh": "成交！等金色沙子漏完，连霸王龙也要乖乖睡觉！",
          "target_ids": []
        }
      ]
    },
    {
      "panel_number": 8,
      "image_file": "images/panel_08.png",
      "scene_description_en": "Warm uplifting epilogue: protagonist and wife clink warm tea mugs by the quiet moonlight window while grandma smiles softly in the cozy living room.",
      "image_prompt": "Studio Ghibli hand-painted anime epilogue scene, serene blue moonlight outside the apartment window contrasting with warm golden indoor lamp glow, the 32-year-old Chinese engineer in olive hoodie and his 31-year-old PhD wife in oversized cardigan clinking steaming ceramic mugs happily at the wooden dining table while the grandmother smiles warmly in the cozy background, uplifting heartfelt Miyazaki atmosphere, watercolor and gouache, zero text, no speech bubbles, no watermarks",
      "narration_en": "By 9:00 PM, every pipeline in the apartment was finally clear—and the weekend felt wide open.",
      "narration_zh": "晚上九点，屋里所有的流水线终于全线畅通——周末也显得格外舒心。",
      "dialogues": [
        {
          "speaker": "protagonist",
          "en": "Coverage closed at work, bedtime closed at home—cheers to Grandma's arbitration logic!",
          "zh": "公司覆盖率收工，家里哄睡也收工——敬奶奶的无敌仲裁逻辑！",
          "target_ids": []
        },
        {
          "speaker": "wife",
          "en": "Cheers! Tomorrow we'll tackle Reviewer #2 with that exact same calm.",
          "zh": "干杯！明天咱就用这份从容去搞定审稿人二号。",
          "target_ids": []
        }
      ]
    }
  ],
  "vocabulary": [
    {
      "id": "w_throttle",
      "term": "throttle",
      "phonetic": "/ˈθrɒt.əl/",
      "pos": "v./n.",
      "cefr": "B2+",
      "is_review": false,
      "meaning_zh": "限流；节流；抑制（流量/速率）",
      "meaning_en": "To deliberately control or restrict the flow, speed, or bandwidth of something.",
      "roots": [
        { "part": "throat", "meaning": "喉咙（古英语 þrote，词源核心意象为掐住咽喉/收窄通道）" },
        { "part": "-le", "meaning": "表反复或工具性动作的动词/名词后缀" }
      ],
      "etymology": "源于中古英语 throtel（喉管、气管），与 throat 同源。最初指“掐住喉咙”，工业革命后引申为蒸汽机/发动机的“节流阀”，现代工程与计算领域高频用于表示“限流、降频、反压限速”。",
      "memory_hook": "想象 DMA 总线上冲过来一群数据小怪，你轻轻拧紧“喉咙阀门（throttle）”，带宽瞬间从洪峰变溪流——既不丢包也不死锁。",
      "derivatives": [
        { "word": "throttling", "pos": "n.", "meaning_zh": "限流机制；热降频（如 thermal throttling）" },
        { "word": "full-throttle", "pos": "adj./adv.", "meaning_zh": "全速地；全力以赴地" },
        { "word": "unthrottled", "pos": "adj.", "meaning_zh": "未受限流的；全速放行的" }
      ],
      "nuance_compare": "相较于 CET-6 常见的 slow down 或 limit，throttle 更精准地道，特指通过阀门/流控机制有意识地“压低吞吐率或速率”（工程文档和地道口语都极常用，如 throttle the DMA burst / throttle API requests）。",
      "panel_numbers": [1],
      "extra_examples": [
        {
          "en": "When the downstream FIFO fills up, the arbiter has to throttle incoming DMA bursts.",
          "zh": "当下游 FIFO 满载时，仲裁器必须对传入的 DMA 突发请求进行限流。",
          "context": "IC Verification (DMA)"
        },
        {
          "en": "We tried to throttle his sugar intake after 7 PM, with mixed results.",
          "zh": "我们试图在晚上七点后限制他的糖分摄入，但效果喜忧参半。",
          "context": "Family Life"
        }
      ]
    }
  ],
  "phrases": [
    {
      "id": "p_bear_the_brunt",
      "term": "bear the brunt of",
      "is_review": false,
      "meaning_zh": "首当其冲；承受……的主要压力或冲击",
      "literal_vs_idiomatic": "字面意思是“扛住最猛烈的一击（brunt）”；引申指在困难、投诉、负载或混乱中“首当其冲、扛下最大那份压力”。",
      "etymology_or_origin": "brunt 源于 14 世纪中古英语，原指战场上的“猛烈冲击、突袭锋芒”（与古诺尔斯语 bruna 疾冲有关），后固定搭配 bear（承受）构成经典习语。",
      "memory_hook": "家里三岁“小旋风”发功时，白天主力带娃的奶奶往往 bear the brunt of the chaos；芯片里缓存最小的模块则 bear the brunt of backpressure。",
      "register": "neutral / idiomatic spoken & written",
      "synonyms_or_variants": ["take the heat for", "absorb the worst of", "shoulder the burden of"],
      "panel_numbers": [2],
      "extra_examples": [
        {
          "en": "The Ethernet MAC buffer bore the brunt of the sudden traffic spike.",
          "zh": "以太网 MAC 缓冲区首当其冲承受了这波突发流量高峰。",
          "context": "IC Verification (Ethernet)"
        }
      ]
    }
  ],
  "sentence_patterns": [
    {
      "id": "s_no_sooner_than",
      "pattern": "No sooner had S + V-ed ... than + S2 + V2-ed ...",
      "is_review": false,
      "function_zh": "表达“一……就……”，带有“刚松一口气、下一秒就来事儿”的喜剧/戏剧节奏感",
      "structure_breakdown": "No sooner（否定副词前置触发部分倒装）+ had + 主语 + 过去分词 + than + 主语2 + 一般过去时",
      "usage_notes": "比普通 as soon as 更有画面感和幽默反差，非常适合讲 debug 踩坑和带娃名场面。",
      "common_pitfalls_zh": "两大高频中式踩坑：① 把 than 误写成 when（正确配对：No sooner ... than ...；Hardly/Scarcely ... when ...）；② 忘记把 had 提到主语前进行倒装（错：No sooner I had kicked off...）。",
      "panel_numbers": [2],
      "extra_examples": [
        {
          "en": "No sooner had the nightly regression passed than RTL pushed a last-minute fix.",
          "zh": "夜间回归测试刚一通过，RTL 那边就推了个临时修改上来。",
          "context": "IC Verification"
        }
      ]
    }
  ],
  "daily_checkin_prompts": [
    {
      "prompt_id": "chk_01_comprehension",
      "type": "comprehension",
      "prompt_zh": "今天故事里 Grandma 说的 'bear the brunt of'，如果换到你的日常工作中，哪个模块或环节最常 bear the brunt？用一句话聊聊！",
      "prompt_en": "In your own workflow, which block or teammate usually bears the brunt of last-minute changes?",
      "target_ids": ["p_bear_the_brunt"]
    },
    {
      "prompt_id": "chk_02_sentence",
      "type": "sentence_making",
      "prompt_zh": "选 1 个今天的句型或词（比如 `No sooner had ... than ...` 或 `throttle`），结合你这周的工作或带娃瞬间造 1 个英文句子！",
      "prompt_en": "Write 1 original sentence using 'No sooner had ... than ...' or 'throttle' from your week.",
      "target_ids": ["s_no_sooner_than", "w_throttle"]
    },
    {
      "prompt_id": "chk_03_rating",
      "type": "self_rating",
      "prompt_zh": "快速打卡：今天难度如何（太简单 / 刚好 / 偏难）？趣味度 1-5 分？哪些词句你觉得模糊（fuzzy）或不熟（unfamiliar）？",
      "prompt_en": "Rate today's difficulty (too_easy / just_right / too_hard), enjoyment (1-5), and flag any fuzzy or unfamiliar items.",
      "target_ids": ["w_throttle", "p_bear_the_brunt", "s_no_sooner_than"]
    }
  ]
}
```

---

## 8. `lessons/YYYY-MM-DD/interaction.json` & `interaction_template.json`

`render_lesson_md.py` generates `interaction_template.json` pre-filled with every target item from `lesson.json` (including empty `"persona_update_requests": []`, `"auto_soft_updates": []`, and `"proposal_decisions": []` arrays). After the user sends a casual 1-sentence natural-language check-in in Mode B (the user never writes JSON!), the agent writes `interaction.json`, and `record_interaction.py` validates it, executes SRS + profile evolution, processes any optional `persona_update_requests`, `auto_soft_updates` (Tier-1 hard-gated), and `proposal_decisions` idempotently, writes `profile_adjustments_applied`, and renders `interaction.md`.

### Field Specification

| Field | Type | Description / Constraints |
| --- | --- | --- |
| `schema_version` | `string` | `"1.0.0"` |
| `lesson_id` | `string` | `"lesson-YYYY-MM-DD"` |
| `date` | `string` | `YYYY-MM-DD` |
| `recorded_at` | `string` | ISO-8601 UTC timestamp |
| `difficulty_rating` | `string` | Enum: `"too_easy" \| "just_right" \| "too_hard"` |
| `enjoyment_rating` | `integer` | Integer `1` through `5` |
| `humor_feedback` | `string` | Free-text summary of what landed well or felt flat |
| `item_ratings` | `ItemRating[]` | `[{ "id": str, "term": str, "type": "word"\|"phrase"\|"pattern", "status": "known"\|"fuzzy"\|"unfamiliar"\|"mastered" }]` |
| `user_sentences` | `UserSentence[]` | `[{ "prompt_id": str, "target_ids": str[], "user_text": str, "agent_feedback_zh": str, "corrected_en": str, "error_tags": str[] }]` |
| `free_notes` | `string` | Any extra learner comments or theme requests |
| `persona_update_requests` | `PersonaRequest[]` | Optional (default `[]`, backward-compatible): explicit user updates (any tier) `[{ "field_path": str, "operation": "set"\|"add"\|"remove", "value": any, "reason_zh": str }]` |
| `auto_soft_updates` | `AutoSoftUpdate[]` | Optional (default `[]`, backward-compatible): Tier-1 soft preference auto-tunes (Python hard-blocks Tier-2 fields!) `[{ "field_path": str, "operation": "set"\|"add"\|"remove", "value": any, "source": "daily_feedback"\|"user_sentence"\|"agent_memory", "evidence_quote": str, "reason_zh": str }]` |
| `proposal_decisions` | `ProposalDecision[]` | Optional (default `[]`, backward-compatible): user decisions on pending Tier-2 proposals `[{ "proposal_id": str, "decision": "approve"\|"reject", "edited_value": any \| null, "note": str }]` |
| `profile_adjustments_applied` | `object` | Populated/overwritten by `record_interaction.py` recording exact `difficulty_offset` delta, streak update, SRS summary, mistake tags, and applied `persona_updates_applied` / `auto_soft_updates_applied` / `proposals_reviewed` |

### Standardized `error_tags` Taxonomy
Use consistent snake_case tags so `profile/user_profile.json` diagnostics and `learning_stats.json` aggregate cleanly:
- `preposition_slip` — wrong or missing preposition (e.g., `discuss about`, `married with`)
- `article_missing` — omitted/extra `a`/`an`/`the`
- `tense_mismatch` — inconsistent past/present/perfect tense or failed inversion
- `chinglish_collocation` — literal Chinese-to-English verb-noun pairing (e.g., `open the light`, `very like`)
- `word_order` — misplaced adverbial or clause inversion error
- `subject_verb_agreement` — singular/plural verb mismatch
- `register_mismatch` — overly stiff textbook wording in casual speech, or vice versa

### Concrete Example (`lessons/2026-12-18/interaction.json`)
```json
{
  "schema_version": "1.0.0",
  "lesson_id": "lesson-2026-12-18",
  "date": "2026-12-18",
  "recorded_at": "2026-12-18T13:20:00Z",
  "difficulty_rating": "just_right",
  "enjoyment_rating": 5,
  "humor_feedback": "Loved the DMA backpressure vs toddler bedtime crossover—grandma as hardware arbiter was spot on!",
  "item_ratings": [
    {
      "id": "w_throttle",
      "term": "throttle",
      "type": "word",
      "status": "known"
    },
    {
      "id": "p_bear_the_brunt",
      "term": "bear the brunt of",
      "type": "phrase",
      "status": "fuzzy"
    },
    {
      "id": "s_no_sooner_than",
      "term": "No sooner had S + V-ed ... than + S2 + V2-ed ...",
      "type": "pattern",
      "status": "known"
    }
  ],
  "user_sentences": [
    {
      "prompt_id": "chk_02_sentence",
      "target_ids": ["s_no_sooner_than"],
      "user_text": "No sooner I had fixed the DMA bug when my son shouted for another bedtime story.",
      "agent_feedback_zh": "场景超级有画面感！注意两个细节：① No sooner 放句首时 had 要倒装到主语前（had I fixed）；② No sooner 固定搭配 than（而不是 when）。",
      "corrected_en": "No sooner had I fixed the DMA bug than my son shouted for another bedtime story.",
      "error_tags": ["word_order", "chinglish_collocation"]
    }
  ],
  "free_notes": "More Video pipeline and PhD wife reviewer-2 stories next week please!",
  "persona_update_requests": [],
  "auto_soft_updates": [],
  "proposal_decisions": [],
  "profile_adjustments_applied": {
    "applied_at": "2026-12-18T13:20:00Z",
    "difficulty_offset_before": 0.0,
    "difficulty_offset_after": 0.0,
    "difficulty_offset_delta": 0.0,
    "srs_items_updated": 3,
    "srs_summary": {
      "mastered": 0,
      "known": 2,
      "fuzzy": 1,
      "unfamiliar": 0
    },
    "error_tags_recorded": ["word_order", "chinglish_collocation"],
    "weak_patterns_added": [
      "No sooner had S + V-ed ... than + S2 + V2-ed ..."
    ],
    "weak_patterns_resolved": [],
    "streak_before": 0,
    "streak_after": 1,
    "persona_updates_applied": [],
    "auto_soft_updates_applied": [],
    "proposals_reviewed": []
  }
}
```

#### Populated Optional Tiered Persona Update Snippet (when user requests edits, soft preferences tune, or proposals are reviewed)
```json
{
  "persona_update_requests": [
    {
      "field_path": "work_domains",
      "operation": "add",
      "value": "PCIe",
      "reason_zh": "用户在每日打卡中明确提出新增 PCIe 验证领域"
    }
  ],
  "auto_soft_updates": [
    {
      "field_path": "favorite_themes",
      "operation": "add",
      "value": "toddler bedtime humor",
      "source": "daily_feedback",
      "evidence_quote": "最近想多看点轻松搞笑的带娃桥段",
      "reason_zh": "检测到明确的软偏好信号，自动微调 Tier-1 偏爱主题"
    }
  ],
  "proposal_decisions": [
    {
      "proposal_id": "P-0001",
      "decision": "approve",
      "edited_value": null,
      "note": "确认批准"
    }
  ]
}
```

---

## 9. Rendered HTML, Markdown & Export Artifacts Contract

### Per-Lesson Rendered Files
1. **`lessons/YYYY-MM-DD/lesson.html`** (generated by `render_lesson_md.py`):
   - 100% self-contained, offline-ready Studio Ghibli parchment-themed HTML comic reader (**zero external CDNs**; strict HTML escaping & `<\/script>` safety).
   - Header controls: EN/ZH title, date, category/domain/CEFR badges, **Reading Mode Toggle** (`连环滚动` Scroll Strip vs. `翻页漫画` Page-by-Page Comic Flip with Prev/Next + Left/Right arrow keys), and **Hide/Show Chinese Translation Toggle** (`隐藏中文`/`显示中文` for raw English immersion).
   - 3 clean tabs: `📖 漫画阅读` (panels with `./images/panel_0N.png` + clickable highlighted target pills opening rich IPA/word-roots/etymology/memory-hook/derivatives/nuance/examples popovers), `📚 词根词源笔记` (visual Vocabulary/Phrases/Patterns study cards with Chinglish pitfall callouts), and `⚡ 一句话打卡` (interactive status/difficulty/enjoyment composer with **一键复制去对话打卡** that generates a natural 1-paragraph Chinese check-in message—never exposing raw JSON).
2. **`lessons/YYYY-MM-DD/lesson.md`** (generated by `render_lesson_md.py`):
   - YAML frontmatter (`lesson_id`, `date`, `title_en`, `title_zh`, `category`, `domains`, `difficulty_cefr`, `art_style`).
   - Story overview, cast roster, and today's target badge checklist.
   - Panels 1–8 in sequential blocks, each embedding `![Panel N](./images/panel_0N.png)`, bilingual narration, and speaker-attributed bilingual dialogues with target expressions clearly highlighted.
   - Daily Check-in Prompts section at the bottom (including a lightweight optional persona-update reminder).
3. **`lessons/YYYY-MM-DD/notes.md`** (generated by `render_lesson_md.py`):
   - YAML frontmatter (`lesson_id`, `date`, `type: study_notes`, target counts).
   - Quick overview table of all words, phrases, and sentence patterns.
   - **Vocabulary Deep Dive**: IPA, POS, CEFR, Word-Root breakdown table, verified Etymology story, Memory Hook, Cognate Derivatives table, CET-6 Nuance Comparison, Comic Panel cross-references, and Extra Examples.
   - **Phrases & Collocations**: Literal vs. Idiomatic contrast, Origin, Register, Synonyms/Variants, Comic Panel references, and Extra Examples.
   - **Sentence Patterns**: Formula, Structure Breakdown, Usage Notes, Chinglish Pitfalls, Comic Panel references, and Extra Examples.
4. **`lessons/YYYY-MM-DD/interaction.md`** (generated by `record_interaction.py`):
   - YAML frontmatter (`lesson_id`, `date`, `difficulty_rating`, `enjoyment_rating`).
   - Vocabulary/phrase/pattern self-rating table with updated SRS intervals and `next_review_date`.
   - User practice sentences paired with corrected versions, Chinese coaching notes, and `error_tags`.
   - Applied profile adjustment log (and a `## 4. Persona Card Updates` section whenever `persona_update_requests`, `auto_soft_updates`, or `proposal_decisions` were executed).

### Cumulative Exports (`exports/`, generated by `aggregate_corpus.py`)
| File | Format | Purpose |
| --- | --- | --- |
| `exports/all_vocab.json` | JSON | Full enriched corpus combining `vocab_bank.json` SRS state with `lesson.json` roots, etymology, derivatives, and examples. |
| `exports/all_vocab.csv` | CSV (UTF-8) | Spreadsheet-ready 20-column table (`id`, `type`, `term`, `phonetic`, `pos`, `cefr`, `meaning_zh`, `meaning_en`, `roots`, `etymology_or_origin`, `memory_hook`, `status`, `ease_factor`, `interval_days`, `repetitions`, `next_review_date`, `first_seen`, `last_seen`, `lesson_count`, `domain_tags`). |
| `exports/anki_cards.tsv` | TSV (3 cols) | Directly importable into Anki (`Front` = term + IPA + context prompt; `Back` = Chinese gloss + roots + etymology + memory hook + example; `Tags` = space-separated type/domain/status tags). |
| `exports/all_lessons_summary.json` | JSON | Chronological summary of all lessons, scenarios, target counts, and interaction ratings. |
| `exports/review_handbook.md` | Markdown | Cumulative review handbook featuring a weak/fuzzy-item spotlight plus chronological lesson summaries. |
| `exports/learning_stats.json` | JSON | Quantitative dashboard metrics (status breakdown, mastery rate, category distribution vs. `work_life_ratio`, streak, difficulty trend, top recurring `error_tags`). |

---

## 10. Hard Validation Invariants

### Persona Card Validation (`sync_persona_card.py`)
Exits `0` on pass and non-zero with structured error messages on failure:
1. Valid UTF-8 Markdown YAML frontmatter (`--- ... ---`) or valid JSON object.
2. `schema_version == "1.0.0"`, non-empty `user_id`, `estimated_cefr`, and `target_cefr`.
3. `panel_count` is a positive integer; `daily_quotas` has positive integers (`> 0`) for `words`, `phrases`, `patterns`, and non-negative integer (`>= 0`) for `review_callbacks`.
4. `work_life_ratio` values (`work`, `life`, `crossover`) are non-negative and sum to `1.0 ± 0.02`.
5. At least one of work profile (`work_role` / `work_domains`) or life profile (`life_members` / `life_contexts`) is non-empty.

### Compiled Guide, Cast Sheet & Tiered Governance Invariants (`manage_persona_updates.py`)
1. `confirm` fails with exit `1` if either compiled guide (`visual_guide.md`, `pedagogy_guide.md`) is `"missing"` or `"stale"`, OR if `assets/characters/<user_id>/cast_sheet.png` is missing/invalid PNG/JPEG (unless `--allow-missing-cast-sheet` is passed).
2. **Tier-1 Python Hard Gate (`apply-auto`)**: Exits `1` and refuses to edit the card if `field_path` is a Tier-2 core fact (`TIER2_APPROVAL_FIELDS`). Only Tier-1 soft preferences (`TIER1_AUTO_FIELDS`) may be auto-tuned, logging `action: "auto_tune"`, `tier: "tier1_soft"`, and `evidence_quote` to `profile/persona_changelog.jsonl`.
3. `propose` NEVER modifies any Persona Card file and deduplicates identical `(user_id, field_path, operation, normalized_proposed_value)` entries already `"pending"` or `"rejected"`.
4. `review --reject` NEVER modifies any Persona Card file; `review --approve` and `apply-direct` validate `field_path`, update the `.md`/`.json` card deterministically, re-sync `user_profile.json` preserving dynamic SRS/stats, and append to `profile/persona_changelog.jsonl`.

### Lesson Validation (`validate_lesson.py`)
Exits `0` on pass and `1` on any hard-gate failure:

1. **Required Files**: `lesson.json`, `lesson.html`, `lesson.md`, `notes.md`, and `interaction_template.json` exist and are non-empty.
2. **Offline HTML Reader Integrity**: `lesson.html` starts with `<!DOCTYPE html>` and references every panel image path (`images/panel_01.png` .. `images/panel_0N.png`).
3. **Schema & Metadata**: Valid JSON; `schema_version == "1.0.0"`; `lesson_id == "lesson-" + date`; valid `category`; `art_style` matches the active card's `profile.content_preferences.art_style` keyword (case-insensitive; `"Ghibli"` when Studio Ghibli is active).
4. **Panel Completeness**: Exactly `profile.content_preferences.panel_count` (default `8`) panels numbered `1..N` with `image_file` set to `"images/panel_01.png"` .. `"images/panel_0N.png"`.
5. **Artwork Integrity** (unless `--allow-missing-images`): All panel image files exist, size `> 100` bytes, and start with valid PNG (`\x89PNG\r\n\x1a\n`) or JPEG (`\xff\xd8\xff`) magic bytes.
6. **Prompt Quality**: Every `panels[].image_prompt` includes the active `art_style` keyword (default `"Ghibli"`) and contains no draft placeholders (`TODO`, `TBD`, `[insert`).
7. **Pedagogy & Etymology Completeness**:
   - Every `vocabulary[]` item has non-empty `roots`, `etymology`, `memory_hook`, `derivatives`, and `nuance_compare`.
   - Every `phrases[]` item has non-empty `meaning_zh`, `etymology_or_origin`, and `literal_vs_idiomatic`.
   - Every `sentence_patterns[]` item has non-empty `pattern`, `structure_breakdown`, and `common_pitfalls_zh`.
8. **Target Coverage & Referential Integrity**:
   - Every target item's `id` is referenced in at least one `panels[].dialogues[].target_ids`.
   - Each item's `panel_numbers` matches the exact panels where its `id` is referenced.
   - Every `target_id` in dialogues and `daily_checkin_prompts` resolves to a defined target item.
9. **Anti-Duplication**: No item with `"is_review": false` duplicates an already-taught/mastered term in `data/vocab_bank.json` (idempotent when re-validating the same lesson date).
