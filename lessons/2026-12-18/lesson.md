---
schema_version: "1.0.0"
lesson_id: "lesson-2026-12-18"
date: "2026-12-18"
title_en: "The Friday 4:55 PM DMA Merry-Go-Round"
title_zh: "周五 4:55 的 DMA 旋转木马惊魂"
category: "work"
domains: ["DMA"]
difficulty_cefr: "B2+"
tone_tags: ["humorous", "lively", "slightly_exaggerated", "uplifting"]
art_style: "Studio Ghibli"
panel_count: 8
---

# The Friday 4:55 PM DMA Merry-Go-Round

> **周五 4:55 的 DMA 旋转木马惊魂**

- **Date**: `2026-12-18` | **Category**: `work` | **Domains**: `DMA` | **CEFR**: `B2+`
- **Art Style**: Studio Ghibli | **Tone**: humorous, lively, slightly_exaggerated, uplifting
- **Cast**: `protagonist`, `rtl_colleague`, `dv_lead`, `dma_gremlin`
- **Story Summary**: 周五下午 4:55，正当主角准备收工回家陪娃和撸猫时，最后一条 DMA scatter-gather 回归用例突然爆红！一只戴着黄铜护目镜的煤球 DMA 小怪顺着循环描述符链冲出屏幕，把总线堵成旋转木马。在机灵的 RTL 搭档和淡定验证 Lead 的默契配合下，三人抽丝剥茧找出元凶指针，三行代码化解死锁，在夕阳余晖中击掌准点收工！

## Today's Targets (今日学习目标)

- **Words (5)**: `intermittent` · `throttle` · `culprit` · `unravel` · `mitigate`
- **Phrases (3)**: `call it a day` · `pin down` · `out of the woods`
- **Patterns (2)**: `No sooner had S + V-ed ... than + S2 + V2-ed ...` · `Correct me if I'm wrong, but ...`

---

## Panel 1

![Panel 1](./images/panel_01.png)

> *Friday, 4:55 PM. All 999 regression seeds are glowing green, and weekend freedom is five minutes away.*
> 周五下午 4:55。999 条回归用例一片翠绿，距离周末自由只剩最后五分钟。

- **protagonist**: One last DMA seed left and it's almost done—I might actually **call it a day** on time for once! `p_call_it_a_day`
  - 就剩最后一条 DMA 用例快跑完了——我今天居然真能准点收工下班！

## Panel 2

![Panel 2](./images/panel_02.png)

> *Never celebrate before the final seed finishes.*
> 永远别在最后一条用例跑完前开香槟。

- **protagonist**: Are you kidding me? No sooner had I zipped up my backpack than the final DMA test flared red! `s_no_sooner_than`
  - 开什么玩笑？我刚拉上背包拉链，最后一条 DMA 测试就爆红了！
- **protagonist**: And of course it's that sneaky **intermittent** stall that only shows up once every five hundred seeds. `w_intermittent`
  - 而且偏偏是那个每五百个随机种子才露一次面的幽灵级间歇性卡死。

## Panel 3

![Panel 3](./images/panel_03.png)

> *When a DMA bug strikes at 4:56 PM, the classic RTL-versus-DV banter begins.*
> 下午 4:56 冒出 DMA Bug，经典的 RTL 与 DV 拌嘴环节准时开场。

- **rtl_colleague**: Whoa, don't look at me! That scatter-gather engine passed every smoke test on my bench this morning.
  - 喂，别看我呀！这颗 scatter-gather 引擎早上在我自己环境里冒烟测试全过了。
- **protagonist**: Relax, I'm not pointing fingers—help me **pin down** why the channel locks up right on a ring wrap-around! `p_pin_down`
  - 别紧张，我没打算甩锅——快帮我一起锁定一下，为啥通道一到环形回绕地址就锁死了！

## Panel 4

![Panel 4](./images/panel_04.png)

> *Inside the waveform, the scatter-gather descriptor ring has turned into a runaway carnival ride.*
> 波形背后，scatter-gather 描述符环已经变成了一台失控的游乐场旋转木马。

- **rtl_colleague**: Yikes—those back-to-back bursts are piling up so fast they're starting to **throttle** the entire AXI bus! `w_throttle`
  - 哎呀——这波连续突发传输堆得太猛，整条 AXI 总线都要被彻底限流堵死了！
- **protagonist**: Look at that address trace—it's spinning in circles like a merry-go-round that forgot how to stop!
  - 快看这条地址波形——它像一台忘了刹车的旋转木马一样原地转圈！

## Panel 5

![Panel 5](./images/panel_05.png)

> *Just in time, the verification lead drops by with fresh eyes—and a fresh mug of tea.*
> 恰逢其时，验证 Lead 端着热茶走过来——旁观者清，转机出现。

