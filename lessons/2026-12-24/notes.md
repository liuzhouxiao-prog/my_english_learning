---
schema_version: "1.0.0"
lesson_id: "lesson-2026-12-24"
date: "2026-12-24"
type: "study_notes"
title_en: "The Greedy DMA Cafeteria Line"
title_zh: "贪吃 DMA 霸占总线食堂窗口"
category: "work"
difficulty_cefr: "B2"
vocabulary_count: 7
phrases_count: 4
patterns_count: 2
---

# Study Notes: The Greedy DMA Cafeteria Line

> **贪吃 DMA 霸占总线食堂窗口** (`2026-12-24` · `work`)

## Overview Summary (今日知识清单)

| ID | Type | Term / Pattern | Meaning (ZH) | Panels | Tag |
| --- | --- | --- | --- | --- | --- |
| `w_priority` | Word | **priority** | 优先级；优先权；优先事项（IC 仲裁中的 high/low priority） | P1, P7 | New |
| `w_bandwidth` | Word | **bandwidth** | 带宽；总线吞吐能力；（外企职场口语高频）个人时间/精力余量 | P1, P6 | New |
| `w_starve` | Word | **starve** | 饿死；极度饥饿；（IC 总线/仲裁/FIFO）“饿死”、长期拿不到带宽或数据 | P2, P5, P8 | New |
| `w_fairness` | Word | **fairness** | 公平性；公正；（芯片总线仲裁中的）带宽/调度公平性 | P4, P6 | New |
| `w_threshold` | Word | **threshold** | 阈值；临界值；门槛（IC 验证高频词：水位阈值/突发阈值） | P5 | New |
| `w_bottleneck` | Word | **bottleneck** | 瓶颈；卡脖子环节；限制整体吞吐的窄口 | P2, P7 | Review |
| `w_backfire` | Word | **backfire** | 适得其反；弄巧成拙；帮了倒忙 | P2, P7 | Review |
| `p_corner_case` | Phrase | **corner case** | 边界极端场景；角落极端用例（IC 验证 #1 高频行业表达！） | P1, P6 | New |
| `p_walk_through` | Phrase | **walk through** | 带某人一步步过一遍（波形、代码、设计方案或 Bug 根因） | P3, P8 | New |
| `p_hog_the_bus` | Phrase | **hog the bus** | 霸占总线；独占全部带宽不撒手（IC 仲裁地道幽默表达！） | P4, P6 | New |
| `p_hold_off_on` | Phrase | **hold off on** | 先暂缓；先别急着（改代码、合分支或做某决定） | P3, P8 | Review |
| `s_what_tripped_us_up` | Pattern | **What tripped us up was ...** | 把咱们绊倒/坑住的其实是……（站会复盘、讲解 Bug 根因与排坑经验时极度地道自然的主语从句强调句！） | P4 | New |
| `s_instead_of_why_dont_we` | Pattern | **Instead of + V-ing ..., why don't we ...?** | 与其……，咱们不如……？（比 Rather than 更口语高频的建设性提议神句，开会提优化方案、在家商量计划都百搭！） | P5 | New |

---

## 1. Core Vocabulary (核心词汇 · 词根词源与派生拓展)

### `w_priority` priority /praɪˈɒr.ə.ti/ (n.) — `B2`

- **中文释义**: 优先级；优先权；优先事项（IC 仲裁中的 high/low priority）
- **English Definition**: The state or level of being treated as more important or served ahead of other tasks, requests, or hardware channels.
- **Comic Panels**: Panel 1, Panel 7

#### Word Roots & Affixes (词根词缀拆解)

| Part | Meaning |
| --- | --- |
| `pri / prior` | Latin prior: former, earlier, first（在前的、排首位的，与 prime、primary 同源） |
| `-ity` | noun suffix: state or quality（抽象名词后缀） |

