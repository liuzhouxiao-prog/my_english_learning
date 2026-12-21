---
schema_version: "1.0.0"
lesson_id: "lesson-2026-12-21"
date: "2026-12-21"
type: "study_notes"
title_en: "Picasso on the Monday Display Pipeline"
title_zh: "周一显示流水线上的毕加索大展"
category: "work"
difficulty_cefr: "B2"
vocabulary_count: 5
phrases_count: 5
patterns_count: 2
---

# Study Notes: Picasso on the Monday Display Pipeline

> **周一显示流水线上的毕加索大展** (`2026-12-21` · `work`)

## Overview Summary (今日知识清单)

| ID | Type | Term / Pattern | Meaning (ZH) | Panels | Tag |
| --- | --- | --- | --- | --- | --- |
| `w_mismatch` | Word | **mismatch** | 不匹配；对不上号；（验证比对中的）数据/信号不一致 | P2, P7 | New |
| `w_reproduce` | Word | **reproduce** | 复现（Bug/故障）；再现；复制 | P3 | New |
| `w_glitch` | Word | **glitch** | （硬件信号）毛刺；短暂异常故障；（视频/显示）花屏、跳帧小故障 | P3 | New |
| `w_discrepancy` | Word | **discrepancy** | 差异；出入；不一致（尤指本该一致的规范、数据或行为之间对不上） | P4 | New |
| `w_workaround` | Word | **workaround** | 临时规避方案；绕行变通办法（不改根因、先绕开坑让系统跑通） | P6 | New |
| `p_sanity_check` | Phrase | **sanity check** | 冒烟测试；基础合理性检查（国内 IC 团队常说的“跑个 sanity / 冒烟摸底”） | P1, P8 | New |
| `p_on_my_bench` | Phrase | **on my bench** | 在我本地环境里；在我自己的测试台/工作台上（IC 行业地道表达） | P2 | New |
| `p_on_the_same_page` | Phrase | **on the same page** | 达成共识；信息对齐；理解一致（职场“对齐一下”的最地道英文！） | P5, P7 | New |
| `p_call_it_a_day` | Phrase | **call it a day** | 今天就到这里；收工下班 | P1, P8 | Review |
| `p_out_of_the_woods` | Phrase | **out of the woods** | 脱离险境；渡过难关；走出困境 | P5, P7 | Review |
| `s_just_to_make_sure` | Pattern | **Just to make sure we're on the same page, ...** | 为了确保咱们信息对齐/理解一致，……（跨国团队开会、核对 Spec、确认任务分工时最高情商的礼貌确认开场白） | P5 | New |
| `s_it_turns_out_that` | Pattern | **It turns out that ...** | 结果原来是……；查下来竟然是……（汇报 Bug 根因、揭示真相或讲搞笑生活反转时的核心万能句型！） | P6 | New |

---

## 1. Core Vocabulary (核心词汇 · 词根词源与派生拓展)

### `w_mismatch` mismatch /ˈmɪs.mætʃ/ (n./v.) — `B2`

- **中文释义**: 不匹配；对不上号；（验证比对中的）数据/信号不一致
- **English Definition**: A failure to correspond or match; in IC verification, a discrepancy between expected reference output and actual RTL output.
- **Comic Panels**: Panel 2, Panel 7

#### Word Roots & Affixes (词根词缀拆解)

| Part | Meaning |
| --- | --- |
| `mis-` | Old English prefix: wrongly, badly, astray（错误地、走偏地） |
| `match` | Old English gemæcca: mate, equal pair（成对的、相配之物） |

- **Etymology (词源故事)**: 由古英语否定前缀 mis-（错、偏）与名词/动词 match（源自古英语 gemæcca，原指“成双成对的伴侣或势均力敌的对手”）组合而成，字面意为“配错了的一对”。在数字芯片验证（尤其是 UVM scoreboard、CRC、像素比对和总线宽度核对）里，它几乎是每天打开 log 看到频率最高的核心词之一。
- **Memory Hook (记忆钩子)**: 联想 UVM scoreboard 的“连连看”——Reference Model 和 RTL 的像素本来应该严丝合缝成双配对（match），一旦多滑了一个字节，立刻弹出满屏红字 mismatch！
- **Nuance Compare (近义辨析)**: 比起基础词 difference（笼统的“不同”）或 error（宽泛的“报错”），mismatch 精准表达“两份本应逐项对齐的东西对不上号”（比如 data mismatch、width mismatch、clock mismatch），在波形分析和写 Bug 单时最地道。

