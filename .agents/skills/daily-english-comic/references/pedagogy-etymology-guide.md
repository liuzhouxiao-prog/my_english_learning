# Pedagogy, Etymology & Compilation Meta-Guide (`pedagogy-etymology-guide.md`)

This manual is the **user-agnostic teaching & curriculum meta-guide** bundled inside the `daily-english-comic` skill. It defines:
1. Universal CEFR tier calibration, daily target quotas, dialogue-embedding invariants, verified etymology standards, and `<3-min` interactive check-in coaching.
2. The **Mode 0 Pedagogy Guide Compilation Recipe** for generating any user's bespoke `<REPO>/profile/guides/<user_id>/pedagogy_guide.md`.
3. The **Passive Persona Signal Detection Rubric** governing when Mode B should enqueue a proposal via `manage_persona_updates.py propose` (and when NOT to).

> **Two-Layer Runtime Rule**:
> - **Mode 0 (Onboarding / Refresh)**: Read this meta-guide + the active Persona Card -> compile `<REPO>/profile/guides/<user_id>/pedagogy_guide.md` (`confirmed_by_user: false`) -> confirm with user -> run `manage_persona_updates.py confirm`.
> - **Mode A (Daily Lesson Generation)**: Check `guides_status` from `prepare_daily_brief.py`. When `"ready"`, load `<REPO>/profile/guides/<user_id>/pedagogy_guide.md` for the learner's bespoke word filter, domain vocabulary pillars, L1 interference checklist, and 30+ tailored scenario seeds, while enforcing the universal etymology and schema rules below.

---

## 1. Multi-Tier CEFR Calibration Matrix (通用分层定级矩阵)

Read `difficulty_profile` (`baseline_exam`, `estimated_cefr`, `target_cefr`, `difficulty_offset`, `vocabulary_focus`), `persona_extensions.native_language`, and `diagnostics` (`weak_patterns`, `frequent_mistakes`, `preferred_etymology_depth`) from `daily_brief.json`:

| Tier | Card `estimated_cefr` -> `target_cefr` | What to **SKIP** as Targets | What to **TARGET** (High-ROI Goldilocks Zone) | Dialogue & Note Calibration |
|---|---|---|---|---|
| **Tier 1: Foundation** | `A2 -> B1` or `A2/B1` | Ultra-basic A1 survival words (`hello`, `good`, `eat`, `go`, `yes`) AND heavy C1/C2 literary/academic terms | Practical everyday **B1** verbs/adjectives (`arrange`, `handle`, `notice`, `switch`, `relieved`, `awkward`), high-frequency phrasal verbs (`pick up`, `figure out`, `run out of`, `look forward to`), and clear core connectors (`even though`, `make sure that`, `used to`, `would rather`). | Crisp 1–2 sentence turns; strong visual context clues; accessible root families & transparent literal-vs-idiomatic visuals. |
| **Tier 2: Rusty B2 -> Active B2+/C1** *(e.g. CET-6 ~480 5yr ago)* | `B1+/B2-rusty -> B2+/C1-active` | Basic A2–B1 / high-school filler (`important`, `problem`, `happy`, `check`, `fix`, `busy`, `tired`, `fast`, `slow`, `help`, `decide`, `explain`, `suggest`, `actually`) AND archaic low-frequency GRE deadweight (`pulchritude`, `sesquipedalian`, `lachrymose`, `abstemious`, `perspicacious`) | **Active B2+ / practical C1** expressive verbs, nouns & adjectives (`throttle`, `intermittent`, `mitigate`, `unravel`, `culprit`, `workaround`, `backfire`, `preempt`, `triage`, `reconcile`, `erratic`, `scrutinize`, `relent`, `pacify`, `dwindle`, `juggle`, `exasperated`, `tenacious`, `unflappable`, `salvage`, `impasse`, `meticulous`), punchy phrasal verbs & idioms (`iron out`, `pin down`, `boil down to`, `cut corners`, `hold off on`, `cave in`, `hit a snag`, `throw a wrench into`, `bear the brunt of`, `on the same page`, `out of the woods`, `take the edge off`, `get to the bottom of`, `call it a day`), and natural workplace/spoken patterns (`No sooner had S + V-ed ... than ...`, `Not that [A], but [B]`, `Correct me if I'm wrong, but ...`, `The last thing [X] needs right now is ...`, `Had it not been for ...`). | Lively natural banter (1–3 sentences/turn); contrast every target against the lower-tier near-synonym the learner already knows; address L1 interference traps explicitly. |
| **Tier 3: Fluent B2+ -> C1 Precision** | `B2+ -> C1` | Routine B1/B2 textbook words (`negotiate`, `compromise`, `deadline`, `schedule`, `explain`) and obscure archaisms | Crisp **C1** verbs & precision adjectives (`equivocate`, `corroborate`, `unmitigated`, `pragmatic`, `discrepancy`, `caveat`, `contingent`), diplomatic workplace idioms (`strike the right chord`, `read between the lines`, `play devil's advocate`, `move the needle`, `hedge one's bets`), and nuanced discourse frames (`Were it not for...`, `Much as I appreciate..., ...`, `That's not to say..., rather...`). | Snappy workplace & social repartee; deeper register/tone contrast (`nuance_compare` focuses on subtle diplomatic or stylistic differences). |
| **Tier 4: C1 -> C2 Mastery** | `C1 -> C2` | Standard B2/lower-C1 business staples and sterile corporate buzzwords | Expressive **C2-adjacent** native precision (`mercurial`, `fastidious`, `trenchant`, `magnanimous`, `quixotic`, `unflinching`, `galvanize`), understated dry wit & cultural idioms (`a tall order`, `by the same token`, `split hairs`, `take with a grain of salt`, `toe the line`), and layered rhetorical turns (`Far be it from me to..., yet...`, `Little wonder that...`, `If anything, ...`). | High-wit dialogue with crisp timing; etymological doublets & subtle register shifts. |