- **Etymology (词源故事)**: 源自拉丁语 prior（在前的、优先的），加上名词后缀 -ity，字面意思就是“排在最前面的资格”。在数字芯片设计里，strict priority（严格优先级）与 round-robin（轮询）是仲裁器的两大基石；在日常职场里，top priority / set priorities 也是站会和排期的高频词。
- **Memory Hook (记忆钩子)**: 联想拉丁词根 prior（在先）：谁排在队头谁就有 priority——但切记，strict priority 设得太死容易把后排通道饿死！
- **Nuance Compare (近义辨析)**: 基础词 important 只说“重要”；priority 明确强调“排先后次序”，汇报工作时说 'Closing DMA coverage is our top priority this week' 比 'It is very important' 更干练专业。

#### Cognate Derivatives (同源派生词家族)

| Word | POS | Meaning (ZH) |
| --- | --- | --- |
| **prioritize** | `v.` | 按优先级排序；优先处理（如 prioritize tape-out blockers） |
| **prior** | `adj.` | 先前的、在……之前（如 prior to RTL freeze） |
| **primary** | `adj.` | 首要的、主要的（同源词根 pri） |
| **high-priority** | `adj.` | 高优先级的（IC 文档高频合成形容词） |

#### Extra Examples (工作与生活拓展例句)

- `[work]` Real-time video frames usually get higher priority than background DMA memory copies.
  - 实时视频帧通常会拿到比后台 DMA 内存搬运更高的优先级。
- `[life]` Getting our three-year-old to bed by 9:30 PM is our top weekday priority.
  - 工作日晚上九点半前把三岁儿子哄睡是咱们全家的头号优先事项。

### `w_bandwidth` bandwidth /ˈbænd.wɪdθ/ (n.) — `B2`

- **中文释义**: 带宽；总线吞吐能力；（外企职场口语高频）个人时间/精力余量
- **English Definition**: The maximum rate of data transfer across a bus or network; in workplace English, a person's available time or mental capacity.
- **Comic Panels**: Panel 1, Panel 6

#### Word Roots & Affixes (词根词缀拆解)

| Part | Meaning |
| --- | --- |
| `band` | frequency band（频带、波段） |
| `width` | Old English wīd (wide) + -th（宽度） |

- **Etymology (词源故事)**: 20 世纪无线电与通信工程合成词（band 频带 + width 宽度），原指信号占据的频带宽度，随后成为芯片总线与网络吞吐率的绝对核心词（如 AXI bandwidth、DDR bandwidth）。更妙的是，外企和硅谷工程师把 bandwidth 借用到口语中，优雅表示“一个人的精力/时间带宽”！
- **Memory Hook (记忆钩子)**: 一词双杀神技能：测 DMA 吞吐用 max bandwidth，跟 PM 礼貌说这周排满腾不出手说 'I don't have the bandwidth for an extra block this week'！
- **Nuance Compare (近义辨析)**: 技术上比笼统的 speed 更精准（bandwidth 指单位时间的数据吞吐量，latency 才是单次延迟）；职场口语里说 'I'm short on bandwidth' 比生硬的 'I am too busy' 显得从容又专业。

#### Cognate Derivatives (同源派生词家族)

| Word | POS | Meaning (ZH) |
| --- | --- | --- |
| **high-bandwidth** | `adj.` | 高带宽的（如 HBM = High Bandwidth Memory） |
| **broadband** | `n.` | 宽带 |
| **narrowband** | `n.` | 窄带 |

#### Extra Examples (工作与生活拓展例句)

- `[work]` That fairness tweak preserved 85% of the peak DDR bandwidth for the video pipeline.
  - 那个公平性调整为视频流水线保留了 85% 的峰值 DDR 带宽。
- `[work]` Sorry, I don't have the bandwidth to review that extra testplan until Friday afternoon.
  - 不好意思，这周五下午之前我确实腾不出精力来评审那份额外的测试计划。

### `w_starve` starve /stɑːv/ (v.) — `B2`

- **中文释义**: 饿死；极度饥饿；（IC 总线/仲裁/FIFO）“饿死”、长期拿不到带宽或数据
- **English Definition**: To suffer from extreme lack of food; in IC and systems engineering, to be perpetually denied bus access, CPU cycles, or data.
- **Comic Panels**: Panel 2, Panel 5, Panel 8

#### Word Roots & Affixes (词根词缀拆解)

