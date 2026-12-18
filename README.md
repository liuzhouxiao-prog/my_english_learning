# My English Learning — Personalized Daily Studio Ghibli Comic System (v1)

A personalized, closed-loop daily English learning repository built on a **Two-Layer Architecture** and powered by the reusable Antigravity skill **[`daily-english-comic`](./.agents/skills/daily-english-comic/SKILL.md)**.

Delivered cleanly through **Antigravity chat + GitHub repository** (one active learner per repo/fork; zero external CDNs, email, or TTS bloat in v1): every morning at **08:00**, an AI agent reads your **Pluggable Persona Card**, **locked Master Cast Reference Sheet**, and **compiled per-user Visual & Pedagogy Guides**, crafts a humorous, lively, uplifting **8-panel Studio Ghibli-style illustrated comic** with an offline interactive **`lesson.html` comic reader** and deep **word-root & etymology study notes**, validates every output against deterministic Python gates, and evolves your learning curve under **Tiered Governance**.

---

## Two-Layer Architecture（双层解耦与单人单仓复用）

- **Scenario 1（单仓单人 · 开箱即 Fork 复用）**：每个学习仓库专注服务一位活跃学习者；任何朋友或同事只需 Fork / 新建仓库并复制 `profile/cards/_template.md`，2 分钟即可拥有完全属于自己职业、家庭与英语水平的每日漫画系统，无需修改任何 Skill 代码。

| Layer | Location | Responsibility |
| --- | --- | --- |
| **Layer 1: User-Agnostic Skill Meta-Recipes** | `.agents/skills/daily-english-comic/` | 100% generic compilation recipes (`ghibli-style-bible.md`, `pedagogy-etymology-guide.md`), blank template (`resources/persona-card-template.md`), schemas (`output-schemas.md`), and 8 zero-dependency Python 3.12 stdlib CLI scripts. **Never stores private user data.** |
| **Layer 2: Per-User Sovereign State** | `profile/` & `assets/characters/<user_id>/` | Your Persona Card (`profile/cards/default.md`), compiled bespoke guides (`profile/guides/<user_id>/{visual,pedagogy}_guide.md`), locked `16:9` Master Cast Reference Sheet (`assets/characters/<user_id>/cast_sheet.png`), Tier-2 pending proposal queue (`profile/pending_persona_updates.json`), and immutable audit log (`profile/persona_changelog.jsonl`). |

---

## Core v1 Highlights

- **First-Run Face Lock（首日定妆照锁脸，365 天不崩）**: On Day 0 (Mode 0), the agent compiles your visual guide and generates a Studio Ghibli `16:9` **Master Cast Reference Sheet** (`assets/characters/<user_id>/cast_sheet.png`). Once you approve the 角色卡确认单 + preview, `confirm` locks it (`cast_sheet_locked: true`), and every daily lesson chains `[cast_sheet.png, panel_01.png]` across Panels 2–8 for long-term visual consistency.
- **Offline Studio Ghibli Comic Reader (`lessons/YYYY-MM-DD/lesson.html`)**: 100% self-contained single-file HTML (zero external CDNs!) styled like a warm Ghibli storybook—featuring **Scroll Strip / Page-by-Page Comic Flip** modes (with arrow keys), **Hide/Show Chinese** immersion toggle, clickable target-term **Word-Root & Etymology Popovers**, a full **Study Notes** tab, and a **1-Click Check-in Composer** (zero raw JSON!).
- **Tiered Governance（分级自治派人物卡更新）**: Soft preferences (Tier 1) can auto-tune transparently via `apply-auto` with full changelog rollback; core life/work/identity facts (Tier 2) are **hard-blocked in Python** from silent edits and always require your explicit approval via `pending_persona_updates.json`.
- **Ultra-Light 1-Sentence Check-in（一句话自然语言打卡）**: You **never** write JSON—just reply with one casual Chinese/mixed sentence in Antigravity chat, and the agent grades your practice sentences, updates SM-2 spaced repetition (`data/vocab_bank.json`), adapts `difficulty_offset`, and exports spreadsheets (`all_vocab.csv`), **Anki decks** (`anki_cards.tsv`), and review handbooks (`review_handbook.md`).

---