### Dynamic Micro-Calibration via `difficulty_offset` (`-1.0` to `+1.0`)
Read `difficulty_profile.difficulty_offset` (bounded `[-1.0, +1.0]`, adjusted `±0.15` on `too_easy`/`too_hard` or drifted `0.05` toward `0.0` on `just_right` by `record_interaction.py`) to tune **within** the active card's tier:

| `difficulty_offset` Range | Mode | Calibration Adjustment |
|---|---|---|
| **`-1.00` to `-0.35`** | **Gentle Consolidation** | Favor the lower edge of the card's target tier (higher-frequency active expressions), shorter turns (1–2 sentences), and unmistakable context clues. |
| **`-0.34` to `+0.34`** | **Balanced Tier Center** *(Default `0.0`)* | Target the center of the card's `estimated_cefr` -> `target_cefr` band; lively natural dialogue (1–3 sentences/turn). |
| **`+0.35` to `+1.00`** | **Upper-Tier Stretch** | Push toward the upper edge of `target_cefr` (sharper precision verbs, richer register nuance, snappier irony/banter). |

- **Diagnostics Feedback**: Whenever `diagnostics.weak_patterns` or `diagnostics.frequent_mistakes` flags recurring issues, reinforce **at least 1** of them inside today's `sentence_patterns` (`common_pitfalls_zh`) or `daily_checkin_prompts`.

---

## 2. Daily Target Quotas, Anti-Duplication & Comic Embedding Rules

### Dynamic Quotas & SRS Review Callbacks
- Follow `daily_quotas` from `daily_brief.json` (default: `words: 5`, `phrases: 3`, `patterns: 2`, `review_callbacks: 2`).
- Mark new targets `"is_review": false` with stable semantic IDs (`w_<slug>`, `p_<slug>`, `s_<slug>`).
- Weave due items from `review_callbacks` naturally into their matching arrays with **`"is_review": true`** and their **exact existing `id`** from `vocab_bank.json`.
- **Strict Anti-Duplication**: Cross-check every `"is_review": false` candidate against `avoid_duplicate_terms` and `avoid_duplicate_ids` from `prepare_daily_brief.py` (duplicates fail `validate_lesson.py`!).