| Part | Meaning |
| --- | --- |
| `steorfan / starve` | Old English steorfan: to die, perish（原指枯竭死亡，与德语 sterben 同源；16 世纪起特指饿死） |

- **Etymology (词源故事)**: 源自古英语 steorfan（死亡、枯竭），16 世纪起专门指“因断粮而饿死”。计算机与芯片架构师极其形象地借用了这个词：如果仲裁器偏心高优先级通道，让低优先级通道永远抢不到总线授权（grant），就叫 channel starvation / Channel 2 is starving！
- **Memory Hook (记忆钩子)**: 今天漫画的绝妙双关：第 2 格低优先级 DMA 通道抢不到总线快 starve（饿死），第 8 格忙到中午老爸自己也 starting to starve（饿扁了）！
- **Nuance Compare (近义辨析)**: 不要再用中式直译 *Channel 2 gets no data for a long time*！直接用地道 IC 术语：'Low-priority channels will starve under strict priority'，精准又生动。

#### Cognate Derivatives (同源派生词家族)

| Word | POS | Meaning (ZH) |
| --- | --- | --- |
| **starvation** | `n.` | 饥饿；总线/资源饿死（芯片仲裁必考词：bus starvation！） |
| **starving** | `adj.` | 快饿扁了的（口语：I'm starving!） |
| **bandwidth-starved** | `adj.` | 带宽严重饥渴/吃不饱的 |

#### Extra Examples (工作与生活拓展例句)

- `[work]` Without an aging counter, low-priority Ethernet queues can easily starve during heavy DMA bursts.
  - 如果没有老化计数器，重负载 DMA 突发期间低优先级以太网队列很容易被饿死。
- `[life]` After two hours at the playground, both Daddy and the toddler came home starving!
  - 在游乐场疯玩两小时后，老爸和三岁儿子回到家全都饿扁了！

### `w_fairness` fairness /ˈfeə.nəs/ (n.) — `B2`

- **中文释义**: 公平性；公正；（芯片总线仲裁中的）带宽/调度公平性
- **English Definition**: Impartial and reasonable treatment; in hardware arbitration, ensuring every active master receives guaranteed access without starvation.
- **Comic Panels**: Panel 4, Panel 6

#### Word Roots & Affixes (词根词缀拆解)

| Part | Meaning |
| --- | --- |
| `fair` | Old English fæger: pleasing, clean, free from bias（洁净无偏私的 -> 公平的） |
| `-ness` | Old English noun suffix: state or quality（抽象名词后缀） |

- **Etymology (词源故事)**: 由古英语形容词 fæger（原意为清澈洁净、毫无偏私，后引申为“公平合理的”）加抽象名词后缀 -ness 构成。在芯片 SoC 互联和 DMA 仲裁架构文档里，arbitration fairness（仲裁公平性）与 latency/throughput 并列三大核心指标！
- **Memory Hook (记忆钩子)**: 写 UVM 仲裁 scoreboard 时别只测带宽，记得补上一条 fairness check（公平性检查），像食堂阿姨按顺序打饭一样不偏不倚！
- **Nuance Compare (近义辨析)**: 注意区分 fairness 与 equality：equality 指绝对一刀切平均分（每个通道各 33%）；fairness 则是工程里更聪明的“合理公平”（允许视频通道拿 85%，但保证其他通道每次都能轮到、绝不饿死）。

#### Cognate Derivatives (同源派生词家族)

| Word | POS | Meaning (ZH) |
| --- | --- | --- |
| **fair** | `adj.` | 公平的；合理的 |
| **unfair** | `adj.` | 不公平的 |
| **fairly** | `adv.` | 公平地；相当地 |

#### Extra Examples (工作与生活拓展例句)

- `[work]` We added a dedicated fairness assertion to verify that no AXI master waits over 64 cycles.
  - 我们加了一条专门的公平性断言，用来验证没有任何 AXI 主设备会等待超过 64 个周期。
- `[life]` In all fairness, Grandma's bedtime routine works much better than any parenting app we tried.
  - 平心而论，老妈那套哄睡流程比我们试过的任何育儿 App 都管用得多。