## 可插拔私人信息卡片与分级自治更新机制

### Mode 0：初次接入、定妆照锁脸与角色卡确认（2 分钟上手任何新用户）
- **当前默认卡片**：[`profile/cards/default.md`](./profile/cards/default.md)（已编译对应的 [`visual_guide.md`](./profile/guides/default_user/visual_guide.md) 与 [`pedagogy_guide.md`](./profile/guides/default_user/pedagogy_guide.md)）。
- **接入新用户（Fork 后运行）**：
  ```bash
  # 1. 复制空白模板（支持 .md 或 .json），填写你的背景并设置新的 user_id
  cp profile/cards/_template.md profile/cards/alice.md

  # 2. 同步人物卡（更换 user_id 自动干净重置动态学习状态）
  python3 .agents/skills/daily-english-comic/scripts/sync_persona_card.py \
    --repo-root . --card profile/cards/alice.md --json
  ```
- **Mode 0 编译 + 定妆照 + 确认**：让 Agent 执行 Mode 0，它会编译你的专属 `visual_guide.md` & `pedagogy_guide.md`，生成 `16:9` 角色定妆照 `assets/characters/<user_id>/cast_sheet.png`，并展示 **角色卡确认单 + 定妆照预览**；你确认后运行 `manage_persona_updates.py confirm` 即可锁定 `card_confirmed: true` 与 `cast_sheet_locked: true`！

### 分级自治派（Tiered Governance · 全链路记入 `profile/persona_changelog.jsonl`）

| 通道 / 分级 | 适用字段与触发场景 | 行为与硬门控安全边界 |
| --- | --- | --- |
| **显式主动更新（任意字段）** | 你在打卡或对话中明确提出修改（如“把 PCIe 加进工作领域”） | 立即通过 `apply-direct`（或 `interaction.json` 的 `persona_update_requests`）写回 `.md`/`.json` 卡片，保留 SRS/连击并记入审计日志。 |
| **Tier 1 — 软偏好自动微调** | `favorite_themes`, `avoid_themes`, `tone`, `work_life_ratio.*`, `daily_quotas.*`, `scenario_hooks`, `extra_notes`, `preferred_etymology_depth` | LLM 捕捉到明确偏好信号时，可调用 `apply-auto` 自动微调，记为 `action: "auto_tune"`（`tier: "tier1_soft"`）并在回复中透明告知你（随时可回滚）。 |
| **Tier 2 — 核心事实审批门控** | `display_name`, `native_language`, `baseline_exam`, `estimated_cefr`, `target_cefr`, `vocabulary_focus`, `work_role`, `work_domains`, `work_contexts`, `life_members`, `life_contexts`, `art_style`, `panel_count`, `cast_visual_anchors.*`, `comedic_metaphors.*` | **Python 硬门控拒绝 `apply-auto`（exit 1）！** 隐式推测必须走 `propose` 进入 `profile/pending_persona_updates.json`，仅在你明确 `review --approve` 后才写卡；拒绝后永久去重不打扰。 |
| **手动编辑 `.md` 卡片** | 直接编辑 `profile/cards/<name>.md` | 下次 `prepare_daily_brief.py` 自动通过 `card_sha256` 同步（同 `user_id` 完整保留学习记录），并将旧指南标为 `stale`。 |

---

## Repository Layout