- **dv_lead**: Easy, guys—zoom in two cycles before the stall. Which descriptor is the actual **culprit** here? `w_culprit`
  - 别急，伙计们——往卡死前放大两个周期看看。这里真正的罪魁祸首是哪条描述符？
- **protagonist**: Hold on! Correct me if I'm wrong, but this last descriptor's next-pointer loops straight back to itself! `s_correct_me_if_wrong`
  - 等等！如果我看错了请纠正我，但最后这条描述符的下一个指针居然直接指回了自己！

## Panel 6

![Panel 6](./images/panel_06.png)

> *One missing end-of-ring check—and suddenly the whole mystery clicks into place.*
> 少了一个环形尾指针判断——整团迷雾瞬间豁然开朗。

- **rtl_colleague**: Ooh, busted! When the ring wraps on an unaligned burst, my state machine skips the terminal flag.
  - 哎呀，破案了！环形队列遇到非对齐突发回绕时，我的状态机把终止标志给跳过去了。
- **protagonist**: Nice catch! Once we **unravel** that wrap-around corner case, the fix is literally three lines of RTL. `w_unravel`
  - 抓得漂亮！把那个回绕边界条件抽丝剥茧理顺之后，修复也就三行 RTL 代码的事。

## Panel 7

![Panel 7](./images/panel_07.png)

> *Three lines of RTL plus one crisp assertion, and seed #1000 sails straight through.*
> 三行 RTL 修复加上一条精准断言，第 1000 条用例丝滑通过。

- **dv_lead**: Clean patch—and adding that guard assertion will nicely **mitigate** any future self-loop risk before tape-out. `w_mitigate`
  - 补丁很干净——顺手加上那条保护断言，能在流片前稳稳缓解以后所有自循环风险。
- **rtl_colleague**: Green across the board! Okay, I officially owe you iced Americanos on Monday morning.
  - 全线飘绿！行，周一早上的冰美式我正式包了。

## Panel 8

![Panel 8](./images/panel_08.png)

> *5:15 PM. Golden sunset, clean regression, and a weekend well earned.*
> 下午 5:15。金色晚霞、全绿回归，以及一个实至名归的轻松周末。

- **protagonist**: Deal! Looks like we're officially **out of the woods**—now let's **call it a day** before another bug wakes up! `p_out_of_the_woods` `p_call_it_a_day`
  - 一言为定！看来咱们正式脱离险境了——趁下一个 Bug 还没睡醒，赶紧收工回家！

---

## Daily Check-in (每日互动打卡)

完成下面 2~3 分钟的轻松互动后，系统会自动更新你的词汇记忆曲线（SRS）与个人画像：

1. **[comprehension] `chk_01_comprehension`** (Targets: `culprit`, `Correct me if I'm wrong, but ...`)
   - 趣味回顾：在第 5 格里，主角不用生硬的“你写错了”，而是用哪个高情商句式优雅指出了 DMA 描述符自循环的 culprit（元凶）？
   - *Quick recap: In Panel 5, which diplomatic pattern did the protagonist use to point out the DMA descriptor culprit without sounding confrontational?*

2. **[sentence_making] `chk_02_sentence`** (Targets: `intermittent`, `throttle`, `pin down`, `No sooner had S + V-ed ... than + S2 + V2-ed ...`)
   - 一句实战造句：挑今天最顺手的 1–2 个表达（比如 `intermittent` / `throttle` / `pin down` / `No sooner had ... than ...`），结合你这周真实的 IC 验证工作或家里撸猫带娃瞬间造一句英文吧！
   - *Write one quick English sentence using 1–2 targets from today about a real IC verification moment or home life scene!*

3. **[self_rating] `chk_03_rating`** (Targets: `intermittent`, `throttle`, `culprit`, `unravel`, `mitigate`, `call it a day`, `pin down`, `out of the woods`, `No sooner had S + V-ed ... than + S2 + V2-ed ...`, `Correct me if I'm wrong, but ...`)
   - 一句话超轻量打卡：直接回我一句自然语言就行（无需 JSON！）——顺手提一下今天漫画好不好玩、难度偏简/刚好/偏难，以及哪些词还模糊或不熟（例如：“今天挺有意思，难度刚好；throttle 和 unravel 有点模糊，其他都熟；造句：...”）。
   - *Reply in one casual sentence with fun/difficulty feedback, any fuzzy/unfamiliar terms, and your practice sentence!*

> *Optional Persona Update / 顺手更新人物卡片*: 如果你的工作模块、生活近况或偏好有变化，或者有待确认的人物卡更新建议，也可以直接回复告诉教练；系统只会在你明确提出或确认后更新人物卡片。

---

- Interactive Comic Reader: [lesson.html](./lesson.html)
- Detailed Etymology & Study Notes: [notes.md](./notes.md)
- Interaction Template: [interaction_template.json](./interaction_template.json)