### Hard Binding & Natural Dialogue Rules (Validator-Enforced!)
1. **100% Dialogue Presence**: Every target item in `vocabulary`, `phrases`, and `sentence_patterns` MUST appear naturally in at least one panel's `dialogues[].en` and have its exact `id` listed in that turn's `target_ids`.
2. **Exact `panel_numbers` Synchronization**: Each item's `panel_numbers` array MUST equal the exact sorted list of `panel_number`s whose `dialogues[].target_ids` reference that item's `id`.
3. **Visible Lexical Presence**: For `vocabulary` and `phrases`, the target term (or a natural inflection like `throttling`, `ironed out`, `bore the brunt of`) MUST visibly appear in the referenced `dialogues[].en` text.
4. **Even Panel Distribution**: Spread targets smoothly across all panels (typically 1–2 targets per panel; never dump 5 targets into one speech turn).
5. **Crisp Spoken Rhythm**: **1–3 natural sentences per turn** (~10–30 English words), **1–3 turns per panel**. Reject stiff textbook lines in favor of vivid conversational phrasing.
6. **Universal Cast Voice Rule**: Derive each speaker's voice from the user's `pedagogy_guide.md`. Keep speech age-appropriate for young children/toddlers (simple short lines; adults deliver calibrated B2+/C1 targets!) and keep pets / Comedic Spirits purely visual slapstick.

---

## 3. Etymology, Word Roots & Memory Expansion Standard (词根词源与联想记忆规范)

Honor `diagnostics.preferred_etymology_depth` (default `"root_origin_and_cognates"`).

### Rule Zero: Zero Folk Etymology (严禁杜撰伪词源!)
- **NEVER** fabricate fake backronyms or invented Latin/Greek splits (e.g., NEVER claim *news* = North-East-West-South, NEVER invent fake classical roots for native compounds).
- **Be honest about Germanic / Old English / Dutch / Old Norse origins**: Break genuine morphemes (`throat` + `-le`, `un-` + `ravel` from Middle Dutch *ravelen*) and trace the real historical sense shift!

### Field-by-Field Quality Rubric (`lesson.json`)
- **`vocabulary[]` (`w_<slug>`)**:
  - `roots`: non-empty `[{"part", "meaning"}]` (classical prefix+root+suffix OR genuine Germanic/compound morphemes).
  - `etymology`: 2–4 concise, verified sentences tracing ancient literal image -> modern usage.
  - `memory_hook`: 1–2 vivid sentences anchoring the root image **directly to the active user's `work_profile` or `life_profile`**!
  - `derivatives`: **3–4** high-value cognate family members (`{"word", "pos", "meaning_zh"}`).
  - `nuance_compare`: contrast against a familiar lower-tier near-synonym (precision, register, collocation).
  - `extra_examples`: **2 fresh cross-domain examples** (`{"en", "zh", "context"}`, 1 work + 1 personal life, NOT copied from the comic).
- **`phrases[]` (`p_<slug>`)**:
  - `literal_vs_idiomatic`, verified `etymology_or_origin`, user-tailored `memory_hook`, explicit `register`, 2–3 `synonyms_or_variants`, and 2 fresh `extra_examples`.
- **`sentence_patterns[]` (`s_<slug>`)**:
  - Reusable slot formula `pattern`, `function_zh`, slot-by-slot `structure_breakdown`, `usage_notes`, concrete `common_pitfalls_zh` (`❌ L1 interference -> ✅ native fix`), and 2 fresh `extra_examples`.

