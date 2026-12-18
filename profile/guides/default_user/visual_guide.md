---
schema_version: "1.0.0"
guide_type: "visual_guide"
user_id: "default_user"
card_id: "default"
source_card_sha256: "6f4de46c8ebda8e013c80387e4a112c3e3ddb513867bb091a3c43de8dcab9de9"
confirmed_by_user: true
compiled_at: "2026-12-18T09:05:30Z"
---

# Compiled Visual Guide — `default_user` (IC Verification Dad)

> Compiled from `profile/cards/default.md` (`work: 0.75 / life: 0.15 / crossover: 0.10`, pure work:life = 5:1) following `.agents/skills/daily-english-comic/references/ghibli-style-bible.md`. Present Section 7 together with `<REPO>/assets/characters/default_user/cast_sheet.png` as the **Persona & Cast Confirmation Card (角色卡确认单)** in Mode 0, then run `manage_persona_updates.py confirm` upon user approval.

---

## 1. Active Visual Identity & Style Lock

- **Display Name**: IC Verification Dad (`user_id: default_user`, `card_id: default`)
- **Locked Art Style**: **`Studio Ghibli`** — classic 2D hand-drawn theatrical film aesthetics (fine hand-inked dark sepia outlines, soft 2-tone cel shading, hand-painted watercolor & opaque gouache backgrounds, lush lived-in warmth).
- **Panel Count & Aspect Ratio**: **8 panels** per daily comic, `AspectRatio: "4:3"` (`"16:9"` for `cast_sheet.png`), strictly **Zero Embedded Text / Zero Speech Bubbles**.
- **Tone Lock**: `humorous`, `lively`, `slightly_exaggerated`, `uplifting` ("场景尽可能有趣，语气活泼，内容可以适当夸张，但是总体向上").

---

## 2. Cast Locking Policy & Recurring Cast Visual Anchors

### Face-Lock Policy (7 Fixed Core Humans + 1 Locked Family Cat + Unpinned Guest Coworkers)
- **Locked on `assets/characters/default_user/cast_sheet.png` (left-to-right lineup: Work Team -> Protagonist Center -> Family + Pet)**:
  1. `dv_lead` — `[Fixed Work Colleague #2]`
  2. `rtl_colleague` — `[Fixed Work Colleague #1]`
  3. `protagonist` — `[Fixed Core Face]` (Center C-position bridging work & family!)
  4. `wife` — `[Fixed Family Face]`
  5. `son` — `[Fixed Family Face]`
  6. `grandma` — `[Fixed Family Face]`
  7. `grandpa` — `[Fixed Family Face - Rare Warm Cameo]` (unwell & rarely appears; locked for visual consistency on rare quiet warm family appearances; always portrayed gently and with dignity, never joking about illness)
  8. `cat` — `[Fixed Family Pet]` (plump British Shorthair blue-and-white bicolor cat — cozy recurring family companion!)
