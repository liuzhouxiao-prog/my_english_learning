# Studio Ghibli Visual Meta-Guide & Compilation Recipe (`ghibli-style-bible.md`)

This manual is the **user-agnostic visual meta-guide** bundled inside the `daily-english-comic` skill. It defines:
1. Universal Studio Ghibli visual laws, aesthetic tokens, 8-panel camera grammar, `generate_image` continuity pipeline, and visual QA triggers.
2. The **Mode 0 Visual Guide Compilation Recipe** used to compile (or refresh) any user's bespoke `<REPO>/profile/guides/<user_id>/visual_guide.md` from their active Persona Card (`profile/cards/<name>.md` or `.json`).

> **Two-Layer Runtime Rule**:
> - **Mode 0 (Onboarding / Refresh)**: Read this meta-guide + the active Persona Card -> compile `<REPO>/profile/guides/<user_id>/visual_guide.md` (`confirmed_by_user: false`) -> present the **Persona & Cast Confirmation Card (角色卡确认单)** -> run `manage_persona_updates.py confirm` once approved.
> - **Mode A (Daily Comic Generation)**: Check `guides_status` from `prepare_daily_brief.py`. When `"ready"`, load `<REPO>/profile/guides/<user_id>/visual_guide.md` for all user-specific cast anchors, bespoke comedic spirits, and backdrops, applying the universal `generate_image` continuity and No-Text rules from this meta-guide. If `"missing"` or `"stale"`, compile/refresh the user's guide first!

---

## 1. Non-Negotiable Visual Laws (不可妥协的视觉铁律)