#### Cognate Derivatives (同源派生词家族)

| Word | POS | Meaning (ZH) |
| --- | --- | --- |
| **mismatched** | `adj.` | 不配对的；错位的（如 mismatched widths 位宽不匹配） |
| **unmatched** | `adj.` | 无与伦比的；未配对的 |
| **matchup** | `n.` | 配对；对决 |
| **rematch** | `n.` | 重赛；再战 |

#### Extra Examples (工作与生活拓展例句)

- `[work]` The scoreboard flagged a 1-byte data mismatch on the very last pixel of line 480.
  - 计分板在第 480 行的最后一个像素上标出了 1 字节的数据不匹配。
- `[life]` My son insisted on wearing mismatched dinosaur socks because he said each foot needed its own hero.
  - 儿子坚持要穿两只不配对的恐龙袜子，说左右脚各有各的英雄。

### `w_reproduce` reproduce /ˌriː.prəˈdjuːs/ (v.) — `B2`

- **中文释义**: 复现（Bug/故障）；再现；复制
- **English Definition**: To make a bug, error, or result happen again under controlled conditions so it can be investigated and fixed.
- **Comic Panels**: Panel 3

#### Word Roots & Affixes (词根词缀拆解)

| Part | Meaning |
| --- | --- |
| `re-` | Latin prefix: again, back（再次、重新） |
| `pro-` | Latin prefix: forward, forth（向前、出来） |
| `duc / duct` | Latin ducere: to lead, bring（引导、带出） |

- **Etymology (词源故事)**: 源自拉丁语 producere（引出、带来），加上前缀 re-（再次），字面意思是“再次把它带出来”。在芯片前端验证与工程排错中，reproduce 专指“用同一套随机种子（seed）或更小、更快的定向测试把故障稳定复现出来”，是定位根因前最关键的一步。
- **Memory Hook (记忆钩子)**: 抓住词根 duc（引导）：re + pro + duce = 把藏起来的 Bug 用同一个 seed “再次引出水面”！
- **Nuance Compare (近义辨析)**: 国内工程师口语常误用中式直译 *make the bug happen again* 或 *repeat the bug*；地道英文技术协作中，“复现问题”一律用 reproduce the bug / failure（而 repeat 指重复动作本身，不强调重现故障现象）。

#### Cognate Derivatives (同源派生词家族)

| Word | POS | Meaning (ZH) |
| --- | --- | --- |
| **reproducible** | `adj.` | 可稳定复现的（如 a 100% reproducible failure） |
| **reproduction** | `n.` | 复现步骤；复制品 |
| **deduce** | `v.` | 推断、演绎（de- 向下 + duc 引出结论） |
| **induce** | `v.` | 诱发、引起（in- 向内 + duc 引发） |

#### Extra Examples (工作与生活拓展例句)

- `[work]` Can you reproduce this Ethernet packet drop with a smaller testbench so simulation runs faster?
  - 你能用更轻量一点的测试平台复现这个以太网丢包吗？这样仿真跑得更快。
- `[life]` I tried to reproduce Grandma's crispy pan-fried dumplings, and the cat looked very skeptical.
  - 我试着复刻老妈做的脆皮煎饺，旁边蓝白猫一脸怀疑地盯着我。

### `w_glitch` glitch /ɡlɪtʃ/ (n./v.) — `B2`

- **中文释义**: （硬件信号）毛刺；短暂异常故障；（视频/显示）花屏、跳帧小故障
- **English Definition**: A sudden, usually brief malfunction, visual artifact, or unwanted electrical pulse in a hardware or software system.
- **Comic Panels**: Panel 3

#### Word Roots & Affixes (词根词缀拆解)

| Part | Meaning |
| --- | --- |
| `glitsh` | Yiddish glitsh: a slippery place, a slip（打滑、溜了一下） |
| `glitschen` | Middle High German: to slide, glide（滑动，与英语 glide 同源） |