### Schema-Valid Generic Gold-Standard Trio (Structural Benchmark)
```json
{
  "word_example": {
    "id": "w_intermittent",
    "term": "intermittent",
    "phonetic": "/ˌɪn.təˈmɪt.ənt/",
    "pos": "adj.",
    "cefr": "C1",
    "is_review": false,
    "meaning_zh": "间歇性的；时断时续的；偶发的",
    "meaning_en": "Occurring at irregular intervals; stopping and starting repeatedly rather than continuous.",
    "roots": [
      { "part": "inter-", "meaning": "between（在……之间）" },
      { "part": "mit(t)- (Latin mittere)", "meaning": "to send / let go（发送、放开）" },
      { "part": "-ent", "meaning": "adjective suffix（形容词后缀，表处于某种状态）" }
    ],
    "etymology": "源自拉丁语 intermittere（inter-“在中间” + mittere“放开、暂停”），字面意思是“在中间时不时松手停一下”。16 世纪进入英语，最初用于医学形容间歇热（intermittent fever），如今在工程排错、临床症状描述和日常口语中都是极高频的精准形容词。",
    "memory_hook": "把 inter-（中间）+ mit（松手）想象成一盏“时不时松开开关”的信号灯——亮两秒、灭三秒，毫无固定规律，这就是 intermittent！",
    "derivatives": [
      { "word": "intermittently", "pos": "adv.", "meaning_zh": "间歇地；时断时续地" },
      { "word": "transmit", "pos": "v.", "meaning_zh": "传输（trans- 跨过 + mit 送）" },
      { "word": "omit", "pos": "v.", "meaning_zh": "遗漏；省略（ob- 离开 + mit 放开）" },
      { "word": "emission", "pos": "n.", "meaning_zh": "发射；排放（e- 向外 + miss 送）" }
    ],
    "nuance_compare": "相比基础词 sometimes happens 或 unstable，intermittent 一词更干练精准，特指“无固定规律地停停走走”，无论是汇报偶发故障（an intermittent Wi-Fi drop）还是聊周末阵雨（intermittent showers）都很地道。",
    "panel_numbers": [3],
    "extra_examples": [
      {
        "en": "An intermittent issue is always ten times harder to pin down than a consistent failure.",
        "zh": "偶发问题永远比稳定必现的故障难定位十倍。",
        "context": "Workplace"
      },
      {
        "en": "We only had intermittent sunshine all afternoon, so we moved our picnic indoors.",
        "zh": "整个下午太阳时出时没，我们干脆把野餐搬进了屋里。",
        "context": "Daily Life"
      }
    ]
  },
  "phrase_example": {
    "id": "p_iron_out",
    "term": "iron out",
    "is_review": false,
    "meaning_zh": "抚平；解决（遗留的小问题、分歧或细枝末节）",
    "literal_vs_idiomatic": "字面意思是“用熨斗把衣服上的褶皱熨平”；引申为“把方案、流程或人际沟通里剩下的小磕绊逐一理顺解决”。",
    "etymology_or_origin": "源于 19 世纪末至 20 世纪初英语日常家务意象：衣物大体成型后，用热熨斗（iron）压平细小褶皱，因此天然带有“大方向已定，收尾打磨细节”的积极语气。",
    "memory_hook": "想象方案已经完成 95%，只剩几条小褶皱——端杯咖啡和队友聊聊，把最后几个细节轻松 iron out！",
    "register": "spoken / workplace-friendly",
    "synonyms_or_variants": ["smooth out", "hash out", "work out the kinks"],
    "panel_numbers": [6],
    "extra_examples": [
      {
        "en": "Let's grab ten minutes after lunch to iron out the remaining scheduling conflicts.",
        "zh": "午饭后咱们抽十分钟，把剩下的排期冲突理顺吧。",
        "context": "Workplace"
      },
      {
        "en": "They spent Sunday morning ironing out the final details of their road trip itinerary.",
        "zh": "他们周日上午把自驾游行程的最后几个细节全部敲定了。",
        "context": "Daily Life"
      }
    ]
  },
  "pattern_example": {
    "id": "s_not_that_but",
    "pattern": "Not that [clause A], but [clause B]",
    "is_review": false,
    "function_zh": "委婉撇清质疑或指责，丝滑引出真正想说的重点（跨团队沟通 / 家庭高情商表达神句）",
    "structure_breakdown": "Not that + 从句 A（先主动声明“倒不是说 A / 并非责怪 A”，保留正常语序）+ , but + 从句 B（引出核心事实、担忧或幽默反转）",
    "usage_notes": "比直接说 'I am not blaming you, but...' 更轻巧幽默、不伤和气，适合职场温和纠偏或生活善意吐槽。",
    "common_pitfalls_zh": "常见中式踩坑：① 错写成 ❌ 'Not because ..., but ...'（表因果而非委婉转折）；② 漏掉 that 直接说 ❌ 'Not I mind waiting, but...'（正确：✅ 'Not that I mind waiting, but...'）。",
    "panel_numbers": [5],
    "extra_examples": [
      {
        "en": "Not that I'm questioning the timeline, but we might need a small buffer before launch.",
        "zh": "倒不是质疑这个时间表，但上线前咱们可能得留一点缓冲余量。",
        "context": "Workplace"
      },
      {
        "en": "Not that I'm complaining about the spice level, but my water glass is already empty.",
        "zh": "倒不是嫌这道菜太辣，只是我的水杯已经见底了。",
        "context": "Daily Life"
      }
    ]
  }
}
```