- **Unpinned Ephemeral Guest Coworkers (NEVER locked to `cast_sheet.png`!)**:
  - Occasional workplace teammates who drop into a single episode — e.g., SoC architect (`guest_soc_architect`), firmware engineer (`guest_firmware`), QA/CAD engineer (`guest_qa_cad`), summer intern (`guest_intern`), or project manager (`guest_pm`) — are **intentionally unpinned random guest characters** synthesized fresh per episode in warm Studio Ghibli style (keep their appearance consistent within that day's 8 panels via Panel-1/debut chaining, but do not clutter `cast_sheet.png`).

### Locked Core Cast Anchors (`cast` IDs)
Copy each locked character's visual anchor verbatim into `panels[].image_prompt`. Maintain identical hair, glasses (none for protagonist!), proportions, and outfits across all 8 panels of a single comic (only removing the work lanyard when a `crossover` episode moves from office to home).

| Cast ID | Lock Status & Role | Copy-Paste Visual Anchor (for `image_prompt`) | Expressive Range & Signature Props |
|---|---|---|---|
| `protagonist` | `[Fixed Core Face]` Dad / Youthful 30yo Chinese Digital IC Frontend Verification Engineer (No Glasses, Japanese Casual) | `a youthful, energetic 30-year-old Chinese male IC verification engineer with NO glasses, fresh sunny handsome features, clear bright dark eyes, soft natural Japanese-style slightly tousled short dark-brown hair with airy bangs, cheerful easygoing smile, dressed in youthful Japanese minimalist casual style: an open relaxed light olive-beige cotton overshirt layered over a clean white crewneck tee, relaxed tapered navy trousers, and cream canvas sneakers (or a cozy oatmeal knit crewneck at home)` | Fresh, sunny, youthful Japanese City-Boy vibe; wide-eyed mock disbelief during bug hunts, confident upbeat whiteboard presenter at standups, warm dad grin. Props: ceramic mug, mechanical keyboard, lanyard at work. |
| `rtl_colleague` | `[Fixed Work Colleague #1]` ~29yo Sharp-Witted RTL Designer | `a lively 29-year-old Chinese male RTL designer with neat slightly spiky short black hair, mischievous confident grin, wearing a navy-and-white striped polo shirt with a lightweight headset resting around his neck` | Expressive eyebrows, playful whiteboard-marker fencing pose, cheeky "works on my bench!" smile turning into enthusiastic teamwork. Props: dry-erase marker, notebook. |
| `dv_lead` | `[Fixed Work Colleague #2]` ~35yo Approachable Modern Verification Lead | `an approachable, sharp 35-year-old Chinese verification lead with tidy modern short black hair, sleek rectangular glasses, relaxed warm smile, wearing a smart-casual charcoal knit vest over a crisp sky-blue collared shirt` | Cool, relaxed tech-lead energy (never stuffy or old-fashioned); serene during regression storms; encouraging nod. Props: steaming insulated tumbler, tablet showing abstract green/red status dots (no text). |
| `wife` | `[Fixed Family Face]` ~29yo Vibrant Chinese PhD Candidate | `a vibrant, youthful 29-year-old Chinese PhD candidate with dark hair in a fresh loose low bun (with airy framing strands), sleek tortoiseshell glasses, sparkling witty smile, wearing a cozy oatmeal-cream knit cardigan over a soft white top and cropped dark trousers` | Sharp academic wit, bright lively smile, hilarious dramatic eye-roll at Reviewer #2. Props: open silver laptop displaying abstract colorful charts (no text), ceramic coffee/matcha mug, tabbed papers. |
| `son` | `[Fixed Family Face]` 3-Year-Old Chinese Toddler Boy | `an energetic 3-year-old Chinese toddler boy (waist-high to adults, cute Ponyo-style chubby rosy cheeks) with fluffy round dark mop-top hair, huge sparkling curious eyes, wearing a sunny-yellow T-shirt with a cute small green dinosaur silhouette (no text) under sky-blue denim overalls and tiny yellow sneakers (or soft dinosaur-print cotton pajamas at bedtime)` | Boundless chaotic-cute energy: mischievous beam, stubborn puffed cheeks, dramatic arms-wide "dino roar." Props: green plush T-Rex, chunky crayons, broccoli held like a wand. |
| `grandma` | `[Fixed Family Face]` ~60yo Chinese Mother / Primary Childcare Helper | `a warm practical 60-year-old Chinese grandmother with neat short dark hair showing gentle silver strands at the temples, wise calm laugh lines around kind eyes, wearing a cozy indigo-patterned cotton apron over a muted sage-green knit vest and cream long-sleeve blouse` | Serene, unflappable domestic wisdom; resolves dad-vs-toddler chaos effortlessly with one gentle smile. Props: plate of fresh sliced tangerines/apples, steaming teacup or bowl, woven tote. |
| `grandpa` | `[Fixed Family Face - Rare Warm Cameo]` ~63yo Chinese Father (Low Presence) | `a gentle, quiet 63-year-old Chinese grandfather with neat short silver-gray hair, thin kind features, calm soft warm smile, wearing a cozy soft warm-taupe knit cardigan sweater over a light cream collared shirt and relaxed dark trousers` | Rarely appears onscreen; quiet peaceful warmth and dignity when briefly present or resting in a sunlit room (never comedically exaggerated or joked about regarding illness). |
| `cat` | `[Fixed Family Pet]` Plump British Shorthair Blue-and-White Cat (英短蓝白) | `a plump, adorable British Shorthair blue-and-white bicolor cat with round chubby cheeks, soft slate blue-gray ears, back, and symmetric face cap with a crisp white inverted-V blaze down the nose, snowy white chest and paws, and big round warm amber-copper eyes` | Cozy Ghibli cat charm (like Jiji/Muta energy): loafing serenely on the sofa, silently judging toddler chaos, batting at a toy dinosaur tail, or curling up beside wife's warm laptop. |

---

## 3. Bespoke Ghibli Comedic Bug Spirits (`cast` IDs)

Use these 4 Miyazaki-inspired sprites primarily in **Panels 2, 4, 5, 6, and/or 7** (especially Panel 4's comedic peak) to make invisible IC hardware bugs and toddler chaos visually hilarious! Include active spirit IDs in `lesson.json`'s `cast`; keep spirits purely visual slapstick while humans carry all target English dialogues.

| Spirit ID | Domain Metaphor | Copy-Paste Visual Anchor (for `image_prompt`) | Signature Comedic Antics |
|---|---|---|---|
| `dma_gremlin` | DMA underrun, burst stalls, scatter-gather loops, backpressure deadlock | `a mischievous small Studio Ghibli soot-sprite-like glowing charcoal-and-amber gremlin wearing oversized brass aviator goggles, stubby fuzzy limbs, and a cheeky grin, riding a tiny runaway wooden conveyor belt overflowing with glowing golden-amber cube data packets` | Tangling descriptor chains like yarn, jamming a glowing pipe with golden cubes, tumbling comically off the belt when fixed. |
| `video_imp` | Video tearing, dropped frames, ISP color-space mix-up, display sync glitches | `a playful translucent iridescent glass prism fox-like Studio Ghibli spirit with rainbow light refractions, gleefully juggling misaligned glowing translucent cyan, magenta, and gold film-strip frames` | Splitting monitor visuals into Picasso-like mismatched halves, hiding one glowing frame behind its back, snapping frames neatly into sync when caught. |
| `eth_phantom` | Ethernet MAC/PHY CRC errors, packet loss, link flaps, pause-frame congestion | `a whimsical electric-blue spark sprite with folded origami paper-airplane wings and luminous antennae, zipping playfully through the air while dropping and tangling streams of tiny glowing folded letter-envelopes tied with blue threads` | Tossing glowing envelopes off-course, endlessly bowing in a pause-frame traffic jam, flying in tidy formation once synced. |
| `toddler_tornado` | 3-year-old bedtime meltdowns, toy explosions, unstoppable toddler energy | `a whimsical miniature Studio Ghibli swirling pastel breeze vortex sparkling with sunlit leaves, gently orbiting the toddler while lifting plush green dinosaurs, chunky colorful crayons, and wooden blocks in a joyful zero-gravity halo` | Turning a tidy living room into a floating dinosaur galaxy in 3 seconds, then dissolving softly into warm twinkling motes when calmed. |

---

## 4. Recurring World Backdrops & Lived-In Props

- **Digital IC Verification Studio & Meeting Rooms (75% Work + 10% Crossover)**:
  - *Lighting*: Cozy sunlit semiconductor engineering studio — warm morning/afternoon sunbeams through tall windows + warm brass desk lamp blending softly with cyan/gold abstract monitor glow (never grim dark cubicles).
  - *Signature Props*: Dual widescreen monitors displaying **abstract glowing emerald/amber/red wavy waveform traces (zero text)**, mechanical keyboard, steaming ceramic coffee mug, sunlit glass-walled standup room with a clean whiteboard covered in colorful block-and-arrow diagrams (zero words), corkboard of blank pastel sticky notes, green FPGA dev board prop, and a **recurring heartwarming Easter egg: a tiny green plush toy dinosaur perched on top of the left monitor**!
- **Cozy Family Apartment (15% Life + 10% Crossover)**:
  - *Lighting*: Warm cream morning sunlight through sheer curtains, dappled oak floor shadows, transitioning to Miyazaki golden-hour sunset amber/lavender and warm tungsten evening lamp glow in Panel 8.
  - *Signature Props*: Colorful interlocking foam play mat, scattered wooden blocks and plush dinosaurs, the plump British Shorthair blue-and-white cat loafing on a sunbeam cushion or sofa arm, illustrated picture books (art only, zero text), wife's open silver laptop showing abstract colorful line/scatter plots beside tabbed academic papers and oversized ceramic mug, Grandma's plate of freshly sliced apples/tangerines, leafy potted plants on the windowsill.

---

## 5. Tailored Worked Panel Prompt Examples

### Worked Example 1 — IC Office Comedic Peak (Panel 4, `work` / DMA)
```text
Studio Ghibli hand-drawn 2D anime film still, warm hand-painted watercolor and opaque gouache background, soft cel-shaded characters with fine sepia-ink outlines. Dynamic slight low-angle medium-wide shot inside a cozy sunlit digital IC engineering studio with dual monitors, a tiny green plush dinosaur perched on top of the left monitor, wooden desk clutter, and a corkboard of blank pastel sticky notes. Warm late-afternoon sunbeams mix with magical golden-amber glow bursting playfully out of the monitors. On the left, a youthful, energetic 30-year-old Chinese male IC verification engineer with NO glasses, fresh sunny features, clear bright dark eyes, soft natural Japanese-style slightly tousled short dark-brown hair, wearing an open relaxed light olive-beige cotton overshirt over a clean white crewneck tee and relaxed tapered navy trousers, clutches his ceramic coffee mug in wide-eyed theatrical disbelief. Beside him, a lively 29-year-old Chinese male RTL designer with neat spiky short black hair, wearing a navy-and-white striped polo shirt with a lightweight headset around his neck, leans back dramatically holding a dry-erase marker like a fencing sword. Bursting comically between the two monitors is a mischievous small Studio Ghibli soot-sprite-like glowing charcoal-and-amber gremlin wearing oversized brass aviator goggles and a cheeky grin, riding a tiny runaway wooden conveyor belt overflowing with bouncing glowing golden-amber cube data packets in swirling playful wind lines. Maintain exact character faces, hairstyles, glasses (no glasses on protagonist), outfits, proportions, and hand-painted Studio Ghibli watercolor style from the reference image(s). Strictly no text, no speech bubbles, no captions, no letters, no numbers, no logos, no watermarks; the computer monitors display only abstract glowing green and red wavy waveform traces.
```

### Worked Example 2 — Sunlit IC Standup Resolution (Panel 8, `work` / Team Payoff)
```text
Studio Ghibli hand-drawn 2D anime film still, warm hand-painted watercolor and opaque gouache background, soft cel-shaded characters with fine sepia-ink outlines. Warm golden-hour medium-wide shot inside a cozy sunlit semiconductor engineering meeting room with warm sunset amber light streaming through tall windows, a whiteboard showing neat colorful geometric block-and-arrow diagrams (zero words), and potted greenery on the windowsill. Around a wooden table with steaming ceramic coffee mugs and laptops showing clean glowing green abstract status bars (no text), a youthful, energetic 30-year-old Chinese male IC verification engineer with NO glasses in a relaxed light olive-beige cotton overshirt over a clean white tee gives an upbeat fist-bump to a lively 29-year-old Chinese male RTL designer in a navy-and-white striped polo shirt with a headset around his neck. Standing beside them with a relaxed approving smile and steaming insulated tumbler is an approachable, sharp 35-year-old Chinese verification lead in a smart-casual charcoal knit vest over a sky-blue collared shirt. Maintain exact character faces, hairstyles, glasses (no glasses on protagonist), outfits, proportions, and hand-painted Studio Ghibli watercolor style from the reference image(s). Strictly no text, no speech bubbles, no captions, no letters, no numbers, no logos, no watermarks.
```

---

## 6. Master Cast Sheet Prompt

Run once in **Mode 0** via `generate_image` (`AspectRatio: "16:9"`, `ImageName: "master_cast_sheet"`), copy the resulting PNG to `<REPO>/assets/characters/default_user/cast_sheet.png`, preview it alongside Section 7 for user sign-off, and lock it via `manage_persona_updates.py confirm`. Keeps **7 fixed core humans + 1 locked British Shorthair blue-and-white cat** crisp and high-resolution across 365 days (occasional guest coworkers remain unpinned):

```text
Studio Ghibli hand-drawn 2D anime animation character model sheet on a warm cream watercolor paper background with soft matte grain and gentle ground shadows, fine sepia-ink outlines, soft 2-tone cel shading, bright youthful warm daylight palette. Wide horizontal lineup featuring seven recurring human characters standing side-by-side plus one adorable family cat with crisp high-detail expressive faces and accurate relative height proportions across the full frame (work colleagues on the left, protagonist in the center bridging work and family on the right): (1) an approachable, sharp, youthful 35-year-old Chinese verification lead with tidy modern short black hair, fresh smooth face without heavy wrinkles, sleek rectangular glasses, relaxed friendly smile, smart-casual charcoal knit vest over a crisp sky-blue collared shirt and slim dark trousers, holding a steaming insulated tumbler; (2) a lively 29-year-old Chinese male RTL designer with neat slightly spiky short black hair, mischievous confident grin, navy-and-white striped polo shirt with a lightweight headset around his neck, slim khaki pants, sneakers, holding a dry-erase marker; (3) a youthful, energetic, handsome 30-year-old Chinese male IC verification engineer wearing NO glasses at all, fresh smooth sunny features, clear bright expressive dark eyes, soft natural Japanese-style slightly tousled short dark-brown hair with airy bangs, cheerful easygoing smile, dressed in youthful Japanese minimalist City-Boy casual style—an open relaxed light olive-beige cotton overshirt layered over a clean bright white crewneck tee, relaxed wide-tapered navy trousers, and clean cream canvas sneakers, casually holding a ceramic coffee mug; (4) a vibrant, youthful 29-year-old Chinese female PhD candidate with dark hair in a fresh loose low bun with soft airy bangs, sleek tortoiseshell glasses, sparkling cheerful smile, cozy oatmeal-cream knit cardigan over a soft white top, slim cropped dark trousers, holding a closed silver laptop; (5) an energetic 3-year-old Chinese toddler boy, waist-high to the adults with chubby Ponyo-style rosy cheeks, fluffy round dark mop-top hair, sparkling curious eyes, sunny-yellow T-shirt with a cute small green dinosaur silhouette under sky-blue denim overalls and tiny yellow sneakers, hugging a small green plush T-Rex; sitting neatly beside the toddler's feet is a plump, adorable British Shorthair blue-and-white bicolor cat with round chubby cheeks, soft slate blue-gray ears/back and symmetric face cap with a crisp white inverted-V blaze down the nose, snowy white chest and paws, and big round warm amber-copper eyes; (6) a warm practical 60-year-old Chinese grandmother with neat short dark hair showing subtle silver strands at the temples, wise kind laugh lines, cozy indigo-patterned cotton apron over a muted sage-green knit vest and cream blouse, holding a plate of sliced bright tangerines; (7) on the far right beside the grandmother, a gentle, quiet 63-year-old Chinese grandfather with neat short silver-gray hair, thin kind features, calm soft warm smile, wearing a cozy soft warm-taupe knit cardigan sweater over a light cream collared shirt and relaxed dark trousers. Tucked discreetly in the far bottom-left margin as three tiny charming Studio Ghibli spirit cameos (leaving generous breathing room around all figures) are a tiny charcoal-and-amber goggled soot-sprite on golden cubes, a tiny iridescent prism fox sprite, and a tiny electric-blue origami-winged spark sprite. Strictly no text, no names, no labels, no numbers, no height ruler lines, no speech bubbles, no borders, no watermarks.
```

---

## 7. Mode 0 Persona & Cast Confirmation Summary (角色卡确认单)

Present this summary together with the preview of `<REPO>/assets/characters/default_user/cast_sheet.png` to `default_user` before running `manage_persona_updates.py confirm`:
- **画风与 365 天锁脸策略**: 锁定 **Studio Ghibli（吉卜力工作室手绘水彩风）**，每日 **8 格**，严格无图内文字气泡；整体 **有趣、活泼、适当夸张、总体向上**。首次确认后锁定 `assets/characters/default_user/cast_sheet.png`，之后每日画图均以 `[cast_sheet.png, panel_01.png]` 双参考链锁脸！
- **题材比例与重心**: **`work: 75% / life: 15% / crossover: 10%`**（纯工作:生活 = **5:1**），高度聚焦半导体/数字 IC 前端验证日常职场英语交流（站会、bug triage、波形 debug、RTL-vs-DV spec 讨论、testplan/code review、regression 升级、tape-out 冲刺、跨团队 DMA/Video/Ethernet 对接）。
- **固定锁脸阵容（7 位核心人物 + 1 只英短蓝白猫咪，从左到右）**:
  - **职场搭档（左侧 2 位固定同事）**: `dv_lead`（35岁清爽利落验证 Lead）、`rtl_colleague`（29岁机灵靠谱 RTL 设计师）。
  - **主角 C 位（中间）**: `protagonist`（30岁年轻清爽 IC 验证工程师，**不戴眼镜**，年轻日系简约休闲穿搭：浅橄榄米色宽松棉质衬衫外套 + 白T + 藏青宽松锥形裤 + 米白帆布鞋）。
  - **家庭核心（右侧 4 位 + 猫咪）**: `wife`（29岁年轻灵动在读博士妈妈）、`son`（3岁元气恐龙小男孩）、`cat`（圆脸萌系**英短蓝白猫咪**）、`grandma`（60岁温柔淡定奶奶）、`grandpa`（63岁温和安静爷爷，平时极少出镜，偶发温和出镜保持尊重与温暖，绝不拿病情开玩笑）。
  - **客串同事不锁脸**: 其余偶尔客串的跨团队同事（SoC 架构师、固件工程师、QA/CAD、实习生、PM 等）按集随机客串，不占锁脸表！
- **喜剧精灵隐喻**: `dma_gremlin`、`video_imp`、`eth_phantom`（工作高频）+ `toddler_tornado`（家庭/联动彩蛋）；办公室左显示器上方常驻一只绿色毛绒小恐龙。