- **Etymology (词源故事)**: 源自意第绪语 glitsh（打滑、滑了一脚），追根溯源与中古高地德语 glitschen 及英语 glide（滑行）同源。20 世纪 60 年代由美国航天员约翰·格伦（John Glenn）在 NASA 水星计划中带火，用来形容电路里突如其来的电压“小毛刺”，后来成为半导体硬件（如 clock glitch 时钟毛刺、display glitch 画面故障）和日常口语中极高人气的词。
- **Memory Hook (记忆钩子)**: 把 glitch 和同源词 glide（滑行）连在一起记：信号波形或视频像素本来平稳滑行，突然“脚底打滑（glitch）”闪了一下毛刺！
- **Nuance Compare (近义辨析)**: 相对于通用词 bug（偏代码逻辑错误）或 crash（彻底崩溃死机），glitch 更有物理与画面感：在 IC 领域既指电平瞬态“毛刺”（timing/clock glitch），也指视频花屏、音频卡顿等“突然抽风的小故障”。

#### Cognate Derivatives (同源派生词家族)

| Word | POS | Meaning (ZH) |
| --- | --- | --- |
| **glitchy** | `adj.` | 动不动卡顿/花屏/出小毛病的 |
| **glitch-free** | `adj.` | 无毛刺的（IC 面试高频词：glitch-free clock switch！） |
| **glide** | `v.` | 平滑移动、滑行（同源词） |

#### Extra Examples (工作与生活拓展例句)

- `[work]` We need a glitch-free clock mux here so switching video modes won't corrupt a frame.
  - 这里需要一个无毛刺时钟切换器，免得切换视频模式时把画面搞花。
- `[work]` There was a brief audio glitch on the call, so I asked the team to repeat the schedule.
  - 刚刚电话会议声音突然卡了一下，所以我请大家把排期再重复一遍。

### `w_discrepancy` discrepancy /dɪˈskrep.ən.si/ (n.) — `B2+`

- **中文释义**: 差异；出入；不一致（尤指本该一致的规范、数据或行为之间对不上）
- **English Definition**: An unexpected or illogical difference between two specifications, figures, or behaviors that ought to agree.
- **Comic Panels**: Panel 4

#### Word Roots & Affixes (词根词缀拆解)

| Part | Meaning |
| --- | --- |
| `dis-` | Latin prefix: apart, in different directions（分开、各异） |
| `crep` | Latin crepare: to rattle, creak, sound（发出声响、吱嘎作响） |
| `-ancy` | noun suffix: state or quality（名词后缀，表状态） |

- **Etymology (词源故事)**: 源自拉丁语 discrepantia（不和谐、分歧），由 dis-（分开）+ crepare（发出声响）构成，最初是个生动的音乐比喻——乐器合奏时“各响各的调、不合拍”。进入职场与工程英语后，专门指“Spec 文档和 RTL 代码、或两份报表之间出现了说不通的出入”。
- **Memory Hook (记忆钩子)**: 想象验证工程师和 RTL 设计师对 Spec 时像两把没调准音的吉他“各弹各的调（dis + crep）”——发现 discrepancy，立刻拉到白板调音对齐！
- **Nuance Compare (近义辨析)**: 普通词 difference 只是中性地说“两者不一样”（比如两杯咖啡口味不同）；discrepancy 则自带排查语气，专指“按理说必须完全一致的东西却出现了出入”（比如 spec discrepancy、counter discrepancy），汇报问题时比 difference 专业得多。

#### Cognate Derivatives (同源派生词家族)

| Word | POS | Meaning (ZH) |
| --- | --- | --- |
| **discrepant** | `adj.` | 有出入的；不一致的 |
| **decrepit** | `adj.` | 老旧破败的（原指走起来吱嘎作响的，同源词根 crep） |
| **crevice** | `n.` | 细缝、裂隙（源自 crepare 啪地裂开，同源词） |

#### Extra Examples (工作与生活拓展例句)

- `[work]` During testplan review, we spotted a small discrepancy between the register table and the prose description.
  - 在评审测试计划时，我们发现寄存器表格和文字描述之间有一处小出入。
- `[life]` My wife laughed when she caught a tiny discrepancy in my story about how many cookies our son ate.
  - 老婆一眼看出我汇报儿子吃了几块饼干时前后数字有出入，直接笑出声。

### `w_workaround` workaround /ˈwɜːk.ə.raʊnd/ (n.) — `B2`

- **中文释义**: 临时规避方案；绕行变通办法（不改根因、先绕开坑让系统跑通）
- **English Definition**: A temporary method or bypass for getting past a bug or limitation without yet fixing the underlying root cause.
- **Comic Panels**: Panel 6

#### Word Roots & Affixes (词根词缀拆解)

