---
# ==============================================================================
# Pluggable Persona Card Template | 可插拔人物信息卡片模板
# ==============================================================================
# How to use / 使用方法 (2 minutes):
# 1. Copy this file to `profile/cards/<your_name>.md` (or edit `profile/cards/default.md`).
#    复制本文件为 `profile/cards/<你的名字>.md`（或直接编辑 `profile/cards/default.md`）。
# 2. Replace the example values below with your own English level, work/study
#    context, everyday life, and preferred comic style.
#    将下方示例内容替换为你的英语基础、工作/学习领域、生活成员与漫画偏好。
# 3. Plug it in (or let `prepare_daily_brief.py` auto-sync on edit):
#    python3 .agents/skills/daily-english-comic/scripts/sync_persona_card.py \
#      --repo-root . --card profile/cards/<your_name>.md --json
#
# Parsing tip / 语法提示:
# Keep YAML simple (no anchors/multiline `>-` blocks; quote strings containing `:`).
# Same `user_id` preserves your SRS history & streak; changing `user_id` resets them.
# 保持相同 `user_id` 修改卡片会保留学习进度与连击；更换 `user_id` 会自动重置为新用户状态。
# ==============================================================================

schema_version: "1.0.0"

# Unique slug matching this card filename (e.g. "alice", "default")
card_id: "my_persona"

# Learner identity: keep unchanged when updating your own card; change for a brand-new user
user_id: "my_user"

# Friendly display name used in briefs and reports / 显示昵称
display_name: "Your Name"

# Native language code for study notes & Chinglish/L1 pitfall notes (e.g. "zh-CN", "ja-JP")
native_language: "zh-CN"

# --- English Proficiency Calibration | 英语水平校准 ---
# Historical exam or self-assessment baseline / 历史考试成绩或基础描述
baseline_exam: "CET-6 ~480 (or IELTS 6.0 / TOEIC 750 / self-assessed)"

# Current estimated CEFR level (e.g. A2, B1, B1+, B2-rusty, B2, B2+, C1)
estimated_cefr: "B2-rusty"

# Target active proficiency level (e.g. B1+/B2-active, B2+/C1-active, C1/C2-fluent)
target_cefr: "B2+/C1-active"

# Priority registers & vocabulary themes / 词汇与表达侧重点
vocabulary_focus:
  - "idiomatic_spoken"
  - "workplace_communication"
  - "daily_life_expression"

# --- Work / Study Profile | 工作或学业背景 ---
# Job title or academic major (e.g. Product Manager / Pediatrician / CS Graduate Student)
work_role: "Product Manager"

# 2-5 core professional or study domains rotated across work/crossover stories
work_domains:
  - "Product Strategy"
  - "User Research"
  - "Cross-Functional Launch"

# Typical daily work/study situations for comic plots
work_contexts:
  - "roadmap prioritization meetings"
  - "last-minute stakeholder feedback"
  - "sprint demos and retrospective banter"
  - "debugging user funnel drop-offs"

# --- Life Profile | 日常生活背景 ---
# Family, friends, roommates, or pets who can appear as recurring cast members
life_members:
  - "partner"
  - "energetic orange cat"
  - "weekend running club friends"

# Typical everyday life moments for comic plots
life_contexts:
  - "morning coffee rituals and commute quirks"
  - "cooking experiments and grocery runs"
  - "weekend workouts and outdoor adventures"
  - "work-life balance humor"

# --- Comic & Curriculum Preferences | 漫画风格与每日配额 ---
# Default is "Studio Ghibli" (hand-painted watercolor/gouache, text-free art)
art_style: "Studio Ghibli"

# Number of comic panels per daily lesson (recommended: 8)
panel_count: 8

# Narrative tone tags / 剧情基调
tone:
  - "humorous"
  - "lively"
  - "slightly_exaggerated"
  - "uplifting"

# Ratio across work / life / crossover stories (must sum to 1.0)
work_life_ratio:
  work: 0.4
  life: 0.4
  crossover: 0.2

# Daily target item quotas / 每日学习配额
daily_quotas:
  words: 5
  phrases: 3
  patterns: 2
  review_callbacks: 2

# Optional themes to prioritize or avoid / 偏爱或避开的话题（可留空 []）
favorite_themes: []
avoid_themes: []

# Etymology explanation depth ("root_origin_and_cognates" recommended)
preferred_etymology_depth: "root_origin_and_cognates"
---

## Cast Visual Anchors
<!--
Describe recurring characters visually (age, hair, glasses, outfit, vibe) so
the image generator keeps them consistent across all 8 panels.
Format: `- cast_id: purely visual description (no embedded text)`
请用纯视觉描述定义常驻角色（年龄、发型、穿搭、神态），便于 8 格漫画保持人物一致。
-->
- protagonist: Late-20s East Asian professional with short tidy hair, smart-casual knit sweater, canvas tote bag, expressive optimistic eyes, warm everyday demeanor
- partner: Cheerful supportive partner in a relaxed denim jacket holding a reusable coffee tumbler and grocery bag
- colleague: Sharp-witted teammate wearing wireless headphones and holding a colorful sticky-note pad

## Comedic Metaphors & Spirits
<!--
Optional Ghibli-inspired whimsical spirits for slightly exaggerated ("适当夸张")
comedic beats—e.g. deadline dragons, inbox gremlins, sleepy alarm clouds.
Format: `- spirit_id: playful visual metaphor description`
可选：为“适当夸张”的搞笑桥段定义吉卜力风小精灵隐喻。
-->
- scope_creep_gremlin: Tiny mischievous soot-sprite-like creature stacking floating glowing sticky notes higher and higher
- coffee_sprite: Cheerful translucent amber steam spirit swirling out of a ceramic mug to recharge tired eyes

## Scenario Ideas & Personal Hooks
<!--
Add real-life quirks, pet peeves, or recurring funny moments from your own
week so the daily comic feels unmistakably yours!
欢迎写下你日常工作/生活中的真实趣事、吐槽点或小确幸，让故事更有代入感。
-->
- Trying to explain a complex roadmap trade-off before morning caffeine kicks in
- Negotiating with a stubborn pet who sits directly on the laptop keyboard during a video call
- Turning a chaotic weekday afternoon into a cozy, uplifting evening victory

## Extra Notes
<!--
Any extra coaching instructions for the daily agent (e.g. British vs. American
spelling, upcoming interview prep, topics to explain with extra nuance).
其他补充说明（如偏爱美式/英式表达、近期面试/汇报需求、想重点强化的语法痛点等）。
-->
Keep dialogues crisp, natural, and idiomatic rather than textbook-stiff. Highlight common L1-to-English phrasing traps clearly in study notes.