```text
my_english_learning/
├── README.md
├── .agents/
│   └── skills/
│       └── daily-english-comic/                   # Layer 1: 100% user-agnostic Skill
│           ├── SKILL.md                           # Main runbook (Modes 0 / A / B / C)
│           ├── resources/
│           │   └── persona-card-template.md       # Bundled blank Pluggable Persona Card template
│           ├── references/
│           │   ├── output-schemas.md              # Contracts: Persona Cards, Guides, Cast Sheet, Tiered Updates
│           │   ├── ghibli-style-bible.md          # User-agnostic Visual Meta-Guide, Cast Sheet & Mode 0 Recipe
│           │   └── pedagogy-etymology-guide.md    # User-agnostic Pedagogy Recipe, Tiered Governance & Check-in Rubric
│           └── scripts/                           # Zero-dependency Python 3.12 stdlib toolchain
│               ├── init_workspace.py
│               ├── sync_persona_card.py
│               ├── manage_persona_updates.py
│               ├── prepare_daily_brief.py
│               ├── render_lesson_md.py
│               ├── validate_lesson.py
│               ├── record_interaction.py
│               └── aggregate_corpus.py
├── profile/                                       # Layer 2: Per-user sovereign state & compiled guides
│   ├── cards/
│   │   ├── _template.md                           # Ready-to-copy blank template for any new learner
│   │   └── default.md                             # Active learner's Pluggable Persona Card
│   ├── guides/
│   │   └── <user_id>/
│   │       ├── visual_guide.md                    # Compiled cast sheets, backdrops & Master Cast Sheet Prompt
│   │       └── pedagogy_guide.md                  # Compiled CEFR band, L1 pitfalls & 30+ story seeds
│   ├── user_profile.json                          # Runtime synced profile, card_sha256, confirmation, cast_sheet_locked
│   ├── pending_persona_updates.json               # Tier-2 LLM proposal queue awaiting user review
│   └── persona_changelog.jsonl                    # Append-only audit log of confirm / apply_direct / approve / auto_tune
├── assets/
│   └── characters/
│       └── <user_id>/
│           └── cast_sheet.png                     # First-run locked 16:9 Studio Ghibli Master Cast Reference Sheet
├── data/
│   ├── vocab_bank.json                            # Master SM-2 spaced-repetition vocabulary ledger
│   └── lessons_index.json                         # Chronological catalog of all lessons
├── lessons/
│   └── YYYY-MM-DD/                                # One self-contained directory per day
│       ├── lesson.json                            # Single source of truth (machine-parsable)
│       ├── images/
│       │   ├── panel_01.png .. panel_08.png       # 8 Studio Ghibli text-free comic illustrations
│       ├── lesson.html                            # Offline Studio Ghibli interactive comic reader (auto-rendered)
│       ├── lesson.md                              # GitHub-friendly illustrated comic reader (auto-rendered)
│       ├── notes.md                               # Etymology, roots & patterns study guide (auto-rendered)
│       ├── interaction_template.json              # Pre-filled agent check-in skeleton
│       ├── interaction.json                       # Recorded feedback, corrections & persona decisions
│       └── interaction.md                         # Human-readable interaction, SRS & persona update report
├── exports/                                       # Cumulative review exports (aggregate_corpus.py)
│   ├── all_vocab.json
│   ├── all_vocab.csv
│   ├── anki_cards.tsv
│   ├── all_lessons_summary.json
│   ├── review_handbook.md
│   └── learning_stats.json
└── tests/
    └── test_pipeline.py                           # End-to-end automated verification suite
```

---

## Daily Learning Workflow

### 1. Morning 08:00 Automated Generation (Mode A)
Ask Antigravity to execute `daily-english-comic` manually, or automate it at **08:00 every day** using Antigravity's `/schedule` command (`0 8 * * *`, timezone `Asia/Shanghai`):

> **Recommended `/schedule` prompt:**
> `Use the daily-english-comic skill in Mode A to generate today's personalized 8-panel Studio Ghibli English comic lesson (with offline lesson.html reader) in /home/antigravity/liuzhouxiao-prog/my_english_learning from the active Persona Card, locked cast_sheet.png, and compiled per-user guides, run render_lesson_md.py and validate_lesson.py --register, commit and push the new lesson and updated state files to origin main, and present links to lesson.html, lesson.md, notes.md, 3 quick check-in prompts, and any pending Tier-2 proposals.`

### 2. Ultra-Light 1-Sentence Check-in (Mode B — 无需手写任何 JSON！)
看完 `lesson.html`（也可以直接在页面里点选词义掌握度后点击 **一键复制去对话打卡**）或 `lesson.md` 后，在 Antigravity 对话框里**随手发一句自然语言**即可：

- **示例 1（日常打卡 + 造句 + 偏好微调）**：
  > 今天难度刚好、5分！`bear the brunt of` 还有点 fuzzy，其他都懂了。造句：No sooner had I fixed the DMA bug than my son asked for another T-Rex story. 最近想多看点轻松搞笑的带娃桥段。