### `w_threshold` threshold /ˈθreʃ.həʊld/ (n.) — `B2`

- **中文释义**: 阈值；临界值；门槛（IC 验证高频词：水位阈值/突发阈值）
- **English Definition**: The exact numeric level, watermark, or point at which a hardware action, alarm, or transition is triggered.
- **Comic Panels**: Panel 5

#### Word Roots & Affixes (词根词缀拆解)

| Part | Meaning |
| --- | --- |
| `thresh` | Old English þrescan: to tread, trample, thresh（踩踏——进门必踩之处） |
| `-hold` | Old English -old / -wold: piece of wood（木条/门槛，与现代动词 hold 并非同源，属拼写类化） |

- **Etymology (词源故事)**: 源自古英语 þrescold，本义是家门口底部的木头“门槛”（人进出必踩的木条）。现代工程与科学英语把“跨过门槛触发新状态”的意象发扬光大，成为芯片 Spec 中极高频的“阈值”（如 FIFO watermark threshold 水位阈值、burst threshold 突发阈值、voltage threshold 阈值电压）。
- **Memory Hook (记忆钩子)**: 把 threshold 记成“门槛”：DMA 连续发包一脚跨过这道“门槛（hit the threshold）”，就得礼貌退一步让别的通道通行！
- **Nuance Compare (近义辨析)**: 昨天为了平滑过渡用了通用词 limit；今天正式升级到芯片工程最正宗的 threshold——limit 泛指“天花板上限”，而 threshold 精准指“一触碰就触发某个动作切换的临界阈值”（如触发 pause、切换仲裁通道、触发报警）。

#### Cognate Derivatives (同源派生词家族)

| Word | POS | Meaning (ZH) |
| --- | --- | --- |
| **watermark threshold** | `n. phr.` | 水位阈值（FIFO 流控核心术语！） |
| **threshold voltage** | `n. phr.` | 阈值电压（晶体管/工艺基础词） |
| **cross the threshold** | `phr.` | 跨过门槛；突破临界值 |

#### Extra Examples (工作与生活拓展例句)

- `[work]` When the FIFO fill level crosses the high-watermark threshold, the controller raises backpressure.
  - 当 FIFO 填充水位跨过高水位阈值时，控制器就会拉起背压信号。
- `[life]` Our British Shorthair cat has a very low noise threshold—one vacuum click and she vanishes under the bed.
  - 咱家英短蓝白猫对噪音的忍耐阈值极低——吸尘器一响，她瞬间钻床底消失。

### `w_bottleneck` bottleneck /ˈbɒt.əl.nek/ (n./v.) — `B2` `[SRS Review]`

- **中文释义**: 瓶颈；卡脖子环节；限制整体吞吐的窄口
- **English Definition**: A narrow point in a bus, arbiter, or workflow that slows down overall throughput or causes queues to back up.
- **Comic Panels**: Panel 2, Panel 7

#### Word Roots & Affixes (词根词缀拆解)

| Part | Meaning |
| --- | --- |
| `bottle` | Old French boteille < Late Latin butticula: small vessel（瓶子） |
| `neck` | Old English hnecca: neck（细窄瓶口） |

- **Etymology (词源故事)**: 由 bottle（瓶子）+ neck（细窄脖子）构成的形象合成词：瓶子再大，水倒出来也全卡在最细的瓶口处。在芯片性能分析和项目复盘里几乎天天出现。
- **Memory Hook (记忆钩子)**: 【昨日 fuzzy 精准复现】想想今天食堂打饭窗口：0 号通道堵在最窄的“瓶口（bottle + neck）”不走，后面两条通道立刻堵成大 bottleneck！
- **Nuance Compare (近义辨析)**: 记住高频动词搭配：create a bottleneck（制造瓶颈）、hit a bottleneck（撞上瓶颈）、clear/remove a bottleneck（疏通瓶颈）。

#### Cognate Derivatives (同源派生词家族)

| Word | POS | Meaning (ZH) |
| --- | --- | --- |
| **bottlenecked** | `adj.` | 卡在瓶颈里的 |
| **chokepoint** | `n.` | 咽喉卡点 |
| **throughput** | `n.` | 吞吐量 |