| Part | Meaning |
| --- | --- |
| `work` | Old English weorc: deed, action, labor（运作、处理，与希腊语 ergon/energy 同源） |
| `around` | a- (in/on) + round: bypassing an obstacle（绕着圈避开障碍） |

- **Etymology (词源故事)**: 20 世纪 60 年代诞生于工程与计算机领域的复合词，直接由动词短语 work around（绕过障碍继续干活）合并为名词 workaround。在半导体行业里非常实用——比如芯片流片后发现硬件小缺陷，固件团队往往会写一个软件 workaround 来“绕过”硬件坑；但在流片前，能根治就尽量不留 workaround。
- **Memory Hook (记忆钩子)**: 路中间有个 Bug 大坑：拿铲子填平叫 fix（根治），先修条临时小路“绕着走（work + around）”叫 workaround！
- **Nuance Compare (近义辨析)**: 不要把 workaround 和 solution / fix 混用：fix 是彻底解决根因（root-cause fix），workaround 明确带有“权宜之计、先绕过去应急”的含义，在 tape-out 决策和跨团队沟通中区分这两个词非常关键。

#### Cognate Derivatives (同源派生词家族)

| Word | POS | Meaning (ZH) |
| --- | --- | --- |
| **workable** | `adj.` | 行得通的；可操作的 |
| **workflow** | `n.` | 工作流；流程 |
| **framework** | `n.` | 框架（如 UVM verification framework） |

#### Extra Examples (工作与生活拓展例句)

- `[work]` Firmware can add a temporary workaround for the bring-up board, while we put the clean fix into the next tape-out.
  - 固件可以先在调试板上加个临时规避方案，同时我们把彻底修复合进下一次流片。
- `[life]` When the toddler refused to brush his teeth, Grandma's clever workaround was letting his plush T-Rex go first.
  - 儿子死活不肯刷牙时，奶奶的机智绕行方案是先让他的绿色小霸王龙刷一遍。

---

## 2. Idiomatic Phrases & Collocations (地道短语与习惯搭配)

### `p_sanity_check` sanity check

- **中文释义**: 冒烟测试；基础合理性检查（国内 IC 团队常说的“跑个 sanity / 冒烟摸底”） | **Register (语域)**: `workplace / IC industry idiom` | **Comic Panels**: Panel 1, Panel 8
- **Literal vs. Idiomatic (字面 vs. 习惯含义)**: 字面意思是“神智清醒度检查”（确认自己没发疯）；在芯片验证和软件工程中，它对应国内工程师常挂在嘴边的“基础冒烟检查 / 合理性快速摸底”——在跑大回归或正式演示前，先用几分钟快速验一遍基本盘有没有离谱翻车。
- **Origin / Etymology (来源典故)**: sanity 源自拉丁语 sanitas（健康、神智清醒，与 sane 同源）。20 世纪后期在工程、数学和科技团队里流行起来，带着一点工程师式的幽默：“先做个基本常识检查，确定结果不是彻底疯了！”
- **Memory Hook (记忆钩子)**: 中文里你说“先跑个冒烟/sanity 看看没大毛病再上大回归”，换成地道英文就是 'Let's run a quick sanity check first!'
- **Synonyms / Variants (近义表达)**: `smoke test（冒烟测试，侧重跑基本用例）`, `quick reality check（快速核对）`, `sanity test（基础连通性测试）`

#### Extra Examples (拓展例句)

- `[work]` Before kicking off the 5,000-seed overnight regression, always run a 5-minute sanity check on the new RTL.
  - 在拉起 5000 条种子的夜间大回归前，务必先对新 RTL 跑个 5 分钟的基础冒烟检查。
- `[life]` Could you do a quick sanity check on my abstract before I upload the paper tonight?
  - 今晚提交论文前，能帮我快速扫一眼摘要、把把关看看有没有硬伤吗？

### `p_on_my_bench` on my bench