1. **Card-Driven Art Style — Default Locked to Studio Ghibli (`art_style: "Studio Ghibli"`)**
   - Read `content_preferences.art_style` from `daily_brief.json` (sourced from the active Persona Card, defaulting to `"Studio Ghibli"`).
   - Whenever `art_style` is `"Studio Ghibli"` (default), every panel MUST look like a frame from a classic 2D hand-drawn Studio Ghibli theatrical film (Hayao Miyazaki / Kazuo Oga / Nizo Yamamoto sensibility: *My Neighbor Totoro*, *Kiki's Delivery Service*, *Whisper of the Heart*, *Spirited Away*, *Ponyo*). **NEVER** drift into 3D Pixar/CGI renders, glossy modern neon anime, gritty cyberpunk, photorealism, or flat corporate vectors.
   - If a user's Persona Card specifies a custom `art_style` (e.g., `"Watercolor Storybook"`), honor that card's style tokens consistently across all panels while strictly keeping Laws 2 & 3, the 8-panel arc, `AspectRatio: "4:3"`, and the `ImagePaths <= 3` continuity pipeline.
   - **Validator hard gate**: `lesson.json` MUST match the active profile's `content_preferences.art_style`, and **every** `panels[].image_prompt` MUST include the active style keyword (default `"Studio Ghibli"`) and contain zero draft placeholders (`TODO`, `TBD`, `[insert`).

2. **Strict Zero-Text Rule (严禁图内文字与气泡)**
   - **NO** speech bubbles, thought clouds, narration boxes, captions, subtitles, comic sound-effect lettering (`"BAM!"`, `"WHOOSH!"`, `"ERR!"`), watermarks, signatures, or legible English/Chinese letters anywhere in the artwork.
   - All English/Chinese dialogues and narration live cleanly in `lesson.json` and `lesson.md`, preventing garbled AI typography and keeping every lesson 100% machine-parsable.
   - **Screens, Whiteboards, Charts, Books & Sticky Notes Rule**: Whenever a monitor, laptop, whiteboard, medical chart, design mockup, or notebook appears, explicitly instruct the generator to show **abstract glowing colored lines, wavy traces, colorful bar/scatter plots, geometric block-and-arrow diagrams, or blank pastel sticky notes** — NEVER readable words, code text, or numbers.

3. **Emotional Tone: Lively, Slightly Exaggerated, Always Uplifting (有趣、活泼、适当夸张、总体向上)**
   - Honor `content_preferences.tone` from `daily_brief.json` (default: `["humorous", "lively", "slightly_exaggerated", "uplifting"]`).
   - Embrace joyful Ghibli physical comedy: puffed cheeks, a stray hair tuft standing up in mock shock, sparkling eyes, dramatic mug clutching, miniature gusts of wind/steam, and whimsical Miyazaki-inspired **Comedic Metaphor Spirits** that visually personify invisible workplace bugs, deadlines, or everyday life chaos.
   - **Never** make scenes grim, horror-tinged, bleak, or mean-spirited. Even a crunch-time meltdown feels lively, relatable, and affectionate, and the final panel MUST land on a warm, cozy, uplifting emotional beat.

---

## 2. Locked Studio Ghibli Aesthetic Token Palette (通用吉卜力视觉基因库)

Use these aesthetic tokens whenever the active card's `art_style` is `"Studio Ghibli"`:

| Visual Layer | Required Ghibli Aesthetic Tokens | Avoid |
|---|---|---|
| **Linework** | `fine hand-inked dark sepia outlines`, `gentle organic brush-pen linework` | Harsh pure-black thick vector strokes, lineless flat art |
| **Character Shading** | `soft 2-tone cel shading`, `warm translucent skin tones`, `subtle sunlit rim highlights`, `expressive anime-adjacent facial animation` | Plastic 3D shading, hyper-glossy hair speculars, uncanny realism |
| **Backgrounds** | `hand-painted watercolor and opaque gouache background`, `visible matte paper grain`, `lush painterly foliage and lived-in room detail` | Sterile blank white backgrounds, photorealistic bokeh, neon sci-fi grids |
| **Daytime Personal / Home Lighting** | `warm cream morning sunlight streaming through sheer curtains`, `dappled shadows on honeyed oak floors`, `cozy sunlit domestic palette` | Cold gray shadows, clinical sterile interiors |
| **Workplace / Studio Lighting** | `cozy sunlit studio, clinic, lab, or office`, `warm brass desk lamp glow blending gently with soft screen or window reflections`, `inviting wooden textures and potted greenery` | Cold dark basement cubicles, harsh green hacker grids, sterile fluorescent glare |
| **Comedic Peak (Panels 4–5)** | `dynamic playful wind lines`, `luminous warm-amber or iridescent magical glow`, `theatrical Spirited Away bathhouse bustle energy` | Scary horror shadows, violent explosions, grimdark tones |
| **Golden-Hour Epilogue (Panel 8)** | `warm Miyazaki sunset amber and soft lavender sky through the window`, `gentle tungsten lamp glow`, `steaming tea/dinner warmth` | Abrupt cold lighting shift |

---

## 3. Mode 0 Visual Guide Compilation Recipe (个人视觉指南编译规范)

Whenever `prepare_daily_brief.py` or `manage_persona_updates.py check-guides` reports `guides_status` as `"missing"` or `"stale"`, compile (or refresh) `<REPO>/profile/guides/<user_id>/visual_guide.md` from `profile/user_profile.json` and the active Persona Card.

### Mandatory YAML Frontmatter Contract
Every compiled `<REPO>/profile/guides/<user_id>/visual_guide.md` **MUST** begin with this exact stdlib-parsable YAML frontmatter (read directly by `manage_persona_updates.py check-guides` and updated by `manage_persona_updates.py confirm`):

```yaml
---
schema_version: "1.0.0"
guide_type: "visual_guide"
user_id: "<user_id>"
card_id: "<card_id>"
source_card_sha256: "<exact card_sha256 from profile/user_profile.json>"
confirmed_by_user: false
compiled_at: "<ISO-8601 UTC timestamp, e.g. 2026-12-18T07:00:00Z>"
---
```

> **Never manually set `confirmed_by_user: true` during compilation.** Always compile with `confirmed_by_user: false`, present the Persona & Cast Confirmation Card to the user, and let `manage_persona_updates.py confirm` stamp `confirmed_by_user: true` after explicit user sign-off!

### Required Sections Inside Every Compiled `visual_guide.md`

1. **`## 1. Active Visual Identity & Style Lock`**
   - Record the user's `art_style` (default `"Studio Ghibli"`), `panel_count` (default `8`), `tone` tags, and any visual preferences from `persona_extensions.extra_notes`.
2. **`## 2. Recurring Cast Visual Anchors`**
   - **Priority 1**: Copy every `cast_id: description` entry from `persona_extensions.cast_visual_anchors` verbatim as canonical anchors.
   - **Priority 2**: For any recurring role implied by `work_profile` (`role`, `typical_contexts`) or `life_profile` (`family`, `typical_contexts`) that lacks an explicit card anchor, synthesize a clean `snake_case` cast ID (e.g., `protagonist`, `colleague`, `mentor`, `partner`, `child`, `pet_cat`) using the **4-Token Visual Anchor Formula**:
     1. *Age, presentation & silhouette* (clear Ghibli proportions, e.g., waist-high toddler vs. adult).
     2. *Hair & one signature facial trait* (easily reproducible across 8 panels: messy bun, thin round glasses, stray cowlick, warm laugh lines).
     3. *Locked single-episode Ghibli wardrobe* (distinct warm earth/pastel color palette so characters contrast cleanly in two-shots).
     4. *1–2 signature props* derived from `work_domains` / `life_members`.
   - Include a one-line **Wardrobe Continuity Rule** keeping each character in the same outfit within a single comic unless the plot transitions between work and home.
3. **`## 3. Bespoke Comedic Metaphor Spirits`**
   - **Priority 1**: Copy every `spirit_id: description` from `persona_extensions.comedic_metaphors` verbatim.
   - **Priority 2**: Ensure the user's guide defines **3–4 charming Miyazaki-inspired Comedic Spirits** covering their top `work_domains` and `life_contexts` using the **Universal Spirit Formula**:
     ```text
     [Small Miyazaki Spirit Silhouette: soot-sprite / Kodama / prism fox / origami spark bird / pastel breeze]
     + [Luminous Accent Color]
     + [Miniature Prop From User's work_domains or life_contexts]
     + [Playful Slapstick Action (never scary!)]
     ```
   - **Cross-Profession Synthesis Examples**:
     - *Pediatrician / Physician*: `triage_gremlin` — charcoal-and-mint soot-sprite wearing a toy paper cap juggling floating blank pastel clinic slips.
     - *Product Manager / Designer*: `scope_creep_imp` — iridescent chameleon sprite blowing oversized glowing wireframe soap bubbles off a whiteboard.
     - *Grad Student / Researcher*: `citation_phantom` — origami paper-airplane blue spark sprite trailing tiny glowing index cards across a sunlit desk.
     - *Pet Owner / Runner / Parent*: `zoomie_tornado` — swirling pastel wind vortex lifting plush toys, yarn balls, or runaway running shoes in a joyful halo.
   - Reiterate the **Spirit Rule**: include active spirit IDs in `lesson.json`'s `cast`; keep spirits purely visual slapstick while humans carry all target English dialogues; reserve spirits primarily for Panels 2, 4, 5, 6, and/or 7.
4. **`## 4. Recurring World Backdrops & Lived-In Props`**
   - Define 2–3 tailored lighting palettes and authentic background props for the user's **Workplace** (screens/charts/boards explicitly abstract & text-free) and **Personal/Home** settings, plus any heartwarming personal Easter egg from `persona_extensions.scenario_hooks`.
5. **`## 5. Tailored Worked Panel Prompt Examples`**
   - Provide **2 ready-to-adapt validator-safe prompts** tailored to the user's own cast and backdrops (1 Panel-4 comedic peak with a bespoke spirit + 1 Panel-8 warm golden-hour epilogue), strictly obeying the Zero-Text Rule.
6. **`## 6. Master Cast Sheet Prompt`** *(Mandatory for First-Run Face Lock)*
   - Provide a ready-to-run `16:9` Zero-Text Studio Ghibli animation model-sheet prompt combining ALL of the user's recurring human cast (standing side-by-side in full/three-quarter poses with true relative height scale) plus a compact bottom/side corner row for their bespoke comedic spirits, targeting `<REPO>/assets/characters/<user_id>/cast_sheet.png`.
7. **`## 7. Mode 0 Persona & Cast Confirmation Summary (角色卡确认单)`**
   - A concise bullet summary of the user's cast roster, spirit metaphors, art style, key props, and `cast_sheet.png` preview note so the agent can show BOTH the summary and the generated `cast_sheet.png` directly to the user before running `manage_persona_updates.py confirm`.

---

## 4. Mode 0 Master Cast Reference Sheet (`assets/characters/<user_id>/cast_sheet.png`)

To guarantee **365-day face, hairstyle, glasses, height-proportion, and wardrobe consistency** across months of daily comics, every learner locks a single **Master Cast Reference Sheet** during Mode 0 onboarding (and refreshes it only if `cast_visual_anchors` or `art_style` changes):

### Generation Spec
- **Target Path**: `<REPO>/assets/characters/<user_id>/cast_sheet.png` (recorded in `profile/user_profile.json` under `guides.cast_sheet`).
- **Tool Parameters**:
  - `AspectRatio`: **`"16:9"`** (wide animation studio lineup layout)
  - `ImageName`: `"master_cast_sheet"`
  - `Prompt`: Use the compiled `## Master Cast Sheet Prompt` from `<REPO>/profile/guides/<user_id>/visual_guide.md`.
- **Composition Rules**:
  - Warm cream Studio Ghibli hand-painted watercolor animation model-sheet backdrop (subtle paper grain, clean open margins, gentle cast shadows beneath feet).
  - Recurring **human cast** standing side-by-side in clear full-body / three-quarter front poses showing exact true relative height proportions (e.g., waist-high young child beside adults) and distinct single-episode outfits.
  - Compact **bottom or right-side corner row** showcasing the 3–4 bespoke **Comedic Metaphor Spirits** in clear readable silhouettes.
  - **STRICTLY ZERO TEXT**: no character names, no title banner, no height ruler numbers, no arrows, no speech bubbles, no signatures, no watermarks.

### Lock-In Confirmation Flow
1. Copy the generated PNG artifact to `<REPO>/assets/characters/<user_id>/cast_sheet.png` and inspect via `view_file` (retry up to 2 times if text/labels appear, height scale breaks, or style drifts).
2. Present BOTH the **角色卡确认单** (`visual_guide.md` + `pedagogy_guide.md` summary) AND the `cast_sheet.png` visual preview to the user.
3. Once the user approves, run `manage_persona_updates.py confirm --repo-root <REPO>` — Python verifies `cast_sheet.png` exists and is a valid PNG/JPEG (`> 100` bytes), stamps `card_confirmed: true` + `cast_sheet_locked: true` in `user_profile.json`, and stamps `confirmed_by_user: true` in both compiled guides! *(Use `--allow-missing-cast-sheet` only when explicitly deferring cast-sheet generation.)*

---

## 5. Universal 8-Panel Storytelling Arc & Camera Grammar (八格视觉叙事节奏)

Every daily comic follows this 8-beat cinematic rhythm (scaling cleanly if a Persona Card configures another `panel_count`). Vary camera angles across consecutive panels — **never repeat the exact same shot framing 3 panels in a row**.

| Panel | Story Beat | Recommended Camera Framing | Visual & Emotional Direction |
|---|---|---|---|
| **Panel 1** | **Establishing Wide Shot** (温暖日常开场) | Wide or Medium-Wide Establishing Shot (eye-level) | Establish time of day, cozy world from the user's `visual_guide.md`, protagonist's exact face/outfit, and peaceful starting mood. **Today's scene & lighting anchor for Panels 2–8.** |
| **Panel 2** | **Inciting Quirk** (微妙异样/导火索) | Over-the-Shoulder or Medium Close-Up | Introduce the comedic spark: an unexpected alert/glitch, a suspiciously quiet room, or a glowing Comedic Spirit peeking cheekily from behind a mug or screen. |
| **Panel 3** | **Escalation 1** (活泼交锋/初次升级) | Medium Two-Shot (banter angle) | Lively human back-and-forth (`protagonist` + colleague, partner, family member, or friend). Expressive gestures, leaning forward, animated eyebrows. |
| **Panel 4** | **Comedic Exaggeration Peak** (适当夸张高潮 — 精灵显灵!) | Dynamic Low-Angle or Slight Dutch-Tilt Medium-Wide | **Signature slapstick showcase!** A bespoke Comedic Spirit bursts into full comical action, paired with Miyazaki-style wind-blown comedic shock or playful theatrical dismay! |
| **Panel 5** | **Escalation 2 / Twist** (二次转折/关键人物登场) | Medium Shot or Reaction Close-Up | Second character enters or plot twists: a calm helper/mentor/partner steps in with dry wisdom, or someone spots a funny cross-domain analogy. |
| **Panel 6** | **Aha Moment / Clever Pivot** (灵光一闪/协同破局) | Crisp Bright Medium Close-Up (warm sunbeam lighting) | Breakthrough! Eyes light up, fingers point excitedly at an abstract diagram or clever compromise; the Comedic Spirit looks startled or shrinks comically. |
| **Panel 7** | **Resolution** (幽默化解/胜利收尾) | Medium-Wide Action/Celebration Shot | Satisfying payoff or hilarious compromise: displays glow harmoniously green, chaos tidies into playful order, or the Comedic Spirit dozes peacefully in a teacup. |
| **Panel 8** | **Warm Uplifting Epilogue** (治愈收尾/金色余晖) | Warm Golden-Hour Wide or Cozy Medium-Close | Miyazaki sunset amber or cozy evening lamp glow. Genuine smiles, shared tea/dinner/high-five/hug. Leaves the learner uplifted and smiling! |

---

## 6. Production `generate_image` Protocol & 365-Day Consistency Pipeline

### Exact Tool Arguments
- `AspectRatio`: **`"4:3"`** for all 8 daily comic panels (`"16:9"` for Mode 0 `cast_sheet.png`).
- `ImageName`: lowercase with underscores, **maximum 3 words**, e.g. `comic_panel_01` through `comic_panel_08`.
- `ImagePaths`: optional list of **at most 3 absolute image paths** (`<= 3` is a hard tool limit!).

### 365-Day Reference-Chaining Consistency Protocol (锁脸 + 同集连贯双保险)
1. **Step 1 — Generate Panel 1 With Locked `cast_sheet.png`**:
   - When `<REPO>/assets/characters/<user_id>/cast_sheet.png` exists (standard locked workflow), pass **`[<REPO>/assets/characters/<user_id>/cast_sheet.png]`** as Panel 1's `ImagePaths` (1 path).
   - Immediately copy the generated artifact PNG to `<REPO>/lessons/YYYY-MM-DD/images/panel_01.png`.
2. **Step 2 — Chain `[cast_sheet.png, panel_01.png]` into Panels 2–8 (`ImagePaths` <= 3)**:
   - For **Panels 2–8**, pass **`[<REPO>/assets/characters/<user_id>/cast_sheet.png, <REPO>/lessons/YYYY-MM-DD/images/panel_01.png]`** (2 paths `<= 3`) so every panel locks BOTH 365-day cast faces/outfits AND today's exact room lighting and props!
   - Optionally include **1** additional debut panel as the 3rd path (`<= 3` total!) if a secondary character or spirit debuts in a distinct new room (e.g., Panel 5 moving from office to home in a `crossover` episode).
   - *(Fallback if `cast_sheet.png` was explicitly deferred via `--allow-missing-cast-sheet`: generate Panel 1 from text anchors, then pass `[panel_01.png]` plus up to 2 debut panels `<= 3` into Panels 2–8.)*
3. **Step 3 — Always Append the Continuity Clause**:
   - Append to Panel 1 (when using `cast_sheet.png`) and all Panels 2–8:
     `Maintain exact character faces, hairstyles, glasses, outfits, proportions, and hand-painted Studio Ghibli watercolor/gouache style from the reference image(s).` *(Adjust style wording only if the active card overrides `art_style`.)*
4. **Step 4 — Copy & Verify All 8 Files**:
   - Persist generated images strictly as `<REPO>/lessons/YYYY-MM-DD/images/panel_01.png` .. `panel_08.png`.
   - Ensure each file exists, is `> 100` bytes, and starts with valid PNG (`\x89PNG\r\n\x1a\n`) or JPEG (`\xff\xd8\xff`) magic bytes (verified automatically by `validate_lesson.py`).

### Universal Validator-Safe Prompt Template
```text
Studio Ghibli hand-drawn 2D anime film still, warm hand-painted watercolor and opaque gouache background, soft cel-shaded characters with fine sepia-ink outlines. [SHOT TYPE & CAMERA ANGLE]. [SETTING, LIVED-IN PROPS & LIGHTING FROM profile/guides/<user_id>/visual_guide.md]. [CHARACTERS USING VERBATIM VISUAL ANCHORS FROM visual_guide.md, POSES & EXPRESSIONS]. [ACTION / COMEDIC EXAGGERATION / BESPOKE COMEDIC SPIRIT IF ANY]. Maintain exact character faces, hairstyles, glasses, outfits, proportions, and hand-painted Studio Ghibli watercolor style from the reference image(s). Strictly no text, no speech bubbles, no captions, no letters, no numbers, no logos, no watermarks; any screens, papers, or whiteboards show only abstract glowing lines, wavy traces, or geometric shapes.
```

---

## 7. Visual Quality Checklist & Retry Triggers (视觉质检与重试机制)

Spot-check generated panels (via `view_file` on any uncertain image) against these 6 rejection triggers. **Retry budget: up to 2 regenerations per defective panel**, editing the prompt specifically to eliminate the defect:

| # | Defect Detected | Immediate Prompt Fix on Retry |
|---|---|---|
| 1 | **Accidental text, letters, or empty comic speech bubbles** | Add `"completely clean open background above characters' heads, zero speech balloons, blank abstract colored shapes on screens and papers with zero written characters"`. |
| 2 | **Style drift** (3D CGI, glossy modern anime, photorealistic, harsh neon) | Strengthen opening tokens: `"classic 1995-2004 Studio Ghibli 2D hand-painted cel animation film frame, matte hand-painted gouache paper texture, soft natural earth-and-sunlight palette, no 3D render, no neon glow"`. |
| 3 | **Character continuity break** (wrong hair, missing glasses, sudden wardrobe swap) | Verify `[cast_sheet.png, panel_01.png]` are passed in `ImagePaths` (`<= 3`), and repeat the character's exact visual anchor verbatim from `profile/guides/<user_id>/visual_guide.md`. |
| 4 | **Proportion or anatomy glitch** (wrong child age, extra fingers, detached mug) | Restate exact age/height proportion; simplify complex hand gestures into one clear action (holding one object or resting hands naturally). |
| 5 | **Tone too dark, scary, or stressed** | Replace tense wording with `"warm playful Miyazaki comedy, lighthearted expressive surprise, cozy inviting sunlight, heartwarming charm"`. |
| 6 | **Visual clutter / too many spirits** | Limit to **at most 1 Comedic Spirit** per panel (2 only if a `crossover` climax explicitly contrasts a work spirit and a life spirit) and trim redundant background props. |