---

## 4. Mode 0 Pedagogy Guide Compilation Recipe (个人教学与场景指南编译规范)

Whenever `prepare_daily_brief.py` or `manage_persona_updates.py check-guides` reports `guides_status` as `"missing"` or `"stale"`, compile (or refresh) `<REPO>/profile/guides/<user_id>/pedagogy_guide.md` from `profile/user_profile.json` and the active Persona Card.

### Mandatory YAML Frontmatter Contract
Every compiled `<REPO>/profile/guides/<user_id>/pedagogy_guide.md` **MUST** begin with this exact stdlib-parsable YAML frontmatter:

```yaml
---
schema_version: "1.0.0"
guide_type: "pedagogy_guide"
user_id: "<user_id>"
card_id: "<card_id>"
source_card_sha256: "<exact card_sha256 from profile/user_profile.json>"
confirmed_by_user: false
compiled_at: "<ISO-8601 UTC timestamp, e.g. 2026-12-18T07:00:00Z>"
---
```

> **Never manually set `confirmed_by_user: true` during compilation.** Present the compiled guide summary inside the Mode 0 Confirmation Card and let `manage_persona_updates.py confirm` stamp `confirmed_by_user: true`!

### Required Sections Inside Every Compiled `pedagogy_guide.md`

1. **`## 1. Tailored Proficiency Band & Goldilocks Word Filter`**
   - State the learner's exact `baseline_exam`, `estimated_cefr` -> `target_cefr`, `vocabulary_focus`, `daily_quotas`, and `preferred_etymology_depth`.
   - Provide explicit **SKIP** (too easy / too archaic) and **TARGET** sample lists customized to their tier and profession.
2. **`## 2. Domain Vocabulary Pillars`**
   - Define 3–4 curated lexical clusters aligned to `work_profile.domains`, `work_profile.typical_contexts`, `life_profile.family`, and `life_profile.typical_contexts` (verbs, nouns, idioms, and workplace/family sentence patterns).
3. **`## 3. L1 Interference & Nuance Calibration Checklist`**
   - Calibrated to `persona_extensions.native_language` (e.g., for `zh-CN`: concrete lower-tier -> target-tier upgrade pairs, article/preposition/inversion traps, and authentic cast voice rules derived from `life_members` and `work_role`).