#### Extra Examples (工作与生活拓展例句)

- `[work]` Adding fair burst arbitration cleared the memory bottleneck without hurting video speed.
  - 加上公平突发仲裁后，既疏通了内存瓶颈，又没伤到视频传输速度。
- `[life]` The checkout counter turned into a huge bottleneck right before the holiday weekend.
  - 节前周末一到，超市收银台立刻变成了一个大瓶颈。

### `w_backfire` backfire /ˌbækˈfaɪər/ (v.) — `B2` `[SRS Review]`

- **中文释义**: 适得其反；弄巧成拙；帮了倒忙
- **English Definition**: To produce the opposite result of what was intended, causing an unexpected problem instead of an improvement.
- **Comic Panels**: Panel 2, Panel 7

#### Word Roots & Affixes (词根词缀拆解)

| Part | Meaning |
| --- | --- |
| `back` | Old English bæc: backward（向后、反向） |
| `fire` | Old English fȳr: fire, ignition（点火、开火） |

- **Etymology (词源故事)**: 原指发动机或火炮异常“向后回火”烧到自己，引申为“好心做的优化反而事与愿违、适得其反”。
- **Memory Hook (记忆钩子)**: 【昨日 unfamiliar 强化复现】昨天以太网流控太客气 backfire 了，今天 DMA 严格优先级太霸道也 backfire 了——只要想到“本想提速却开枪回火打中自己（back + fire）”，一辈子忘不掉！
- **Nuance Compare (近义辨析)**: 主语永远是“计划、改动、策略”（如 That priority change backfired / Our shortcut backfired），千万别把人当主语！

#### Cognate Derivatives (同源派生词家族)

| Word | POS | Meaning (ZH) |
| --- | --- | --- |
| **misfire** | `v.` | 哑火；没起作用 |
| **backlash** | `n.` | 强烈反弹 |
| **firepower** | `n.` | 火力 |

#### Extra Examples (工作与生活拓展例句)

- `[work]` Skipping the corner-case check to save ten minutes almost always backfires during regression.
  - 为了省十分钟而跳过边界场景检查，跑回归时几乎次次都会适得其反。
- `[life]` Giving our toddler an extra cup of sweet juice right before nap time totally backfired!
  - 午睡前多给了三岁儿子一杯甜果汁，结果彻底适得其反，精神得满屋乱跑！

---

## 2. Idiomatic Phrases & Collocations (地道短语与习惯搭配)

### `p_corner_case` corner case

- **中文释义**: 边界极端场景；角落极端用例（IC 验证 #1 高频行业表达！） | **Register (语域)**: `workplace / IC industry idiom` | **Comic Panels**: Panel 1, Panel 6
- **Literal vs. Idiomatic (字面 vs. 习惯含义)**: 字面是“角落里的情形”，在数字芯片验证里精准对应国内团队天天挂嘴边的“极端边界场景 / corner 用例”——指多个参数同时推到极限值交汇处（多维参数空间的角落）才暴露出来的刁钻 Bug 场景。
- **Origin / Etymology (来源典故)**: 源自多维工程参数空间的几何隐喻：单一参数取极值叫 edge case（边），多个参数（如最长突发 + 满负载 + 多通道并发）同时取极值交汇的点就落在空间盒子的“角落（corner）”。
- **Memory Hook (记忆钩子)**: 中文里你说“普通场景全过了，但多通道极端 corner 挂了”，地道英文立刻脱口而出：'The normal tests passed, but the multi-channel corner case failed!'
- **Synonyms / Variants (近义表达)**: `edge case（单一边界场景）`, `boundary condition（边界条件）`, `stress scenario（压力极限场景）`

#### Extra Examples (拓展例句)

- `[work]` AI tools write standard tests fast, but experienced engineers shine at hunting down tricky corner cases.
  - AI 工具写常规用例很快，但资深工程师最厉害的地方正是揪出刁钻的边界极端场景。
- `[life]` Packing an umbrella on a sunny day felt silly—until a sudden summer corner-case thunderstorm hit!
  - 大晴天塞把伞本来觉得多余——直到一场突如其来的夏日极端雷阵雨砸下来！