- **中文释义**: 在我本地环境里；在我自己的测试台/工作台上（IC 行业地道表达） | **Register (语域)**: `workplace / IC industry idiom` | **Comic Panels**: Panel 2
- **Literal vs. Idiomatic (字面 vs. 习惯含义)**: 字面是“在我的实验长凳/工作台上”，地道行业含义就是国内 IC 团队嘴里的“在我本地环境 / 我自己测试台子上”。RTL 同事最爱说的一句幽默名言就是 'It works on my bench!'（“在我本地跑得好好的呀！”）。
- **Origin / Etymology (来源典故)**: 源自传统硬件电子实验室里摆满示波器、电源和开发板的实验长台（lab bench / workbench）。现代数字芯片仿真虽然搬进了服务器，但 UVM 的 testbench（测试平台）和口语里的 on my bench（在我本地台子上）完整保留了这个硬件人的专属印记。
- **Memory Hook (记忆钩子)**: 把 testbench（测试平台）拆开看就秒懂：on my bench = 在我自己的测试台上/本地环境里！下次听到同事说 'clean on my bench' 立刻会心一笑。
- **Synonyms / Variants (近义表达)**: `in my local setup（在我本地环境）`, `on my local testbench（在我本地测试平台）`, `works on my machine（软件口语对应版）`

#### Extra Examples (拓展例句)

- `[work]` The Video block passed on my bench, so let's check if our top-level config file differs.
  - 视频模块在我本地环境是全过的，咱们看看是不是顶层配置文件不一样。
- `[work]` We caught the timing issue on the lab bench before the customer ever saw the board.
  - 客户还没拿到板子前，我们就在实验室台架上把这个时序问题抓出来了。

### `p_on_the_same_page` on the same page

- **中文释义**: 达成共识；信息对齐；理解一致（职场“对齐一下”的最地道英文！） | **Register (语域)**: `workplace / spoken` | **Comic Panels**: Panel 5, Panel 7
- **Literal vs. Idiomatic (字面 vs. 习惯含义)**: 字面是“翻到同一页书上”，地道含义是“团队成员对需求、Spec 细节或行动计划的理解完全对齐，没有信息差”。
- **Origin / Etymology (来源典故)**: 源自合唱团排练、乐队合奏或课堂齐读时，所有人必须翻到乐谱/书本的同一页才能步调一致。20 世纪后期成为英语职场站会、跨团队评审和日常家庭沟通中几乎天天都会听到的高频习语。
- **Memory Hook (记忆钩子)**: 国内职场天天说“拉个会对齐一下”，以后直接优雅地说 'Let's get on the same page!'——大家翻到 Spec 同一页，Bug 再也不会各唱各的调！
- **Synonyms / Variants (近义表达)**: `aligned on this（在这件事上对齐）`, `in sync（保持同步）`, `speaking the same language（说到一块儿去）`

#### Extra Examples (拓展例句)

- `[work]` Let's spend five minutes reviewing the DMA handshake diagram so RTL and DV are on the same page.
  - 咱们花五分钟过一遍 DMA 握手时序图，确保 RTL 和 DV 理解完全对齐。
- `[life]` Grandma and I are finally on the same page: no chocolate cookies after 6 PM!
  - 我跟老妈终于达成共识了：晚上六点以后绝对不给巧克力饼干！

### `p_call_it_a_day` call it a day `[SRS Review]`

- **中文释义**: 今天就到这里；收工下班 | **Register (语域)**: `spoken` | **Comic Panels**: Panel 1, Panel 8
- **Literal vs. Idiomatic (字面 vs. 习惯含义)**: 字面是“把它算作一整天”，地道含义是“今天活干得够漂亮了，咱们收工下班吧！”
- **Origin / Etymology (来源典故)**: 19 世纪末源自美式口语 call it half a day（半天就收工），20 世纪初固定为 call it a day，意思是“把眼前已完成的进度正式算作今天的一天工作”。
- **Memory Hook (记忆钩子)**: 【SRS 复习打卡】衔接上周五第 1 课：周五修完 DMA 准点 call it a day，周一修完 Video 照样冲着准点收工去！
- **Synonyms / Variants (近义表达)**: `wrap up for the day`, `call it a night（晚上收工）`, `pack it in`

#### Extra Examples (拓展例句)

- `[work]` The video demo went smoothly and the logs are clean—let's call it a day!
  - 视频演示顺顺利利，日志也干干净净——今天收工下班吧！
- `[life]` After reading two picture books, our three-year-old finally yawned and agreed to call it a day.
  - 听完两本绘本后，三岁儿子终于打着哈欠同意今天玩到这儿去睡觉了。

### `p_out_of_the_woods` out of the woods `[SRS Review]`

