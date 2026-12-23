---
name: daily-english-comic
description: >-
  Generates personalized daily 8-panel Studio Ghibli-style English comic
  lessons (including an offline interactive lesson.html comic reader) calibrated
  to any learner's pluggable Persona Card, locked Master Cast Reference Sheet,
  and compiled per-user Visual & Pedagogy Guides, with Tiered Governance
  persona updates, structured word-root/etymology study notes, 1-sentence
  natural-language check-ins, SM-2 spaced repetition, and review exports
  (including Anki TSV). Use this skill when the user or a daily scheduled
  trigger asks to onboard/confirm a Persona Card, generate a cast sheet or
  per-user guides, create today's English comic lesson, process a casual daily
  check-in or persona update/proposal decision, or export cumulative vocabulary
  and review handbooks.
---

# Daily English Comic Skill (v1)

Generate personalized, machine-parsable daily illustrated English comic lessons
(default: 8 Studio Ghibli-style panels + offline interactive `lesson.html`
reader) delivered cleanly through **Antigravity chat + GitHub repository**
(one active learner per repo/fork; zero external CDNs, email, or TTS
dependencies in v1) using a **Two-Layer Architecture**:

- **Layer 1 (User-Agnostic Skill Meta-Recipes in `<SKILL_DIR>`)**: Universal
  compilation recipes, schemas, and 8 zero-dependency Python 3.12 stdlib CLI
  tools—completely free of hardcoded user identities.
- **Layer 2 (Per-User Sovereign State in `<REPO>/profile/` & `assets/characters/<user_id>/`)**:
  Pluggable Persona Card (`profile/cards/<name>.md|.json`), compiled bespoke
  guides (`profile/guides/<user_id>/visual_guide.md` & `pedagogy_guide.md`),
  locked Master Cast Reference Sheet (`assets/characters/<user_id>/cast_sheet.png`),
  pending Tier-2 proposals (`profile/pending_persona_updates.json`), and
  immutable audit log (`profile/persona_changelog.jsonl`).

## Quick Mode Routing

| Trigger / User Intent | Mode | Primary Outputs |
| --- | --- | --- |
| New user card plugged in, `guides_status` is `missing`/`stale`/`unconfirmed`, or `needs_cast_sheet` is true ("初始化人物卡", "生成定妆照", "确认角色卡") | **Mode 0: Onboarding, Guide Compilation, Cast Sheet & Confirmation** | `profile/guides/<user_id>/{visual,pedagogy}_guide.md`, `assets/characters/<user_id>/cast_sheet.png`, 角色卡确认单 + preview, `card_confirmed: true` & `cast_sheet_locked: true` |
| Daily 08:00 scheduled run, "generate today's lesson", "今天的英语漫画" | **Mode A: Daily Lesson Generation** | `lessons/YYYY-MM-DD/` (`lesson.json`, 8 PNGs, `lesson.html`, `lesson.md`, `notes.md`, `interaction_template.json`) + ledger registration + auto-open `lesson.html` in built-in browser |
| User replies with a casual 1-sentence check-in, ratings, practice sentences, persona tweaks, or proposal decisions ("打卡", "批准提案", "修改人物卡") | **Mode B: 1-Sentence Check-in & Tiered Persona Evolution** | `lessons/YYYY-MM-DD/interaction.json`, `interaction.md` + SM-2/profile evolution + Tier-1 auto-tuning / Tier-2 proposals |
| User asks for review export, Anki deck, progress stats, or handbook ("汇总", "导出复习") | **Mode C: Corpus Aggregation & Review Export** | `exports/` (`all_vocab.json`, `all_vocab.csv`, `anki_cards.tsv`, `all_lessons_summary.json`, `review_handbook.md`, `learning_stats.json`) |

## Progressive Disclosure Map