### `p_walk_through` walk through

- **中文释义**: 带某人一步步过一遍（波形、代码、设计方案或 Bug 根因） | **Register (语域)**: `workplace / spoken` | **Comic Panels**: Panel 3, Panel 8
- **Literal vs. Idiomatic (字面 vs. 习惯含义)**: 字面是“领着某人一步步走穿过去（walk someone through something）”，在跨国芯片团队站会、拉波形调试和设计评审中是使用率第一的职场短语，完美对应中文里的“我带你过一下波形 / 我带大家过一下方案”。
- **Origin / Etymology (来源典故)**: 源自剧场彩排术语 walk-through（演员先按顺序走一遍台词和走位），20 世纪后期成为科技行业讲解文档、代码和波形的标志性表达。
- **Memory Hook (记忆钩子)**: 记住固定语序：walk + 人 + through + 事物！下次拉会共享屏幕，一句优雅开场白：'Let me quickly walk you through the DMA waveform.'
- **Synonyms / Variants (近义表达)**: `go over step by step（逐步过一遍）`, `talk someone through（口头一步步讲清楚）`, `step through（单步跟踪）`

#### Extra Examples (拓展例句)

- `[work]` Could you walk me through how the Ethernet pause counter resets after link-down?
  - 你能带我一步步过一下链路断开后以太网暂停计数器是怎么复位的吗？
- `[life]` My wife walked me through her conference slides over evening tea so she could time her talk.
  - 晚饭后喝茶时，老婆带着我把她的会议 PPT 从头到尾过了一遍，顺便掐一下演讲时间。

### `p_hog_the_bus` hog the bus

- **中文释义**: 霸占总线；独占全部带宽不撒手（IC 仲裁地道幽默表达！） | **Register (语域)**: `workplace / IC industry idiom & colloquial` | **Comic Panels**: Panel 4, Panel 6
- **Literal vs. Idiomatic (字面 vs. 习惯含义)**: hog 原指贪吃的大肥猪，作动词 hog [something] 是英文里超传神的口语“像大肥猪一样自私霸占”。在芯片架构和验证口语里，hog the bus / hog the bandwidth 精准对应中文团队常说的“把总线全占死了 / 霸占带宽”！
- **Origin / Etymology (来源典故)**: hog 源自古英语 hogg（猪）；19 世纪末美式英语衍生出动词 to hog（独占、霸占），如 hog the road（占道）、hog the sofa（霸占沙发），进入硬件界自然成了描述贪心 DMA 主设备的头号神词。
- **Memory Hook (记忆钩子)**: 脑补第 4 格戴着护目镜的煤球 DMA 小怪霸占整个食堂打饭窗口——它就是在 hog the bus！家里蓝白猫横躺在沙发正中间，也可以笑着说 'The cat is hogging the sofa again!'
- **Synonyms / Variants (近义表达)**: `monopolize the bus（垄断总线，偏书面）`, `hog the bandwidth（霸占带宽）`, `starve other masters（饿死其他主设备）`

#### Extra Examples (拓展例句)

- `[work]` If one DMA master hogs the AXI bus with unthrottled bursts, real-time video will drop frames.
  - 如果某个 DMA 主设备用不限流的长突发霸占 AXI 总线，实时视频就会掉帧。
- `[life]` Our British Shorthair cat loves to hog the warmest sunbeam on the living room rug.
  - 咱家英短蓝白猫最爱霸占客厅地毯上最暖和的那一块太阳光。

### `p_hold_off_on` hold off on `[SRS Review]`

