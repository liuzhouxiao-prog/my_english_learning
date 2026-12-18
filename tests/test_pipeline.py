#!/usr/bin/env python3
"""End-to-end automated test suite for the daily-english-comic CLI toolchain.

All tests execute inside tempfile.TemporaryDirectory so the real repository's
lessons/, data/, profile/, and exports/ directories are never polluted.
"""

from __future__ import annotations

import copy
import csv
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = REPO_ROOT / ".agents" / "skills" / "daily-english-comic" / "scripts"


def run_script(script_name: str, *args: str) -> subprocess.CompletedProcess[str]:
    """Run one of the skill CLI scripts in a subprocess."""
    script_path = SCRIPTS_DIR / script_name
    return subprocess.run(
        [sys.executable, str(script_path), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def make_valid_png(width: int = 32, height: int = 24) -> bytes:
    """Create a valid minimal PNG (>100 bytes) using stdlib zlib + struct only."""

    def chunk(chunk_type: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)

    # Create colorful scanlines so compressed output is comfortably > 100 bytes
    rows = bytearray()
    for y in range(height):
        rows.append(0)  # filter type 0
        for x in range(width):
            rows.extend(((x * 7 + y * 3) % 256, (y * 11) % 256, (x * 13) % 256))

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    idat = zlib.compress(bytes(rows))
    png_bytes = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", idat)
        + chunk(b"IEND", b"")
    )
    assert len(png_bytes) > 100
    return png_bytes


def write_panel_images(lesson_dir: Path, count: int = 8) -> None:
    """Write valid PNG files for panel_01.png .. panel_0N.png."""
    images_dir = lesson_dir / "images"
    images_dir.mkdir(parents=True, exist_ok=True)
    png_data = make_valid_png()
    for i in range(1, count + 1):
        (images_dir / f"panel_{i:02d}.png").write_bytes(png_data)


def build_sample_lesson(
    lesson_date: str = "2026-12-18",
    category: str = "crossover",
    domains: list[str] | None = None,
) -> dict:
    """Build a realistic 8-panel Studio Ghibli IC-verification + family comic lesson."""
    if domains is None:
        domains = ["DMA", "3-year-old son"]

    return {
        "schema_version": "1.0.0",
        "lesson_id": f"lesson-{lesson_date}",
        "date": lesson_date,
        "title_en": "DMA Backpressure vs. The Bedtime Toddler Bus",
        "title_zh": "DMA 反压风暴大战三岁萌娃睡前总线拥堵",
        "category": category,
        "domains": domains,
        "difficulty_cefr": "B2+",
        "tone_tags": ["humorous", "lively", "slightly_exaggerated", "uplifting"],
        "art_style": "Studio Ghibli",
        "cast": ["protagonist", "son", "wife", "grandma", "dma_gremlin"],
        "scenario_summary_zh": "周五傍晚刚解决完 DMA 描述符反压死锁，回家又遇上三岁儿子把绘本和恐龙玩具堆成睡前总线拥堵；在读博妻子和外婆的联手仲裁下，父子俩把硬件流控变成温馨睡前小游戏。",
        "panels": [
            {
                "panel_number": 1,
                "image_file": "images/panel_01.png",
                "scene_description_en": "Warm late-afternoon verification office desk with dual waveform monitors and a steaming tea mug.",
                "image_prompt": "Studio Ghibli hand-painted watercolor anime style, cozy verification workstation at sunset, Chinese male IC engineer in olive hoodie smiling at green waveform monitors, warm golden light, rich desk details, no text, no speech bubbles.",
                "narration_en": "At 5:45 PM, the overnight DMA regression finally turned green.",
                "narration_zh": "下午五点四十五分，熬了一宿的 DMA 回归终于全绿了。",
                "dialogues": [
                    {
                        "speaker": "protagonist",
                        "en": "I finally managed to unravel that erratic DMA burst bug before dinner!",
                        "zh": "赶在晚饭前，我总算把那个飘忽不定的 DMA 突发传输 bug 给理清了！",
                        "target_ids": ["w1", "w2"],
                    }
                ],
            },
            {
                "panel_number": 2,
                "image_file": "images/panel_02.png",
                "scene_description_en": "Protagonist opens the apartment door to find a mountain of plush dinosaurs blocking the hallway.",
                "image_prompt": "Studio Ghibli style cozy sunlit apartment hallway, 3-year-old Chinese toddler boy in yellow dinosaur T-shirt waving a wooden block beside a comical mountain of plush dinosaurs, soft cel shading, hand-painted gouache background, no text.",
                "narration_en": "Back home, however, a brand-new hardware bottleneck awaited in the hallway.",
                "narration_zh": "然而一推开家门，走廊里正上演着另一场全新瓶颈。",
                "dialogues": [
                    {
                        "speaker": "protagonist",
                        "en": "Whoa, no sooner had I escaped the office bottleneck than a toddler traffic jam hit the hallway!",
                        "zh": "哇，我刚逃出公司的性能瓶颈，走廊里立马撞上了萌娃大堵车！",
                        "target_ids": ["w3", "s1"],
                    }
                ],
            },
            {
                "panel_number": 3,
                "image_file": "images/panel_03.png",
                "scene_description_en": "Wife sits at the dining table surrounded by PhD journal drafts and a ceramic coffee mug, laughing warmly.",
                "image_prompt": "Studio Ghibli watercolor illustration, warm Chinese living room dining table, PhD candidate wife in glasses and oversized cardigan laughing beside laptop with academic plots and steaming mug, cozy evening glow, no text.",
                "narration_en": "His wife paused her PhD manuscript revision and offered a knowing grin.",
                "narration_zh": "正在改博士论文的妻子抬起头，露出了心照不宣的笑容。",
                "dialogues": [
                    {
                        "speaker": "wife",
                        "en": "Welcome home! Don't cut corners on bedtime negotiations, or he'll escalate to full dinosaur diplomacy.",
                        "zh": "欢迎回家！睡前谈判可千万别偷工减料，不然他马上升级成全套恐龙外交。",
                        "target_ids": ["p1", "w4"],
                    }
                ],
            },
            {
                "panel_number": 4,
                "image_file": "images/panel_04.png",
                "scene_description_en": "Exaggerated whimsical Ghibli fantasy vision showing a soot-sprite DMA gremlin riding toy dinosaurs on a glowing conveyor belt.",
                "image_prompt": "Studio Ghibli whimsical fantasy exaggeration, mischievous glowing soot-sprite DMA gremlin riding plush toy dinosaurs down a sparkling glowing data conveyor belt spilling crayons, expressive Miyazaki animation energy, warm palette, no text.",
                "narration_en": "In dad's imagination, a mischievous DMA gremlin hijacked the toy conveyor belt.",
                "narration_zh": "在老爸的脑补画面里，一只调皮的 DMA 小妖精正劫持着玩具传送带。",
                "dialogues": [
                    {
                        "speaker": "son",
                        "en": "Daddy! Five more stories, three toy trains, and zero sleep!",
                        "zh": "爸爸！再讲五个故事、玩三列小火车，零睡觉！",
                        "target_ids": [],
                    },
                    {
                        "speaker": "protagonist",
                        "en": "Buddy, if we don't throttle this toy queue right now, the whole bedtime pipeline will stall!",
                        "zh": "小家伙，咱们要是现在不给这堆玩具队列限流，整个睡前流水线都要卡死啦！",
                        "target_ids": ["w5"],
                    },
                ],
            },
            {
                "panel_number": 5,
                "image_file": "images/panel_05.png",
                "scene_description_en": "Grandma steps out of the warm kitchen holding sliced apples and warm milk with calm comedic poise.",
                "image_prompt": "Studio Ghibli warm domestic kitchen doorway, cheerful 60-year-old Chinese grandmother in cozy knit vest and apron holding a wooden tray with sliced apples and warm milk, gentle Miyazaki lighting, expressive calm smile, no text.",
                "narration_en": "Right on cue, Grandma stepped in as the household's master arbiter.",
                "narration_zh": "说时迟那时快，外婆化身家庭终极仲裁器稳稳登场。",
                "dialogues": [
                    {
                        "speaker": "grandma",
                        "en": "Let's get on the same page: one apple slice per dinosaur parked in the basket.",
                        "zh": "咱们先对齐一下规则：每把一只恐龙停回篮子里，就换一片苹果。",
                        "target_ids": ["p2"],
                    }
                ],
            },
            {
                "panel_number": 6,
                "image_file": "images/panel_06.png",
                "scene_description_en": "Toddler enthusiastically tossing plush dinosaurs into a woven laundry basket while dad cheers like a race announcer.",
                "image_prompt": "Studio Ghibli lively indoor scene, 3-year-old toddler boy happily tossing plush dinosaurs into a woven basket while father in olive hoodie cheers playfully, motion lines, warm living room lamp light, hand-painted watercolor, no text.",
                "narration_en": "Suddenly, cleanup turned into a high-throughput burst transfer game.",
                "narration_zh": "眨眼间，收拾玩具变成了一场高吞吐量的突发传输游戏。",
                "dialogues": [
                    {
                        "speaker": "protagonist",
                        "en": "Not only did Grandma's rule break the deadlock, but it also doubled our cleanup bandwidth!",
                        "zh": "外婆这招不仅打破了死锁，还把咱们的收拾带宽翻了一倍！",
                        "target_ids": ["s2"],
                    }
                ],
            },
            {
                "panel_number": 7,
                "image_file": "images/panel_07.png",
                "scene_description_en": "Father reading a glowing picture book to a sleepy toddler tucked under a starry blanket.",
                "image_prompt": "Studio Ghibli tender bedtime bedroom scene, father reading an illustrated dinosaur picture book to a sleepy 3-year-old boy tucked under a starry quilt, soft amber bedside lamp glow, peaceful watercolor textures, no text.",
                "narration_en": "Within ten minutes, every dinosaur was parked and the tiny eyes grew heavy.",
                "narration_zh": "不到十分钟，所有恐龙顺利入库，小家伙的眼皮也开始打架。",
                "dialogues": [
                    {
                        "speaker": "protagonist",
                        "en": "Looks like we won't let a single bedtime promise fall through the cracks tonight.",
                        "zh": "看来今晚咱们一个睡前承诺都不会落空。",
                        "target_ids": ["p3"],
                    }
                ],
            },
            {
                "panel_number": 8,
                "image_file": "images/panel_08.png",
                "scene_description_en": "Cozy moonlit living room as protagonist, wife, and grandma clink herbal tea mugs together peacefully.",
                "image_prompt": "Studio Ghibli uplifting moonlit evening living room, Chinese engineer husband, PhD wife, and smiling grandmother clinking warm tea mugs by a window overlooking city stars, serene Miyazaki golden lamp glow, no text.",
                "narration_en": "Outside, the city twinkled; inside, both silicon and family ran smoothly.",
                "narration_zh": "窗外灯火闪烁，屋内芯片与小家皆已顺畅运行。",
                "dialogues": [
                    {
                        "speaker": "wife",
                        "en": "Cheers to clean regressions, finished paragraphs, and zero-deadlock bedtimes!",
                        "zh": "干杯！敬全绿回归、顺利写完的论文段落，还有零死锁的睡前时光！",
                        "target_ids": [],
                    }
                ],
            },
        ],
        "vocabulary": [
            {
                "id": "w1",
                "term": "unravel",
                "phonetic": "/ʌnˈrævəl/",
                "pos": "v.",
                "cefr": "C1",
                "is_review": False,
                "meaning_zh": "解开（谜团、复杂问题）；拆散",
                "meaning_en": "To investigate and solve or explain something complicated or mysterious.",
                "roots": [
                    {"part": "un-", "meaning": "反转、解开 (reverse/undo)"},
                    {"part": "ravel", "meaning": "源自荷兰语 ravelen，意为‘纠缠/拆线’"},
                ],
                "etymology": "16世纪末经由荷兰语 ravelen（原指织物线头缠绕或抽丝）进入英语，加上前缀 un- 后引申为把缠成一团的复杂线索逐根理顺。",
                "memory_hook": "就像把一团缠死的多通道 DMA 波形逐根抽丝剥茧，最后终于 unravel the bug。",
                "derivatives": [
                    {"word": "unraveling", "pos": "n.", "meaning_zh": "解开；瓦解过程"},
                    {"word": "ravel", "pos": "v.", "meaning_zh": "使纠缠；解开"},
                    {"word": "unraveled", "pos": "adj.", "meaning_zh": "已解开的；散开的"},
                ],
                "nuance_compare": "比 CET-6 常见的 solve 更具画面感，强调问题原本像线团一样盘根错节（如复杂 waveform bug）。",
                "panel_numbers": [1],
                "extra_examples": [
                    {
                        "en": "It took two hours of waveform inspection to unravel why the Ethernet MAC dropped every eighth frame.",
                        "zh": "花了两小时看波形，才弄清楚以太网 MAC 为什么每八帧就丢一帧。",
                        "context": "work",
                    },
                    {
                        "en": "My wife helped unravel a tricky statistical paradox in her PhD chapter.",
                        "zh": "妻子帮着理清了她博士论文章节里一个棘手的统计悖论。",
                        "context": "life",
                    },
                ],
            },
            {
                "id": "w2",
                "term": "erratic",
                "phonetic": "/ɪˈrætɪk/",
                "pos": "adj.",
                "cefr": "C1",
                "is_review": False,
                "meaning_zh": "飘忽不定的；不稳定的；无规律的",
                "meaning_en": "Not even or regular in pattern or movement; unpredictable.",
                "roots": [
                    {"part": "err-", "meaning": "拉丁语 errare，漫游、偏离正轨"},
                    {"part": "-atic", "meaning": "形容词后缀，表示‘具有……特征的’"},
                ],
                "etymology": "源自拉丁语 erraticus（漫游的、飘忽的），词根 err- 与 error（偏离正确路径的错误）同源，古人也用它形容在夜空中轨迹飘忽的行星。",
                "memory_hook": "联想到只有随机种子才会复现的 erratic DMA bug，以及三岁娃飘忽不定的午睡时间。",
                "derivatives": [
                    {"word": "erratically", "pos": "adv.", "meaning_zh": "无规律地；飘忽地"},
                    {"word": "error", "pos": "n.", "meaning_zh": "错误；偏差"},
                    {"word": "aberration", "pos": "n.", "meaning_zh": "反常现象；偏差"},
                ],
                "nuance_compare": "比 unstable 更强调‘捉摸不定、时好时坏’的偶发性，非常适合描述难复现的硬件偶发故障。",
                "panel_numbers": [1],
                "extra_examples": [
                    {
                        "en": "The video scaler showed erratic latency spikes whenever DMA traffic surged.",
                        "zh": "每当 DMA 流量飙升时，视频缩放器就会出现飘忽不定的延迟毛刺。",
                        "context": "work",
                    }
                ],
            },
            {
                "id": "w3",
                "term": "bottleneck",
                "phonetic": "/ˈbɒtlnek/",
                "pos": "n.",
                "cefr": "B2",
                "is_review": False,
                "meaning_zh": "瓶颈；拥堵环节",
                "meaning_en": "A narrow point in a system or process that slows down overall throughput.",
                "roots": [
                    {"part": "bottle", "meaning": "瓶子"},
                    {"part": "neck", "meaning": "瓶颈、窄口"},
                ],
                "etymology": "19世纪末由物理‘瓶子最细的颈部’比喻演化而来，水流倒出时在瓶颈处受阻，后来成为工程、交通与管理学高频词。",
                "memory_hook": "芯片总线带宽受限是 bottleneck，三岁娃把恐龙堆满走廊同样是物理 bottleneck。",
                "derivatives": [
                    {"word": "bottlenecked", "pos": "adj.", "meaning_zh": "陷入瓶颈的"},
                    {"word": "chokepoint", "pos": "n.", "meaning_zh": "咽喉要道；阻塞点"},
                    {"word": "throughput", "pos": "n.", "meaning_zh": "吞吐量"},
                ],
                "nuance_compare": "比泛泛的 problem 精准得多，专指‘卡住整体吞吐速度的那个窄口’。",
                "panel_numbers": [2],
                "extra_examples": [
                    {
                        "en": "Profiling revealed that descriptor fetching—not SRAM bandwidth—was the real bottleneck.",
                        "zh": "性能分析显示，描述符预取才是真正的瓶颈，而不是 SRAM 带宽。",
                        "context": "work",
                    }
                ],
            },
            {
                "id": "w4",
                "term": "escalate",
                "phonetic": "/ˈeskəleɪt/",
                "pos": "v.",
                "cefr": "B2",
                "is_review": False,
                "meaning_zh": "升级；加剧；向上汇报升级处理",
                "meaning_en": "To increase rapidly in intensity or raise an issue to a higher level.",
                "roots": [
                    {"part": "scala-", "meaning": "拉丁语 scala，梯子、阶梯"},
                    {"part": "-ate", "meaning": "动词后缀，使成为……"},
                ],
                "etymology": "20世纪中期由 escalator（自动扶梯，源于拉丁语 scala 阶梯）逆生造词而来，形象表示事态像乘扶梯一样逐级攀升。",
                "memory_hook": "回归阻塞要 escalate 给 RTL 负责人，三岁娃的睡前讨价还价也能瞬间 escalate 成恐龙外交。",
                "derivatives": [
                    {"word": "escalation", "pos": "n.", "meaning_zh": "升级；加剧"},
                    {"word": "escalator", "pos": "n.", "meaning_zh": "自动扶梯"},
                    {"word": "scale", "pos": "v./n.", "meaning_zh": "攀登；规模；缩放"},
                ],
                "nuance_compare": "比 get worse 更正式且具动作感，职场中常用于‘把阻塞问题升级同步给团队负责人’。",
                "panel_numbers": [3],
                "extra_examples": [
                    {
                        "en": "If the Ethernet PHY mismatch blocks tape-out signoff, we need to escalate it today.",
                        "zh": "如果以太网 PHY 不匹配阻塞了流片签核，我们今天必须升级上报。",
                        "context": "work",
                    }
                ],
            },
            {
                "id": "w5",
                "term": "throttle",
                "phonetic": "/ˈθrɒtl/",
                "pos": "v.",
                "cefr": "C1",
                "is_review": False,
                "meaning_zh": "节流；限速；控制流量",
                "meaning_en": "To regulate or restrict the speed, flow, or rate of something.",
                "roots": [
                    {"part": "throt-", "meaning": "中古英语 throte（喉咙，同 throat）"},
                    {"part": "-le", "meaning": "动词后缀，表示反复或动作"},
                ],
                "etymology": "源自中古英语‘掐住喉咙’，工业时代引申为蒸汽机与内燃机的‘节气门’（控制进气量），如今在芯片与网络领域专指流量控制/限流。",
                "memory_hook": "DMA/Ethernet 里的流量限速就是 throttle traffic，家里睡前给玩具限流同理！",
                "derivatives": [
                    {"word": "throttling", "pos": "n.", "meaning_zh": "限流；降频节流"},
                    {"word": "full-throttle", "pos": "adj./adv.", "meaning_zh": "全速地；全力以赴"},
                    {"word": "throat", "pos": "n.", "meaning_zh": "喉咙"},
                ],
                "nuance_compare": "比 slow down 更地道专业，明确表达‘通过可控阀门主动限制速率’而非被动变慢。",
                "panel_numbers": [4],
                "extra_examples": [
                    {
                        "en": "The arbiter throttles low-priority DMA channels whenever the video FIFO runs low.",
                        "zh": "每当视频 FIFO 水位偏低时，仲裁器就会对低优先级 DMA 通道限流。",
                        "context": "work",
                    }
                ],
            },
        ],
        "phrases": [
            {
                "id": "p1",
                "term": "cut corners",
                "is_review": False,
                "meaning_zh": "偷工减料；图省事走捷径（导致隐患）",
                "literal_vs_idiomatic": "字面意思是‘切掉拐角’，实际指为了省时省力跳过必要步骤而埋下隐患。",
                "etymology_or_origin": "19世纪马车与赛跑文化中，拐弯时斜切内角以抄近路，后来引申为在流程或质量上偷工减料。",
                "memory_hook": "验证覆盖率不能 cut corners，哄三岁娃睡觉更不能 cut corners，否则必返工！",
                "register": "neutral/conversational",
                "synonyms_or_variants": ["take shortcuts", "skimp on quality"],
                "panel_numbers": [3],
                "extra_examples": [
                    {
                        "en": "We cannot cut corners on UVM corner-case assertions just to hit Friday's milestone.",
                        "zh": "我们不能为了赶周五节点就在 UVM 边界断言上偷工减料。",
                        "context": "work",
                    }
                ],
            },
            {
                "id": "p2",
                "term": "on the same page",
                "is_review": False,
                "meaning_zh": "达成共识；信息对齐；想法一致",
                "literal_vs_idiomatic": "字面是‘翻在同一页书上’，实际指各方理解一致、步调对齐。",
                "etymology_or_origin": "源自合唱团排练或课堂朗读时，所有人必须翻到乐谱或课本的同一页才能齐声协作，20世纪末成为高频职场习语。",
                "memory_hook": "RTL 与 DV 对齐 spec 要 get on the same page，外婆定家规也要全家对齐！",
                "register": "neutral/workplace",
                "synonyms_or_variants": ["aligned", "in sync"],
                "panel_numbers": [5],
                "extra_examples": [
                    {
                        "en": "Let's hold a ten-minute sync with the RTL designer so everyone is on the same page about backpressure.",
                        "zh": "咱们跟 RTL 工程师开个十分钟同步会，确保大家对反压机制的理解完全一致。",
                        "context": "work",
                    }
                ],
            },
            {
                "id": "p3",
                "term": "fall through the cracks",
                "is_review": False,
                "meaning_zh": "被遗漏；疏漏；从缝隙中漏掉",
                "literal_vs_idiomatic": "字面是‘从地板缝隙掉下去’，实际指细节、任务或边界场景被忽略遗漏。",
                "etymology_or_origin": "源自老式木地板的缝隙，硬币或小物件容易掉进缝里不见踪影，20世纪美式英语中广泛用来形容疏漏。",
                "memory_hook": "验证工程师最怕 corner case 漏测（fall through the cracks），答应娃的故事也绝不能漏！",
                "register": "neutral/workplace",
                "synonyms_or_variants": ["slip through the cracks", "go unnoticed"],
                "panel_numbers": [7],
                "extra_examples": [
                    {
                        "en": "Automated coverage tracking ensures no Ethernet CRC edge case falls through the cracks.",
                        "zh": "自动化覆盖率追踪能确保没有任何以太网 CRC 边界场景被遗漏。",
                        "context": "work",
                    }
                ],
            },
        ],
        "sentence_patterns": [
            {
                "id": "s1",
                "pattern": "No sooner had + S + V-pp + than + S + V-ed",
                "is_review": False,
                "function_zh": "一……就……（带夸张戏剧感的紧凑衔接）",
                "structure_breakdown": "No sooner 置于句首触发部分倒装（had 提前至主语前），后半句必须用 than（不可用 when）引导过去时从句。",
                "usage_notes": "非常适合讲故事或幽默吐槽两件紧挨着发生的突发状况。",
                "common_pitfalls_zh": "中式英语常误写成 'No sooner I had...'（忘倒装）或把 than 错写成 when（注意 Hardly...when vs. No sooner...than）。",
                "panel_numbers": [2],
                "extra_examples": [
                    {
                        "en": "No sooner had the regression passed than RTL pushed a new clock-gating patch.",
                        "zh": "回归测试刚一通过，RTL 那边就提交了一个新的门控时钟补丁。",
                        "context": "work",
                    }
                ],
            },
            {
                "id": "s2",
                "pattern": "Not only did + S + V-base ..., but it also + V-ed ...",
                "is_review": False,
                "function_zh": "不仅……而且……（强调双重收获或递进效果）",
                "structure_breakdown": "Not only 置于句首时前半句需部分倒装（助动词 did/does/has 提到主语前），后半句保持正常语序。",
                "usage_notes": "在复盘汇报与生活夸赞中极有感染力，比平铺直叙的 and 更有层次感。",
                "common_pitfalls_zh": "中式英语常忘记句首 Not only 后的倒装，或者在 did 后面又把实义动词写成了过去式（如误写 Not only did it broke）。",
                "panel_numbers": [6],
                "extra_examples": [
                    {
                        "en": "Not only did the scoreboard catch the packet drop, but it also pinpointed the exact cycle.",
                        "zh": "记分板不仅抓住了丢包问题，还精准定位到了具体的时钟周期。",
                        "context": "work",
                    }
                ],
            },
        ],
        "daily_checkin_prompts": [
            {
                "prompt_id": "q1",
                "type": "comprehension",
                "prompt_zh": "外婆用什么妙招打破了客厅玩具‘死锁’？请用英文简短回答（试着用上 on the same page 或 throttle）。",
                "prompt_en": "How did Grandma break the living-room toy deadlock? Reply in 1-2 sentences using 'on the same page' or 'throttle'.",
                "target_ids": ["p2", "w5"],
            },
            {
                "prompt_id": "q2",
                "type": "sentence_making",
                "prompt_zh": "结合你最近的 DMA/Video/Ethernet 调试或带娃日常，用 'No sooner had ... than ...' 或 'fall through the cracks' 造一个句子！",
                "prompt_en": "Make one sentence about your IC verification work or family life using 'No sooner had ... than ...' or 'fall through the cracks'.",
                "target_ids": ["s1", "p3"],
            },
            {
                "prompt_id": "q3",
                "type": "self_rating",
                "prompt_zh": "今天这 8 格漫画难度如何（too_easy / just_right / too_hard）？有哪些词已经掌握、哪些还有点模糊？",
                "prompt_en": "Rate today's difficulty (too_easy / just_right / too_hard) and mark which items feel mastered, known, fuzzy, or unfamiliar.",
                "target_ids": ["w1", "w2", "w3", "w4", "w5"],
            },
        ],
    }


def build_day2_lesson(lesson_date: str = "2026-12-19", review_w2: bool = True) -> dict:
    """Build a compact second lesson for multi-day SRS review & deduplication tests."""
    lesson = build_sample_lesson(
        lesson_date=lesson_date,
        category="life",
        domains=["wife (PhD candidate)"],
    )
    lesson["title_en"] = "Reviewer Two Meets Midnight Coffee"
    lesson["title_zh"] = "审稿人二号遇上午夜咖啡"

    # Replace terms with fresh Day 2 items, keeping w2 ('erratic') optionally as a review callback
    fresh_words = [
        ("w2_1", "scrutinize", "/ˈskruːtənaɪz/", "v.", "C1", False, "仔细审查"),
        (
            "w2_2",
            "erratic",
            "/ɪˈrætɪk/",
            "adj.",
            "C1",
            review_w2,
            "飘忽不定的",
        ),
        ("w2_3", "bolster", "/ˈbəʊlstə/", "v.", "C1", False, "巩固；增强"),
        ("w2_4", "concise", "/kənˈsaɪs/", "adj.", "B2", False, "简明扼要的"),
        ("w2_5", "tenacious", "/təˈneɪʃəs/", "adj.", "C1", False, "坚韧不拔的"),
    ]
    for idx, (wid, term, phon, pos, cefr, is_rev, mzh) in enumerate(fresh_words):
        lesson["vocabulary"][idx]["id"] = wid
        lesson["vocabulary"][idx]["term"] = term
        lesson["vocabulary"][idx]["phonetic"] = phon
        lesson["vocabulary"][idx]["pos"] = pos
        lesson["vocabulary"][idx]["cefr"] = cefr
        lesson["vocabulary"][idx]["is_review"] = is_rev
        lesson["vocabulary"][idx]["meaning_zh"] = mzh

    fresh_phrases = [
        ("p2_1", "iron out", False, "解决小分歧/捋平细节问题"),
        ("p2_2", "go the extra mile", False, "多走一步；格外用心"),
        ("p2_3", "bear fruit", False, "开花结果；取得成效"),
    ]
    for idx, (pid, term, is_rev, mzh) in enumerate(fresh_phrases):
        lesson["phrases"][idx]["id"] = pid
        lesson["phrases"][idx]["term"] = term
        lesson["phrases"][idx]["is_review"] = is_rev
        lesson["phrases"][idx]["meaning_zh"] = mzh

    fresh_patterns = [
        ("s2_1", "What strikes me most is that + Clause", False, "最令我印象深刻的是……"),
        ("s2_2", "It is worth + V-ing + before + V-ing", False, "在……之前值得先……"),
    ]
    for idx, (sid, pat, is_rev, fzh) in enumerate(fresh_patterns):
        lesson["sentence_patterns"][idx]["id"] = sid
        lesson["sentence_patterns"][idx]["pattern"] = pat
        lesson["sentence_patterns"][idx]["is_review"] = is_rev
        lesson["sentence_patterns"][idx]["function_zh"] = fzh

    # Align panel dialogues and target_ids cleanly
    panel_dialogues_map = {
        1: ("I need to scrutinize these erratic plots before replying to Reviewer Two.", ["w2_1", "w2_2"]),
        2: ("What strikes me most is that your experimental section already looks rock solid!", ["w2_3", "s2_1"]),
        3: ("Let's iron out the phrasing so our rebuttal stays crisp and concise.", ["p2_1", "w2_4"]),
        4: ("Stay tenacious—even Reviewer Two can't argue with clean confidence intervals!", ["w2_5"]),
        5: ("You always go the extra mile to bolster every single table with raw data.", ["p2_2"]),
        6: ("It is worth double-checking the citations before clicking submit.", ["s2_2"]),
        7: ("Months of midnight coffee are finally about to bear fruit!", ["p2_3"]),
        8: ("Cheers to accepted papers and peaceful weekends ahead!", []),
    }
    for panel in lesson["panels"]:
        pnum = panel["panel_number"]
        text_en, tids = panel_dialogues_map[pnum]
        panel["dialogues"] = [
            {
                "speaker": "wife" if pnum % 2 == 1 else "protagonist",
                "en": text_en,
                "zh": f"第 {pnum} 格对话中文翻译。",
                "target_ids": tids,
            }
        ]

    # Set panel_numbers to match panel_dialogues_map exactly
    tid_to_panels: dict[str, list[int]] = {}
    for pnum, (_txt, tids) in panel_dialogues_map.items():
        for tid in tids:
            tid_to_panels.setdefault(tid, []).append(pnum)
    for grp in ("vocabulary", "phrases", "sentence_patterns"):
        for item in lesson[grp]:
            item["panel_numbers"] = tid_to_panels[item["id"]]

    lesson["daily_checkin_prompts"][0]["target_ids"] = ["p2_1", "w2_5"]
    lesson["daily_checkin_prompts"][1]["target_ids"] = ["s2_1", "p2_3"]
    lesson["daily_checkin_prompts"][2]["target_ids"] = ["w2_1", "w2_2", "w2_3", "w2_4", "w2_5"]
    return lesson


class TestDailyEnglishComicPipeline(unittest.TestCase):
    """Comprehensive tests covering all 6 CLI scripts and edge cases."""

    def test_01_init_workspace_and_idempotency(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            res = run_script("init_workspace.py", "--repo-root", str(root))
            self.assertEqual(res.returncode, 0, res.stderr)

            profile_path = root / "profile" / "user_profile.json"
            vocab_path = root / "data" / "vocab_bank.json"
            index_path = root / "data" / "lessons_index.json"
            for p in (
                profile_path,
                vocab_path,
                index_path,
                root / "lessons" / ".gitkeep",
                root / "exports" / ".gitkeep",
                root / "assets" / "characters" / ".gitkeep",
            ):
                self.assertTrue(p.exists(), f"Expected {p} to exist")

            profile = json.loads(profile_path.read_text(encoding="utf-8"))
            self.assertEqual(profile["schema_version"], "1.0.0")
            self.assertEqual(profile["user_id"], "default_user")
            self.assertEqual(
                profile["english_level"]["baseline_exam"], "CET-6 ~480 (5 years ago)"
            )
            self.assertEqual(profile["work_profile"]["domains"], ["DMA", "Video", "Ethernet"])
            self.assertEqual(profile["content_preferences"]["art_style"], "Studio Ghibli")
            self.assertEqual(profile["content_preferences"]["panel_count"], 8)
            self.assertEqual(
                profile["content_preferences"]["work_life_ratio"],
                {"work": 0.75, "life": 0.15, "crossover": 0.1},
            )
            self.assertEqual(
                profile["content_preferences"]["daily_quotas"],
                {"words": 5, "phrases": 3, "patterns": 2, "review_callbacks": 2},
            )

            # Mutate profile and re-run without --force: must preserve changes
            profile["english_level"]["difficulty_offset"] = 0.25
            profile_path.write_text(json.dumps(profile, indent=2), encoding="utf-8")
            res2 = run_script("init_workspace.py", "--repo-root", str(root))
            self.assertEqual(res2.returncode, 0, res2.stderr)
            profile_after = json.loads(profile_path.read_text(encoding="utf-8"))
            self.assertEqual(profile_after["english_level"]["difficulty_offset"], 0.25)

            # Re-run with --force: resets to default 0.0
            res3 = run_script("init_workspace.py", "--repo-root", str(root), "--force")
            self.assertEqual(res3.returncode, 0, res3.stderr)
            profile_reset = json.loads(profile_path.read_text(encoding="utf-8"))
            self.assertEqual(profile_reset["english_level"]["difficulty_offset"], 0.0)

    def test_02_prepare_daily_brief_rotation_and_srs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(
                run_script("init_workspace.py", "--repo-root", str(root)).returncode, 0
            )

            # Day 1 brief on empty history
            out_file = root / "brief_day1.json"
            res = run_script(
                "prepare_daily_brief.py",
                "--repo-root",
                str(root),
                "--date",
                "2026-12-18",
                "--out",
                str(out_file),
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            brief1 = json.loads(res.stdout)
            self.assertEqual(brief1["recommended_category"], "work")
            self.assertEqual(brief1["recommended_domains"], ["DMA"])
            self.assertEqual(brief1["review_callbacks"], [])
            self.assertTrue(out_file.exists())

            # Explicit category override
            res_override = run_script(
                "prepare_daily_brief.py",
                "--repo-root",
                str(root),
                "--date",
                "2026-12-18",
                "--category",
                "life",
            )
            self.assertEqual(res_override.returncode, 0, res_override.stderr)
            brief_life = json.loads(res_override.stdout)
            self.assertEqual(brief_life["recommended_category"], "life")
            self.assertEqual(brief_life["recommended_domains"], ["3-year-old son"])

            # 12-day simulated sequence with default 75/15/10 work/life/crossover ratio
            # must achieve ~75% work lessons without being artificially capped at 66.7%!
            index_path = root / "data" / "lessons_index.json"
            sim_lessons = []
            sim_counts = {"work": 0, "life": 0, "crossover": 0}
            for day_num in range(1, 13):
                d_str = f"2026-11-{day_num:02d}"
                idx_payload = {
                    "schema_version": "1.0.0",
                    "updated_at": "2026-11-01T00:00:00Z",
                    "lessons": sim_lessons,
                }
                index_path.write_text(json.dumps(idx_payload, indent=2), encoding="utf-8")
                sim_res = run_script(
                    "prepare_daily_brief.py",
                    "--repo-root",
                    str(root),
                    "--date",
                    d_str,
                )
                self.assertEqual(sim_res.returncode, 0, sim_res.stderr)
                chosen = json.loads(sim_res.stdout)["recommended_category"]
                sim_counts[chosen] += 1
                sim_lessons.append(
                    {
                        "date": d_str,
                        "lesson_id": f"lesson-{d_str}",
                        "title_en": f"Day {day_num}",
                        "title_zh": f"第 {day_num} 天",
                        "category": chosen,
                        "domains": ["DMA"] if chosen == "work" else ["3-year-old son"],
                        "panel_count": 8,
                        "target_counts": {"words": 5, "phrases": 3, "patterns": 2, "reviews": 0},
                        "interaction_recorded": True,
                        "difficulty_rating": "just_right",
                        "path": f"lessons/{d_str}",
                    }
                )
            self.assertEqual(sim_counts["work"], 9, f"Expected 9/12 (75%) work lessons, got {sim_counts}")
            self.assertGreaterEqual(sim_counts["life"], 1)
            self.assertGreaterEqual(sim_counts["crossover"], 1)

            # Verify 40/40/20 card blocks 'work' after 2 consecutive days (max_streak == 2)
            self.assertEqual(
                run_script(
                    "manage_persona_updates.py",
                    "apply-direct",
                    "--repo-root",
                    str(root),
                    "--field",
                    "work_life_ratio",
                    "--op",
                    "set",
                    "--value",
                    '{"work": 0.4, "life": 0.4, "crossover": 0.2}',
                    "--reason",
                    "测试均衡比例连击限制",
                ).returncode,
                0,
            )

            # Seed history with 2 consecutive 'work' lessons (DMA, Video) to verify:
            # 1) 3-day streak guard blocks 'work' under 40/40/20
            # 2) Domain rotation puts 'Ethernet' ahead of DMA & Video
            index_data = json.loads(index_path.read_text(encoding="utf-8"))
            index_data["lessons"] = [
                {
                    "date": "2026-12-16",
                    "lesson_id": "lesson-2026-12-16",
                    "title_en": "DMA Day",
                    "title_zh": "DMA",
                    "category": "work",
                    "domains": ["DMA"],
                    "panel_count": 8,
                    "target_counts": {"words": 5, "phrases": 3, "patterns": 2, "reviews": 0},
                    "interaction_recorded": True,
                    "difficulty_rating": "just_right",
                    "path": "lessons/2026-12-16",
                },
                {
                    "date": "2026-12-17",
                    "lesson_id": "lesson-2026-12-17",
                    "title_en": "Video Day",
                    "title_zh": "Video",
                    "category": "work",
                    "domains": ["Video"],
                    "panel_count": 8,
                    "target_counts": {"words": 5, "phrases": 3, "patterns": 2, "reviews": 0},
                    "interaction_recorded": True,
                    "difficulty_rating": "just_right",
                    "path": "lessons/2026-12-17",
                },
            ]
            index_path.write_text(json.dumps(index_data, indent=2), encoding="utf-8")

            # Seed vocab_bank with due fuzzy, due learning, future learning, and mastered items
            vocab_path = root / "data" / "vocab_bank.json"
            vocab_data = json.loads(vocab_path.read_text(encoding="utf-8"))
            vocab_data["items"] = [
                {
                    "id": "v_mastered",
                    "type": "word",
                    "term": "mitigate",
                    "phonetic": "/ˈmɪtɪɡeɪt/",
                    "pos": "v.",
                    "meaning_zh": "缓解",
                    "first_seen": "2026-12-16",
                    "last_seen": "2026-12-16",
                    "lesson_dates": ["2026-12-16"],
                    "status": "mastered",
                    "ease_factor": 2.7,
                    "interval_days": 30,
                    "repetitions": 3,
                    "next_review_date": "2026-12-18",
                    "domain_tags": ["DMA"],
                },
                {
                    "id": "v_due_learning",
                    "type": "word",
                    "term": "throttle",
                    "phonetic": "/ˈθrɒtl/",
                    "pos": "v.",
                    "meaning_zh": "节流",
                    "first_seen": "2026-12-16",
                    "last_seen": "2026-12-16",
                    "lesson_dates": ["2026-12-16"],
                    "status": "learning",
                    "ease_factor": 2.5,
                    "interval_days": 1,
                    "repetitions": 1,
                    "next_review_date": "2026-12-17",
                    "domain_tags": ["DMA"],
                },
                {
                    "id": "v_due_fuzzy",
                    "type": "word",
                    "term": "erratic",
                    "phonetic": "/ɪˈrætɪk/",
                    "pos": "adj.",
                    "meaning_zh": "飘忽不定的",
                    "first_seen": "2026-12-17",
                    "last_seen": "2026-12-17",
                    "lesson_dates": ["2026-12-17"],
                    "status": "fuzzy",
                    "ease_factor": 2.35,
                    "interval_days": 1,
                    "repetitions": 0,
                    "next_review_date": "2026-12-18",
                    "domain_tags": ["Video"],
                },
                {
                    "id": "v_future",
                    "type": "phrase",
                    "term": "cut corners",
                    "phonetic": "",
                    "pos": "phrase",
                    "meaning_zh": "偷工减料",
                    "first_seen": "2026-12-17",
                    "last_seen": "2026-12-17",
                    "lesson_dates": ["2026-12-17"],
                    "status": "learning",
                    "ease_factor": 2.55,
                    "interval_days": 3,
                    "repetitions": 1,
                    "next_review_date": "2026-12-20",
                    "domain_tags": ["Video"],
                },
            ]
            vocab_path.write_text(json.dumps(vocab_data, indent=2), encoding="utf-8")

            res3 = run_script(
                "prepare_daily_brief.py",
                "--repo-root",
                str(root),
                "--date",
                "2026-12-18",
            )
            self.assertEqual(res3.returncode, 0, res3.stderr)
            brief3 = json.loads(res3.stdout)
            self.assertIn("work", brief3["category_distribution"]["blocked_for_streak"])
            self.assertNotEqual(brief3["recommended_category"], "work")
            self.assertEqual(brief3["recommended_category"], "life")
            self.assertEqual(brief3["domain_rotation"]["work"][0]["domain"], "Ethernet")

            # Fuzzy item must be prioritized first, mastered and future excluded
            review_ids = [r["id"] for r in brief3["review_callbacks"]]
            self.assertEqual(review_ids, ["v_due_fuzzy", "v_due_learning"])
            # Non-selected bank terms appear in avoid_duplicate_terms
            self.assertIn("mitigate", brief3["avoid_duplicate_terms"])
            self.assertIn("cut corners", brief3["avoid_duplicate_terms"])
            self.assertNotIn("erratic", brief3["avoid_duplicate_terms"])
            self.assertNotIn("throttle", brief3["avoid_duplicate_terms"])

    def test_03_render_and_validate_pass_and_defects(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(
                run_script("init_workspace.py", "--repo-root", str(root)).returncode, 0
            )

            lesson_dir = root / "lessons" / "2026-12-18"
            lesson_dir.mkdir(parents=True, exist_ok=True)
            lesson = build_sample_lesson("2026-12-18")
            (lesson_dir / "lesson.json").write_text(
                json.dumps(lesson, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            write_panel_images(lesson_dir, count=8)

            # Render Markdown + interaction_template.json
            render_res = run_script("render_lesson_md.py", "--lesson-dir", str(lesson_dir))
            self.assertEqual(render_res.returncode, 0, render_res.stderr)

            lesson_md = (lesson_dir / "lesson.md").read_text(encoding="utf-8")
            notes_md = (lesson_dir / "notes.md").read_text(encoding="utf-8")
            template = json.loads(
                (lesson_dir / "interaction_template.json").read_text(encoding="utf-8")
            )

            self.assertTrue(lesson_md.startswith("---\n"))
            for i in range(1, 9):
                self.assertIn(f"![Panel {i}](./images/panel_{i:02d}.png)", lesson_md)
            self.assertIn("**unravel**", lesson_md)
            self.assertIn("**throttle**", lesson_md)
            self.assertIn("Daily Check-in", lesson_md)

            self.assertIn("Word Roots & Affixes", notes_md)
            self.assertIn("Cognate Derivatives", notes_md)
            self.assertIn("Nuance Compare", notes_md)
            self.assertIn("Literal vs. Idiomatic", notes_md)
            self.assertIn("Common Pitfalls", notes_md)
            self.assertEqual(len(template["item_ratings"]), 10)
            self.assertEqual(len(template["user_sentences"]), 2)

            # Full validation must PASS
            val_res = run_script(
                "validate_lesson.py",
                "--repo-root",
                str(root),
                "--lesson-dir",
                str(lesson_dir),
                "--json",
            )
            self.assertEqual(val_res.returncode, 0, val_res.stdout + val_res.stderr)
            val_json = json.loads(val_res.stdout)
            self.assertTrue(val_json["valid"])
            self.assertEqual(val_json["errors"], [])

            # Defect 1: Missing image fails without --allow-missing-images, passes with it
            img4 = lesson_dir / "images" / "panel_04.png"
            saved_img4 = img4.read_bytes()
            img4.unlink()
            fail_img = run_script(
                "validate_lesson.py",
                "--repo-root",
                str(root),
                "--lesson-dir",
                str(lesson_dir),
                "--json",
            )
            self.assertEqual(fail_img.returncode, 1)
            self.assertTrue(
                any("missing image file" in e for e in json.loads(fail_img.stdout)["errors"])
            )
            pass_allow_missing = run_script(
                "validate_lesson.py",
                "--repo-root",
                str(root),
                "--lesson-dir",
                str(lesson_dir),
                "--allow-missing-images",
                "--json",
            )
            self.assertEqual(pass_allow_missing.returncode, 0)

            # Defect 1b: Corrupt/non-PNG image magic bytes fails, valid JPEG passes
            img4.write_bytes(b"NOT_A_REAL_PNG" * 20)
            fail_magic = run_script(
                "validate_lesson.py",
                "--repo-root",
                str(root),
                "--lesson-dir",
                str(lesson_dir),
                "--json",
            )
            self.assertEqual(fail_magic.returncode, 1)
            self.assertTrue(
                any("magic bytes" in e for e in json.loads(fail_magic.stdout)["errors"])
            )
            img4.write_bytes(b"\xff\xd8\xff\xe0" + b"\x00" * 120)
            pass_jpeg = run_script(
                "validate_lesson.py",
                "--repo-root",
                str(root),
                "--lesson-dir",
                str(lesson_dir),
                "--json",
            )
            self.assertEqual(pass_jpeg.returncode, 0, pass_jpeg.stdout)
            img4.write_bytes(saved_img4)

            # Defect 1c: Unsupported schema_version fails
            bad_ver = copy.deepcopy(lesson)
            bad_ver["schema_version"] = "2.0.0"
            (lesson_dir / "lesson.json").write_text(
                json.dumps(bad_ver, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            fail_ver = run_script(
                "validate_lesson.py",
                "--repo-root",
                str(root),
                "--lesson-dir",
                str(lesson_dir),
                "--json",
            )
            self.assertEqual(fail_ver.returncode, 1)
            self.assertTrue(
                any("schema_version" in e for e in json.loads(fail_ver.stdout)["errors"])
            )
            (lesson_dir / "lesson.json").write_text(
                json.dumps(lesson, ensure_ascii=False, indent=2), encoding="utf-8"
            )

            # Defect 2: Non-Ghibli image prompt + placeholder marker
            bad_prompt_lesson = copy.deepcopy(lesson)
            bad_prompt_lesson["panels"][2]["image_prompt"] = "Cyberpunk neon city TODO [insert style]"
            (lesson_dir / "lesson.json").write_text(
                json.dumps(bad_prompt_lesson, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            fail_prompt = run_script(
                "validate_lesson.py",
                "--repo-root",
                str(root),
                "--lesson-dir",
                str(lesson_dir),
                "--json",
            )
            self.assertEqual(fail_prompt.returncode, 1)
            prompt_errors = json.loads(fail_prompt.stdout)["errors"]
            self.assertTrue(any("Ghibli" in e for e in prompt_errors))
            self.assertTrue(any("placeholder" in e for e in prompt_errors))

            # Defect 3: Missing etymology and empty roots
            bad_etym_lesson = copy.deepcopy(lesson)
            bad_etym_lesson["vocabulary"][0]["etymology"] = ""
            bad_etym_lesson["vocabulary"][0]["roots"] = []
            (lesson_dir / "lesson.json").write_text(
                json.dumps(bad_etym_lesson, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            fail_etym = run_script(
                "validate_lesson.py",
                "--repo-root",
                str(root),
                "--lesson-dir",
                str(lesson_dir),
                "--json",
            )
            self.assertEqual(fail_etym.returncode, 1)
            etym_errors = json.loads(fail_etym.stdout)["errors"]
            self.assertTrue(any("etymology" in e for e in etym_errors))
            self.assertTrue(any("roots" in e for e in etym_errors))

            # Defect 4: Target term not referenced in any panel dialogue
            bad_cov_lesson = copy.deepcopy(lesson)
            bad_cov_lesson["panels"][3]["dialogues"][1]["target_ids"] = []
            (lesson_dir / "lesson.json").write_text(
                json.dumps(bad_cov_lesson, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            fail_cov = run_script(
                "validate_lesson.py",
                "--repo-root",
                str(root),
                "--lesson-dir",
                str(lesson_dir),
                "--json",
            )
            self.assertEqual(fail_cov.returncode, 1)
            cov_errors = json.loads(fail_cov.stdout)["errors"]
            self.assertTrue(any("Coverage error" in e and "throttle" in e for e in cov_errors))

            # Restore valid Day 1 lesson and test --register idempotency
            (lesson_dir / "lesson.json").write_text(
                json.dumps(lesson, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            reg1 = run_script(
                "validate_lesson.py",
                "--repo-root",
                str(root),
                "--lesson-dir",
                str(lesson_dir),
                "--register",
                "--json",
            )
            self.assertEqual(reg1.returncode, 0, reg1.stdout + reg1.stderr)
            reg2 = run_script(
                "validate_lesson.py",
                "--repo-root",
                str(root),
                "--lesson-dir",
                str(lesson_dir),
                "--register",
                "--json",
            )
            self.assertEqual(reg2.returncode, 0, reg2.stdout + reg2.stderr)

            index_after = json.loads(
                (root / "data" / "lessons_index.json").read_text(encoding="utf-8")
            )
            vocab_after = json.loads(
                (root / "data" / "vocab_bank.json").read_text(encoding="utf-8")
            )
            profile_after = json.loads(
                (root / "profile" / "user_profile.json").read_text(encoding="utf-8")
            )
            self.assertEqual(len(index_after["lessons"]), 1)
            self.assertEqual(len(vocab_after["items"]), 10)
            self.assertEqual(profile_after["stats"]["total_lessons"], 1)
            self.assertEqual(profile_after["stats"]["last_lesson_date"], "2026-12-18")

            # Defect 5: Duplicate non-review term on Day 2 must fail, while is_review=True passes
            day2_dir = root / "lessons" / "2026-12-19"
            day2_dir.mkdir(parents=True, exist_ok=True)
            write_panel_images(day2_dir, count=8)

            day2_dup = build_day2_lesson("2026-12-19", review_w2=False)
            (day2_dir / "lesson.json").write_text(
                json.dumps(day2_dup, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            self.assertEqual(
                run_script("render_lesson_md.py", "--lesson-dir", str(day2_dir)).returncode,
                0,
            )
            fail_dup = run_script(
                "validate_lesson.py",
                "--repo-root",
                str(root),
                "--lesson-dir",
                str(day2_dir),
                "--json",
            )
            self.assertEqual(fail_dup.returncode, 1)
            dup_errors = json.loads(fail_dup.stdout)["errors"]
            self.assertTrue(any("Duplicate non-review" in e and "erratic" in e for e in dup_errors))

            day2_review = build_day2_lesson("2026-12-19", review_w2=True)
            (day2_dir / "lesson.json").write_text(
                json.dumps(day2_review, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            self.assertEqual(
                run_script("render_lesson_md.py", "--lesson-dir", str(day2_dir)).returncode,
                0,
            )
            pass_review = run_script(
                "validate_lesson.py",
                "--repo-root",
                str(root),
                "--lesson-dir",
                str(day2_dir),
                "--register",
                "--json",
            )
            self.assertEqual(pass_review.returncode, 0, pass_review.stdout + pass_review.stderr)
            vocab_day2 = json.loads(
                (root / "data" / "vocab_bank.json").read_text(encoding="utf-8")
            )
            # 10 items from Day 1 + 9 fresh items from Day 2 ('erratic' updated in place)
            self.assertEqual(len(vocab_day2["items"]), 19)
            erratic_entry = next(
                x for x in vocab_day2["items"] if x["term"] == "erratic"
            )
            self.assertEqual(erratic_entry["lesson_dates"], ["2026-12-18", "2026-12-19"])

    def test_04_record_interaction_sm2_profile_streak_and_exports(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(
                run_script("init_workspace.py", "--repo-root", str(root)).returncode, 0
            )

            # Register Day 1 & Day 2
            day1_dir = root / "lessons" / "2026-12-18"
            day1_dir.mkdir(parents=True, exist_ok=True)
            (day1_dir / "lesson.json").write_text(
                json.dumps(build_sample_lesson("2026-12-18"), ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            write_panel_images(day1_dir, count=8)
            self.assertEqual(
                run_script("render_lesson_md.py", "--lesson-dir", str(day1_dir)).returncode,
                0,
            )
            self.assertEqual(
                run_script(
                    "validate_lesson.py",
                    "--repo-root",
                    str(root),
                    "--lesson-dir",
                    str(day1_dir),
                    "--register",
                ).returncode,
                0,
            )

            day2_dir = root / "lessons" / "2026-12-19"
            day2_dir.mkdir(parents=True, exist_ok=True)
            (day2_dir / "lesson.json").write_text(
                json.dumps(build_day2_lesson("2026-12-19", review_w2=True), ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            write_panel_images(day2_dir, count=8)
            self.assertEqual(
                run_script("render_lesson_md.py", "--lesson-dir", str(day2_dir)).returncode,
                0,
            )
            self.assertEqual(
                run_script(
                    "validate_lesson.py",
                    "--repo-root",
                    str(root),
                    "--lesson-dir",
                    str(day2_dir),
                    "--register",
                ).returncode,
                0,
            )

            # Day 1 interaction testing all 4 SRS statuses + too_easy + mistakes
            inter1 = {
                "schema_version": "1.0.0",
                "lesson_id": "lesson-2026-12-18",
                "date": "2026-12-18",
                "recorded_at": "2026-12-18T13:05:00Z",
                "difficulty_rating": "too_easy",
                "enjoyment_rating": 5,
                "humor_feedback": "The DMA gremlin riding plush dinosaurs cracked me up!",
                "item_ratings": [
                    {"id": "w1", "term": "unravel", "type": "word", "status": "mastered"},
                    {"id": "w2", "term": "erratic", "type": "word", "status": "fuzzy"},
                    {"id": "w3", "term": "bottleneck", "type": "word", "status": "known"},
                    {"id": "w4", "term": "escalate", "type": "word", "status": "unfamiliar"},
                    {"id": "w5", "term": "throttle", "type": "word", "status": "known"},
                    {"id": "p1", "term": "cut corners", "type": "phrase", "status": "known"},
                    {"id": "p2", "term": "on the same page", "type": "phrase", "status": "mastered"},
                    {"id": "p3", "term": "fall through the cracks", "type": "phrase", "status": "fuzzy"},
                    {
                        "id": "s1",
                        "term": "No sooner had + S + V-pp + than + S + V-ed",
                        "type": "pattern",
                        "status": "fuzzy",
                    },
                    {
                        "id": "s2",
                        "term": "Not only did + S + V-base ..., but it also + V-ed ...",
                        "type": "pattern",
                        "status": "known",
                    },
                ],
                "user_sentences": [
                    {
                        "prompt_id": "q2",
                        "target_ids": ["s1", "p3"],
                        "user_text": "No sooner I fixed the DMA bug when another issue fell through cracks.",
                        "agent_feedback_zh": "记得 No sooner 后要倒装并用 than，且 the cracks 需加定冠词。",
                        "corrected_en": "No sooner had I fixed the DMA bug than another issue fell through the cracks.",
                        "error_tags": ["word_order", "article_missing"],
                    }
                ],
                "free_notes": "More Ethernet MAC / toddler crossover stories please!",
                "profile_adjustments_applied": {},
            }
            inter1_path = day1_dir / "interaction.json"
            inter1_path.write_text(
                json.dumps(inter1, ensure_ascii=False, indent=2), encoding="utf-8"
            )

            rec1 = run_script(
                "record_interaction.py",
                "--repo-root",
                str(root),
                "--interaction-file",
                str(inter1_path),
            )
            self.assertEqual(rec1.returncode, 0, rec1.stderr)
            rec1_out = json.loads(rec1.stdout)
            self.assertFalse(rec1_out["already_recorded"])
            self.assertFalse(rec1_out["skipped_duplicate_mutation"])
            self.assertTrue((day1_dir / "interaction.md").exists())

            # Re-running record_interaction.py on the exact same interaction.json must be idempotent
            rec1_dup = run_script(
                "record_interaction.py",
                "--repo-root",
                str(root),
                "--interaction-file",
                str(inter1_path),
            )
            self.assertEqual(rec1_dup.returncode, 0, rec1_dup.stderr)
            rec1_dup_out = json.loads(rec1_dup.stdout)
            self.assertTrue(rec1_dup_out["already_recorded"])
            self.assertTrue(rec1_dup_out["skipped_duplicate_mutation"])

            # Verify exact SM-2 SRS calculations (untouched by duplicate run)
            vocab = json.loads(
                (root / "data" / "vocab_bank.json").read_text(encoding="utf-8")
            )
            by_term = {item["term"]: item for item in vocab["items"]}

            # mastered: interval=max(30, int(1*2.5))=30, ease=2.65, reps=1, next=2027-01-17
            self.assertEqual(by_term["unravel"]["status"], "mastered")
            self.assertEqual(by_term["unravel"]["interval_days"], 30)
            self.assertEqual(by_term["unravel"]["ease_factor"], 2.65)
            self.assertEqual(by_term["unravel"]["repetitions"], 1)
            self.assertEqual(by_term["unravel"]["next_review_date"], "2027-01-17")

            # known (1st rep): status=learning, reps=1, interval=3, ease=2.55, next=2026-12-21
            self.assertEqual(by_term["bottleneck"]["status"], "learning")
            self.assertEqual(by_term["bottleneck"]["interval_days"], 3)
            self.assertEqual(by_term["bottleneck"]["ease_factor"], 2.55)
            self.assertEqual(by_term["bottleneck"]["repetitions"], 1)
            self.assertEqual(by_term["bottleneck"]["next_review_date"], "2026-12-21")

            # fuzzy: status=fuzzy, interval=1, ease=2.35, next=2026-12-19
            self.assertEqual(by_term["erratic"]["status"], "fuzzy")
            self.assertEqual(by_term["erratic"]["interval_days"], 1)
            self.assertEqual(by_term["erratic"]["ease_factor"], 2.35)
            self.assertEqual(by_term["erratic"]["next_review_date"], "2026-12-19")

            # unfamiliar: status=learning, reps=0, interval=1, ease=2.25, next=2026-12-19
            self.assertEqual(by_term["escalate"]["status"], "learning")
            self.assertEqual(by_term["escalate"]["repetitions"], 0)
            self.assertEqual(by_term["escalate"]["interval_days"], 1)
            self.assertEqual(by_term["escalate"]["ease_factor"], 2.25)
            self.assertEqual(by_term["escalate"]["next_review_date"], "2026-12-19")

            # Profile updated once only: difficulty_offset +0.15, streak=1, mistakes count=1
            profile1 = json.loads(
                (root / "profile" / "user_profile.json").read_text(encoding="utf-8")
            )
            self.assertEqual(profile1["english_level"]["difficulty_offset"], 0.15)
            self.assertEqual(profile1["stats"]["current_streak"], 1)
            self.assertEqual(profile1["stats"]["total_interactions"], 1)
            self.assertIn(
                "No sooner had + S + V-pp + than + S + V-ed",
                profile1["learning_diagnostics"]["weak_patterns"],
            )
            mistake_tags = {
                m["tag"]: m["count"]
                for m in profile1["learning_diagnostics"]["frequent_mistakes"]
            }
            self.assertEqual(mistake_tags["word_order"], 1)
            self.assertEqual(mistake_tags["article_missing"], 1)

            # interaction.json has profile_adjustments_applied populated
            inter1_saved = json.loads(inter1_path.read_text(encoding="utf-8"))
            self.assertEqual(
                inter1_saved["profile_adjustments_applied"]["difficulty_offset_after"],
                0.15,
            )

            # lessons_index.json reflects interaction_recorded=True and difficulty_rating
            index_data = json.loads(
                (root / "data" / "lessons_index.json").read_text(encoding="utf-8")
            )
            day1_idx = next(
                l for l in index_data["lessons"] if l["date"] == "2026-12-18"
            )
            self.assertTrue(day1_idx["interaction_recorded"])
            self.assertEqual(day1_idx["difficulty_rating"], "too_easy")

            # Consecutive Day 2 interaction (2026-12-19): streak -> 2, too_hard -> offset 0.0
            inter2 = {
                "schema_version": "1.0.0",
                "lesson_id": "lesson-2026-12-19",
                "date": "2026-12-19",
                "recorded_at": "",
                "difficulty_rating": "too_hard",
                "enjoyment_rating": 4,
                "humor_feedback": "Reviewer Two joke hit close to home!",
                "item_ratings": [
                    {"id": "w2_2", "term": "erratic", "type": "word", "status": "known"},
                    {"id": "w3", "term": "bottleneck", "type": "word", "status": "known"},
                ],
                "user_sentences": [
                    {
                        "prompt_id": "q2",
                        "target_ids": ["s2_1"],
                        "user_text": "What strikes me most is paper needs cleaner figures.",
                        "agent_feedback_zh": "记得加上定冠词 the paper。",
                        "corrected_en": "What strikes me most is that the paper needs cleaner figures.",
                        "error_tags": ["article_missing"],
                    }
                ],
                "free_notes": "",
                "profile_adjustments_applied": {},
            }
            inter2_path = day2_dir / "interaction.json"
            inter2_path.write_text(
                json.dumps(inter2, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            rec2 = run_script(
                "record_interaction.py",
                "--repo-root",
                str(root),
                "--interaction-file",
                str(inter2_path),
            )
            self.assertEqual(rec2.returncode, 0, rec2.stderr)

            profile2 = json.loads(
                (root / "profile" / "user_profile.json").read_text(encoding="utf-8")
            )
            self.assertEqual(profile2["stats"]["current_streak"], 2)
            self.assertEqual(profile2["english_level"]["difficulty_offset"], 0.0)
            # article_missing should now be top mistake with count=2
            self.assertEqual(
                profile2["learning_diagnostics"]["frequent_mistakes"][0]["tag"],
                "article_missing",
            )
            self.assertEqual(
                profile2["learning_diagnostics"]["frequent_mistakes"][0]["count"], 2
            )

            # bottleneck now on 2nd 'known' -> interval=7, reps=2
            vocab2 = json.loads(
                (root / "data" / "vocab_bank.json").read_text(encoding="utf-8")
            )
            b2 = next(x for x in vocab2["items"] if x["term"] == "bottleneck")
            self.assertEqual(b2["repetitions"], 2)
            self.assertEqual(b2["interval_days"], 7)
            self.assertEqual(b2["status"], "learning")

            # Gap interaction on 2026-12-23: streak resets to 1, 3rd 'known' on bottleneck -> mastered!
            day3_inter_dir = root / "lessons" / "2026-12-23"
            day3_inter_dir.mkdir(parents=True, exist_ok=True)
            inter3 = {
                "schema_version": "1.0.0",
                "lesson_id": "lesson-2026-12-23",
                "date": "2026-12-23",
                "recorded_at": "2026-12-23T12:00:00Z",
                "difficulty_rating": "just_right",
                "enjoyment_rating": 5,
                "humor_feedback": "",
                "item_ratings": [
                    {"id": "w3", "term": "bottleneck", "type": "word", "status": "known"},
                    {
                        "id": "s1",
                        "term": "No sooner had + S + V-pp + than + S + V-ed",
                        "type": "pattern",
                        "status": "mastered",
                    },
                ],
                "user_sentences": [],
                "free_notes": "",
                "profile_adjustments_applied": {},
            }
            inter3_path = day3_inter_dir / "interaction.json"
            inter3_path.write_text(json.dumps(inter3, indent=2), encoding="utf-8")
            rec3 = run_script(
                "record_interaction.py",
                "--repo-root",
                str(root),
                "--interaction-file",
                str(inter3_path),
            )
            self.assertEqual(rec3.returncode, 0, rec3.stderr)
            profile3 = json.loads(
                (root / "profile" / "user_profile.json").read_text(encoding="utf-8")
            )
            self.assertEqual(profile3["stats"]["current_streak"], 1)
            # Weak pattern resolved once mastered
            self.assertNotIn(
                "No sooner had + S + V-pp + than + S + V-ed",
                profile3["learning_diagnostics"]["weak_patterns"],
            )
            vocab3 = json.loads(
                (root / "data" / "vocab_bank.json").read_text(encoding="utf-8")
            )
            b3 = next(x for x in vocab3["items"] if x["term"] == "bottleneck")
            self.assertEqual(b3["repetitions"], 3)
            self.assertEqual(b3["status"], "mastered")
            self.assertEqual(b3["interval_days"], round(7 * 2.60))

            # Corpus aggregation across all lessons
            exports_dir = root / "exports"
            agg_res = run_script(
                "aggregate_corpus.py",
                "--repo-root",
                str(root),
                "--out-dir",
                str(exports_dir),
            )
            self.assertEqual(agg_res.returncode, 0, agg_res.stderr)

            expected_exports = (
                "all_vocab.json",
                "all_vocab.csv",
                "anki_cards.tsv",
                "all_lessons_summary.json",
                "review_handbook.md",
                "learning_stats.json",
            )
            for fname in expected_exports:
                fpath = exports_dir / fname
                self.assertTrue(fpath.exists(), f"Missing export {fname}")
                self.assertGreater(fpath.stat().st_size, 0, f"Empty export {fname}")

            all_vocab = json.loads(
                (exports_dir / "all_vocab.json").read_text(encoding="utf-8")
            )
            self.assertEqual(all_vocab["total_items"], 19)
            unravel_item = next(
                x for x in all_vocab["items"] if x["term"] == "unravel"
            )
            self.assertEqual(unravel_item["status"], "mastered")
            self.assertTrue(len(unravel_item["roots"]) >= 2)
            self.assertTrue(len(unravel_item["lesson_appearances"]) == 1)

            with (exports_dir / "all_vocab.csv").open("r", encoding="utf-8", newline="") as fh:
                rows = list(csv.DictReader(fh))
            self.assertEqual(len(rows), 19)
            self.assertIn("roots", rows[0])

            tsv_lines = (
                (exports_dir / "anki_cards.tsv")
                .read_text(encoding="utf-8")
                .strip()
                .splitlines()
            )
            self.assertEqual(tsv_lines[0], "Front\tBack\tTags")
            self.assertEqual(len(tsv_lines), 20)  # header + 19 items
            for line in tsv_lines[1:]:
                cols = line.split("\t")
                self.assertEqual(len(cols), 3, f"Expected 3 TSV columns, got {cols}")

            lessons_sum = json.loads(
                (exports_dir / "all_lessons_summary.json").read_text(encoding="utf-8")
            )
            self.assertEqual(lessons_sum["total_lessons"], 2)
            self.assertTrue(lessons_sum["lessons"][0]["interaction"]["recorded"])

            handbook = (exports_dir / "review_handbook.md").read_text(encoding="utf-8")
            self.assertIn("Weak & Fuzzy Items Spotlight", handbook)
            self.assertIn("fall through the cracks", handbook)
            self.assertIn("DMA Backpressure vs. The Bedtime Toddler Bus", handbook)

            stats_export = json.loads(
                (exports_dir / "learning_stats.json").read_text(encoding="utf-8")
            )
            self.assertEqual(stats_export["lessons"]["total_lessons"], 2)
            self.assertEqual(stats_export["vocabulary"]["total_items"], 19)
            self.assertGreater(stats_export["vocabulary"]["mastery_rate"], 0.0)
            self.assertEqual(
                stats_export["diagnostics"]["top_mistake_tags"][0]["tag"],
                "article_missing",
            )

    def test_05_empty_corpus_aggregation_and_invalid_interaction(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(
                run_script("init_workspace.py", "--repo-root", str(root)).returncode, 0
            )
            agg_res = run_script("aggregate_corpus.py", "--repo-root", str(root))
            self.assertEqual(agg_res.returncode, 0, agg_res.stderr)
            stats = json.loads(
                (root / "exports" / "learning_stats.json").read_text(encoding="utf-8")
            )
            self.assertEqual(stats["lessons"]["total_lessons"], 0)
            self.assertEqual(stats["vocabulary"]["total_items"], 0)

            bad_inter = root / "bad_interaction.json"
            bad_inter.write_text(
                json.dumps(
                    {
                        "schema_version": "1.0.0",
                        "lesson_id": "lesson-2026-12-18",
                        "date": "2026-12-18",
                        "difficulty_rating": "invalid_level",
                        "enjoyment_rating": 9,
                        "item_ratings": [],
                        "user_sentences": [],
                    }
                ),
                encoding="utf-8",
            )
            rec_fail = run_script(
                "record_interaction.py",
                "--repo-root",
                str(root),
                "--interaction-file",
                str(bad_inter),
            )
            self.assertEqual(rec_fail.returncode, 1)

    def test_06_interaction_validation_idempotency_and_corpus_edge_cases(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(
                run_script("init_workspace.py", "--repo-root", str(root)).returncode, 0
            )

            # 1. Reject unsupported schema_version and mismatched lesson_id
            bad_schema = root / "bad_schema.json"
            bad_schema.write_text(
                json.dumps(
                    {
                        "schema_version": "9.9.9",
                        "lesson_id": "wrong-id",
                        "date": "2026-12-18",
                        "difficulty_rating": "just_right",
                        "enjoyment_rating": 4,
                        "item_ratings": [],
                        "user_sentences": [],
                    }
                ),
                encoding="utf-8",
            )
            res_bad = run_script(
                "record_interaction.py",
                "--repo-root",
                str(root),
                "--interaction-file",
                str(bad_schema),
            )
            self.assertEqual(res_bad.returncode, 1)
            self.assertIn("schema_version", res_bad.stderr)
            self.assertIn("lesson_id", res_bad.stderr)

            # 2. Seed a lesson containing a domain with parentheses for Anki tag test
            lesson_dir = root / "lessons" / "2026-12-18"
            lesson_dir.mkdir(parents=True, exist_ok=True)
            lesson = build_sample_lesson(
                "2026-12-18",
                category="crossover",
                domains=["DMA", "mother (primary childcare helper)"],
            )
            (lesson_dir / "lesson.json").write_text(
                json.dumps(lesson, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            write_panel_images(lesson_dir, count=8)
            self.assertEqual(
                run_script("render_lesson_md.py", "--lesson-dir", str(lesson_dir)).returncode,
                0,
            )
            self.assertEqual(
                run_script(
                    "validate_lesson.py",
                    "--repo-root",
                    str(root),
                    "--lesson-dir",
                    str(lesson_dir),
                    "--register",
                ).returncode,
                0,
            )

            # Record interaction once, then clear profile_adjustments_applied and re-run:
            # lessons_index.interaction_recorded=True must still prevent duplicate mutations!
            inter_path = lesson_dir / "interaction.json"
            inter_payload = {
                "schema_version": "1.0.0",
                "lesson_id": "lesson-2026-12-18",
                "date": "2026-12-18",
                "recorded_at": "2026-12-18T14:00:00Z",
                "difficulty_rating": "too_easy",
                "enjoyment_rating": 5,
                "humor_feedback": "Hilarious!",
                "item_ratings": [
                    {"id": "w3", "term": "bottleneck", "type": "word", "status": "known"},
                ],
                "user_sentences": [
                    {
                        "prompt_id": "q2",
                        "target_ids": ["s1"],
                        "user_text": "No sooner I fixed it when it broke.",
                        "agent_feedback_zh": "注意倒装与 than。",
                        "corrected_en": "No sooner had I fixed it than it broke.",
                        "error_tags": ["word_order"],
                    }
                ],
                "free_notes": "",
                "profile_adjustments_applied": {},
            }
            inter_path.write_text(json.dumps(inter_payload, indent=2), encoding="utf-8")
            first = run_script(
                "record_interaction.py",
                "--repo-root",
                str(root),
                "--interaction-file",
                str(inter_path),
            )
            self.assertEqual(first.returncode, 0, first.stderr)

            # Rewrite interaction.json with empty profile_adjustments_applied and re-run
            inter_path.write_text(json.dumps(inter_payload, indent=2), encoding="utf-8")
            second = run_script(
                "record_interaction.py",
                "--repo-root",
                str(root),
                "--interaction-file",
                str(inter_path),
            )
            self.assertEqual(second.returncode, 0, second.stderr)
            second_out = json.loads(second.stdout)
            self.assertTrue(second_out["already_recorded"])
            self.assertTrue(second_out["skipped_duplicate_mutation"])
            self.assertTrue((lesson_dir / "interaction.md").exists())

            vocab_after = json.loads(
                (root / "data" / "vocab_bank.json").read_text(encoding="utf-8")
            )
            b_item = next(x for x in vocab_after["items"] if x["term"] == "bottleneck")
            self.assertEqual(b_item["repetitions"], 1)
            self.assertEqual(b_item["interval_days"], 3)
            self.assertEqual(b_item["ease_factor"], 2.55)

            profile_after = json.loads(
                (root / "profile" / "user_profile.json").read_text(encoding="utf-8")
            )
            self.assertEqual(profile_after["english_level"]["difficulty_offset"], 0.15)
            self.assertEqual(
                profile_after["learning_diagnostics"]["frequent_mistakes"][0]["count"], 1
            )

            # 3. Verify aggregate_corpus.py by_id fallback merges slightly reworded pattern
            #    into a single entry AND collapses double underscores in Anki tags
            s1_bank = next(x for x in vocab_after["items"] if x["id"] == "s1")
            s1_bank["term"] = "No sooner had S + V-pp ... than ..."
            (root / "data" / "vocab_bank.json").write_text(
                json.dumps(vocab_after, ensure_ascii=False, indent=2), encoding="utf-8"
            )

            agg = run_script("aggregate_corpus.py", "--repo-root", str(root))
            self.assertEqual(agg.returncode, 0, agg.stderr)

            all_vocab = json.loads(
                (root / "exports" / "all_vocab.json").read_text(encoding="utf-8")
            )
            # Still strictly 10 items (s1 merged via by_id fallback, NOT split into 11)
            self.assertEqual(all_vocab["total_items"], 10)
            s1_merged = next(x for x in all_vocab["items"] if x["id"] == "s1")
            self.assertTrue(bool(s1_merged["structure_breakdown"]))
            self.assertEqual(len(s1_merged["lesson_appearances"]), 1)

            anki_text = (root / "exports" / "anki_cards.tsv").read_text(encoding="utf-8")
            self.assertIn("mother_primary_childcare_helper", anki_text)
            self.assertNotIn("mother__primary_childcare_helper", anki_text)

    def test_07_persona_card_markdown_and_json_sync(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_res = run_script("init_workspace.py", "--repo-root", str(root))
            self.assertEqual(init_res.returncode, 0, init_res.stderr)

            template_card = root / "profile" / "cards" / "_template.md"
            default_card = root / "profile" / "cards" / "default.md"
            self.assertTrue(template_card.exists())
            self.assertTrue(default_card.exists())

            profile = json.loads(
                (root / "profile" / "user_profile.json").read_text(encoding="utf-8")
            )
            self.assertEqual(profile["active_card"], "profile/cards/default.md")
            self.assertEqual(len(profile["card_sha256"]), 64)
            self.assertEqual(profile["persona_extensions"]["display_name"], "IC Verification Dad")
            self.assertIn("protagonist", profile["persona_extensions"]["cast_visual_anchors"])
            self.assertIn("dma_gremlin", profile["persona_extensions"]["comedic_metaphors"])
            self.assertTrue(len(profile["persona_extensions"]["scenario_hooks"]) >= 3)

            # Syncing the bundled _template.md directly must parse cleanly (comments, lists, nested maps, HTML comments)
            tpl_sync = run_script(
                "sync_persona_card.py",
                "--repo-root",
                str(root),
                "--card",
                str(template_card),
                "--json",
            )
            self.assertEqual(tpl_sync.returncode, 0, tpl_sync.stdout + tpl_sync.stderr)
            tpl_out = json.loads(tpl_sync.stdout)
            self.assertTrue(tpl_out["synced"])
            self.assertTrue(tpl_out["user_switched"])
            self.assertTrue(tpl_out["learning_state_reset"])

            # Sync a .json persona card with Chinese + English fields
            json_card_path = root / "profile" / "cards" / "bob.json"
            json_card_path.write_text(
                json.dumps(
                    {
                        "schema_version": "1.0.0",
                        "card_id": "bob",
                        "user_id": "bob_eng",
                        "display_name": "鲍勃架构师",
                        "native_language": "zh-CN",
                        "baseline_exam": "IELTS 6.5",
                        "estimated_cefr": "B2",
                        "target_cefr": "C1-active",
                        "vocabulary_focus": ["system_architecture", "casual_banter"],
                        "work_role": "Backend Distributed Systems Engineer",
                        "work_domains": ["Consensus", "Storage"],
                        "work_contexts": ["on-call incident reviews", "latency profiling"],
                        "life_members": ["shiba inu", "hiking buddy"],
                        "life_contexts": ["weekend trail hikes"],
                        "art_style": "Studio Ghibli",
                        "panel_count": 8,
                        "tone": ["humorous", "uplifting"],
                        "work_life_ratio": {"work": 0.5, "life": 0.3, "crossover": 0.2},
                        "daily_quotas": {
                            "words": 4,
                            "phrases": 2,
                            "patterns": 2,
                            "review_callbacks": 1,
                        },
                        "favorite_themes": ["trail snacks"],
                        "avoid_themes": [],
                        "preferred_etymology_depth": "root_origin_and_cognates",
                        "cast_visual_anchors": {
                            "protagonist": "Late-20s backend engineer in a navy fleece vest with a smiling Shiba Inu"
                        },
                        "comedic_metaphors": {
                            "raft_gremlin": "Tiny boat-captain sprite tossing consensus ballots in the wind"
                        },
                        "scenario_hooks": ["Explaining Raft leader election while walking a stubborn Shiba Inu"],
                        "extra_notes": "Prefer crisp American English phrasing.",
                    },
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )
            bob_sync = run_script(
                "sync_persona_card.py",
                "--repo-root",
                str(root),
                "--card",
                "profile/cards/bob.json",
                "--json",
            )
            self.assertEqual(bob_sync.returncode, 0, bob_sync.stdout + bob_sync.stderr)
            bob_profile = json.loads(
                (root / "profile" / "user_profile.json").read_text(encoding="utf-8")
            )
            self.assertEqual(bob_profile["user_id"], "bob_eng")
            self.assertEqual(bob_profile["active_card"], "profile/cards/bob.json")
            self.assertEqual(bob_profile["work_profile"]["domains"], ["Consensus", "Storage"])
            self.assertEqual(bob_profile["persona_extensions"]["display_name"], "鲍勃架构师")
            self.assertIn("raft_gremlin", bob_profile["persona_extensions"]["comedic_metaphors"])

    def test_08_persona_card_auto_sync_user_switch_and_dynamic_style(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(
                run_script("init_workspace.py", "--repo-root", str(root)).returncode, 0
            )

            # Simulate existing learning progress on default_user
            profile_path = root / "profile" / "user_profile.json"
            prof = json.loads(profile_path.read_text(encoding="utf-8"))
            prof["english_level"]["difficulty_offset"] = 0.30
            prof["learning_diagnostics"]["weak_patterns"] = ["No sooner had ... than ..."]
            prof["learning_diagnostics"]["frequent_mistakes"] = [
                {"tag": "article_missing", "count": 3, "last_seen": "2026-12-17"}
            ]
            prof["stats"]["total_lessons"] = 4
            prof["stats"]["total_interactions"] = 4
            prof["stats"]["current_streak"] = 3
            prof["stats"]["last_interaction_date"] = "2026-12-17"
            profile_path.write_text(json.dumps(prof, ensure_ascii=False, indent=2), encoding="utf-8")

            # Edit default.md in place (same user_id) -> prepare_daily_brief.py must auto-sync & preserve state
            default_card_path = root / "profile" / "cards" / "default.md"
            card_text = default_card_path.read_text(encoding="utf-8")
            card_text = card_text.replace('  - "Ethernet"\n', '  - "Ethernet"\n  - "PCIe"\n')
            card_text = card_text.replace("favorite_themes: []", 'favorite_themes: ["weekend cycling"]')
            card_text = card_text.replace(
                "## Scenario Ideas & Personal Hooks\n",
                "## Scenario Ideas & Personal Hooks\n- 周末骑车带娃去公园买冰淇淋的趣事\n",
            )
            default_card_path.write_text(card_text, encoding="utf-8")

            brief_res = run_script(
                "prepare_daily_brief.py",
                "--repo-root",
                str(root),
                "--date",
                "2026-12-18",
            )
            self.assertEqual(brief_res.returncode, 0, brief_res.stderr)
            brief = json.loads(brief_res.stdout)
            self.assertTrue(brief["card_synced"])
            self.assertFalse(brief["learning_state_reset"])
            self.assertIn("PCIe", brief["work_profile"]["domains"])
            self.assertEqual(brief["content_preferences"]["favorite_themes"], ["weekend cycling"])
            self.assertIn(
                "周末骑车带娃去公园买冰淇淋的趣事",
                brief["persona_extensions"]["scenario_hooks"],
            )
            # Dynamic learning state MUST be preserved
            self.assertEqual(brief["difficulty_profile"]["difficulty_offset"], 0.30)
            self.assertEqual(brief["stats"]["current_streak"], 3)
            self.assertEqual(brief["stats"]["total_lessons"], 4)
            self.assertEqual(
                brief["diagnostics"]["weak_patterns"], ["No sooner had ... than ..."]
            )

            # Second brief with unchanged default.md reports card_synced=False
            brief_res2 = run_script(
                "prepare_daily_brief.py",
                "--repo-root",
                str(root),
                "--date",
                "2026-12-18",
            )
            self.assertEqual(brief_res2.returncode, 0, brief_res2.stderr)
            self.assertFalse(json.loads(brief_res2.stdout)["card_synced"])

            # Explicit --reset-learning-state on same user_id resets dynamic state
            reset_res = run_script(
                "sync_persona_card.py",
                "--repo-root",
                str(root),
                "--reset-learning-state",
                "--json",
            )
            self.assertEqual(reset_res.returncode, 0, reset_res.stderr)
            self.assertTrue(json.loads(reset_res.stdout)["learning_state_reset"])
            prof_reset = json.loads(profile_path.read_text(encoding="utf-8"))
            self.assertEqual(prof_reset["english_level"]["difficulty_offset"], 0.0)
            self.assertEqual(prof_reset["stats"]["current_streak"], 0)

            # Restore streak to verify switching to a brand-new user card resets automatically
            prof_reset["stats"]["current_streak"] = 5
            prof_reset["english_level"]["difficulty_offset"] = -0.3
            profile_path.write_text(json.dumps(prof_reset, indent=2), encoding="utf-8")

            # Plug in a completely different non-IC user card: alice.md (pediatrician + marathon + cat)
            alice_card = root / "profile" / "cards" / "alice.md"
            alice_card.write_text(
                """---
# Alice's custom persona card | 儿科医生爱丽丝卡片
schema_version: "1.0.0"
card_id: "alice"
user_id: "alice_md"
display_name: "Dr. Alice"
native_language: "zh-CN"
baseline_exam: "CET-4 520"
estimated_cefr: "B1"
target_cefr: "B2-active"
vocabulary_focus: ["clinical_warmth", "everyday_running"]
work_role: "Pediatrician"
work_domains: [Pediatrics, "Sleep Medicine", "Clinic Communication"]
work_contexts:
  - "reassuring anxious parents"
  - "busy morning clinic rounds"
life_members:
  - "orange tabby cat"
  - "weekend marathon club"
life_contexts:
  - "early-morning 10k training runs"
  - "cat knocking over coffee mugs"
art_style: "Watercolor Storybook"
panel_count: 8
tone: [humorous, warm, uplifting]
work_life_ratio:
  work: 0.4
  life: 0.4
  crossover: 0.2
daily_quotas:
  words: 5
  phrases: 3
  patterns: 2
  review_callbacks: 2
favorite_themes: ["marathon humor", "cat antics"]
avoid_themes: ["heavy medical jargon"]
preferred_etymology_depth: "root_origin_and_cognates"
---

## Cast Visual Anchors
- `protagonist`: Cheerful 29-year-old female pediatrician with a neat ponytail, crisp white lab coat over a pastel mint sweater, stethoscope with a tiny cat charm
- `marmalade`: Plump mischievous orange tabby cat wearing a tiny red bandana

## Comedic Metaphors & Spirits
- `alarm_cloud`: Sleepy lavender cloud sprite ringing a tiny brass bell above running shoes

## Scenario Ideas & Personal Hooks
- Trying to lace up marathon shoes at 6 AM while Marmalade claims both sneakers as a bed
- Explaining bedtime routines to toddlers using funny superhero analogies

## Extra Notes
Focus on warm, empathetic spoken B1->B2 phrases for clinic conversations and lighthearted weekend running chats.
""",
                encoding="utf-8",
            )

            alice_brief_res = run_script(
                "prepare_daily_brief.py",
                "--repo-root",
                str(root),
                "--date",
                "2026-12-18",
                "--card",
                "profile/cards/alice.md",
            )
            self.assertEqual(alice_brief_res.returncode, 0, alice_brief_res.stderr)
            alice_brief = json.loads(alice_brief_res.stdout)
            self.assertTrue(alice_brief["card_synced"])
            self.assertTrue(alice_brief["learning_state_reset"])
            self.assertEqual(alice_brief["user_id"], "alice_md")
            self.assertEqual(alice_brief["active_card"], "profile/cards/alice.md")
            self.assertEqual(alice_brief["recommended_domains"], ["Pediatrics"])
            self.assertEqual(alice_brief["difficulty_profile"]["estimated_cefr"], "B1")
            self.assertEqual(alice_brief["difficulty_profile"]["difficulty_offset"], 0.0)
            self.assertEqual(alice_brief["stats"]["current_streak"], 0)
            self.assertIn("marmalade", alice_brief["persona_extensions"]["cast_visual_anchors"])
            self.assertIn("alarm_cloud", alice_brief["persona_extensions"]["comedic_metaphors"])
            self.assertEqual(len(alice_brief["persona_extensions"]["scenario_hooks"]), 2)

            # validate_lesson.py dynamically validates against Alice's custom art_style ("Watercolor Storybook")
            alice_lesson_dir = root / "lessons" / "2026-12-18"
            alice_lesson_dir.mkdir(parents=True, exist_ok=True)
            alice_lesson = build_sample_lesson("2026-12-18", category="work", domains=["Pediatrics"])
            # Still says "Studio Ghibli" -> must FAIL against Alice's "Watercolor Storybook" profile
            (alice_lesson_dir / "lesson.json").write_text(
                json.dumps(alice_lesson, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            self.assertEqual(
                run_script("render_lesson_md.py", "--lesson-dir", str(alice_lesson_dir)).returncode,
                0,
            )
            wrong_style = run_script(
                "validate_lesson.py",
                "--repo-root",
                str(root),
                "--lesson-dir",
                str(alice_lesson_dir),
                "--allow-missing-images",
                "--json",
            )
            self.assertEqual(wrong_style.returncode, 1)
            self.assertTrue(
                any("Watercolor Storybook" in e for e in json.loads(wrong_style.stdout)["errors"])
            )

            # Update lesson & prompts to "Watercolor Storybook" -> must PASS!
            alice_lesson["art_style"] = "Watercolor Storybook"
            for panel in alice_lesson["panels"]:
                panel["image_prompt"] = panel["image_prompt"].replace(
                    "Studio Ghibli", "Watercolor Storybook"
                )
            (alice_lesson_dir / "lesson.json").write_text(
                json.dumps(alice_lesson, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            self.assertEqual(
                run_script("render_lesson_md.py", "--lesson-dir", str(alice_lesson_dir)).returncode,
                0,
            )
            right_style = run_script(
                "validate_lesson.py",
                "--repo-root",
                str(root),
                "--lesson-dir",
                str(alice_lesson_dir),
                "--allow-missing-images",
                "--json",
            )
            self.assertEqual(right_style.returncode, 0, right_style.stdout)

            # Also test init_workspace.py --card directly on a fresh repo
            with tempfile.TemporaryDirectory() as tmp2:
                root2 = Path(tmp2)
                init_custom = run_script(
                    "init_workspace.py",
                    "--repo-root",
                    str(root2),
                    "--card",
                    str(alice_card),
                )
                self.assertEqual(init_custom.returncode, 0, init_custom.stderr)
                prof2 = json.loads(
                    (root2 / "profile" / "user_profile.json").read_text(encoding="utf-8")
                )
                self.assertEqual(prof2["user_id"], "alice_md")
                self.assertEqual(prof2["work_profile"]["role"], "Pediatrician")

    def test_09_malformed_persona_card_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(
                run_script("init_workspace.py", "--repo-root", str(root)).returncode, 0
            )

            # Missing frontmatter
            no_fm = root / "no_fm.md"
            no_fm.write_text("# Just markdown without YAML frontmatter\n", encoding="utf-8")
            res1 = run_script(
                "sync_persona_card.py",
                "--repo-root",
                str(root),
                "--card",
                str(no_fm),
                "--json",
            )
            self.assertEqual(res1.returncode, 1)

            # Invalid ratio sum, non-positive quotas, bad schema_version, empty work & life
            bad_card = root / "bad_card.md"
            bad_card.write_text(
                """---
schema_version: "2.0.0"
card_id: "broken"
user_id: "broken_user"
estimated_cefr: "B1"
target_cefr: "B2"
art_style: "Studio Ghibli"
panel_count: 0
work_life_ratio:
  work: 0.6
  life: 0.6
  crossover: 0.2
daily_quotas:
  words: 0
  phrases: 3
  patterns: 2
  review_callbacks: 2
---
""",
                encoding="utf-8",
            )
            res2 = run_script(
                "sync_persona_card.py",
                "--repo-root",
                str(root),
                "--card",
                str(bad_card),
                "--json",
            )
            self.assertEqual(res2.returncode, 1)
            err_msg = json.loads(res2.stdout)["error"]
            self.assertIn("schema_version", err_msg)
            self.assertIn("panel_count", err_msg)
            self.assertIn("work_life_ratio", err_msg)
            self.assertIn("daily_quotas.words", err_msg)
            self.assertIn("non-empty work profile", err_msg)

            # Non-existent --card passed to prepare_daily_brief.py fails cleanly
            res3 = run_script(
                "prepare_daily_brief.py",
                "--repo-root",
                str(root),
                "--date",
                "2026-12-18",
                "--card",
                "profile/cards/does_not_exist.md",
            )
            self.assertEqual(res3.returncode, 1)

            # daily_quotas.review_callbacks == 0 must be accepted, while -1 must be rejected
            zero_cb_card = root / "zero_cb.md"
            zero_cb_card.write_text(
                """---
schema_version: "1.0.0"
card_id: "zero_cb"
user_id: "zero_cb_user"
display_name: "Zero Callback Learner"
native_language: "zh-CN"
estimated_cefr: "B1"
target_cefr: "B2"
work_role: "Software Engineer"
work_domains: ["Backend"]
art_style: "Studio Ghibli"
panel_count: 8
work_life_ratio:
  work: 0.5
  life: 0.3
  crossover: 0.2
daily_quotas:
  words: 5
  phrases: 3
  patterns: 2
  review_callbacks: 0
---
""",
                encoding="utf-8",
            )
            res_zero = run_script(
                "sync_persona_card.py",
                "--repo-root",
                str(root),
                "--card",
                str(zero_cb_card),
                "--json",
            )
            self.assertEqual(res_zero.returncode, 0, res_zero.stdout + res_zero.stderr)

            neg_cb_card = root / "neg_cb.md"
            neg_cb_card.write_text(
                zero_cb_card.read_text(encoding="utf-8").replace(
                    "review_callbacks: 0", "review_callbacks: -1"
                ),
                encoding="utf-8",
            )
            res_neg = run_script(
                "sync_persona_card.py",
                "--repo-root",
                str(root),
                "--card",
                str(neg_cb_card),
                "--json",
            )
            self.assertEqual(res_neg.returncode, 1)
            self.assertIn("review_callbacks", json.loads(res_neg.stdout)["error"])

    def test_10_compiled_guides_lifecycle_and_confirm(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(
                run_script("init_workspace.py", "--repo-root", str(root)).returncode, 0
            )
            profile = json.loads(
                (root / "profile" / "user_profile.json").read_text(encoding="utf-8")
            )
            sha1 = profile["card_sha256"]
            self.assertFalse(profile["card_confirmed"])
            self.assertTrue((root / "profile" / "pending_persona_updates.json").exists())
            self.assertTrue((root / "profile" / "persona_changelog.jsonl").exists())

            # 1. Missing guides -> check-guides returns missing, confirm fails
            chk1 = run_script(
                "manage_persona_updates.py",
                "check-guides",
                "--repo-root",
                str(root),
                "--json",
            )
            self.assertEqual(chk1.returncode, 0, chk1.stderr)
            c1 = json.loads(chk1.stdout)
            self.assertEqual(c1["guides_status"], "missing")
            self.assertTrue(c1["needs_guide_compilation"])
            self.assertTrue(c1["needs_user_confirmation"])

            conf_fail = run_script(
                "manage_persona_updates.py",
                "confirm",
                "--repo-root",
                str(root),
                "--json",
            )
            self.assertEqual(conf_fail.returncode, 1)

            # 2. Write compiled guides with matching source_card_sha256 & confirmed_by_user: false
            gdir = root / "profile" / "guides" / "default_user"
            gdir.mkdir(parents=True, exist_ok=True)

            def write_guides(sha: str, confirmed: bool) -> None:
                c_str = "true" if confirmed else "false"
                for gtype in ("visual_guide", "pedagogy_guide"):
                    (gdir / f"{gtype}.md").write_text(
                        f"---\n"
                        f'schema_version: "1.0.0"\n'
                        f'guide_type: "{gtype}"\n'
                        f'user_id: "default_user"\n'
                        f'card_id: "default"\n'
                        f'source_card_sha256: "{sha}"\n'
                        f"confirmed_by_user: {c_str}\n"
                        f'compiled_at: "2026-12-18T07:00:00Z"\n'
                        f"---\n\n# Compiled {gtype}\n",
                        encoding="utf-8",
                    )

            write_guides(sha1, confirmed=False)
            chk2 = run_script(
                "manage_persona_updates.py",
                "check-guides",
                "--repo-root",
                str(root),
                "--json",
            )
            c2 = json.loads(chk2.stdout)
            self.assertEqual(c2["guides_status"], "unconfirmed")
            self.assertFalse(c2["needs_guide_compilation"])
            self.assertTrue(c2["needs_user_confirmation"])
            self.assertFalse(c2["cast_sheet_exists"])
            self.assertFalse(c2["cast_sheet_locked"])
            self.assertTrue(c2["needs_cast_sheet"])

            # 3a. Confirm WITHOUT cast_sheet.png must FAIL unless --allow-missing-cast-sheet is passed
            conf_no_sheet = run_script(
                "manage_persona_updates.py",
                "confirm",
                "--repo-root",
                str(root),
                "--json",
            )
            self.assertEqual(conf_no_sheet.returncode, 1)
            self.assertIn("Cast Reference Sheet", json.loads(conf_no_sheet.stdout)["error"])

            # 3b. Confirm WITH --allow-missing-cast-sheet succeeds with cast_sheet_locked=False
            conf_skip = run_script(
                "manage_persona_updates.py",
                "confirm",
                "--repo-root",
                str(root),
                "--allow-missing-cast-sheet",
                "--json",
            )
            self.assertEqual(conf_skip.returncode, 0, conf_skip.stdout + conf_skip.stderr)
            skip_out = json.loads(conf_skip.stdout)
            self.assertEqual(skip_out["guides_status"], "ready")
            self.assertFalse(skip_out["cast_sheet_locked"])

            # 3c. Write valid PNG cast_sheet.png and confirm -> locks cast_sheet_locked=True!
            cast_sheet_path = root / "assets" / "characters" / "default_user" / "cast_sheet.png"
            cast_sheet_path.parent.mkdir(parents=True, exist_ok=True)
            cast_sheet_path.write_bytes(make_valid_png())

            conf_ok = run_script(
                "manage_persona_updates.py",
                "confirm",
                "--repo-root",
                str(root),
                "--json",
            )
            self.assertEqual(conf_ok.returncode, 0, conf_ok.stdout + conf_ok.stderr)
            ok_out = json.loads(conf_ok.stdout)
            self.assertEqual(ok_out["guides_status"], "ready")
            self.assertTrue(ok_out["cast_sheet_exists"])
            self.assertTrue(ok_out["cast_sheet_locked"])
            self.assertIn(
                "confirmed_by_user: true",
                (gdir / "visual_guide.md").read_text(encoding="utf-8"),
            )
            self.assertIn(
                "confirmed_by_user: true",
                (gdir / "pedagogy_guide.md").read_text(encoding="utf-8"),
            )

            # Non-structural update keeps guides ready without requiring full recompile
            non_struct = run_script(
                "manage_persona_updates.py",
                "apply-direct",
                "--repo-root",
                str(root),
                "--field",
                "favorite_themes",
                "--op",
                "add",
                "--value",
                "Friday coffee rituals",
                "--reason",
                "新增偏爱主题",
                "--json",
            )
            self.assertEqual(non_struct.returncode, 0, non_struct.stdout + non_struct.stderr)
            ns_out = json.loads(non_struct.stdout)
            self.assertFalse(ns_out["guides_need_refresh"])
            self.assertEqual(ns_out["guides_status"], "ready")

            # 4. Structural update (work_domains) makes guides stale!
            struct_upd = run_script(
                "manage_persona_updates.py",
                "apply-direct",
                "--repo-root",
                str(root),
                "--field",
                "work_domains",
                "--op",
                "add",
                "--value",
                "PCIe",
                "--reason",
                "新增 PCIe 验证模块",
                "--json",
            )
            self.assertEqual(struct_upd.returncode, 0, struct_upd.stdout + struct_upd.stderr)
            su_out = json.loads(struct_upd.stdout)
            self.assertTrue(su_out["guides_need_refresh"])
            self.assertEqual(su_out["guides_status"], "stale")

            chk_stale = json.loads(
                run_script(
                    "manage_persona_updates.py",
                    "check-guides",
                    "--repo-root",
                    str(root),
                    "--json",
                ).stdout
            )
            self.assertEqual(chk_stale["guides_status"], "stale")
            self.assertTrue(chk_stale["needs_guide_compilation"])
            self.assertTrue(chk_stale["needs_user_confirmation"])

            # 5. Re-compile guides with new SHA -> ready again
            write_guides(su_out["card_sha256"], confirmed=True)
            chk_ready = run_script(
                "manage_persona_updates.py",
                "check-guides",
                "--repo-root",
                str(root),
                "--json",
            )
            self.assertEqual(json.loads(chk_ready.stdout)["guides_status"], "ready")

    def test_11_apply_direct_markdown_and_json_mutations(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(
                run_script("init_workspace.py", "--repo-root", str(root)).returncode, 0
            )
            profile_path = root / "profile" / "user_profile.json"
            prof = json.loads(profile_path.read_text(encoding="utf-8"))
            prof["english_level"]["difficulty_offset"] = 0.25
            prof["stats"]["total_lessons"] = 6
            prof["stats"]["current_streak"] = 4
            profile_path.write_text(json.dumps(prof, indent=2), encoding="utf-8")

            updates = [
                ("display_name", "set", "IC Dad 2.0", "更新昵称"),
                ("work_domains", "add", "PCIe", "新增 PCIe 模块"),
                ("work_domains", "remove", "Video", "暂移出 Video 模块"),
                ("work_life_ratio.work", "set", "0.5", "提高工作场景占比"),
                ("daily_quotas.review_callbacks", "set", "0", "暂时关闭复习回调"),
                (
                    "cast_visual_anchors.new_pet",
                    "set",
                    "Tiny fluffy corgi puppy wearing a mini yellow scarf",
                    "家里新添小柯基",
                ),
                (
                    "comedic_metaphors.pcie_sprite",
                    "set",
                    "Tiny copper-winged courier sprite zipping along glowing lanes",
                    "新增 PCIe 小精灵",
                ),
                ("scenario_hooks", "add", "调试 PCIe 链路训练同时哄娃搭乐高", "新增场景钩子"),
                ("extra_notes", "add", "多加入口语化职场会议反问表达。", "补充学习要求"),
            ]
            for fp, op, val, reason in updates:
                res = run_script(
                    "manage_persona_updates.py",
                    "apply-direct",
                    "--repo-root",
                    str(root),
                    "--field",
                    fp,
                    "--op",
                    op,
                    "--value",
                    val,
                    "--reason",
                    reason,
                    "--json",
                )
                self.assertEqual(res.returncode, 0, f"{fp}: {res.stdout} {res.stderr}")

            # Re-syncing default.md directly confirms the edited .md re-parses cleanly
            resync = run_script(
                "sync_persona_card.py", "--repo-root", str(root), "--json"
            )
            self.assertEqual(resync.returncode, 0, resync.stdout + resync.stderr)

            prof_after = json.loads(profile_path.read_text(encoding="utf-8"))
            self.assertEqual(prof_after["persona_extensions"]["display_name"], "IC Dad 2.0")
            self.assertIn("PCIe", prof_after["work_profile"]["domains"])
            self.assertNotIn("Video", prof_after["work_profile"]["domains"])
            self.assertEqual(prof_after["content_preferences"]["work_life_ratio"]["work"], 0.5)
            self.assertAlmostEqual(
                sum(prof_after["content_preferences"]["work_life_ratio"].values()),
                1.0,
                places=2,
            )
            self.assertEqual(
                prof_after["content_preferences"]["daily_quotas"]["review_callbacks"], 0
            )
            self.assertIn(
                "new_pet", prof_after["persona_extensions"]["cast_visual_anchors"]
            )
            self.assertIn(
                "pcie_sprite", prof_after["persona_extensions"]["comedic_metaphors"]
            )
            self.assertIn(
                "调试 PCIe 链路训练同时哄娃搭乐高",
                prof_after["persona_extensions"]["scenario_hooks"],
            )
            self.assertIn(
                "多加入口语化职场会议反问表达。",
                prof_after["persona_extensions"]["extra_notes"],
            )
            # Dynamic learning state preserved throughout all direct card updates
            self.assertEqual(prof_after["english_level"]["difficulty_offset"], 0.25)
            self.assertEqual(prof_after["stats"]["total_lessons"], 6)
            self.assertEqual(prof_after["stats"]["current_streak"], 4)

            # Changelog recorded all 9 entries
            changelog_lines = (
                (root / "profile" / "persona_changelog.jsonl")
                .read_text(encoding="utf-8")
                .strip()
                .splitlines()
            )
            self.assertEqual(len(changelog_lines), len(updates))

            # Also verify apply-direct works cleanly on a .json Persona Card
            json_card = root / "profile" / "cards" / "json_user.json"
            json_card.write_text(
                json.dumps(
                    {
                        "schema_version": "1.0.0",
                        "card_id": "json_user",
                        "user_id": "json_user",
                        "display_name": "JSON User",
                        "native_language": "zh-CN",
                        "estimated_cefr": "B1",
                        "target_cefr": "B2",
                        "work_role": "Designer",
                        "work_domains": ["UI"],
                        "life_members": ["cat"],
                        "art_style": "Studio Ghibli",
                        "panel_count": 8,
                        "work_life_ratio": {"work": 0.4, "life": 0.4, "crossover": 0.2},
                        "daily_quotas": {"words": 5, "phrases": 3, "patterns": 2, "review_callbacks": 2},
                    },
                    indent=2,
                ),
                encoding="utf-8",
            )
            self.assertEqual(
                run_script(
                    "sync_persona_card.py",
                    "--repo-root",
                    str(root),
                    "--card",
                    "profile/cards/json_user.json",
                ).returncode,
                0,
            )
            j_upd = run_script(
                "manage_persona_updates.py",
                "apply-direct",
                "--repo-root",
                str(root),
                "--field",
                "work_domains",
                "--op",
                "add",
                "--value",
                "Motion Design",
                "--reason",
                "新增动效设计领域",
                "--json",
            )
            self.assertEqual(j_upd.returncode, 0, j_upd.stdout + j_upd.stderr)
            j_prof = json.loads(profile_path.read_text(encoding="utf-8"))
            self.assertIn("Motion Design", j_prof["work_profile"]["domains"])

    def test_12_proposal_queue_brief_and_interaction_integration(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(
                run_script("init_workspace.py", "--repo-root", str(root)).returncode, 0
            )
            default_card = root / "profile" / "cards" / "default.md"
            orig_card_bytes = default_card.read_bytes()

            # 1. Propose -> list-pending -> duplicate skipped
            p1 = run_script(
                "manage_persona_updates.py",
                "propose",
                "--repo-root",
                str(root),
                "--field",
                "work_domains",
                "--op",
                "add",
                "--value",
                "DDR",
                "--source",
                "user_sentence",
                "--evidence",
                "I was debugging DDR controller refresh timing all afternoon.",
                "--reason",
                "造句中提到正在调试 DDR 控制器",
                "--date",
                "2026-12-18",
                "--json",
            )
            self.assertEqual(p1.returncode, 0, p1.stdout + p1.stderr)
            p1_out = json.loads(p1.stdout)
            self.assertFalse(p1_out["skipped"])
            self.assertEqual(p1_out["proposal"]["proposal_id"], "P-0001")
            # Passive propose MUST NOT modify card
            self.assertEqual(default_card.read_bytes(), orig_card_bytes)

            p1_dup = run_script(
                "manage_persona_updates.py",
                "propose",
                "--repo-root",
                str(root),
                "--field",
                "work_domains",
                "--op",
                "add",
                "--value",
                "ddr",
                "--source",
                "daily_feedback",
                "--evidence",
                "DDR again",
                "--reason",
                "重复建议",
                "--json",
            )
            self.assertEqual(p1_dup.returncode, 0)
            p1_dup_out = json.loads(p1_dup.stdout)
            self.assertTrue(p1_dup_out["skipped"])
            self.assertEqual(p1_dup_out["reason"], "already_pending")
            self.assertEqual(p1_dup_out["existing_proposal_id"], "P-0001")

            listed = run_script(
                "manage_persona_updates.py",
                "list-pending",
                "--repo-root",
                str(root),
                "--json",
            )
            self.assertEqual(json.loads(listed.stdout)["pending_count"], 1)

            # 2. Reject P-0001 -> card untouched -> re-proposing skipped as previously_rejected
            rej = run_script(
                "manage_persona_updates.py",
                "review",
                "--repo-root",
                str(root),
                "--reject",
                "P-0001",
                "--note",
                "只是临时协助同事看一眼 DDR",
                "--json",
            )
            self.assertEqual(rej.returncode, 0, rej.stdout + rej.stderr)
            self.assertFalse(json.loads(rej.stdout)["card_updated"])
            self.assertEqual(default_card.read_bytes(), orig_card_bytes)

            p1_nag = run_script(
                "manage_persona_updates.py",
                "propose",
                "--repo-root",
                str(root),
                "--field",
                "work_domains",
                "--op",
                "add",
                "--value",
                "DDR",
                "--source",
                "agent_memory",
                "--evidence",
                "Mentioned DDR once",
                "--reason",
                "再次尝试",
                "--json",
            )
            self.assertEqual(p1_nag.returncode, 0)
            self.assertTrue(json.loads(p1_nag.stdout)["skipped"])
            self.assertEqual(json.loads(p1_nag.stdout)["reason"], "previously_rejected")

            # 3. Propose P-0002 & P-0003; verify brief exposes pending proposals & guides_status
            p2 = run_script(
                "manage_persona_updates.py",
                "propose",
                "--repo-root",
                str(root),
                "--field",
                "work_domains",
                "--op",
                "add",
                "--value",
                "PCIe",
                "--source",
                "daily_feedback",
                "--evidence",
                "Next quarter I am taking over PCIe verification.",
                "--reason",
                "下季度将接手 PCIe 验证",
                "--json",
            )
            self.assertEqual(json.loads(p2.stdout)["proposal"]["proposal_id"], "P-0002")

            p3 = run_script(
                "manage_persona_updates.py",
                "propose",
                "--repo-root",
                str(root),
                "--field",
                "favorite_themes",
                "--op",
                "add",
                "--value",
                "coffee humor",
                "--source",
                "agent_memory",
                "--evidence",
                "Loved the midnight coffee gag",
                "--reason",
                "喜欢咖啡相关幽默桥段",
                "--json",
            )
            self.assertEqual(json.loads(p3.stdout)["proposal"]["proposal_id"], "P-0003")

            brief_default = json.loads(
                run_script(
                    "prepare_daily_brief.py",
                    "--repo-root",
                    str(root),
                    "--date",
                    "2026-12-18",
                ).stdout
            )
            self.assertEqual(brief_default["guides_status"], "missing")
            self.assertTrue(brief_default["needs_guide_compilation"])
            self.assertEqual(len(brief_default["pending_persona_proposals"]), 2)

            # Approve P-0002 via CLI with --edited-value, then verify idempotent re-approve
            app2 = run_script(
                "manage_persona_updates.py",
                "review",
                "--repo-root",
                str(root),
                "--approve",
                "P-0002",
                "--edited-value",
                "PCIe Gen5",
                "--note",
                "更精确写为 PCIe Gen5",
                "--json",
            )
            self.assertEqual(app2.returncode, 0, app2.stdout + app2.stderr)
            app2_out = json.loads(app2.stdout)
            self.assertTrue(app2_out["card_updated"])
            self.assertTrue(app2_out["guides_need_refresh"])

            app2_again = run_script(
                "manage_persona_updates.py",
                "review",
                "--repo-root",
                str(root),
                "--approve",
                "P-0002",
                "--json",
            )
            self.assertEqual(app2_again.returncode, 0)
            self.assertTrue(json.loads(app2_again.stdout)["already_reviewed"])

            # 4. Register Day 1 lesson and process persona_update_requests + proposal_decisions via record_interaction.py
            day1_dir = root / "lessons" / "2026-12-18"
            day1_dir.mkdir(parents=True, exist_ok=True)
            (day1_dir / "lesson.json").write_text(
                json.dumps(build_sample_lesson("2026-12-18"), ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            write_panel_images(day1_dir, count=8)
            self.assertEqual(
                run_script("render_lesson_md.py", "--lesson-dir", str(day1_dir)).returncode,
                0,
            )
            tpl = json.loads(
                (day1_dir / "interaction_template.json").read_text(encoding="utf-8")
            )
            self.assertEqual(tpl["persona_update_requests"], [])
            self.assertEqual(tpl["proposal_decisions"], [])

            self.assertEqual(
                run_script(
                    "validate_lesson.py",
                    "--repo-root",
                    str(root),
                    "--lesson-dir",
                    str(day1_dir),
                    "--register",
                ).returncode,
                0,
            )

            inter = {
                "schema_version": "1.0.0",
                "lesson_id": "lesson-2026-12-18",
                "date": "2026-12-18",
                "recorded_at": "2026-12-18T13:30:00Z",
                "difficulty_rating": "too_easy",
                "enjoyment_rating": 5,
                "humor_feedback": "Awesome!",
                "item_ratings": [
                    {"id": "w1", "term": "unravel", "type": "word", "status": "known"}
                ],
                "user_sentences": [],
                "free_notes": "Add bicycle rides to life_contexts please.",
                "persona_update_requests": [
                    {
                        "field_path": "life_contexts",
                        "operation": "add",
                        "value": "weekend family bike rides",
                        "reason_zh": "用户在每日打卡中显式新增生活场景",
                    }
                ],
                "proposal_decisions": [
                    {
                        "proposal_id": "P-0003",
                        "decision": "approve",
                        "edited_value": None,
                        "note": "确实很喜欢咖啡梗",
                    }
                ],
                "profile_adjustments_applied": {},
            }
            inter_path = day1_dir / "interaction.json"
            inter_path.write_text(
                json.dumps(inter, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            rec = run_script(
                "record_interaction.py",
                "--repo-root",
                str(root),
                "--interaction-file",
                str(inter_path),
            )
            self.assertEqual(rec.returncode, 0, rec.stderr)
            rec_out = json.loads(rec.stdout)
            adj = rec_out["profile_adjustments_applied"]
            self.assertEqual(len(adj["persona_updates_applied"]), 1)
            self.assertEqual(len(adj["proposals_reviewed"]), 1)

            inter_md = (day1_dir / "interaction.md").read_text(encoding="utf-8")
            self.assertIn("## 4. Persona Card Updates", inter_md)
            self.assertIn("weekend family bike rides", inter_md)
            self.assertIn("P-0003", inter_md)

            prof_post = json.loads(
                (root / "profile" / "user_profile.json").read_text(encoding="utf-8")
            )
            self.assertEqual(prof_post["english_level"]["difficulty_offset"], 0.15)
            self.assertEqual(prof_post["stats"]["current_streak"], 1)
            self.assertIn("PCIe Gen5", prof_post["work_profile"]["domains"])
            self.assertIn("weekend family bike rides", prof_post["life_profile"]["typical_contexts"])
            self.assertIn("coffee humor", prof_post["content_preferences"]["favorite_themes"])

            changelog_count_before = len(
                (root / "profile" / "persona_changelog.jsonl")
                .read_text(encoding="utf-8")
                .strip()
                .splitlines()
            )
            # Re-run record_interaction.py on same file -> idempotent, no extra changelog lines
            rec_dup = run_script(
                "record_interaction.py",
                "--repo-root",
                str(root),
                "--interaction-file",
                str(inter_path),
            )
            self.assertEqual(rec_dup.returncode, 0, rec_dup.stderr)
            self.assertTrue(json.loads(rec_dup.stdout)["skipped_duplicate_mutation"])
            changelog_count_after = len(
                (root / "profile" / "persona_changelog.jsonl")
                .read_text(encoding="utf-8")
                .strip()
                .splitlines()
            )
            self.assertEqual(changelog_count_before, changelog_count_after)

            # 5. Third-party user card (alice.md) gets isolated guide status & zero leaked proposals
            alice_card = root / "profile" / "cards" / "alice.md"
            alice_card.write_text(
                """---
schema_version: "1.0.0"
card_id: "alice"
user_id: "alice_md"
display_name: "Dr. Alice"
native_language: "zh-CN"
estimated_cefr: "B1"
target_cefr: "B2-active"
work_role: "Pediatrician"
work_domains: ["Pediatrics", "Sleep Medicine"]
life_members: ["orange tabby cat"]
art_style: "Studio Ghibli"
panel_count: 8
work_life_ratio:
  work: 0.4
  life: 0.4
  crossover: 0.2
daily_quotas:
  words: 5
  phrases: 3
  patterns: 2
  review_callbacks: 2
---
""",
                encoding="utf-8",
            )
            brief_alice = json.loads(
                run_script(
                    "prepare_daily_brief.py",
                    "--repo-root",
                    str(root),
                    "--date",
                    "2026-12-19",
                    "--card",
                    "profile/cards/alice.md",
                ).stdout
            )
            self.assertEqual(brief_alice["user_id"], "alice_md")
            self.assertEqual(brief_alice["guides_status"], "missing")
            self.assertTrue(brief_alice["needs_guide_compilation"])
            self.assertEqual(
                brief_alice["guide_paths"]["visual_guide"],
                "profile/guides/alice_md/visual_guide.md",
            )
            self.assertEqual(brief_alice["pending_persona_proposals"], [])

    def test_13_interactive_html_reader_and_validation_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(
                run_script("init_workspace.py", "--repo-root", str(root)).returncode, 0
            )
            lesson_dir = root / "lessons" / "2026-12-18"
            lesson_dir.mkdir(parents=True, exist_ok=True)
            lesson = build_sample_lesson("2026-12-18")
            # Inject HTML/script breakout payloads to verify strict escaping
            lesson["vocabulary"][0]["memory_hook"] += " </script><script>alert(1)</script>"
            lesson["panels"][0]["dialogues"][0]["zh"] += ' <img src="x" onerror="alert(1)">'
            (lesson_dir / "lesson.json").write_text(
                json.dumps(lesson, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            write_panel_images(lesson_dir, count=8)

            render_res = run_script("render_lesson_md.py", "--lesson-dir", str(lesson_dir))
            self.assertEqual(render_res.returncode, 0, render_res.stderr)

            html_path = lesson_dir / "lesson.html"
            self.assertTrue(html_path.exists())
            html_text = html_path.read_text(encoding="utf-8")

            # Offline self-contained Studio Ghibli comic reader assertions
            self.assertTrue(html_text.startswith("<!DOCTYPE html>"))
            self.assertNotIn("https://", html_text)
            self.assertNotIn("http://", html_text)
            for i in range(1, 9):
                self.assertIn(f"./images/panel_{i:02d}.png", html_text)
            for ui_token in (
                "📖 漫画阅读",
                "📚 词根词源笔记",
                "⚡ 一句话打卡",
                "连环滚动",
                "翻页漫画",
                "隐藏中文",
                "一键复制去对话打卡",
                'data-tid="w1"',
                'id="study-modal"',
            ):
                self.assertIn(ui_token, html_text)

            # Strict XSS / </script> breakout escaping verified
            self.assertNotIn("<script>alert(1)</script>", html_text)
            self.assertNotIn('<img src="x" onerror="alert(1)">', html_text)
            self.assertIn("&lt;img src=&quot;x&quot;", html_text)
            self.assertIn("<\\/script><script>alert(1)<\\/script>", html_text)

            # interaction_template.json includes auto_soft_updates
            tpl = json.loads(
                (lesson_dir / "interaction_template.json").read_text(encoding="utf-8")
            )
            self.assertEqual(tpl["auto_soft_updates"], [])

            # validate_lesson.py passes with valid lesson.html
            ok_val = run_script(
                "validate_lesson.py",
                "--repo-root",
                str(root),
                "--lesson-dir",
                str(lesson_dir),
                "--json",
            )
            self.assertEqual(ok_val.returncode, 0, ok_val.stdout)

            # Defect A: Missing lesson.html rejected
            saved_html = html_text
            html_path.unlink()
            miss_val = run_script(
                "validate_lesson.py",
                "--repo-root",
                str(root),
                "--lesson-dir",
                str(lesson_dir),
                "--json",
            )
            self.assertEqual(miss_val.returncode, 1)
            self.assertTrue(
                any("lesson.html" in e for e in json.loads(miss_val.stdout)["errors"])
            )

            # Defect B: Corrupt lesson.html missing DOCTYPE rejected
            html_path.write_text("<html><body>broken</body></html>", encoding="utf-8")
            corrupt_val = run_script(
                "validate_lesson.py",
                "--repo-root",
                str(root),
                "--lesson-dir",
                str(lesson_dir),
                "--json",
            )
            self.assertEqual(corrupt_val.returncode, 1)
            corrupt_errs = json.loads(corrupt_val.stdout)["errors"]
            self.assertTrue(any("<!DOCTYPE html>" in e for e in corrupt_errs))
            self.assertTrue(any("images/panel_01.png" in e for e in corrupt_errs))

            # Defect C: lesson.html missing panel_05 image path rejected
            html_path.write_text(
                saved_html.replace("images/panel_05.png", "images/missing_panel.png"),
                encoding="utf-8",
            )
            missing_panel_val = run_script(
                "validate_lesson.py",
                "--repo-root",
                str(root),
                "--lesson-dir",
                str(lesson_dir),
                "--json",
            )
            self.assertEqual(missing_panel_val.returncode, 1)
            self.assertTrue(
                any("images/panel_05.png" in e for e in json.loads(missing_panel_val.stdout)["errors"])
            )

    def test_14_tiered_governance_hard_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(
                run_script("init_workspace.py", "--repo-root", str(root)).returncode, 0
            )
            card_path = root / "profile" / "cards" / "default.md"

            # 1. Tier-1 soft fields PASS apply-auto
            tier1_cases = [
                ("favorite_themes", "add", "waveform detective comedy", "喜欢波形侦探梗"),
                ("tone", "add", "witty", "偏好机智幽默语气"),
                ("work_life_ratio.work", "set", "0.5", "略提高工作场景占比"),
                ("extra_notes", "add", "多增加美式职场口语例句。", "补充偏好说明"),
            ]
            for fp, op, val, reason in tier1_cases:
                res = run_script(
                    "manage_persona_updates.py",
                    "apply-auto",
                    "--repo-root",
                    str(root),
                    "--field",
                    fp,
                    "--op",
                    op,
                    "--value",
                    val,
                    "--source",
                    "daily_feedback",
                    "--evidence",
                    "User praised the waveform detective gag!",
                    "--reason",
                    reason,
                    "--json",
                )
                self.assertEqual(res.returncode, 0, f"{fp}: {res.stdout} {res.stderr}")
                out = json.loads(res.stdout)
                self.assertTrue(out["auto_applied"])
                self.assertEqual(out["action"], "auto_tune")
                self.assertEqual(out["tier"], "tier1_soft")
                self.assertFalse(out["guides_need_refresh"])

            # 2. Tier-2 core facts HARD-FAIL on apply-auto, leaving card untouched!
            card_before_tier2 = card_path.read_bytes()
            tier2_blocked = [
                ("work_domains", "add", "PCIe"),
                ("life_members", "add", "golden retriever"),
                ("estimated_cefr", "set", "C1"),
                ("cast_visual_anchors.son", "set", "Older boy"),
                ("comedic_metaphors.dma_gremlin", "set", "Different spirit"),
                ("art_style", "set", "Cyberpunk"),
            ]
            for fp, op, val in tier2_blocked:
                res = run_script(
                    "manage_persona_updates.py",
                    "apply-auto",
                    "--repo-root",
                    str(root),
                    "--field",
                    fp,
                    "--op",
                    op,
                    "--value",
                    val,
                    "--source",
                    "user_sentence",
                    "--evidence",
                    "Mentioned in a practice sentence",
                    "--reason",
                    "尝试自动改核心事实（必须被硬门禁拦截）",
                    "--json",
                )
                self.assertEqual(res.returncode, 1, f"Expected Tier-2 block for {fp}")
                err = json.loads(res.stdout)["error"]
                self.assertIn("Tier 2 core fact", err)
                self.assertIn("propose", err)

            self.assertEqual(card_path.read_bytes(), card_before_tier2)

            # 3. record_interaction.py enforces exact same Tier-1 Hard Gate on auto_soft_updates
            day1_dir = root / "lessons" / "2026-12-18"
            day1_dir.mkdir(parents=True, exist_ok=True)
            (day1_dir / "lesson.json").write_text(
                json.dumps(build_sample_lesson("2026-12-18"), ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            write_panel_images(day1_dir, count=8)
            self.assertEqual(
                run_script("render_lesson_md.py", "--lesson-dir", str(day1_dir)).returncode,
                0,
            )
            self.assertEqual(
                run_script(
                    "validate_lesson.py",
                    "--repo-root",
                    str(root),
                    "--lesson-dir",
                    str(day1_dir),
                    "--register",
                ).returncode,
                0,
            )

            # Smuggling Tier-2 field into auto_soft_updates MUST be rejected (exit 1)
            bad_inter = {
                "schema_version": "1.0.0",
                "lesson_id": "lesson-2026-12-18",
                "date": "2026-12-18",
                "recorded_at": "2026-12-18T14:00:00Z",
                "difficulty_rating": "just_right",
                "enjoyment_rating": 5,
                "humor_feedback": "Loved it",
                "item_ratings": [
                    {"id": "w1", "term": "unravel", "type": "word", "status": "known"}
                ],
                "user_sentences": [],
                "free_notes": "",
                "auto_soft_updates": [
                    {
                        "field_path": "work_domains",
                        "operation": "add",
                        "value": "PCIe",
                        "source": "daily_feedback",
                        "evidence_quote": "Mentioned PCIe",
                        "reason_zh": "不应允许自动改 Tier 2",
                    }
                ],
                "profile_adjustments_applied": {},
            }
            inter_path = day1_dir / "interaction.json"
            inter_path.write_text(
                json.dumps(bad_inter, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            rec_blocked = run_script(
                "record_interaction.py",
                "--repo-root",
                str(root),
                "--interaction-file",
                str(inter_path),
            )
            self.assertEqual(rec_blocked.returncode, 1)
            self.assertIn("Tier 2 core fact", rec_blocked.stderr)

            # Valid Tier-1 auto_soft_updates passes, applies cleanly, logs auto_tune, and stays idempotent
            good_inter = copy.deepcopy(bad_inter)
            good_inter["auto_soft_updates"] = [
                {
                    "field_path": "avoid_themes",
                    "operation": "add",
                    "value": "late-night overtime stress",
                    "source": "daily_feedback",
                    "evidence_quote": "不要太焦虑的加班剧情",
                    "reason_zh": "用户偏好轻松向上的节奏，避开焦虑加班主题",
                }
            ]
            inter_path.write_text(
                json.dumps(good_inter, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            rec_ok = run_script(
                "record_interaction.py",
                "--repo-root",
                str(root),
                "--interaction-file",
                str(inter_path),
            )
            self.assertEqual(rec_ok.returncode, 0, rec_ok.stderr)
            rec_out = json.loads(rec_ok.stdout)
            self.assertEqual(
                len(rec_out["profile_adjustments_applied"]["auto_soft_updates_applied"]),
                1,
            )
            prof_final = json.loads(
                (root / "profile" / "user_profile.json").read_text(encoding="utf-8")
            )
            self.assertIn(
                "late-night overtime stress",
                prof_final["content_preferences"]["avoid_themes"],
            )
            self.assertIn(
                "Tier-1 Auto-Tune",
                (day1_dir / "interaction.md").read_text(encoding="utf-8"),
            )

            # Verify changelog contains action='auto_tune' & tier='tier1_soft'
            changelog_entries = [
                json.loads(ln)
                for ln in (root / "profile" / "persona_changelog.jsonl")
                .read_text(encoding="utf-8")
                .strip()
                .splitlines()
            ]
            self.assertTrue(
                any(
                    e.get("action") == "auto_tune"
                    and e.get("tier") == "tier1_soft"
                    and e.get("field_path") == "avoid_themes"
                    for e in changelog_entries
                )
            )


if __name__ == "__main__":
    unittest.main()