Read Layer-1 references **only when needed** (in Mode A, read the learner's compiled Layer-2 guides under `<REPO>/profile/guides/<user_id>/` first!):

- **Blank Pluggable Persona Card Template**:
  [persona-card-template.md](./resources/persona-card-template.md)
- **Data Contracts, Two-Layer Guide, Cast Sheet & Tiered Governance Schemas**:
  [output-schemas.md](./references/output-schemas.md)
- **Visual Meta-Guide, Master Cast Sheet & Mode 0 Recipe** (100% user-agnostic):
  [ghibli-style-bible.md](./references/ghibli-style-bible.md)
- **Pedagogy Meta-Guide, Mode 0 Recipe, Tiered Governance & 1-Sentence Check-in Rubric** (100% user-agnostic):
  [pedagogy-etymology-guide.md](./references/pedagogy-etymology-guide.md)

Deterministic Python 3.12 stdlib CLI toolchain (zero external dependencies):

1. [init_workspace.py](./scripts/init_workspace.py) — Initialize `profile/` (including `cards/_template.md`, starter/custom card, `guides/`, `pending_persona_updates.json`, `persona_changelog.jsonl`), `data/`, `lessons/`, `exports/`, `assets/characters/`.
2. [sync_persona_card.py](./scripts/sync_persona_card.py) — Validate and sync a `.md` or `.json` Persona Card into `profile/user_profile.json` with `card_sha256`, `cast_sheet_locked`, and safe state preservation/reset.
3. [manage_persona_updates.py](./scripts/manage_persona_updates.py) — Manage guide & cast-sheet readiness (`check-guides`), Mode 0 confirmation & face lock (`confirm`), explicit updates (`apply-direct`), Tier-1 soft auto-tuning (`apply-auto`, hard-blocked on Tier-2!), Tier-2 proposals (`propose`, `list-pending`), and approval/rejection (`review`) with JSONL audit logging.
4. [prepare_daily_brief.py](./scripts/prepare_daily_brief.py) — Auto-sync edited active cards on `card_sha256` change, report `guides_status`, `cast_sheet_*`, and `pending_persona_proposals`, balance category/domain rotation, and select due SRS callbacks.
5. [render_lesson_md.py](./scripts/render_lesson_md.py) — Deterministically render offline interactive `lesson.html` (Ghibli parchment comic reader), `lesson.md`, `notes.md`, and `interaction_template.json` from `lesson.json`.
6. [validate_lesson.py](./scripts/validate_lesson.py) — Enforce schema, `lesson.html` integrity, dynamic `art_style`, image, etymology, coverage, and anti-duplication gates; optionally `--register` into ledgers.
7. [record_interaction.py](./scripts/record_interaction.py) — Apply idempotent SM-2 updates, evolve `user_profile.json`, process optional `persona_update_requests`, `auto_soft_updates` (Tier-1 hard-gated), and `proposal_decisions`, update `lessons_index.json`, and render `interaction.md`.
8. [aggregate_corpus.py](./scripts/aggregate_corpus.py) — Build all 6 export artifacts in `exports/`.

---

## Path Conventions (Portability)

- `<REPO>`: Path to the target learning repository root (one active learner per repo/fork, e.g., `/home/antigravity/liuzhouxiao-prog/my_english_learning`).
- `<SKILL_DIR>`: Directory containing this `SKILL.md` (default `<REPO>/.agents/skills/daily-english-comic`, or the installed skill directory path if loaded from another customization root).
- `<DATE>`: Target lesson date in `YYYY-MM-DD` format (use the learner's local timezone unless explicitly specified).

Always invoke helper scripts via `python3 <SKILL_DIR>/scripts/<script>.py` and git commands via `git -C <REPO>` so the workflow succeeds regardless of the shell's current working directory.

---

## Mode 0: Onboarding, Guide Compilation, Master Cast Sheet & Confirmation

Run Mode 0 whenever a new learner plugs in a Persona Card, edits an existing card structurally, or when `guides_status` is `"missing"` / `"stale"` / `"unconfirmed"` or `needs_cast_sheet` is `true`.

### Step 1 — Plug In & Sync the Persona Card
Copy `<REPO>/profile/cards/_template.md` (or [persona-card-template.md](./resources/persona-card-template.md)) to `<REPO>/profile/cards/<name>.md` (`.json` also supported), or edit `<REPO>/profile/cards/default.md`, then sync:

```bash
python3 <SKILL_DIR>/scripts/sync_persona_card.py \
  --repo-root <REPO> \
  --card <REPO>/profile/cards/<name>.md \
  --json
```

*(Same `user_id` preserves `stats`, `difficulty_offset`, and `learning_diagnostics`; different `user_id` or `--reset-learning-state` cleanly resets dynamic state, `card_confirmed: false`, and `cast_sheet_locked: false`.)*

### Step 2 — Check Guide & Cast Sheet Readiness
```bash
python3 <SKILL_DIR>/scripts/manage_persona_updates.py check-guides \
  --repo-root <REPO> \
  --json
```

Inspect `guides_status` (`"missing" | "stale" | "unconfirmed" | "ready"`), `needs_guide_compilation`, `needs_user_confirmation`, `cast_sheet_path`, `cast_sheet_exists`, `cast_sheet_locked`, and `needs_cast_sheet`.

### Step 3 — Compile Per-User Guides (when `guides_status` is `"missing"` or `"stale"`)
1. Read `<REPO>/profile/user_profile.json` (`user_id`, `card_sha256`, `persona_extensions`) plus Layer-1 meta-recipes [ghibli-style-bible.md](./references/ghibli-style-bible.md) and [pedagogy-etymology-guide.md](./references/pedagogy-etymology-guide.md).
2. Compile `<REPO>/profile/guides/<user_id>/visual_guide.md` (recurring cast 4-token visual sheets, 3–4 bespoke comedic spirits, backdrops, worked panel prompts, AND a ready-to-run `## Master Cast Sheet Prompt`) and `<REPO>/profile/guides/<user_id>/pedagogy_guide.md` (CEFR band, vocabulary pillars, L1 pitfalls, 30+ bespoke story seeds).
3. Stamp **both** files with exact YAML frontmatter (`schema_version: "1.0.0"`, `guide_type`, `user_id`, `card_id`, `source_card_sha256` matching `user_profile.json["card_sha256"]`, `confirmed_by_user: false`, `compiled_at`).

### Step 4 — Generate Master Cast Reference Sheet (First-Run Face Lock)
When `needs_cast_sheet` is `true` (or `cast_visual_anchors`/`art_style` changed):
1. Call `generate_image` once using `visual_guide.md`'s `## Master Cast Sheet Prompt` with `AspectRatio: "16:9"`, warm cream Studio Ghibli model-sheet layout, full/three-quarter cast lineup + compact comedic spirits corner, and **strictly ZERO text/labels/names/bubbles**.
2. Copy the generated PNG to `<REPO>/assets/characters/<user_id>/cast_sheet.png` and spot-check via `view_file` (regenerate once if any garbled text or missing cast member appears).

### Step 5 — Present 角色卡确认单 + `cast_sheet.png` Preview
Show the user **both**:
1. A crisp **Persona & Cast Confirmation Card (角色卡确认单)** summarizing CEFR level, daily quotas, `work_life_ratio`, cast anchors, comedic spirits, and 3–5 sample story seeds.
2. Preview/link to `assets/characters/<user_id>/cast_sheet.png` so the user confirms character likenesses and outfits before locking.

If the user asks for tweaks, apply them via `manage_persona_updates.py apply-direct`, refresh guides/cast sheet as needed, and re-confirm.

### Step 6 — Stamp Confirmation & Lock Cast Sheet
Once approved by the user, run:

```bash
python3 <SKILL_DIR>/scripts/manage_persona_updates.py confirm \
  --repo-root <REPO> \
  --json
```

*(By default `confirm` requires a valid PNG/JPEG at `assets/characters/<user_id>/cast_sheet.png` and sets `card_confirmed: true`, `cast_sheet_locked: true`, and `confirmed_by_user: true` in both compiled guides. Pass `--allow-missing-cast-sheet` only if the user explicitly opts out of face-locking.)*

---

## Mode A: Daily Comic Lesson Generation

### Step 1 — Sync Repo & Ensure Workspace Is Initialized
```bash
git -C <REPO> pull --rebase origin main || true
python3 <SKILL_DIR>/scripts/init_workspace.py --repo-root <REPO>
```

### Step 2 — Generate Today's Card-Driven Brief
```bash
python3 <SKILL_DIR>/scripts/prepare_daily_brief.py \
  --repo-root <REPO> \
  --date <DATE>
```

*(Optionally pass `--card <path>` or `--category work|life|crossover`.)*

**Guide & Cast-Sheet Gate**:
- If `needs_guide_compilation` is `true` (`"missing"` or `"stale"`): run **Mode 0 Step 3** before authoring `lesson.json`.
- If `needs_cast_sheet` is `true` and interactive: run **Mode 0 Steps 4–6**; in unattended daily cron runs, generate `cast_sheet.png` (or fall back to Panel-1 chaining if unavailable), deliver today's lesson smoothly, and invite confirmation in Step 10.

### Step 3 — Load Contracts & Compiled Per-User Guides
Read [output-schemas.md](./references/output-schemas.md), `<REPO>/profile/guides/<user_id>/visual_guide.md`, and `<REPO>/profile/guides/<user_id>/pedagogy_guide.md`.

### Step 4 — Author `<REPO>/lessons/<DATE>/lesson.json`
`lesson.json` is the **single source of truth**:
- **Story & Cast**: Draw characters, visual metaphors, and story hooks from today's brief and the learner's compiled guides. Honor `favorite_themes`, `avoid_themes`, `tone`, and `panel_count` (default `8`).
- **Calibrated Target Quotas**: Follow `difficulty_profile` and `daily_quotas` (default: 5 words + 3 phrases + 2 patterns, plus due `review_callbacks` marked `"is_review": true`). Never duplicate non-review items in `avoid_duplicate_terms`.
- **Natural Dialogue Embedding**: Embed every target item naturally (1–3 crisp sentences per turn) and keep `panels[].dialogues[].target_ids` strictly synced with item `panel_numbers`.
- **Verified Etymology & Pedagogy**: Complete verified `roots` (no folk etymology), `etymology`, domain-linked `memory_hook`, 3–4 `derivatives`, `nuance_compare`, `literal_vs_idiomatic`, `etymology_or_origin`, `structure_breakdown`, `common_pitfalls_zh`, and `extra_examples`.
- **3-Minute Check-in Prompts**: Include 3 `daily_checkin_prompts` (`"comprehension"`, `"sentence_making"`, `"self_rating"`).
- **No-Text Image Prompts**: Match `content_preferences.art_style` (default `"Studio Ghibli"`), match cast details from `visual_guide.md`, and explicitly forbid text, speech bubbles, captions, and watermarks.

### Step 5 — Pre-Image Dry-Run Render & Validation
```bash
python3 <SKILL_DIR>/scripts/render_lesson_md.py \
  --lesson-dir <REPO>/lessons/<DATE>

python3 <SKILL_DIR>/scripts/validate_lesson.py \
  --repo-root <REPO> \
  --lesson-dir <REPO>/lessons/<DATE> \
  --allow-missing-images \
  --json
```

Fix any errors in `lesson.json` and re-run Step 5 until zero errors remain.

### Step 6 — Generate 8 Face-Locked Studio Ghibli Panels
Create `<REPO>/lessons/<DATE>/images/` and generate panels `1..panel_count` via `generate_image` (`AspectRatio: "4:3"`):
1. **Panel 1 (Anchor Panel)**: Pass `[<REPO>/assets/characters/<user_id>/cast_sheet.png]` via `ImagePaths` whenever `cast_sheet.png` exists! (Otherwise generate directly from `panels[0].image_prompt`.)
2. **Panels 2–N (365-Day Face-Lock Chaining)**: Pass `[<REPO>/assets/characters/<user_id>/cast_sheet.png, <panel_01_path>]` via `ImagePaths` (total 2 <= 3 paths; optionally +1 key panel if a secondary character debuts, **never > 3 paths**) with explicit character-face, outfit, and zero-text continuity cues.
3. **Copy & Inspect**: Copy generated PNGs to `<REPO>/lessons/<DATE>/images/panel_01.png`..`panel_08.png`. Spot-check complex panels via `view_file`; regenerate defects (max 2 retries/panel).

### Step 7 — Final Render (`lesson.html` + Markdown), Validation & Registration
```bash
python3 <SKILL_DIR>/scripts/render_lesson_md.py \
  --lesson-dir <REPO>/lessons/<DATE>

python3 <SKILL_DIR>/scripts/validate_lesson.py \
  --repo-root <REPO> \
  --lesson-dir <REPO>/lessons/<DATE> \
  --register \
  --json
```

### Step 8 — Persist State via Git (Antigravity + GitHub Continuity)
```bash
git -C <REPO> add lessons/<DATE> data/vocab_bank.json data/lessons_index.json profile/ assets/characters/
git -C <REPO> commit -m "feat(lesson): add daily English comic lesson <DATE>"
git -C <REPO> pull --rebase origin main && git -C <REPO> push origin main
```

*(If GitHub is offline/disconnected or push fails, leave the clean local commit in place and inform the user.)*

### Step 9 — Auto-Open `lesson.html` in the Built-In Browser
Immediately after committing/pushing, open `<REPO>/lessons/<DATE>/lesson.html` directly in Antigravity's built-in browser so the learner can view today's interactive comic reader right away:
1. **Start (or reuse) a local daemon HTTP server** rooted at `<REPO>` using `run_command` with **`IsDaemon: true`** (default loopback port `8765`; if already running in this conversation, reuse it; if occupied by another process, pick another free port such as `8766`):
   ```bash
   python3 -m http.server 8765 --bind 127.0.0.1 --directory <REPO>
   ```
2. **Open in the built-in browser via the `browser` subagent** (`invoke_subagent` with `TypeName: "browser"`, `Model: "flash"` — or send a message to the already-open comic reader browser subagent in the same conversation):
   - Navigate directly to `http://localhost:<PORT>/lessons/<DATE>/lesson.html` without probing the port first with `curl`/`ss`/`lsof`.
   - Confirm the lesson title, all `1..panel_count` Studio Ghibli panel images (`HTTP 200`, zero broken images), and reader tabs load cleanly, then leave the page open at the top on Panel 1 (`📖 漫画阅读`).
   - *(If the `browser` subagent is unavailable in a headless/CLI-only run, note it briefly and proceed smoothly to Step 10 without failing delivery.)*

### Step 10 — Present the Daily Lesson in Antigravity Chat
Confirm that `lessons/<DATE>/lesson.html` is open in the built-in browser preview, and link all three reader outputs:
- **`lessons/<DATE>/lesson.html`** (offline Studio Ghibli interactive comic reader: Scroll/Flip modes, Hide/Show Chinese toggle, clickable word-root popovers, 1-click check-in composer; if GitHub Pages is active for the repo, also include the live `https://<owner>.github.io/<repo>/lessons/<DATE>/lesson.html` URL for external browser viewing — never tell the user to open a remote `localhost` URL in their own external browser)
- **`lessons/<DATE>/lesson.md`** (GitHub-browsable comic reader)
- **`lessons/<DATE>/notes.md`** (full word-root, etymology & pattern notes)

Summarize today's story hook and targets, show the 3 quick **Daily Check-in Prompts**, and remind the user they can reply in **one casual Chinese/mixed sentence** (zero JSON needed!).
- If `pending_persona_proposals` is non-empty, gently list pending Tier-2 proposals (`P-xxxx`) for one-word approve/reject.
- If `needs_user_confirmation` is `true`, invite quick confirmation of the compiled guides / `cast_sheet.png`.

---

## Mode B: Ultra-Light 1-Sentence Check-in & Tiered Persona Evolution

**Zero JSON friction**: The user **NEVER** writes JSON. Parse any casual 1-sentence Chinese, English, or mixed reply directly into `interaction.json`, e.g.:
- *"今天难度刚好、5分！`bear the brunt of` 有点 fuzzy，其他都懂了。造句：No sooner had I fixed the DMA bug than my son asked for another T-Rex story. 最近想多看点轻松搞笑的带娃桥段。"*
- *"偏难一点，`throttle` 熟了，其余一般；批准 P-0001，顺便把 PCIe 加进我的工作领域。"*

### Step 1 — Load Context & Parse Reply
Identify target lesson date (default: latest in `data/lessons_index.json`). Read `lesson.json`, `interaction_template.json`, [output-schemas.md](./references/output-schemas.md), and the error-tagging + Tiered Governance rubrics in [pedagogy-etymology-guide.md](./references/pedagogy-etymology-guide.md).
1. Map difficulty (`"too_easy" | "just_right" | "too_hard"`), enjoyment (`1..5`), and item ratings (`"known" | "fuzzy" | "unfamiliar" | "mastered"`).
2. For each user sentence: praise naturally first, provide `corrected_en`, concise `agent_feedback_zh`, and canonical `error_tags` (`preposition_slip`, `article_missing`, `tense_mismatch`, `chinglish_collocation`, `word_order`, `subject_verb_agreement`, `register_mismatch`).

### Step 2 — Tiered Governance Persona Update Protocol (分级自治派)
- **Explicit User Request (Any Tier — Immediate Apply)**:
  When the user explicitly asks to change ANY field (e.g., "把 PCIe 加进工作领域"), put it in `interaction.json`'s `persona_update_requests` (or run `manage_persona_updates.py apply-direct` for chat-only updates).
- **Tier 1 — Auto-Tunable Soft Preferences** (`favorite_themes`, `avoid_themes`, `tone`, `work_life_ratio.*`, `daily_quotas.*`, `scenario_hooks`, `extra_notes`, `preferred_etymology_depth`):
  When you detect a clear preference signal from feedback/sentences/memory, record it in `interaction.json`'s `auto_soft_updates` OR call:
  ```bash
  python3 <SKILL_DIR>/scripts/manage_persona_updates.py apply-auto \
    --repo-root <REPO> \
    --field <field_path> --op set|add|remove --value '<json_or_str>' \
    --source daily_feedback|user_sentence|agent_memory \
    --evidence "<exact quote>" --reason "<reason_zh>" --date <DATE> --json
  ```
  Always inform the user transparently in your reply (every auto-tune is logged as `action: "auto_tune"`, `tier: "tier1_soft"` in `persona_changelog.jsonl` and easily reversible).
- **Tier 2 — Approval-Required Core Facts** (`display_name`, `native_language`, `baseline_exam`, `estimated_cefr`, `target_cefr`, `vocabulary_focus`, `work_role`, `work_domains`, `work_contexts`, `life_members`, `life_contexts`, `art_style`, `panel_count`, `cast_visual_anchors.*`, `comedic_metaphors.*`):
  **Python HARD-BLOCKS `apply-auto` on Tier-2 fields!** Passive LLM detections MUST call `propose`:
  ```bash
  python3 <SKILL_DIR>/scripts/manage_persona_updates.py propose \
    --repo-root <REPO> \
    --field <field_path> --op set|add|remove --value '<json_or_str>' \
    --source daily_feedback|user_sentence|agent_memory \
    --evidence "<exact quote>" --reason "<reason_zh>" --date <DATE> --json
  ```
  When the user approves or rejects a pending proposal (`P-0001`), record it in `interaction.json`'s `proposal_decisions` OR call `manage_persona_updates.py review --repo-root <REPO> --approve|--reject <proposal_id> [--edited-value '<val>'] [--note "<note>"] --json`.
- **Channel 3 — Manual `.md` Card Edit**: Auto-synced on the next `prepare_daily_brief.py` run via `card_sha256`.

### Step 3 — Write `interaction.json` & Execute Deterministic Update
Write `<REPO>/lessons/<DATE>/interaction.json` (`profile_adjustments_applied: {}`, plus any `persona_update_requests`, `auto_soft_updates`, `proposal_decisions`) and run:

```bash
python3 <SKILL_DIR>/scripts/record_interaction.py \
  --repo-root <REPO> \
  --interaction-file <REPO>/lessons/<DATE>/interaction.json
```

If any applied update reports `guides_need_refresh: true`, refresh the affected compiled guide(s) under `profile/guides/<user_id>/` (Mode 0 Step 3).

### Step 4 — Persist State & Report Back
```bash
git -C <REPO> add lessons/<DATE>/interaction.json lessons/<DATE>/interaction.md \
        data/vocab_bank.json data/lessons_index.json profile/
git -C <REPO> commit -m "chore(interaction): record check-in for <DATE>"
# Sync to remote when automated or requested:
git -C <REPO> pull --rebase origin main && git -C <REPO> push origin main
```

Reply warmly with: sentence feedback & corrections, link to `lessons/<DATE>/interaction.md`, SRS/profile summary, transparent notice of any Tier-1 `auto_tune` changes, any new Tier-2 `P-xxxx` proposals awaiting approval, and tomorrow's queued `fuzzy`/`unfamiliar` review items.

---

## Mode C: Corpus Aggregation & Review Export

### Step 1 — Run Aggregation Script
```bash
python3 <SKILL_DIR>/scripts/aggregate_corpus.py \
  --repo-root <REPO> \
  --out-dir <REPO>/exports
```

### Step 2 — Verify & Present Export Artifacts
Verify all 6 files under `<REPO>/exports/` (`all_vocab.json`, `all_vocab.csv`, `anki_cards.tsv`, `all_lessons_summary.json`, `review_handbook.md`, `learning_stats.json`), summarize key stats, and link `exports/review_handbook.md` and `exports/anki_cards.tsv`.

---

## Validation & Failure-Handling Protocol

Never present an unvalidated lesson or bypass `validate_lesson.py`, `sync_persona_card.py`, or `manage_persona_updates.py`:

| Failure Symptom | Root Cause | Required Fix |
| --- | --- | --- |
| `guides_status` is `"missing"` or `"stale"` | Compiled guides under `profile/guides/<user_id>/` are missing or `source_card_sha256` mismatches `card_sha256` | Compile/refresh `visual_guide.md` and `pedagogy_guide.md` per Mode 0 Step 3 with exact `card_sha256`, then re-run `check-guides`. |
| `confirm` fails on missing `cast_sheet.png` | `assets/characters/<user_id>/cast_sheet.png` missing or invalid PNG/JPEG | Generate the `16:9` Master Cast Reference Sheet per Mode 0 Step 4 (or pass `--allow-missing-cast-sheet` only if the user explicitly skips face lock). |
| `apply-auto` exits 1 with Tier-2 core fact error | Attempted auto-tuning a Tier-2 core fact (`work_domains`, `life_members`, `estimated_cefr`, `cast_visual_anchors.*`, etc.) | Do NOT bypass; route passive Tier-2 detections through `manage_persona_updates.py propose` and wait for user approval (`review --approve`). |
| `sync_persona_card.py` rejects Persona Card | Bad YAML frontmatter, missing keys, `work_life_ratio` sum outside `1.0 ± 0.02`, invalid quotas, or empty work+life profile | Fix card per [persona-card-template.md](./resources/persona-card-template.md) and [output-schemas.md](./references/output-schemas.md), then re-run `sync_persona_card.py`. |
| Missing/corrupt `lesson.html` or missing `target_ids` / etymology / duplicate term | `lesson.json` incomplete or `render_lesson_md.py` not re-run after edits | Fix `lesson.json`, re-run `render_lesson_md.py` (regenerating `lesson.html`/`lesson.md`/`notes.md`), and re-run `validate_lesson.py`. |
| Art-style mismatch, missing PNG, or unwanted speech bubbles | Prompt lacked active `art_style` keyword, artifact not copied, or image model drew text | Regenerate panel via `generate_image` (`4:3`, `ImagePaths: [cast_sheet.png, panel_01.png]`, strong zero-text cue), overwrite `images/panel_0N.png`, and re-run `validate_lesson.py --register`. |
| `record_interaction.py` rejects `interaction.json` | Bad `schema_version`, mismatched `lesson_id`, invalid enum, or Tier-2 field inside `auto_soft_updates` | Move any Tier-2 passive inference out of `auto_soft_updates` to `propose`, verify against [output-schemas.md](./references/output-schemas.md), and re-run `record_interaction.py`. |