- **中文释义**: 先暂缓；先别急着（改代码、合分支或做某决定） | **Register (语域)**: `workplace / spoken` | **Comic Panels**: Panel 3, Panel 8
- **Literal vs. Idiomatic (字面 vs. 习惯含义)**: 字面是“伸手挡住先推迟一下”，在英语职场里是礼貌又专业地建议大家“先按兵不动，等查清情况再动手”的高频短语。
- **Origin / Etymology (来源典故)**: 由 hold off（推迟、暂缓）+ 介词 on（针对某项行动）组成；介词 on 后面接名词或动名词 V-ing（hold off on changing / hold off on merging）。
- **Memory Hook (记忆钩子)**: 【昨日 fuzzy 精准复现】记住黄金介词链：hold + off + on + V-ing！看到 Bug 先别急着乱改 RTL：'Let's hold off on changing the arbiter until we see the waveform!'
- **Synonyms / Variants (近义表达)**: `pause before doing（动手前先暂停）`, `put on hold（暂缓搁置）`, `wait on（先等一下）`

#### Extra Examples (拓展例句)

- `[work]` Let's hold off on signing off coverage until the DMA fairness corner case passes.
  - 在 DMA 公平性边界场景通过之前，咱们先暂缓签核覆盖率吧。
- `[life]` We decided to hold off on opening the big dinosaur box until after dinner.
  - 我们决定晚饭后再拆那个大恐龙礼盒。

---

## 3. Sentence Patterns (地道句型与中式英语避坑)

### `s_what_tripped_us_up` What tripped us up was ...

- **语用功能**: 把咱们绊倒/坑住的其实是……（站会复盘、讲解 Bug 根因与排坑经验时极度地道自然的主语从句强调句！） | **Comic Panels**: Panel 4
- **Structure Breakdown (结构拆解)**: 主语从句 What tripped us up（trip someone up = 绊倒某人/把某人坑了）+ 系动词 was + 动名词短语 / 名词短语 / that 从句（精准点出真正踩到的坑）。
- **Usage Notes (使用要点)**: 比起教科书腔的 'The mistake we made was...'，用 'What tripped us up was...' 既诚恳接地气，又带一点“一起踩坑一起成长”的团队感，非常适合无指责复盘（blameless post-mortem）！
- **Common Pitfalls (中式英语避坑)**: ① 注意 trip up 过去式双写 p：tripped（不是 *triped*），人称代词放中间（tripped us up，不能说 *tripped up us*）；② was 后面接动作时用动名词 V-ing（was letting... / was forgetting...）最地道流畅。

#### Extra Examples (拓展例句)

- `[work]` What tripped us up was assuming both teams used the same byte alignment in the video spec.
  - 把咱们坑住的其实是默认两边团队在视频规范里用了相同的字节对齐方式。
- `[life]` What tripped us up at bedtime was promising 'just one quick dinosaur story' without picking the shortest book first!
  - 睡前把咱们坑住的其实是答应了“只讲一个小恐龙故事”，却没提前挑最薄的那本！

### `s_instead_of_why_dont_we` Instead of + V-ing ..., why don't we ...?

- **语用功能**: 与其……，咱们不如……？（比 Rather than 更口语高频的建设性提议神句，开会提优化方案、在家商量计划都百搭！） | **Comic Panels**: Panel 5
- **Structure Breakdown (结构拆解)**: 介词短语 Instead of + 动名词 V-ing / 名词（要放弃的旧方案）+ 逗号 + 友好提议句 why don't we + 动词原形（更聪明的新方案）？
- **Usage Notes (使用要点)**: 和前天学的 `Rather than V-ing ..., why don't we ...?` 是完美双胞胎！Instead of 在日常口语和站会里出现频率更高、语气更轻松，能把“否定别人”瞬间变成“一起头脑风暴”。
- **Common Pitfalls (中式英语避坑)**: 高频避坑：of 是介词，后面接动词必须变成 V-ing（✅ Instead of giving...，❌ *Instead of give...*）；而且 why don't we 后面直接跟动词原形（✅ why don't we set...，不要多加 to）！

#### Extra Examples (拓展例句)

- `[work]` Instead of running all 5,000 seeds right away, why don't we run a 5-minute sanity check first?
  - 与其一上来就跑 5000 条种子，咱们不如先跑个 5 分钟的基础冒烟检查？
- `[life]` Instead of cooking a huge meal tonight, why don't we grab Grandma's favorite noodles together?
  - 与其今晚大费周章做一桌菜，咱们不如一起去吃老妈最爱的那家面馆？

---

- Back to Comic Lesson: [lesson.md](./lesson.md)