- **示例 2（极速打卡 + 审批提案 + 主动改卡）**：
  > 偏难一点，`throttle` 熟了，其余一般；批准 P-0001，顺便把 PCIe 加进我的工作领域。

Agent 会自动解析并写入标准 `interaction.json`，点评纠正你的造句，执行 SM-2 复习调度，按分级自治规则处理软偏好微调（Tier 1）与核心事实提案（Tier 2），并生成 `interaction.md`！

### 3. Periodic Review & Anki Export (Mode C)
Ask the agent to run **Mode C** (or run `aggregate_corpus.py` directly):
- Open `exports/review_handbook.md` for a chronological review + weak/fuzzy items spotlight.
- Import `exports/anki_cards.tsv` directly into Anki (`File -> Import`, tab-separated, 3 fields: Front / Back / Tags).

---

## CLI Toolchain & Automated Tests

All 8 scripts require only **Python 3.12+ standard library** (`pip install` is never needed).

```bash
# 1. Initialize workspace ledgers, template & starter/custom card (--force to reset)
python3 .agents/skills/daily-english-comic/scripts/init_workspace.py \
  --repo-root . [--card profile/cards/<name>.md]

# 2. Validate & plug in a Markdown or JSON Persona Card into profile/user_profile.json
python3 .agents/skills/daily-english-comic/scripts/sync_persona_card.py \
  --repo-root . --card profile/cards/<name>.md [--reset-learning-state] --json

# 3. Manage compiled guides, cast-sheet lock-in & Tiered Governance persona updates
python3 .agents/skills/daily-english-comic/scripts/manage_persona_updates.py check-guides --repo-root . --json
python3 .agents/skills/daily-english-comic/scripts/manage_persona_updates.py confirm --repo-root . [--allow-missing-cast-sheet] --json
python3 .agents/skills/daily-english-comic/scripts/manage_persona_updates.py list-pending --repo-root . --json
python3 .agents/skills/daily-english-comic/scripts/manage_persona_updates.py apply-direct \
  --repo-root . --field work_domains --op add --value "PCIe" --reason "开始负责 PCIe 验证" --json
python3 .agents/skills/daily-english-comic/scripts/manage_persona_updates.py apply-auto \
  --repo-root . --field favorite_themes --op add --value "toddler bedtime humor" \
  --source daily_feedback --evidence "想多看轻松搞笑的带娃桥段" --reason "Tier-1 软偏好自动微调" --json
python3 .agents/skills/daily-english-comic/scripts/manage_persona_updates.py propose \
  --repo-root . --field life_members --op add --value "golden retriever puppy" \
  --source user_sentence --evidence "We adopted a puppy" --reason "Tier-2 核心事实需用户审批" --json
python3 .agents/skills/daily-english-comic/scripts/manage_persona_updates.py review \
  --repo-root . --approve P-0001 --json   # or --reject P-0001 --note "只是开玩笑造句"

# 4. Generate today's card-driven brief (auto-syncs edited card + guide/cast-sheet status + SRS)
python3 .agents/skills/daily-english-comic/scripts/prepare_daily_brief.py \
  --repo-root . --date 2026-12-18 [--card profile/cards/<name>.md]

# 5. Render offline lesson.html, lesson.md, notes.md, and interaction_template.json
python3 .agents/skills/daily-english-comic/scripts/render_lesson_md.py \
  --lesson-dir lessons/2026-12-18

# 6. Validate hard quality gates (incl. lesson.html) and register into ledgers
python3 .agents/skills/daily-english-comic/scripts/validate_lesson.py \
  --repo-root . --lesson-dir lessons/2026-12-18 --register --json

# 7. Record user interaction, apply SM-2 SRS & Tiered Governance updates, render interaction.md
python3 .agents/skills/daily-english-comic/scripts/record_interaction.py \
  --repo-root . --interaction-file lessons/2026-12-18/interaction.json

# 8. Export cumulative vocabulary, Anki TSV, review handbook, and stats
python3 .agents/skills/daily-english-comic/scripts/aggregate_corpus.py \
  --repo-root . --out-dir exports
```

### Run Automated Pipeline Verification
```bash
python3 -m unittest discover -s tests -v
```

For complete schema details, see [output-schemas.md](./.agents/skills/daily-english-comic/references/output-schemas.md).