- **中文释义**: 脱离险境；渡过难关；走出困境 | **Register (语域)**: `spoken` | **Comic Panels**: Panel 5, Panel 7
- **Literal vs. Idiomatic (字面 vs. 习惯含义)**: 字面是“走出幽暗密林”，常用于否定句 not out of the woods yet（提醒大家别高兴太早，还没完全安全）或肯定句 really out of the woods（彻底渡过难关）。
- **Origin / Etymology (来源典故)**: 18 世纪末流行于英美英语，比喻旅人走出容易迷路遇险的茂密森林，重见开阔坦途。
- **Memory Hook (记忆钩子)**: 【SRS 复习打卡】注意今天一负一正的黄金用法：第 5 格提醒 we aren't out of the woods yet（还没脱险别大意），第 7 格彻底修完才欢呼 Now we're really out of the woods！
- **Synonyms / Variants (近义表达)**: `in the clear（彻底安全无忧）`, `past the worst of it（熬过最难关）`, `over the hump（翻过难关）`

#### Extra Examples (拓展例句)

- `[work]` The smoke test passed, but we're not out of the woods until the corner-case widths turn green too.
  - 冒烟测试过了，但在那些边界宽度用例也全绿之前，咱们还不算彻底脱险。
- `[life]` Once the overnight experiment curve converged cleanly, my wife knew her paper was finally out of the woods.
  - 通宵实验曲线漂亮收敛之后，老婆知道这篇论文总算渡过难关了。

---

## 3. Sentence Patterns (地道句型与中式英语避坑)

### `s_just_to_make_sure` Just to make sure we're on the same page, ...

- **语用功能**: 为了确保咱们信息对齐/理解一致，……（跨国团队开会、核对 Spec、确认任务分工时最高情商的礼貌确认开场白） | **Comic Panels**: Panel 5
- **Structure Breakdown (结构拆解)**: 目的状语短语 Just to make sure (that) we're on the same page, + 逗号 + 你想核对的核心问题或一句话总结（陈述句或一般疑问句均可）。
- **Usage Notes (使用要点)**: 比直接问 'Do you understand?'（听起来像老师考学生，略显生硬）温和、专业十倍！它把责任揽成“我们一起核对”，不管是对 RTL 同事、架构师还是老板都非常加分。
- **Common Pitfalls (中式英语避坑)**: ① 避免漏掉逗号或连词衔接，直接接完整句子即可；② 避免说成生硬中式问句 *Let me confirm with you if you understand*；③ make sure 后面的 that 在口语里常省略，读起来更流畅自然。

#### Extra Examples (拓展例句)

- `[work]` Just to make sure we're on the same page, are we freezing the Video RTL branch this Thursday at 6 PM?
  - 为了确保咱们信息对齐，我们是本周四下午六点冻结视频模块 RTL 分支对吧？
- `[life]` Just to make sure we're on the same page, I'm picking up our son while you finish your advisor meeting, right?
  - 确认一下咱们没记岔：你开完导师组会前我去接儿子，对吧？

### `s_it_turns_out_that` It turns out that ...

- **语用功能**: 结果原来是……；查下来竟然是……（汇报 Bug 根因、揭示真相或讲搞笑生活反转时的核心万能句型！） | **Comic Panels**: Panel 6
- **Structure Breakdown (结构拆解)**: 形式主语 It + 动词短语 turns out（过去叙事可用 turned out）+ that（口语常可省略）+ 揭示真相的完整从句。
- **Usage Notes (使用要点)**: 在每日站会和 Bug triage 中极度高频！每当你花了一小时拉波形终于破案，一句 'It turns out that...' 就能干净利落地把大家注意力引向最终根因，比干巴巴的 'The reason is...' 生动得多。
- **Common Pitfalls (中式英语避坑)**: 最大中式高频坑：千万不要用被动语态误写成 *It is turned out that...* 或 *It was turned out that...*！turn out 本身就是主动形式表“结果证明是”，永远直接用 It turns out / It turned out！

#### Extra Examples (拓展例句)

- `[work]` It turns out that the Ethernet CRC error only happened when pause frames arrived back to back.
  - 查下来原来以太网 CRC 错误只在流控暂停帧连续到达时才会触发。
- `[life]` It turns out that our British Shorthair cat was the one hiding my son's green plush dinosaur under the sofa!
  - 结果原来是咱家英短蓝白猫把儿子的绿色小恐龙藏到了沙发底下！

---

- Back to Comic Lesson: [lesson.md](./lesson.md)