4. **`## 4. Bespoke Scenario Seed Bank (30+ Concrete Seeds)`**
   - Build **30+ concrete, funny, uplifting story seeds** proportioned to the card's `work_life_ratio` (e.g., `work` / `life` / `crossover`), **starting with all personal ideas from `persona_extensions.scenario_hooks`**, boosting `favorite_themes`, and strictly excluding `avoid_themes`!
   - Use the **Dynamic Scenario Synthesis Formula**:
     - **`work`**: `[work_profile.domains] + [work_profile.typical_contexts] + [Everyday Snag / Funny Misunderstanding] + [Panel 4 Bespoke Spirit Exaggeration] + [Collaborative Pivot & Warm Payoff]`
     - **`life`**: `[life_profile.family] + [life_profile.typical_contexts] + [Endearing Domestic Quirk / Negotiation / Small Adventure] + [Playful Peak] + [Heartwarming Resolution]`
     - **`crossover`**: `[Core Mental Model or Jargon from work_profile.domains] APPLIED HILARIOUSLY TO [Everyday Scene from life_profile.family / typical_contexts]` (e.g., a pediatrician triaging her orange cat's midnight snack demand; a product manager running a 2-minute sprint retro on Sunday hotpot cooking).
5. **`## 5. Tailored Check-In & Coaching Voice Notes`**
   - Guidance on making `<3-min` daily check-in prompts reference the user's real job/life naturally.

---

## 5. Tiered Governance Rubric for Persona Updates (分级自治派 — Mode B)

> **User-Sovereign Tiered Governance Rule**:
> - **Channel 1 — Explicit User Command** (*"把 X 加到我的 work_domains"* / *"Switch art_style to ..."*): Execute immediately for **either Tier 1 or Tier 2** via `manage_persona_updates.py apply-direct` (or `interaction.json` `persona_update_requests`).
> - **Channel 2A — Passive LLM Detection on Tier 1 Soft Preferences**: May auto-tune via `manage_persona_updates.py apply-auto` (or `interaction.json` `auto_soft_updates`), logged as `action: "auto_tune"` (`tier: "tier1_soft"`) in `profile/persona_changelog.jsonl` with a transparent, reversible user notice!
> - **Channel 2B — Passive LLM Detection on Tier 2 Core Facts**: `apply-auto` is **HARD-BLOCKED by Python**! You MUST enqueue via `manage_persona_updates.py propose --source daily_feedback|user_sentence|agent_memory` -> `profile/pending_persona_updates.json` and wait for explicit user approval (`review --approve` or `proposal_decisions`).

### Exact Tier 1 vs. Tier 2 Field Governance Matrix

| Governance Tier | Exact Allowed `field_path` Set | Passive LLM Action | Audit & User Notification |
|---|---|---|---|
| **Tier 1 — Auto-Tunable Soft Preferences (`tier1_soft`)** | `favorite_themes`, `avoid_themes`, `tone`, `work_life_ratio.work`, `work_life_ratio.life`, `work_life_ratio.crossover`, `daily_quotas.words`, `daily_quotas.phrases`, `daily_quotas.patterns`, `daily_quotas.review_callbacks`, `scenario_hooks`, `extra_notes`, `preferred_etymology_depth` | **`apply-auto`** (or `interaction.json` `auto_soft_updates`) when supported by clear verbatim `evidence_quote` | Logged in `persona_changelog.jsonl` (`action: "auto_tune"`, `tier: "tier1_soft"`). Always inform the user transparently in reply (e.g., *"顺手把‘职场生活联动梗’加进了你的偏好主题，随时可撤销"*)! |
| **Tier 2 — Approval-Required Core Facts (`tier2_core`)** | `display_name`, `native_language`, `baseline_exam`, `estimated_cefr`, `target_cefr`, `vocabulary_focus`, `work_role`, `work_domains`, `work_contexts`, `life_members`, `life_contexts`, `art_style`, `panel_count`, `cast_visual_anchors.<cast_id>`, `comedic_metaphors.<spirit_id>` | **`propose` ONLY** (`apply-auto` exits 1 via hard gate!) | Queued in `pending_persona_updates.json` (`status: "pending"`). Ask the user gently to approve or reject; NEVER mutate the Persona Card silently. |

### Concrete Signal Routing Examples (Supported by Verbatim `evidence_quote`)

| Signal Category | Example Evidence Quote | Tier & Command | `field_path` & `--op` |
|---|---|---|---|
| **Repeated theme / tone / ratio preference** | *"I love the work-meets-home crossover episodes—more of those!"* / *"Skip grocery-store plots."* | **Tier 1 -> `apply-auto`** | `favorite_themes` (`add`), `avoid_themes` (`add`), `tone` (`add`/`remove`), `work_life_ratio.*` (`set`) |
| **Memorable real-life recurring quirk** | *"Every Friday my cat hops on my laptop right before standup."* | **Tier 1 -> `apply-auto`** | `scenario_hooks` (`add`) |
| **New work domain / module / role shift** | *"Next month I'm moving to lead the data platform team."* / *"We just started a new subsystem project."* | **Tier 2 -> `propose`** | `work_role` (`set`), `work_domains` (`add`), `work_contexts` (`add`) |
| **Durable family / life milestone** | *"My kid just started kindergarten!"* / *"My partner defended her thesis!"* / *"We adopted a corgi!"* | **Tier 2 -> `propose`** | `life_members` (`set`/`add`/`remove`), `life_contexts` (`add`), `cast_visual_anchors.<id>` (`set`) |
| **Sustained proficiency or exam goal shift** | *"I registered for IELTS next quarter, aiming for C1 speaking."* | **Tier 2 -> `propose`** | `target_cefr` (`set`), `baseline_exam` (`set`), `vocabulary_focus` (`add`) |

### Anti-Spam Guardrails — WHEN **NOT** TO CALL `apply-auto` OR `propose`
Do **NOT** trigger any Tier 1 or Tier 2 mutation for:
1. **Hypotheticals, jokes, or fictional practice sentences**: *"If I were an astronaut..."*, *"No sooner had I won the lottery than I bought an island."*
2. **Temporary one-day moods or passing states**: *"Super tired today"*, *"Caught a mild cold this week"*, *"Stayed late once on Tuesday."*
3. **Facts already captured in the active Persona Card** or **previously rejected** in `profile/pending_persona_updates.json` (the script also deduplicates pending/rejected proposals automatically).
4. **Routine lesson difficulty feedback**: *"Today felt a bit hard/easy"* -> handled deterministically by `interaction.json`'s `difficulty_rating` -> `difficulty_offset` (`±0.15`), NOT a Persona Card rewrite!
5. **Direct explicit change commands from the user**: Execute immediately via **Channel 1 (`apply-direct` / `persona_update_requests`)** without unnecessary confirmation friction.

---

## 6. Ultra-Light 1-Sentence Check-In & Diagnostic Coaching (一句话零摩擦打卡与画像进化)

### Designing the 3 Daily Check-In Prompts (< 3 Minutes, Zero JSON Friction)
- **Zero-JSON UX Promise**: The user **NEVER** edits or writes JSON! They simply send **one casual Chinese/mixed sentence** in chat (or paste the 1-paragraph summary generated by `lesson.html`'s `⚡ 一句话打卡` tab), and the agent silently parses it into `lessons/YYYY-MM-DD/interaction.json` + Tier-1/Tier-2 governance calls.
- Every `lesson.json` includes **3 `daily_checkin_prompts`** covering all 3 canonical types from `./output-schemas.md`:
  1. **`chk_01_comprehension` (`type: "comprehension"`)** — *15-Second Nuance / Humor Spark*: Ask a witty question linking a comic beat and 1–2 targets to the learner's real life.
  2. **`chk_02_sentence` (`type: "sentence_making"`)** — *Micro-Output Transfer*: Invite 1–2 casual sentences using 1–2 targets from today's comic about the learner's real week.
  3. **`chk_03_rating` (`type: "self_rating"`)** — *Quick-Tap Calibration*: Ask for difficulty (`too_easy` / `just_right` / `too_hard`), enjoyment (`1–5` + favorite joke/panel), and any `fuzzy`/`unfamiliar` items (plus one-word approval/rejection for any pending Tier 2 proposals!).

### One-Sentence Natural-Language Parsing Examples (15 字聊完 -> 完整 `interaction.json`)

**Example 1 — Casual Check-in + Practice Sentence + Tier 1 Soft Preference Auto-Tune**:
> **User writes**: `今天难度刚好、5分超好笑！iron out 有点模糊，其他都熟。造句：No sooner I arrived at office than the Wi-Fi dropped. 以后多来点职场生活联动梗！`
> - **Agent parses silently into `interaction.json`**:
>   - `difficulty_rating`: `"just_right"`, `enjoyment_rating`: `5`, `humor_feedback`: `"5分超好笑，喜欢职场生活联动梗"`
>   - `item_ratings`: `p_iron_out` -> `"fuzzy"`; all other lesson targets -> `"known"` (disclosed transparently)
>   - `user_sentences`: `corrected_en: "No sooner had I arrived at the office than the Wi-Fi dropped."`, `error_tags: ["word_order", "article_missing"]`, warm Chinese coaching praising the vivid workplace scene
>   - **Tier 1 `auto_soft_updates` (`apply-auto`)**: `field_path: "favorite_themes"`, `operation: "add"`, `value: "work-life crossover humor"`, `source: "daily_feedback"`, `evidence_quote: "以后多来点职场生活联动梗！"` -> auto-applied & transparently reported (reversible anytime!)

**Example 2 — Ultra-Short Check-in + Implicit Tier 2 Core Fact Proposal**:
> **User writes**: `今天偏简单，4分，全都会！对了下个月我转去带数据平台团队了，今天这句型正好能用上。`
> - **Agent parses silently into `interaction.json` + Tier 2 `propose`**:
>   - `difficulty_rating`: `"too_easy"`, `enjoyment_rating`: `4`
>   - `item_ratings`: all lesson targets -> `"known"` (or `"mastered"` if user explicitly says already cold-mastered)
>   - **Tier 2 `manage_persona_updates.py propose`** (NEVER `apply-auto`!): enqueues `field_path: "work_domains"`, `operation: "add"`, `value: "Data Platform"`, `source: "daily_feedback"`, `evidence_quote: "下个月我转去带数据平台团队了"` -> agent asks gently in reply: *"恭喜新角色！我先记了一条待确认提案（P-0001）：要不要把‘Data Platform’加入你的角色卡工作领域？回一句‘同意’或‘不用’就行~"*

### Coaching & Evaluating User Sentences (Mode B -> `interaction.json`)
- **Warm + Crisp Coaching (`agent_feedback_zh`)**: Praise what worked first -> give 1 natural native rewrite (`corrected_en`) preserving the learner's voice -> explain 1–2 actionable takeaways clearly.
- **Canonical 7 `error_tags` (MUST match `./output-schemas.md`)**:
  - `preposition_slip` — wrong or missing preposition
  - `article_missing` — omitted or misused `a` / `an` / `the` before singular countable nouns
  - `tense_mismatch` — inconsistent narrative timeline or missing perfect aspect
  - `chinglish_collocation` — direct L1 word-for-word verb-noun pairing
  - `word_order` — misplaced adverbials or missing clause inversion
  - `subject_verb_agreement` — singular/plural verb mismatch
  - `register_mismatch` — overly stiff textbook wording in casual chat or vice versa
  *(Secondary optional tags only when none of the 7 fit: `part_of_speech_mix`, `target_misuse`.)*

### Closed-Loop Evolution Summary
After running `record_interaction.py`:
- **SRS Scheduling (`data/vocab_bank.json`)**: `fuzzy` (`1d`, top priority tomorrow) | `unfamiliar` (`reps=0`, `1d`) | `known` (`3d -> 7d -> interval*ease`, promotes to `mastered` at `reps >= 3`) | `mastered` (`>= 30d`).
- **Difficulty Calibration (`profile/user_profile.json`)**: `too_easy` (`+0.15`), `too_hard` (`-0.15`), `just_right` (gently drifts `difficulty_offset` by `0.05` toward `0.0`, snapping to `0.0` when `|offset| <= 0.05`).
- **Diagnostic Targeting & Tiered Sovereignty**: Recurring `error_tags` feed `frequent_mistakes` and `weak_patterns`; Tier-1 soft updates (`apply-auto`), direct user commands (`apply-direct`), and approved Tier-2 proposals (`review --approve`) update the Persona Card, log to `profile/persona_changelog.jsonl`, preserve SRS/stats on same `user_id`, and flag `guides_need_refresh` when structural fields change.
