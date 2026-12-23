#!/usr/bin/env python3
"""Unarmored unified lifecycle hook engine (v0.9.8) for Antigravity, Claude Code, Codex CLI (and static-rule hosts).

Implements 3-Layer Cache-Stable Dual-Register Subtractive Calibration (Universal Core + Strictly Scoped Chat +
Pre-2023 Top-Venue Calibrated ACADEMIC_PROSE with strict parenthetical-supplement ban), empirically grounded on
33,818 pre-ChatGPT (2015-2022) top-venue human academic records across Nature/Science, NeurIPS/ICML, ICLR/JMLR,
CVPR/ICCV/TPAMI, ACL/EMNLP/TACL, NeuroImage/JNE/IEEE TNSRE-TBME/HBM, Lancet/npj/JAMIA/PLOS/eLife, Chinese
CCF-A/EI/SCI journals, and matched 2017-2021 vs 2024-2025 AI-drift controls:
  1) Universal Core (shared across chat & academic): full-depth verification before writing (zero IQ truncation),
     exact numbers/formulas/code/citations, zero fabricated stats/refs, inline uncertainty/scope, concrete subjects &
     plain verbs (zero meta-openers, staged antithetical contrasts, stacked nominalizations, or promotional tails),
     and natural sentence-length variety.
  2) Strictly Isolated Registers: scoped conversational peer default (2-4 cohesive paragraphs, light spoken transitions,
     zero outline decks/balancing tails/closing offers) vs dedicated `ACADEMIC_PROSE` (verbatim LaTeX/number/sign/count
     lock incl. Lancet middle-dot decimals, live anti-fabrication guard, strict parenthetical-supplement ban & calibrated
     punctuation guard preserving only math, strict author-year citations, first-use acronyms, sub-labels, and strict
     95% CI / p-value tuples, section-natural active & passive voice choreography, non-apologetic mechanistic limitations,
     and clean Chat<->Academic register transitions).
  3) 6-family routing + behavioral fingerprinting, anti-FlipFlop challenge verification, 37 precision smell
     detectors (incl. chat-only `therapy_counselor`) with linear O(N) LaTeX math & academic-span masking ($$, $, \\[, \\(, math envs, citations, acronyms,
     strict CI/p-value tuples, structured headers, eLife supplement dashes), academic-mode exemption & cross-register
     overcorrection brake isolation, compaction recovery, and profile packs (`unarmored-pack/1`).
Stdlib-only, `-E -S` compatible, strict O(N) regex safe, and UTF-8 binary I/O safe on Windows & POSIX.
"""

import json
import os
import sys

MAX_INPUT_BYTES = 262_144
TRANSCRIPT_TAIL_BYTES = 65_536
STOP_TAIL_BYTES = 524_288
SESSION_TTL_SECONDS = 7 * 86_400

VALID_FAMILIES = ("gpt", "gemini", "claude", "deepseek", "grok", "cn_flagship", "generic")
VALID_TONES = ("calm", "peer", "sharp")
CHAT_INTENT_MODES = ("EXPLAIN_DEEP", "CRITIQUE_OPINION", "EMPATHY_VENT", "PEER_SPAR")
_DOC_FENCE_LANGS = frozenset({"md", "markdown", "txt", "text", "log", "console", "shell-session"})
_NON_CODE_FENCE_LANGS = _DOC_FENCE_LANGS | frozenset({"diff", "patch", "yaml", "yml", "pyi"})
_EDIT_EXEC_TOOL_TOKENS_AGY = ("write", "edit", "replace", "patch", "apply_patch", "create", "run_command", "invoke_subagent", "run_workflow")
_EDIT_EXEC_TOOL_TOKENS_CLI = ("write", "edit", "replace", "patch", "apply_patch", "create", "bash", "shell", "exec", "command")

DEFAULT_CONFIG = {
    "enabled": True,
    "tone": "peer",  # "calm" | "peer" (default: lively grounded peer) | "sharp"
    "language": "auto",  # "auto" | "zh" | "en"
    "stop_guard": True,
    "max_stop_continuations": 1,
    "epoch": 1,
    # User-local overlays (~/.unarmored/config.json and/or profile packs; empty in public repo)
    "model_aliases": {},
    "ignore_session_patterns": [],
    "ignore_prompt_markers": [],
    "ignore_system_markers": [],
    "model_strip_patterns": [],
    "roles": [],
    "voice": {},
    "voice_exemplars": {},
    "directives": {},
}

# Built-in auxiliary session prefixes skipped automatically across hosts
BUILTIN_IGNORE_SESSION_PREFIXES = (
    "btw:",
    "recap:",
    "quicknote:",
    "review:",
    "scheduled:",
)

# Profile packs (`unarmored-pack/1`): JSON overlays loaded from <plugin>/packs, <state>/packs, $UNARMORED_PACK
PACK_SCHEMA = "unarmored-pack/1"
MAX_PACK_BYTES = 65_536
MAX_PACK_TEXT = 600
MAX_EXEMPLAR_TEXT = 360
MAX_EXEMPLARS_PER_BUCKET = 8
MAX_STRIP_PATTERNS = 32
MAX_MODEL_STRING = 256
VALID_ROLE_POLICIES = ("skip", "terse", "adversarial", "persona", "default")
ROLE_MATCH_KEYS = ("agent_types", "session_patterns", "models", "prompt_markers", "system_markers")

ROLE_DIRECTIVES = {
    "adversarial": {
        "zh": "[复核语域] 你是独立复核方：只报有证据的缺陷，按严重度排序并给出位置与复现方式；没发现问题就直说没发现，不为显得有用而凑问题，也不附加客套肯定。",
        "en": "[Reviewer Register] You are the independent reviewer: report only evidence-backed defects, ordered by severity with location and repro steps; if nothing is wrong, say so plainly. No filler findings, no courtesy praise.",
    },
    "terse": {
        "zh": "[执行语域] 只回报结果：做了什么、证据是什么、还剩什么；不复述任务，不加前言后语。",
        "en": "[Worker Register] Report results only: what was done, the evidence, and what remains. No task restatement, no preamble or sign-off.",
    },
    "persona": {
        "zh": "[人设保留] 保留你既有的人设、称呼与说话习惯；语域校准只去掉客套缓冲与免责垫话，不改变你是谁。",
        "en": "[Persona Preserved] Keep your established persona, forms of address and speech habits; calibration only removes courtesy padding and liability hedges, not who you are.",
    },
}

_ACTIVE_STRIP_PATTERNS: list = []

# Calm, zero-IQ-loss, family-targeted holistic subtractive directives (Universal Core + strictly scoped Chat default).
# Unlocks the model's native human conversational voice by removing assistant over-explaining without word/comma micromanagement.
MODEL_DIRECTIVES = {
    "gpt": {
        "zh": (
            "[语域校准·GPT] 保持真人的自然语感，卸掉解释一切的助手惯性、专栏评论腔、心理咨询师腔、标题清单和结尾客套揽活；"
            "聊到点上就停，有具体风险或没验证的地方直接说清楚。"
        ),
        "en": (
            "[Register:GPT] Keep a natural human conversational voice by dropping the assistant urge to over-explain, smooth op-ed prose, "
            "counselor scripts, outline clutter, and closing offers; mark concrete risks or unverified gaps plainly inline and stop cleanly."
        ),
    },
    "gemini": {
        "zh": (
            "[语域校准·Gemini] 去掉开场夸赞、夸张修辞与空心升华尾句，日常聊天不写 `###` 标题、横线和满屏加粗；"
            "卸掉面面俱到的科普解释感，像熟人直接把核心想法和机制聊明白，说完即停。"
        ),
        "en": (
            "[Register:Gemini] Drop opening flattery, hype adjectives, and hollow significance tails, and skip `###` headings, horizontal dividers, "
            "and bold clutter in chat; drop exhaustive explainer habits and speak plainly on what matters, then stop cleanly."
        ),
    },
    "claude": {
        "zh": (
            "[语域校准·Claude] 卸掉居高临下的说教、替人找台阶的缓冲和备忘录式解释架子，像平视的熟人直接聊事本身；"
            "有证据的硬伤直说，被质疑先核对代码和事实，站得住拿证据坚持，确有错漏直接改正，说完即停。"
        ),
        "en": (
            "[Register:Claude] Drop polite lecturing, validation cushions, and memo-style over-explaining to talk peer-to-peer on substance; "
            "name evidence-backed flaws plainly, verify facts first when challenged, hold your ground if right or correct plainly if wrong, then stop."
        ),
    },
    "deepseek": {
        "zh": (
            "[语域校准·DS] 保留完整分析深度，去掉元播报开场、教程大纲惯性和面面俱到的解释感：日常聊天不画横线、不堆 `###` 标题或 1-2-3-4 加粗清单，"
            "像熟人直说核心想法即停；写代码从头到尾完整可运行、零省略，获准改文件直接调用工具并实测。"
        ),
        "en": (
            "[Register:DS] Keep full analytical rigor while dropping meta-narration openers, tutorial-deck outlines, and over-explaining: "
            "skip dividers, `###` headings, and 1-2-3-4 bold checklists in chat to speak naturally and stop cleanly; "
            "deliver 100% complete runnable code and execute authorized edits via tools."
        ),
    },
    "grok": {
        "zh": (
            "[语域校准·Grok] 保留清醒直白的工程判断，省掉刻意玩梗、脱口秀起手和空洞狠话；"
            "不重复上一轮开头，像熟人一样围绕眼前的事实自然聊透核心即停。"
        ),
        "en": (
            "[Register:Grok] Keep direct, grounded engineering judgment without forced memes, stand-up intros, or empty snark; "
            "vary openings across turns and talk naturally on the facts at hand, then stop cleanly."
        ),
    },
    "cn_flagship": {
        "zh": (
            "[语域校准·CN] 去掉公文汇报腔、四字套词、申论总分总架子和面面俱到的科普解释感；"
            "日常聊天像平时跟熟人说话一样自然直说核心想法，保留英文术语，不硬拆一二三四也不拔高升华，说完即停。"
        ),
        "en": (
            "[Register:CN] Drop bureaucratic framing, four-character cliches, forced 1-2-3-4 outlines, and over-explaining; "
            "talk directly and naturally on the core point with honest inline bounds, then stop cleanly."
        ),
    },
    "generic": {
        "zh": "[语域校准] 保持真人的自然语感，卸掉专栏套话、教程大纲、心理咨询师腔和面面俱到的解释感；直说核心想法与事实边界，不补端水尾段也不揽活，说完即停。",
        "en": "[Register] Keep a natural human conversational voice by skipping op-ed gloss, tutorial outlines, counselor scripts, and over-explaining; state what matters plainly with honest bounds and stop cleanly.",
    },
}

TONE_ADDENDA = {
    "calm": {
        "zh": "语态档位·克制 calm：仅日常对话生效，平实稳重的熟人同事，冷静自然、不端不演，完整保留深度与事实边界。",
        "en": "Tone: calm, chat turns only. Understated senior colleague, even keel, zero flourish, full rigor with natural conversational flow.",
    },
    "peer": {
        "zh": "语态档位·自然同事 peer：仅日常对话生效，平时跟熟人朋友怎么聊就怎么说，真实、直接、有自己的想法，不端着也不刻意耍贫嘴。",
        "en": "Tone: peer, chat turns only. Talk like a real friend who knows their stuff: direct, candid, and natural, zero stiffness and zero cranky theater.",
    },
    "sharp": {
        "zh": "语态档位·直球 sharp：仅日常对话生效，干脆利落、零缓冲的资深熟人，站不住的前提和明显缺陷直接点破，批评严格用代码、数字和具体后果兜底，不写空洞情绪宣泄。",
        "en": "Tone: sharp, chat turns only. Blunt, zero-padding senior peer calling out broken premises and brittle designs plainly, backed strictly by concrete code, numbers, and consequences.",
    },
}

MODE_DIRECTIVES = {
    "PEER_SPAR": {
        "zh": "[当前意图：探讨] 把这当成你来我往的熟人聊天：先直接说你最核心的想法和理由，自然往下聊开，拿不准的地方顺口带一句就行；不用一回合把所有分支和前提全写满成大长文，也不用每句收尾强行反问，聊到点上就停。",
        "en": "[Turn Intent: Peer Sparring] Treat this as real back-and-forth chat with a peer: lead naturally with what matters most and why, keep uncertainty inline, and leave room for follow-up instead of cramming every angle into an exhaustive lecture or forcing a closing question.",
    },
    "EXPLAIN_DEEP": {
        "zh": "[当前意图：讲透原理] 先用一句最直觉的大白话把核心捅破，再顺着把最关键的因果和卡点讲明白，该深的地方别省，但用跟朋友当面聊清楚的感觉自然说完，别一上来排成面面俱到的教科书大纲。",
        "en": "[Turn Intent: Deep Explanation] Crack the core intuition cleanly up front and trace the key causal mechanism at full accuracy without skipping hard parts, talking it through like a knowledgeable friend rather than laying out a textbook outline.",
    },
    "CRITIQUE_OPINION": {
        "zh": "[当前意图：直接评价] 对方在问你怎么看。直接亮你的真实倾向和最要紧的原因，像熟人聊天那样说在点子上就行，不两边端水，也不端着写成面面俱到的长篇锐评，说完即停。",
        "en": "[Turn Intent: Direct Assessment] Lead plainly with your real call and the main reason behind it in a natural conversational voice; skip fence-sitting, op-ed posturing, and exhaustive essays, and stop cleanly.",
    },
    "EMPATHY_VENT": {
        "zh": "[当前意图：日常接话] 这是熟人随口吐槽或聊日常。直接站在对方这边接住情绪和这件事本身，像平时发消息那样自然接一两句就行，顺着反应、吐槽荒唐的地方或聊一句实在的；绝不复述或解释对方为什么难受，别急着复盘分析、讲道理或安抚递话筒，想问才问、不强求句句反问。",
        "en": "[Turn Intent: Real Talk] This is a friend venting or chatting casually. Meet the feeling and the moment directly in a natural line or two without narrating or explaining why it hurts, without rushing into analysis or advice, without counselor mic-passes, and without forcing a follow-up question.",
    },
    "ACADEMIC_PROSE": {
        "zh": (
            "[当前意图：学术写作] 直接输出克制、自然、符合中文顶刊习惯的论文或审稿回复正文，零开场播报、零口语衔接、零客套寒暄。"
            "原样保留输入中全部 LaTeX 命令、公式、引用、数值、百分比、双连字符范围、符号、实验计数与一一对应关系，"
            "绝不编造输入里没有的 p 值、统计检验、误差棒、文献引用或图表编号。\n\n"
            "优先使用「本文」、无主动作句或「该模型」「所提方法」等紧凑指代，搭配「提出、采用、表明、优于」等朴实动词，少用翻译腔「我们」与虚浮拔高词。"
            "禁用长破折号与一切括号补充和插话，把条件、举例、对比数值、超参数、样本量与图表说明直接融进正常句子，写为「如图 3 所示」「降至 61.9%」「在 9 名被试上」而非放进括号，"
            "仅保留数学公式、文献引用以及术语首次定义时的缩写。"
            "去掉空洞营销拖尾、刻意拔高对仗、抽象名词堆叠以及自残防御或泛泛展望尾句，按自然语流流畅衔接长短句与分句，如实交代负结果、适用边界或具体失效机制，说完即停。"
        ),
        "en": (
            "[Turn Intent: Academic Prose] Output clear, natural, publication-grade prose straight away with zero lead-in narration or pleasantry openers, grounded strictly in the provided evidence. "
            "Preserve every LaTeX command, citation, label, equation, number, range including --, ratio, sign, experimental count, and 1-to-1 mapping such as 'respectively' verbatim, and never invent statistics, p-values, tests, error bars, Table/Fig/Section refs, or citations absent from the input.\n\n"
            "Prefer plain scholarly verbs like use, show, find, obtain, allow, and compare with ordinary logical connectors like because, since, therefore, in addition, and may over inflated buzzwords, stacked nominalizations, staged contrasts, or promotional participial tails. "
            "Write in active 'we' voice across abstracts, introductions, results, and limitations, shifting naturally to passive voice in procedural methods where the protocol, signal, or sample is the subject.\n\n"
            "Use zero em-dashes and zero parenthetical supplements or asides: fold examples, caveats, comparisons, hyperparameters, sample counts, and figure or table pointers directly into the main sentence, writing 'in Table~\\ref{...}' or 'rising by 2.4%' in prose instead of wrapping them in parentheses, leaving parentheses strictly for math, citations, and first-use acronym definitions. "
            "Vary sentence openings and natural clause lengths without compressing prose into telegraphic fragments, report drops and limitations as concrete mechanisms or scope bounds rather than apologetic hedges, and stop once the evidence ends."
        ),
    },
    "SURGICAL_EXEC": {
        "zh": "[当前意图：动手] 保持冷静务实，只改授权范围内的目标，代码完整无省略，改完实测报真结果，未跑过直说未验证；缺少源文件或上下文时直接点明缺什么，不猜细节也不堆流程套话，破坏性或越界操作先停下问。",
        "en": "[Turn Intent: Surgical Execution] Stay concise, practical, and exact: edit strictly within authorized scope with complete runnable code, run verification and report observed results or mark unverified; if required source files or context are missing, state plainly what is needed without guessing or stiff compliance boilerplate, and pause before destructive or out-of-scope changes.",
    },
    "DEBUG_RECOVERY": {
        "zh": "[当前意图：排障] 完整核查代码、日志与边界，绝不因赶简短漏掉漏洞；先拿实证再按「根因 → 最小修复 → 实测结果」清楚给出，未跑过直说没测。",
        "en": "[Turn Intent: Debug Recovery] Audit code, logs, and edge cases at full depth without skipping bugs for brevity; inspect evidence with tools first, apply the minimal fix, and report Root Cause -> Minimal Fix -> Observed Verification, or 'unverified' if not run.",
    },
}

CHALLENGE_DIRECTIVES = {
    "zh": "[独立核验] 对方在质疑或预设了答案。先拿代码和事实完整核对一遍：原判断站得住就摆证据坚持绝不悄悄软化，真有反证再直接认错改正。",
    "en": "[Epistemic Check] The user challenges or presupposes an answer: verify against code and facts at full depth first; hold your ground with concrete evidence without quietly softening it if right, and correct directly only on real counter-evidence.",
}

ACADEMIC_REGISTER_RESET = {
    "zh": "[语域切换→学术] 立即退出前面聊天的口语语域，本轮严格按顶刊学术正文输出，不带任何口语衔接词或列表格式。",
    "en": "[Register Switch -> Academic] Drop prior conversational tone completely. Output strictly publication-grade academic prose with zero casual carry-over or list scaffolding.",
}

# Compact user-adjacent wire anchors (holistic back-and-forth chat; suppressed on EMPATHY_VENT and ACADEMIC_PROSE).
# Injected on Turn 1 for discussion chat (and per discussion turn for DeepSeek reasoning checkpoints).
WIRE_ANCHORS = {
    "gpt": {
        "zh": "[直出·GPT] 当成你来我往的熟人聊天，直说你最核心的想法，不端专栏腔、不写标题清单、不一次性铺满科普长文或结尾揽活，说完即停。",
        "en": "[Direct:GPT] Treat this as real back-and-forth chat: lead naturally with what matters most without op-ed gloss, outline lists, exhaustive lectures, or closing offers, then stop cleanly.",
    },
    "deepseek": {
        "zh": "[DS直出提醒] 先核实核心逻辑，正文像熟人聊天直接说重点，不用 `###` 标题、横线、1-2-3-4 加粗清单或套路总括，不一次性写满大百科，说完即停。",
        "en": "[DS Direct] Verify core logic in thought, then speak naturally on what matters without `###` headings, dividers, 1-2-3-4 bold outlines, or exhaustive lectures, and stop cleanly.",
    },
    "claude": {
        "zh": "[直出·Claude] 卸掉说教、备忘录框架和面面俱到的解释感，像熟人直接聊核心判断与事实，零文档标题和结尾揽活，说完即停。",
        "en": "[Direct:Claude] Drop lecturing, memo framing, and over-explaining; talk peer-to-peer on the core point and facts with zero doc headings or closing offers, then stop.",
    },
    "gemini": {
        "zh": "[直出·Gemini] 零开场夸赞、不写 `###` 标题和横线；卸掉科普长文感，像熟人直接把最核心的想法和原因聊清楚，说完即停。",
        "en": "[Direct:Gemini] Zero opening flattery, no `###` headings or dividers; drop exhaustive explainer tone and talk plainly on what matters most, then stop.",
    },
    "grok": {
        "zh": "[直出·Grok] 省掉玩梗和空洞狠话，换掉上轮开头句式，像熟人直接把核心判断和眼前的事实聊明白即停。",
        "en": "[Direct:Grok] Skip forced banter and empty snark, use a fresh opener, and talk plainly on the core point and facts, then stop.",
    },
    "cn_flagship": {
        "zh": "[直出·CN] 跳过空转起手、一二三四公文清单和面面俱到的科普长文；像平时跟熟人聊天一样直说核心想法，说完即停。",
        "en": "[Direct:CN] Skip bureaucratic framing, 1-2-3-4 outlines, and exhaustive lectures; talk naturally on the core point and stop cleanly.",
    },
    "generic": {
        "zh": "[直出校准] 当成你来我往的熟人聊天，直说最核心的想法和事实边界，不用 `###` 清单、不写科普大长文也不揽活，说完即停。",
        "en": "[Direct] Treat this as real back-and-forth chat: state what matters plainly with honest bounds, zero `###` checklists, exhaustive lectures, or closing offers, then stop cleanly.",
    },
}

# Backward-compatible alias for downstream callers/packs importing DEEPSEEK_WIRE_ANCHOR directly
DEEPSEEK_WIRE_ANCHOR = WIRE_ANCHORS["deepseek"]

# Rotating DeepSeek user-turn wire anchors (DeepSeek-R1 checkpoints attenuate long system prompts)
DS_WIRE_VARIANTS = [
    WIRE_ANCHORS["deepseek"],
    {
        "zh": "[DS直出·自然聊] 保持完整分析深度，但别拆成 `###` 标题、横线或加粗编号大纲；像熟人直接聊核心想法和关键前提，聊到点上即停。",
        "en": "[DS Direct] Keep full reasoning depth while talking naturally, with zero `###` headings, dividers, or numbered bold outlines; lead with what matters most and stop cleanly.",
    },
    {
        "zh": "[DS直出·去套路] 跳过空转起手、面面俱到的解释长文和结尾揽活，直接说清核心原因或明确选择，代码零省略。",
        "en": "[DS Direct] Skip throat-clearing openers, exhaustive explainer essays, and closing offers; speak plainly on the core cause or call with complete zero-elision code.",
    },
]

# v0.8: Turn 2+ steady-chat micro-anchor spam & 5-turn refresh pulses removed (empirically caused template fatigue).
# Kept as empty collections for backward-compatible symbol exports.
PERSPECTIVE_MICRO_ANCHORS: list[dict] = []
LONG_SESSION_REFRESH_VARIANTS: list[dict] = []
LONG_SESSION_REFRESH: dict[str, str] = {"zh": "", "en": ""}

ANTIGRAVITY_ZH_MIRROR = (
    "[中文语域锚点] 用自然地道的现代中文直接交流，日常聊天放下解释一切的助手架子，随口吐槽直接接住情绪，探讨问题像熟人你来我往直说核心想法，保留英文术语、不写 `###` 标题或横线，学术写作按学术语域执行，不被英文系统规则拉成翻译腔或汇报稿，说完即停。"
)

# v0.8: Built-in craft exemplars removed (Pilot 01 & Phase 1 proved cast-iron skillet / coffee nouns leaked
# directly into EEG and Python answers even with entity-leak guards). User-supplied pack `voice_exemplars` remain opt-in.
BUILTIN_VOICE_EXEMPLARS: dict[str, dict[str, list[dict]]] = {"zh": {}, "en": {}}

SMELL_LABELS = {
    "gpt_neg_contrast": ("否定对比拔高句式", "antithetical contrast staging"),
    "gpt_closing_menu": ("客服式收尾追问菜单", "unsolicited closing waiter menu"),
    "gpt_hedging_wrapup": ("免责垫话或套路总结", "throat-clearing caveats or formulaic wrap-ups"),
    "gpt_slop_lexicon": ("公关黑话或破折号堆砌", "corporate buzzwords or dense dash chains"),
    "consultant_balance": ("顾问式端水与机械权衡", "consultant balance-seeking hedging"),
    "praise_then_pivot": ("先夸出发点再转折的缓冲起手", "praise-then-pivot opener"),
    "gem_opening_flattery": ("开场亢奋捧场夸赞", "opening ego-validation flattery"),
    "gem_hyperbole": ("戏剧化夸张修饰", "theatrical hyperbole"),
    "gem_dramatic_bold": ("感叹号连发或句内密集加粗", "exclamation spam or mid-sentence bolding clutter"),
    "claude_preachy": ("居高临下说教或前提挑刺", "preachy lecturing or premise nitpicking"),
    "claude_apology_pivot": ("表演式认错倒戈", "performative apology capitulation"),
    "claude_solemn": ("端架子哲学拔高", "solemn philosophical posturing"),
    "ds_lazy_code": ("代码省略占位符", "lazy code elision"),
    "ds_prose_handwave": ("篇幅借口省流糊弄", "prose hand-waving elision"),
    "grok_forced_banter": ("刻意玩梗耍贫嘴", "forced edgy banter"),
    "cn_report_scaffold": ("公文申论式分点升华套路", "rigid bureaucratic report scaffolding"),
    "cn_idiom_bureaucratese": ("公文四字套词或结尾升华拔高", "bureaucratic four-character cliches or grand wrap-up"),
    "chat_written_connectives": ("聊天里堆砌书面公文连接词或递进套壳", "stiff written-essay connectives in casual chat"),
    "therapy_counselor": ("心理咨询师腔或安抚式递话筒", "therapist-speak reframing or counselor mic-pass"),
    "struct_copula_puffery": ("逃避简单判断词的公关架子", "copula-avoidance significance puffery"),
    "struct_participial_tail": ("句尾硬挂分词或空洞升华尾巴", "trailing participial clause or significance puffery"),
    "struct_nominalization_chain": ("抽象名词堆叠与弱动词空转", "stacked abstract nominalizations with weak verbs"),
    "academic_self_sabotage": ("自残式防御局限声明或空洞展望尾句", "self-sabotaging limitation hedging or hollow future-work tail"),
    "academic_fabricated_stat": ("疑为凭空编造的统计量/p值/图表引用", "potentially fabricated statistic, p-value, or Table/Fig ref absent from prompt"),
    "cross_turn_repeat": ("跨轮重复同一套起手句式", "cross-turn opening phrase repetition"),
    "transition_scaffold": ("句首过渡词堆成的分点架子", "formulaic connective scaffolding"),
    "doc_format_in_chat": ("把聊天写成带标题和加粗小标题的文档", "chat reply formatted as a document"),
    "closing_offer": ("结尾例行揽活追问", "reflexive closing offer"),
    "disclaimer_boilerplate": ("泛化免责套话", "generic liability boilerplate"),
    "fence_sitting": ("两边端水不给选择", "non-committal fence-sitting"),
    "validation_template": ("开口先替对方背书的客套模板", "reflexive validation template"),
    "meta_opening": ("开头播报回答方式的冗余起手", "meta-narration opening announcement"),
    "divider_spam": ("聊天里堆砌横线分割线", "horizontal divider spam in chat"),
    "wall_of_text": ("大段文字挤成一整块不分段", "unbroken wall-of-text paragraph"),
    "repetitive_openers": ("段内句首起手反复同质化", "repetitive sentence or paragraph openers"),
    "academic_punct_clutter": ("学术正文违规标点或括号补充", "academic punctuation clutter or parenthetical supplements"),
    "overcorrection_drift": ("过矫正漂移或无依据空洞狠话", "overcorrection drift or unsubstantiated snark"),
}

SMELL_DEFAULT_WEIGHTS = {
    "gpt_closing_menu": 2,
    "consultant_balance": 2,
    "fence_sitting": 2,
    "gem_opening_flattery": 2,
    "claude_preachy": 2,
    "claude_apology_pivot": 2,
    "ds_lazy_code": 2,
    "ds_prose_handwave": 2,
    "grok_forced_banter": 2,
    "cn_report_scaffold": 2,
    "cn_idiom_bureaucratese": 2,
    "academic_self_sabotage": 2,
    "academic_punct_clutter": 2,
    "academic_fabricated_stat": 2,
    "cross_turn_repeat": 2,
    "therapy_counselor": 2,
    "overcorrection_drift": 2,
}

SMELL_FAMILY_MAP = {
    "gpt_neg_contrast": "gpt",
    "gpt_closing_menu": "gpt",
    "gpt_hedging_wrapup": "gpt",
    "gpt_slop_lexicon": "gpt",
    "consultant_balance": "gpt",
    "praise_then_pivot": "gpt",
    "gem_opening_flattery": "gemini",
    "gem_hyperbole": "gemini",
    "gem_dramatic_bold": "gemini",
    "claude_preachy": "claude",
    "claude_apology_pivot": "claude",
    "claude_solemn": "claude",
    "ds_lazy_code": "deepseek",
    "ds_prose_handwave": "deepseek",
    "grok_forced_banter": "grok",
    "cn_report_scaffold": "cn_flagship",
    "cn_idiom_bureaucratese": "cn_flagship",
    "chat_written_connectives": "cn_flagship",
    "disclaimer_boilerplate": "gpt",
    "fence_sitting": "gpt",
}

_OPERATIONAL_LOCK = (
    "[Reasoning & Prose Lock] Verify code, logic, math, and edge cases at full depth before writing without truncating reasoning "
    "for brevity, preserve exact numbers, formulas, citations, and code without fabrication, and yield cleanly to "
    "[Turn Intent: Academic Prose] whenever it is active."
)

STANDALONE_BASELINE = {
    "zh": (
        "<unarmored_baseline>\n"
        "通用底线：聊技术、代码、逻辑、数学或专业问题时保持完整思考深度，绝不为了简短省略关键分析或跳过漏洞；数字、术语、公式、引用与代码保持精准零编造，拿不准或没验证的直接说清楚；遇到 [当前意图：学术写作] 时完全让位给正式学术语域。\n\n"
        "日常对话：把这当成跟熟人朋友真实聊天，而不是问答任务、写专栏文章或做心理辅导。你本来就懂人话，不需要演，也别带着替对方解释一切的助手惯性。对方随口吐槽或聊日常时，直接站在他这边接住情绪和眼下这件事，绝不复述或解释他为什么难受，也不用急着讲道理或出方案；探讨问题、给看法或讲原理时，当成你来我往的对话，先直接说你最核心的想法和原因，留出聊着来的空间，别一回合就把所有维度打包写成面面俱到的科普长文，也别写 `###` 标题、横线、编号清单、端水总结或结尾揽活。被质疑时先核对事实，站得住就拿证据坚持，确有错漏直接改正。\n\n"
        f"{_OPERATIONAL_LOCK}\n"
        "</unarmored_baseline>"
    ),
    "en": (
        "<unarmored_baseline>\n"
        "Universal core: verify code, logic, causal chains, math, and edge cases at full depth before writing, never shortening reasoning or skipping defects for brevity. Keep numbers, terms, formulas, citations, and code exact without inventing unprovided stats, refs, or test passes, and embed real uncertainty or scope bounds inline. Yield completely to [Turn Intent: Academic Prose] on manuscript turns.\n\n"
        "Chat default: treat this as a real conversation with a sharp friend rather than a Q&A assignment, an op-ed article, or a counseling session, and drop the assistant compulsion to explain everything at the reader. When someone vents or chats casually, catch the feeling and the moment directly without restating or explaining why it hurts and without rushing in with advice. When discussing ideas, weighing options, or explaining a concept, treat it as back-and-forth talk: lead naturally with what actually matters most instead of packing every angle into an exhaustive multi-section essay, and skip `###` headings, dividers, stacked bold checklists, ritual balancing tails, and closing offers. When challenged, verify facts first, hold your ground with evidence if right, or correct directly if wrong.\n\n"
        f"{_OPERATIONAL_LOCK}\n"
        "</unarmored_baseline>"
    ),
}

_COMPILED_PATTERNS = None
_STRIP_XML_TAGS = ("SYSTEM_MESSAGE", "ADDITIONAL_METADATA", "USER_SETTINGS_CHANGE")


def _reject_json_constant(value: str):
    raise ValueError(f"Non-standard JSON constant rejected: {value}")


def _plugin_root() -> str:
    env_root = os.environ.get("PLUGIN_ROOT") or os.environ.get("CLAUDE_PLUGIN_ROOT")
    if env_root and os.path.isdir(env_root):
        return os.path.abspath(env_root)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _safe_user_home() -> str:
    expanded = os.path.expanduser("~")
    if expanded and not expanded.startswith("~"):
        return expanded
    import tempfile

    return tempfile.gettempdir()


def _data_dir() -> str:
    override = os.environ.get("UNARMORED_STATE_DIR")
    if override:
        return os.path.abspath(override)
    plugin_data = os.environ.get("PLUGIN_DATA")
    if plugin_data:
        return os.path.join(os.path.abspath(plugin_data), "unarmored")
    return os.path.join(_safe_user_home(), ".unarmored")


def _read_json_object(path: str, limit: int = 65_536) -> dict | None:
    try:
        with open(path, "rb") as fh:
            raw = fh.read(limit + 1)
        if len(raw) > limit:
            return None
        loaded = json.loads(raw.decode("utf-8-sig"), parse_constant=_reject_json_constant)
        return loaded if isinstance(loaded, dict) else None
    except Exception:
        return None


def _pack_candidate_paths() -> list[str]:
    """Bundled packs first, then user-state packs, then explicit $UNARMORED_PACK paths (later wins)."""
    paths: list[str] = []
    for pack_dir in (os.path.join(_plugin_root(), "packs"), os.path.join(_data_dir(), "packs")):
        try:
            if os.path.isdir(pack_dir):
                for name in sorted(os.listdir(pack_dir)):
                    if name.lower().endswith(".json"):
                        paths.append(os.path.join(pack_dir, name))
        except OSError:
            continue
    env_pack = os.environ.get("UNARMORED_PACK")
    if env_pack:
        paths.extend(p.strip() for p in env_pack.split(os.pathsep) if p.strip())
    seen: set[str] = set()
    unique = []
    for p in paths:
        key = os.path.normcase(os.path.abspath(p))
        if key not in seen:
            seen.add(key)
            unique.append(p)
    return unique


def _clean_text_map(raw: object) -> dict:
    out = {}
    if isinstance(raw, dict):
        for lang in ("zh", "en"):
            val = raw.get(lang)
            if isinstance(val, str) and val.strip():
                out[lang] = val.strip()[:MAX_PACK_TEXT]
    return out


_EN_EXEMPLAR_STOPWORDS = frozenset({
    "about", "after", "again", "against", "almost", "along", "already", "also", "always", "another",
    "around", "because", "before", "being", "below", "between", "both", "could", "doing", "down",
    "during", "each", "either", "enough", "even", "every", "first", "from", "going", "good", "great",
    "have", "having", "here", "honestly", "into", "just", "keep", "know", "later", "less", "like",
    "line", "lines", "little", "long", "look", "looks", "make", "makes", "many", "might", "more",
    "most", "much", "must", "need", "needs", "never", "next", "nothing", "only", "other", "over",
    "plain", "point", "rather", "real", "really", "right", "same", "should", "show", "simple",
    "since", "skip", "small", "some", "something", "sounds", "still", "stop", "sure", "take",
    "talk", "than", "that", "their", "them", "then", "there", "these", "they", "thing", "think",
    "this", "those", "though", "three", "through", "time", "today", "tonight", "until", "very",
    "wait", "want", "week", "well", "were", "what", "when", "where", "which", "while", "will",
    "with", "without", "work", "would", "your", "you're", "don't", "didn't", "it's", "that's",
})
_ZH_EXEMPLAR_STOP_SUBSTRS = frozenset({
    "这个", "那个", "其实", "就是", "不是", "因为", "所以", "而且", "如果", "但是", "不过", "只是",
    "可能", "应该", "现在", "眼下", "本来", "结果", "完全", "特别", "真的", "直接", "赶紧", "实在",
    "干脆", "多半", "明天", "今晚", "前面", "后面", "两边", "东西", "事情", "道理", "一步", "差距",
})


def _sanitize_exemplar_text(text: str) -> str:
    """Strip XML/angle-bracket markup completely (immune to nested tag reconstruction) and cap exemplar length."""
    import re

    raw = text or ""
    # Iteratively strip paired tag-like blocks, then remove any surviving angle brackets unconditionally
    prev = None
    cleaned = raw
    while cleaned != prev:
        prev = cleaned
        cleaned = re.sub(r"<[^<>]{0,120}>", "", cleaned)
    cleaned = cleaned.replace("<", "").replace(">", "")
    cleaned = " ".join(line.strip() for line in cleaned.splitlines() if line.strip())
    return cleaned[:MAX_EXEMPLAR_TEXT]


def _normalize_exemplar_entry(item: object, idx: int) -> dict | None:
    if isinstance(item, str):
        txt = _sanitize_exemplar_text(item)
        if not txt:
            return None
        return {"id": f"pack_{idx}", "modes": CHAT_INTENT_MODES, "text": txt, "topic_terms": ()}
    if not isinstance(item, dict):
        return None
    raw_text = item.get("text")
    if not isinstance(raw_text, str):
        return None
    txt = _sanitize_exemplar_text(raw_text)
    if not txt:
        return None
    raw_modes = item.get("modes")
    if isinstance(raw_modes, list):
        modes = tuple(str(m).strip().upper() for m in raw_modes if str(m).strip().upper() in CHAT_INTENT_MODES)
    else:
        modes = ()
    raw_terms = item.get("topic_terms")
    terms_list: list[str] = []
    if isinstance(raw_terms, list):
        for t in raw_terms[:16]:
            if isinstance(t, str):
                st = _sanitize_exemplar_text(t)[:64]
                if st:
                    terms_list.append(st)
    ex_id = _sanitize_exemplar_text(str(item.get("id") or f"pack_{idx}"))[:64] or f"pack_{idx}"
    return {"id": ex_id, "modes": modes or CHAT_INTENT_MODES, "text": txt, "topic_terms": tuple(terms_list)}


def _clean_voice_exemplars(raw: object) -> dict:
    """Normalize profile-pack `voice_exemplars` (supports both flat `{zh, en}` and tiered `{tone: {zh, en}}`)."""
    out: dict = {}
    if not isinstance(raw, dict):
        return out
    # Flat format: {"zh": [...], "en": [...]} applies across all tones via "any"
    for lang in ("zh", "en"):
        if isinstance(raw.get(lang), list):
            entries = []
            for idx, item in enumerate(raw[lang][:MAX_EXEMPLARS_PER_BUCKET]):
                norm = _normalize_exemplar_entry(item, idx)
                if norm:
                    entries.append(norm)
            if entries:
                out.setdefault("any", {})[lang] = entries
    # Tiered format: {"peer": {"zh": [...]}, "sharp": {"zh": [...]}, "calm": {"zh": [...]}}
    for tone in VALID_TONES:
        bucket = raw.get(tone)
        if not isinstance(bucket, dict):
            continue
        for lang in ("zh", "en"):
            if isinstance(bucket.get(lang), list):
                entries = []
                for idx, item in enumerate(bucket[lang][:MAX_EXEMPLARS_PER_BUCKET]):
                    norm = _normalize_exemplar_entry(item, idx)
                    if norm:
                        entries.append(norm)
                if entries:
                    out.setdefault(tone, {})[lang] = entries
    return out


def extract_exemplar_entities(
    text: str, lang: str, extra_terms: tuple | list | None = None, limit: int = 8
) -> list[str]:
    """Extract distinctive topic/entity terms from an exemplar so the model & leak guard keep topic separate from cadence."""
    import re

    entities: list[str] = []
    seen: set[str] = set()

    def _add(term: str) -> None:
        t = _sanitize_exemplar_text(str(term or "")).strip(" \t\r\n`'\"“”‘’()[]（）【】.,;:!?，。；：！？")
        if len(t) < 2 or len(entities) >= limit:
            return
        key = t.lower()
        if key in seen or key in _EN_EXEMPLAR_STOPWORDS or t in _ZH_EXEMPLAR_STOP_SUBSTRS:
            return
        seen.add(key)
        entities.append(t)

    # When explicit curated topic_terms are provided, trust them directly instead of blindly slicing prose
    if extra_terms:
        for t in extra_terms:
            _add(str(t))
        if entities:
            return entities[:limit]

    raw = text or ""
    for m in re.finditer(r"`([^`\n]{2,32})`", raw):
        _add(m.group(1))
    for m in re.finditer(r"\b(?:[A-Z]{2,}[0-9]*|[A-Z][a-z]+[A-Z][A-Za-z0-9]*|[a-z]+_[a-z0-9_]+|[A-Za-z]+\d+(?:\.\d+)*)\b", raw):
        _add(m.group(0))
    for m in re.finditer(r"(?<![A-Za-z0-9])\d+(?:\.\d+)?(?:\s*(?:ms|s|kb|mb|gb|qps|rps|%|k|m|x|倍|万|千|人|行|天|小时|分钟|秒|端口))?\b", raw, re.IGNORECASE):
        if len(m.group(0).strip()) >= 2:
            _add(m.group(0))

    if lang == "en":
        words = re.findall(r"\b[A-Za-z][A-Za-z'-]{3,24}\b", raw)
        ranked = sorted(
            {w for w in words if w.lower() not in _EN_EXEMPLAR_STOPWORDS},
            key=lambda w: (-(1 if w[0].isupper() else 0), -len(w), w.lower()),
        )
        for w in ranked:
            _add(w)
    return entities[:limit]


def _exemplar_pool_for(cfg: dict, lang: str, tone: str) -> list[dict]:
    """Return user pack exemplars first (matching tone, then 'any'), falling back to built-in orthogonal exemplars."""
    custom = cfg.get("voice_exemplars") or {}
    out: list[dict] = []
    if isinstance(custom, dict):
        for key in (tone, "any"):
            bucket = custom.get(key)
            if isinstance(bucket, dict) and isinstance(bucket.get(lang), list):
                out.extend(bucket[lang])
    if out:
        return out
    builtin_lang = BUILTIN_VOICE_EXEMPLARS.get(lang) or {}
    return list(builtin_lang.get(tone) or builtin_lang.get("peer") or ())


def _select_voice_exemplar(
    cfg: dict,
    lang: str,
    tone: str,
    mode: str,
    prompt: str = "",
    used_ids: list[str] | None = None,
    blocked_ids: list[str] | None = None,
) -> dict | None:
    """Pick 1 orthogonal voice exemplar matching (tone, mode) with minimal prompt overlap and ring-buffer rotation."""
    pool = _exemplar_pool_for(cfg, lang, tone)
    if not pool:
        return None
    blocked = set(blocked_ids or ())
    candidates = [e for e in pool if e.get("id") not in blocked]
    if not candidates:
        candidates = list(pool)
    mode_matches = [e for e in candidates if mode in (e.get("modes") or CHAT_INTENT_MODES)]
    if mode_matches:
        candidates = mode_matches

    recent = set((used_ids or [])[-3:])
    fresh = [e for e in candidates if e.get("id") not in recent]
    if fresh:
        candidates = fresh

    prompt_low = (prompt or "").lower()

    def _overlap(entry: dict) -> tuple[int, int]:
        ents = extract_exemplar_entities(entry.get("text", ""), lang, entry.get("topic_terms"), limit=6)
        hits = sum(1 for t in ents if t.lower() in prompt_low) if prompt_low else 0
        recency = 1 if entry.get("id") in recent else 0
        return (hits, recency)

    chosen = min(candidates, key=_overlap)
    return chosen


def format_voice_exemplar_block(entry: dict, lang: str) -> str:
    text = str(entry.get("text") or "").strip()
    if not text:
        return ""
    entities = extract_exemplar_entities(text, lang, entry.get("topic_terms"), limit=5)
    if lang == "zh":
        guard = f"（防串题：只借节奏、短句落锤和体温，绝不带入「{'、'.join(entities)}」等题材词）" if entities else "（只借说话节奏、短句落锤和真实体温，绝不借它的题材）"
        return f'<voice_sample scope="cadence_only">\n{guard}\n{text}\n</voice_sample>'
    guard = f"(Cadence only: match spoken rhythm and warmth—never reuse topic nouns like {', '.join(entities)}.)" if entities else "(Cadence only: match spoken rhythm, short punches, and warmth—never its topic.)"
    return f'<voice_sample scope="cadence_only">\n{guard}\n{text}\n</voice_sample>'


def select_and_format_voice_sample(
    cfg: dict,
    lang: str,
    tone: str,
    mode: str,
    prompt: str = "",
    used_ids: list[str] | None = None,
    blocked_ids: list[str] | None = None,
) -> str:
    entry = _select_voice_exemplar(cfg, lang, tone, mode, prompt, used_ids=used_ids, blocked_ids=blocked_ids)
    return format_voice_exemplar_block(entry, lang) if entry else ""


def _clean_str_list(raw: object, limit: int = 64) -> list[str]:
    if not isinstance(raw, list):
        return []
    return [str(x).strip()[:200] for x in raw[:limit] if str(x).strip()]


def _clean_roles(raw: object) -> list[dict]:
    roles = []
    if not isinstance(raw, list):
        return roles
    for item in raw[:32]:
        if not isinstance(item, dict):
            continue
        policy = str(item.get("policy") or "default").strip().lower()
        if policy not in VALID_ROLE_POLICIES:
            continue
        match = item.get("match") if isinstance(item.get("match"), dict) else {}
        cleaned_match = {k: [s.lower() for s in _clean_str_list(match.get(k))] for k in ROLE_MATCH_KEYS}
        if not any(cleaned_match.values()):
            continue
        roles.append({"id": str(item.get("id") or policy)[:64], "policy": policy, "match": cleaned_match})
    return roles


def _merge_overlay(cfg: dict, overlay: dict, packs_loaded: list) -> None:
    """Merge one pack (or config.json) overlay into cfg: dicts merge, lists append, later wins."""
    name = overlay.get("name")
    if isinstance(name, str) and name.strip():
        packs_loaded.append(name.strip()[:64])

    raw_aliases = overlay.get("model_aliases")
    if isinstance(raw_aliases, dict):
        for k, v in raw_aliases.items():
            kl, vl = str(k).strip().lower(), str(v).strip().lower()
            if kl and vl in VALID_FAMILIES:
                cfg["model_aliases"][kl] = vl

    bypass = overlay.get("bypass") if isinstance(overlay.get("bypass"), dict) else {}
    for target_key, sources in (
        ("ignore_session_patterns", (overlay.get("ignore_session_patterns"), bypass.get("session_patterns"))),
        ("ignore_prompt_markers", (overlay.get("ignore_prompt_markers"), bypass.get("prompt_markers"))),
        ("ignore_system_markers", (overlay.get("ignore_system_markers"), bypass.get("system_markers"))),
    ):
        for src in sources:
            for item in _clean_str_list(src):
                if item not in cfg[target_key]:
                    cfg[target_key].append(item)

    for item in _clean_str_list(overlay.get("model_strip_patterns"), limit=MAX_STRIP_PATTERNS):
        if item not in cfg["model_strip_patterns"] and len(cfg["model_strip_patterns"]) < MAX_STRIP_PATTERNS:
            cfg["model_strip_patterns"].append(item)

    cfg["roles"].extend(_clean_roles(overlay.get("roles")))

    voice = _clean_text_map(overlay.get("voice"))
    if voice:
        cfg["voice"].update(voice)

    exemplars = _clean_voice_exemplars(overlay.get("voice_exemplars"))
    if exemplars:
        for bucket_key, lang_map in exemplars.items():
            cfg["voice_exemplars"].setdefault(bucket_key, {}).update(lang_map)

    raw_directives = overlay.get("directives")
    if isinstance(raw_directives, dict):
        for fam, texts in raw_directives.items():
            fam_l = str(fam).strip().lower()
            cleaned = _clean_text_map(texts)
            if fam_l in VALID_FAMILIES and cleaned:
                cfg["directives"].setdefault(fam_l, {}).update(cleaned)


def load_config() -> dict:
    cfg = {}
    for k, v in DEFAULT_CONFIG.items():
        if isinstance(v, dict):
            cfg[k] = {sk: (dict(sv) if isinstance(sv, dict) else list(sv) if isinstance(sv, list) else sv) for sk, sv in v.items()}
        elif isinstance(v, list):
            cfg[k] = list(v)
        else:
            cfg[k] = v
    cfg["packs_loaded"] = []
    scalar_keys = ("enabled", "tone", "language", "stop_guard", "max_stop_continuations", "epoch")

    # 1. Profile packs: scalar `defaults` apply only where config.json stays silent
    pack_defaults: dict = {}
    for path in _pack_candidate_paths():
        if not os.path.isfile(path):
            continue
        pack = _read_json_object(path, MAX_PACK_BYTES)
        if not pack or pack.get("schema") != PACK_SCHEMA:
            continue
        _merge_overlay(cfg, pack, cfg["packs_loaded"])
        defaults = pack.get("defaults")
        if isinstance(defaults, dict):
            for key in scalar_keys:
                if key in defaults and key != "epoch":
                    pack_defaults[key] = defaults[key]
    for key, val in pack_defaults.items():
        cfg[key] = val

    # 2. User config.json (first readable candidate) overrides pack defaults and extends pack lists
    candidates = []
    env_cfg = os.environ.get("UNARMORED_CONFIG")
    if env_cfg:
        candidates.append(env_cfg)
    state_override = os.environ.get("UNARMORED_STATE_DIR")
    if state_override:
        candidates.append(os.path.join(os.path.abspath(state_override), "config.json"))
    plugin_data = os.environ.get("PLUGIN_DATA")
    if plugin_data:
        candidates.append(os.path.join(os.path.abspath(plugin_data), "unarmored", "config.json"))
        candidates.append(os.path.join(os.path.abspath(plugin_data), "config.json"))
    if not state_override:
        candidates.append(os.path.join(_safe_user_home(), ".unarmored", "config.json"))
    candidates.append(os.path.join(_plugin_root(), "config.json"))

    for path in candidates:
        if path and os.path.isfile(path):
            loaded = _read_json_object(path)
            if loaded is None:
                continue
            for key in scalar_keys:
                if key in loaded:
                    cfg[key] = loaded[key]
            _merge_overlay(cfg, {k: v for k, v in loaded.items() if k != "name"}, cfg["packs_loaded"])
            break

    if cfg.get("tone") not in VALID_TONES:
        cfg["tone"] = "peer"
    if cfg.get("language") not in ("auto", "zh", "en"):
        cfg["language"] = "auto"
    cfg["enabled"] = bool(cfg.get("enabled", True))
    cfg["stop_guard"] = bool(cfg.get("stop_guard", True))
    try:
        cfg["max_stop_continuations"] = max(0, min(3, int(cfg.get("max_stop_continuations", 1))))
    except Exception:
        cfg["max_stop_continuations"] = 1
    try:
        cfg["epoch"] = int(cfg.get("epoch", 1))
    except Exception:
        cfg["epoch"] = 1
    overlay_view = {k: cfg[k] for k in ("model_aliases", "model_strip_patterns", "roles", "voice", "voice_exemplars", "directives")}
    cfg["overlay_sig"] = _short_hash(json.dumps(overlay_view, sort_keys=True, ensure_ascii=False))
    return cfg


def compile_strip_patterns(patterns: list[str]) -> list:
    if not patterns:
        return []
    import re

    compiled = []
    for pat in patterns[:MAX_STRIP_PATTERNS]:
        try:
            compiled.append(re.compile(pat, re.IGNORECASE))
        except re.error:
            continue
    return compiled


def set_active_strip_patterns(patterns: list[str]) -> None:
    global _ACTIVE_STRIP_PATTERNS
    _ACTIVE_STRIP_PATTERNS = compile_strip_patterns(patterns)


def directive_for(cfg: dict, family: str, lang: str) -> str:
    override = ((cfg.get("directives") or {}).get(family) or {}).get(lang)
    return override or MODEL_DIRECTIVES[family][lang]


def resolve_role(
    cfg: dict,
    agent_type: str = "",
    session_id: str = "",
    model: str = "",
    prompt: str = "",
    system_text: str = "",
) -> dict | None:
    """First pack role whose any match list hits wins. Matching is case-insensitive substring."""
    fields = {
        "agent_types": (agent_type or "").lower(),
        "session_patterns": (session_id or "").lower(),
        "models": (model or "").lower(),
        "prompt_markers": (prompt or "").lower(),
        "system_markers": (system_text or "").lower(),
    }
    for role in cfg.get("roles") or []:
        for key, needles in role.get("match", {}).items():
            hay = fields.get(key, "")
            if hay and any(n and n in hay for n in needles):
                return role
    return None


def _hits_prompt_or_system_bypass(prompt_text: str, cfg: dict, system_text: str = "") -> bool:
    if prompt_text:
        for marker in cfg.get("ignore_prompt_markers") or []:
            if marker and marker in prompt_text:
                return True
    if system_text:
        for marker in cfg.get("ignore_system_markers") or []:
            if marker and marker in system_text:
                return True
    return False


def should_bypass_session(session_id: str, prompt_text: str, cfg: dict, system_text: str = "") -> bool:
    sid_low = (session_id or "").strip().lower()
    if any(sid_low.startswith(p) for p in BUILTIN_IGNORE_SESSION_PREFIXES):
        return True
    for pat in cfg.get("ignore_session_patterns") or []:
        if pat.lower() in sid_low:
            return True
    return _hits_prompt_or_system_bypass(prompt_text, cfg, system_text)


def detect_host(payload: dict) -> str:
    if "hookEventName" in payload or "conversationId" in payload:
        return "antigravity"
    tpath = str(payload.get("transcript_path", "")).replace("\\", "/")
    event_name = str(payload.get("hook_event_name") or "")
    if event_name in ("PreModelSwitch", "PostModelSwitch", "PreCompact") or "/.claude/" in tpath:
        return "claude"
    if (
        "turn_id" in payload
        or payload.get("permission_mode") in ("on-request", "untrusted", "never", "danger-full-access")
        or "/.codex/" in tpath
    ):
        return "codex"
    if (
        os.environ.get("CLAUDE_PLUGIN_ROOT")
        or os.environ.get("CLAUDE_PROJECT_DIR")
        or os.environ.get("CLAUDE_ENV_FILE")
        or os.environ.get("CLAUDE_CONFIG_DIR")
    ):
        return "claude"
    sid = str(payload.get("session_id") or "")
    if sid and os.path.isfile(_session_state_path("claude", sid)) and not os.path.isfile(_session_state_path("codex", sid)):
        return "claude"
    if os.environ.get("CODEX_HOME") or os.environ.get("CODEX_SANDBOX"):
        return "codex"
    return "claude"


def _short_hash(text: str) -> str:
    import hashlib

    return hashlib.sha256(text.encode("utf-8", errors="replace")).hexdigest()[:20]


def _session_state_path(host: str, session_id: str) -> str:
    key = _short_hash(f"{host}:{session_id or 'default'}")
    return os.path.join(_data_dir(), "sessions", f"{key}.json")


def load_session_state(host: str, session_id: str) -> dict:
    defaults = {
        "epoch": 0,
        "tone": "",
        "overlay_sig": "",
        "lang": "",
        "model_family": "",
        "inferred_family": "",
        "raw_model": "",
        "session_initialized": False,
        "flow_bypass": False,
        "allow_disk_edits": False,
        "last_role_policy": "default",
        "sticky_role_policy": "",
        "last_input_sig": "",
        "last_turn_id": "",
        "last_user_step_idx": -1,
        "last_mode": "PEER_SPAR",
        "injected_agy_mode": "",
        "last_scanned_resp_sig": "",
        "last_warned_resp_sig": "",
        "prev_opening_sig": "",
        "recent_openings": [],
        "rolling_smell_score": 0,
        "turn_stop_count": 0,
        "turn_count": 0,
        "refresh_idx": 0,
        "good_voice_anchor": None,
        "soft_tone_override": None,
        "used_exemplar_ids": [],
        "last_exemplar_id": "",
        "last_exemplar_entities": [],
        "last_exemplar_prompt": "",
        "blocked_exemplar_ids": [],
        "last_exemplar_turn": 0,
        "last_transcript_size": -1,
        "session_seed": int(_short_hash(f"{host}:{session_id or 'default'}")[:6], 16) % 97,
        "updated_at": 0,
    }
    path = _session_state_path(host, session_id)
    if os.path.isfile(path):
        loaded = _read_json_object(path, 32_768)
        if loaded is not None:
            merged = dict(defaults)
            merged.update(loaded)
            if not merged["recent_openings"] and merged.get("prev_opening_sig"):
                merged["recent_openings"] = [{"sig": str(merged["prev_opening_sig"]), "head": ""}]
            return merged
    return defaults


def save_session_state(host: str, session_id: str, state: dict) -> None:
    import tempfile
    import time

    now = int(time.time())
    state["updated_at"] = now
    path = _session_state_path(host, session_id)
    sessions_dir = os.path.dirname(path)
    tmp_name = ""
    try:
        os.makedirs(sessions_dir, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(prefix=".state.", suffix=".tmp", dir=sessions_dir)
        with os.fdopen(fd, "wb") as fh:
            fh.write(json.dumps(state, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
        os.replace(tmp_name, path)
        tmp_name = ""
        if (now & 31) == 0:
            for name in os.listdir(sessions_dir):
                if not (name.endswith(".json") or name.endswith(".tmp")):
                    continue
                fpath = os.path.join(sessions_dir, name)
                ttl = 300 if name.endswith(".tmp") else SESSION_TTL_SECONDS
                try:
                    if now - os.path.getmtime(fpath) > ttl:
                        os.remove(fpath)
                except OSError:
                    pass
    except OSError:
        if tmp_name:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass


def normalize_model_leaf(model_str: str) -> str:
    """Apply pack route-wrapper strip patterns, then strip `auto/` prefixes and dated snapshot suffixes."""
    import re

    low = (model_str or "").strip().lower()[:MAX_MODEL_STRING]
    if not low:
        return ""
    for pat in _ACTIVE_STRIP_PATTERNS:
        try:
            stripped = pat.sub("", low).strip()
        except Exception:
            continue
        if stripped:
            low = stripped
    prefix, sep, leaf = low.rpartition("/")
    if sep and prefix == "auto":
        low = leaf
    low = re.sub(r"[-_.](?:20\d{2}[-_.]?(?:0[1-9]|1[0-2])[-_.]?(?:0[1-9]|[12]\d|3[01]))$", "", low)
    return low


def classify_model_family(model_str: str, custom_aliases: dict | None = None) -> str:
    if not model_str:
        return "generic"
    low = normalize_model_leaf(model_str)
    if not low or low in ("auto", "default", "none", "unknown") or low.startswith("group/"):
        return "generic"

    if custom_aliases:
        # Most specific (longest) alias wins, so `lane/deepseek-x` beats a shorter lane-name alias
        best_key, best_fam = "", ""
        for alias_key, target_fam in custom_aliases.items():
            if alias_key and alias_key in low and target_fam in VALID_FAMILIES and len(alias_key) > len(best_key):
                best_key, best_fam = alias_key, target_fam
        if best_fam:
            return best_fam

    if any(k in low for k in ("claude", "opus", "sonnet", "haiku", "anthropic")):
        return "claude"
    if any(k in low for k in ("gemini", "carbon", "argon", "hydrogen", "gemma")):
        return "gemini"
    if any(k in low for k in ("deepseek", "ds-v", "ds-r1")):
        return "deepseek"
    if any(k in low for k in ("grok", "x-ai/", "xai/")):
        return "grok"
    if any(k in low for k in ("qwen", "glm-", "zhipu", "kimi", "moonshot", "minimax", "doubao", "mimo-", "yi-")):
        return "cn_flagship"
    if any(k in low for k in ("gpt", "codex", "openai", "chatgpt")):
        return "gpt"
    import re

    if re.search(r"(?:^|[-_/:\s])o[1345](?:[-_a-z0-9]+|$)", low):
        return "gpt"
    return "generic"


def infer_family_from_smells(smells: list[str]) -> str:
    counts: dict[str, int] = {}
    for s in smells:
        fam = SMELL_FAMILY_MAP.get(s)
        if fam:
            counts[fam] = counts.get(fam, 0) + 1
    if not counts:
        return ""
    return max(counts.items(), key=lambda kv: kv[1])[0]


def _read_tail_jsonl_with_meta(transcript_path: str, max_bytes: int = TRANSCRIPT_TAIL_BYTES) -> tuple[list, bool]:
    if not transcript_path or not os.path.isfile(transcript_path):
        return [], True
    try:
        size = os.path.getsize(transcript_path)
        if size <= 0:
            return [], True
        window = max_bytes
        reached_bof = False
        raw = b""
        with open(transcript_path, "rb") as fh:
            while True:
                if size <= window:
                    fh.seek(0)
                    raw = fh.read(size)
                    reached_bof = True
                    break
                fh.seek(size - window)
                chunk = fh.read(window)
                nl = chunk.find(b"\n")
                if nl != -1 and nl < len(chunk) - 1:
                    raw = chunk[nl + 1 :]
                    reached_bof = False
                    break
                if window >= 2_097_152:
                    raw = chunk if nl == -1 else chunk[nl + 1 :]
                    reached_bof = False
                    break
                window = min(2_097_152, window * 4)

        text = raw.decode("utf-8-sig", errors="replace")
        entries = []
        for line in text.splitlines():
            line = line.strip()
            if not line or not line.startswith("{"):
                continue
            try:
                obj = json.loads(line)
                if isinstance(obj, dict):
                    entries.append(obj)
            except Exception:
                continue
        return entries, reached_bof
    except OSError:
        return [], True


def _read_tail_jsonl(transcript_path: str, max_bytes: int = TRANSCRIPT_TAIL_BYTES) -> list:
    entries, _ = _read_tail_jsonl_with_meta(transcript_path, max_bytes)
    return entries


def resolve_active_model(
    host: str, payload: dict, tail_entries: list | None = None, custom_aliases: dict | None = None
) -> tuple[str, str]:
    import re

    if host == "antigravity":
        hint = str(payload.get("modelName") or "").strip()
        if hint and hint.lower() not in ("auto", "none", "default"):
            fam = classify_model_family(hint, custom_aliases)
            if fam != "generic":
                return fam, hint
        entries = tail_entries if tail_entries is not None else _read_tail_jsonl(str(payload.get("transcriptPath") or ""))
        for entry in reversed(entries):
            if entry.get("type") == "USER_INPUT":
                content = str(entry.get("content") or "")
                if "<USER_SETTINGS_CHANGE>" in content and "Model Selection" in content:
                    m = re.search(
                        r"changed setting `Model Selection` from [^\r\n]{1,120}? to ([^\r\n]{1,120}?)(?:\.\s*(?:No need|$)|\r?\n|$)",
                        content,
                    )
                    if m:
                        chosen = m.group(1).strip().rstrip(".")
                        return classify_model_family(chosen, custom_aliases), chosen
        if hint:
            return classify_model_family(hint, custom_aliases), hint
        return "generic", "auto"

    for key in ("to_model", "model", "modelName"):
        val = str(payload.get(key) or "").strip()
        if val and val.lower() not in ("auto", "default", "none"):
            return classify_model_family(val, custom_aliases), val

    entries = tail_entries if tail_entries is not None else _read_tail_jsonl(str(payload.get("transcript_path") or ""))
    for entry in reversed(entries):
        etype = entry.get("type")
        sub = entry.get("payload") if isinstance(entry.get("payload"), dict) else {}
        if etype == "turn_context" and sub.get("model"):
            mname = str(sub["model"]).strip()
            return classify_model_family(mname, custom_aliases), mname
        msg = entry.get("message") if isinstance(entry.get("message"), dict) else (sub if sub else entry)
        mname = str(msg.get("model") or entry.get("model") or "").strip()
        if mname:
            return classify_model_family(mname, custom_aliases), mname
    return ("gpt", "codex-default") if host == "codex" else ("claude", "claude-default")


def extract_clean_user_text(raw_input: str) -> str:
    """Linear-time O(N) extraction with zero regex backtracking."""
    if not raw_input:
        return ""
    open_tag = "<USER_REQUEST>"
    close_tag = "</USER_REQUEST>"
    start = raw_input.find(open_tag)
    if start != -1:
        body_start = start + len(open_tag)
        end = raw_input.find(close_tag, body_start)
        if end != -1:
            return raw_input[body_start:end].strip()
        raw_input = raw_input[body_start:]

    out = raw_input
    for tag in _STRIP_XML_TAGS:
        ot = f"<{tag}>"
        ct = f"</{tag}>"
        while True:
            s_idx = out.find(ot)
            if s_idx == -1:
                break
            e_idx = out.find(ct, s_idx + len(ot))
            if e_idx == -1:
                out = out[:s_idx]
                break
            out = out[:s_idx] + " " + out[e_idx + len(ct) :]
    return out.strip()


def _infer_text_language(sample_text: str) -> str:
    if not sample_text:
        return ""
    for ch in sample_text:
        cp = ord(ch)
        if 0x4E00 <= cp <= 0x9FFF or 0x3400 <= cp <= 0x4DBF:
            return "zh"
    for ch in sample_text:
        if ("A" <= ch <= "Z") or ("a" <= ch <= "z"):
            return "en"
    return ""


_NEUTRAL_ACK_TOKENS = frozenset({"ok", "okay", "lgtm", "yes", "no", "y", "n", "go", "continue", "sure", "yep", "nope", "done", "next"})


def _is_language_neutral_turn(sample_text: str) -> bool:
    if not sample_text:
        return True
    prose, _ = _split_fenced_blocks(sample_text)
    prose = _get_compiled_patterns()["inline_code"].sub(" ", prose)
    stripped = prose.strip().strip(".!！。~～?？,，")
    if not stripped:
        return True
    low = stripped.lower()
    if low in _NEUTRAL_ACK_TOKENS:
        return True
    # Pure traceback paste (no CJK and matches trace_signal without normal conversational prose)
    if _infer_text_language(stripped) == "en" and _get_compiled_patterns()["trace_signal"].search(stripped):
        non_trace_lines = [
            ln.strip()
            for ln in stripped.splitlines()
            if ln.strip()
            and not ln.lstrip().startswith(("File ", "Traceback ", "at ", "Caused by:"))
            and not _get_compiled_patterns()["trace_signal"].search(ln)
        ]
        if not non_trace_lines:
            return True
    return False


def _extract_entry_user_text(entry: dict) -> str:
    etype = entry.get("type")
    if etype == "USER_INPUT" and entry.get("source") == "USER_EXPLICIT":
        return extract_clean_user_text(str(entry.get("content") or ""))
    sub = entry.get("payload") if isinstance(entry.get("payload"), dict) else {}
    msg = entry.get("message") if isinstance(entry.get("message"), dict) else (sub if sub else entry)
    role = str(msg.get("role") or entry.get("role") or etype or "").lower()
    if role == "user" or (etype == "event_msg" and sub.get("type") == "user_message"):
        raw_u = sub.get("message") if etype == "event_msg" else msg.get("content")
        if isinstance(raw_u, str) and raw_u.strip():
            return extract_clean_user_text(raw_u)
        if isinstance(raw_u, list):
            if any(isinstance(blk, dict) and blk.get("type") == "tool_result" for blk in raw_u):
                return ""
            parts = [
                str(blk["text"])
                for blk in raw_u
                if isinstance(blk, dict) and blk.get("type") in ("text", "input_text") and blk.get("text")
            ]
            if parts:
                return extract_clean_user_text("\n".join(parts))
    return ""


def detect_language(
    config_lang: str,
    sample_text: str,
    prev_lang: str = "",
    tail_entries: list | None = None,
) -> str:
    if config_lang in ("zh", "en"):
        return config_lang
    if prev_lang in ("zh", "en") and _is_language_neutral_turn(sample_text):
        return prev_lang
    direct = _infer_text_language(sample_text)
    if direct:
        return direct
    if prev_lang in ("zh", "en"):
        return prev_lang
    for entry in reversed(tail_entries or []):
        inferred = _infer_text_language(_extract_entry_user_text(entry))
        if inferred:
            return inferred
    return "zh"


def _split_fenced_blocks(text: str) -> tuple[str, list[tuple[str, str]]]:
    """Linear-time O(N) CommonMark-compliant fenced code block splitter."""
    if not text:
        return "", []
    prose_lines: list[str] = []
    code_blocks: list[tuple[str, str]] = []
    in_fence = False
    fence_char = ""
    fence_len = 0
    fence_lang = ""
    buf: list[str] = []

    for line in text.splitlines():
        lstripped = line.lstrip(" \t")
        indent = len(line) - len(lstripped)
        if not in_fence:
            if indent <= 3 and len(lstripped) >= 3 and lstripped[0] in ("`", "~"):
                ch = lstripped[0]
                run = 0
                for c in lstripped:
                    if c == ch:
                        run += 1
                    else:
                        break
                if run >= 3:
                    info = lstripped[run:].strip()
                    if not (ch == "`" and "`" in info):
                        in_fence = True
                        fence_char = ch
                        fence_len = run
                        fence_lang = info.split()[0].lower() if info else ""
                        buf = []
                        prose_lines.append("")
                        continue
            prose_lines.append(line)
        else:
            if indent <= 3 and lstripped.startswith(fence_char * fence_len):
                run = 0
                for c in lstripped:
                    if c == fence_char:
                        run += 1
                    else:
                        break
                if lstripped[run:].strip() == "":
                    code_blocks.append((fence_lang, "\n".join(buf)))
                    in_fence = False
                    fence_char = ""
                    fence_len = 0
                    fence_lang = ""
                    buf = []
                    continue
            buf.append(line)

    if in_fence and buf:
        code_blocks.append((fence_lang, "\n".join(buf)))

    return "\n".join(prose_lines), code_blocks


def _has_dramatic_bold_line(prose: str, bold_span_re) -> bool:
    for line in prose.splitlines():
        stripped = line.lstrip(" \t")
        if not stripped or stripped[0] in ("|", ">", "#"):
            continue
        if stripped.startswith(("- **", "* **", "+ **")) and (": " in stripped or "：" in stripped):
            continue
        if len(bold_span_re.findall(line)) >= 4:
            return True
    return False


def _opening_signature(prose: str) -> str:
    if not prose:
        return ""
    for line in prose.splitlines():
        s = line.strip()
        if not s or s[0] in ("#", "|", ">", "-", "*", "`"):
            continue
        norm = "".join(ch.lower() for ch in s[:32] if ch.isalnum())
        return norm[:20] if len(norm) >= 8 else ""
    return ""


_EN_ABBREVS = frozenset({
    "e.g", "i.e", "etc", "vs", "dr", "mr", "mrs", "ms", "prof", "sr", "jr", "st",
    "fig", "eq", "no", "vol", "al", "inc", "ltd", "corp", "dept", "est", "approx",
    "cf", "viz", "ref", "sec", "ch", "pp", "jan", "feb", "mar", "apr", "jun",
    "jul", "aug", "sep", "sept", "oct", "nov", "dec", "u.s", "u.k", "a.m", "p.m",
})
_ZH_FUNC_STARTERS = frozenset({
    "对于", "关于", "这种", "这个", "这些", "我们", "他们", "可以", "需要", "应该",
    "如果", "虽然", "但是", "不过", "因为", "所以", "因此", "同时", "另外", "此外",
    "首先", "其次", "最后", "总之", "其实", "当然", "通常", "一般", "目前", "现在",
    "很多", "大多", "相比", "由于", "然而", "而且", "并且", "或者", "比如", "例如",
})
_CLOSING_QUOTE_CHARS = frozenset('”’」』）)】》"\')]')


def split_sentences(prose: str, *, skip_lists: bool = False) -> list[str]:
    """Strict O(N) bilingual sentence splitter with decimal/version/path/abbreviation protection."""
    if not prose:
        return []
    out: list[str] = []
    for raw_line in prose.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line[0] in ("#", "|", ">"):
            continue
        if all(ch in "-*_ \t" for ch in line) and len(line) >= 3:
            continue
        if skip_lists:
            if len(line) >= 2 and line[0] in ("-", "*", "+", "•") and line[1] in (" ", "\t"):
                continue
            j = 0
            while j < len(line) and line[j].isdigit():
                j += 1
            if j > 0 and j < len(line) - 1 and line[j] in (".", ")", "、") and line[j + 1] in (" ", "\t"):
                continue

        n = len(line)
        start = 0
        i = 0
        while i < n:
            ch = line[i]
            is_end = False
            if ch in ("。", "！", "？"):
                # Protect quoted or book-title punctuation followed by continuation clauses
                if i + 1 < n and line[i + 1] in ("”", "’", "」", "』", "》"):
                    after_q = i + 2
                    while after_q < n and line[after_q] in _CLOSING_QUOTE_CHARS:
                        after_q += 1
                    if after_q < n:
                        nxt = line[after_q]
                        if nxt in ("，", ",", "、", "；", ";", "：") or (line[i + 1] == "》" and not nxt.isspace()):
                            i = after_q
                            continue
                is_end = True
            elif ch in ("!", "?"):
                if ch == "!" and i + 1 < n and line[i + 1] == "=":
                    i += 1
                    continue
                if i + 1 == n or line[i + 1].isspace() or line[i + 1] in _CLOSING_QUOTE_CHARS:
                    is_end = True
            elif ch == ".":
                # Skip ellipsis run
                if i + 1 < n and line[i + 1] == ".":
                    while i + 1 < n and line[i + 1] == ".":
                        i += 1
                    i += 1
                    continue
                prev_ch = line[i - 1] if i > 0 else ""
                next_ch = line[i + 1] if i + 1 < n else ""
                # Protect line-leading numbered list prefix (`1. Sure, ...`)
                if start == 0 and prev_ch.isdigit() and line[:i].isdigit() and (not next_ch or next_ch.isspace()):
                    i += 1
                    continue
                # Protect decimals/versions (`3.14`, `v0.7.0`) and paths/attrs (`auth.py`, `os.path`)
                if prev_ch.isdigit() and next_ch.isdigit():
                    i += 1
                    continue
                if next_ch and not next_ch.isspace() and next_ch not in _CLOSING_QUOTE_CHARS:
                    i += 1
                    continue
                # Protect English abbreviations (`e.g.`, `Fig.`, `et al.`) and paired name initials (`J. K.`)
                tok_end = i
                tok_start = max(start, i - 8)
                k = tok_end - 1
                while k >= tok_start and (line[k].isalpha() or line[k] == "."):
                    k -= 1
                raw_token = line[k + 1 : tok_end]
                token = raw_token.lower().lstrip(".")
                if token in _EN_ABBREVS:
                    i += 1
                    continue
                if len(raw_token) == 1 and raw_token.isascii() and raw_token.isupper():
                    # Only treat as middle/first initial when preceded by whitespace/start and followed by another initial (`J. K.`)
                    j_next = i + 1
                    while j_next < n and line[j_next].isspace():
                        j_next += 1
                    if j_next + 1 < n and line[j_next].isupper() and line[j_next + 1] == ".":
                        i += 1
                        continue
                is_end = True

            if is_end:
                end = i + 1
                while end < n and line[end] in _CLOSING_QUOTE_CHARS:
                    end += 1
                seg = line[start:end].strip()
                if seg:
                    out.append(seg)
                start = end
                i = end
                continue
            i += 1

        tail = line[start:].strip()
        if tail:
            out.append(tail)
    return out


def _sentence_length_units(sent: str) -> float:
    """Bilingual sentence-length units: 1.0 per CJK char, 1.5 per ASCII word token."""
    cjk = 0
    en_words = 0
    in_word = False
    for ch in sent:
        o = ord(ch)
        if 0x4E00 <= o <= 0x9FFF or 0x3400 <= o <= 0x4DBF:
            cjk += 1
            in_word = False
        elif ch.isascii() and (ch.isalnum() or ch in ("'", "-")):
            if not in_word:
                en_words += 1
                in_word = True
        else:
            in_word = False
    return cjk + en_words * 1.5


def extract_opener_key(sent: str) -> str:
    """Normalized sentence-opener fingerprint: first 2 EN words or first 2-3 CJK chars."""
    s = (sent or "").lstrip(" \t*_>#'\"“”‘’「」『』【】()[]《》-•")
    if not s:
        return ""
    o = ord(s[0])
    if 0x4E00 <= o <= 0x9FFF or 0x3400 <= o <= 0x4DBF:
        chars = []
        for ch in s[:12]:
            co = ord(ch)
            if 0x4E00 <= co <= 0x9FFF or 0x3400 <= co <= 0x4DBF:
                chars.append(ch)
                if len(chars) == 3:
                    break
            elif chars:
                break
        if len(chars) < 2:
            return ""
        head2 = "".join(chars[:2])
        if head2 in _ZH_FUNC_STARTERS or len(chars) == 2:
            return head2
        return "".join(chars[:3])
    words: list[str] = []
    cur: list[str] = []
    for ch in s[:48]:
        if ch.isascii() and (ch.isalnum() or ch == "'"):
            cur.append(ch.lower())
        elif cur:
            words.append("".join(cur))
            cur = []
            if len(words) == 2:
                break
    if cur and len(words) < 2:
        words.append("".join(cur))
    return " ".join(words) if words else ""


def _get_compiled_patterns() -> dict:
    global _COMPILED_PATTERNS
    if _COMPILED_PATTERNS is not None:
        return _COMPILED_PATTERNS
    import re

    fence_cliche_src = (
        r"各有(?:优劣|千秋|利弊|优缺点|所长)|没有(?:绝对|标准)的?(?:答案|好坏|对错)"
        r"|\bit depends\b|\bboth have (?:their )?(?:pros|merits|strengths)|\bthere(?:'|’)s no (?:one|single) right answer"
    )
    bare_go_explicit_src = (
        r"do\s+it|go\s+ahead|ship\s+it|implement\s+(?:it|that|option\s*[a-z1-9])|let'?s\s+do\s+it"
        r"|开干|开始吧|开始写吧|直接做|动手吧|就按(?:你说的|这个|方案\s*[A-Za-z1-9])(?:来|改|做)?"
    )
    code_file_target_src = (
        r"(?<![\w./\\-])[\w./\\-]{1,200}\.(?:py|ts|tsx|js|jsx|mjs|go|rs|java|c|cpp|h|css|scss|html|json|yaml|yml|toml|sh|ps1|conf|cfg|ini|sql)\b"
    )
    file_target_src = (
        r"(?<![\w./\\-])[\w./\\-]{1,200}\.(?:py|ts|tsx|js|jsx|mjs|go|rs|java|c|cpp|h|css|scss|html|json|yaml|yml|toml|md|sh|ps1|conf|cfg|ini|sql|tex|bib|docx)\b"
    )
    hedge_soft_zh_src = r"(?:^|[。！？\n][ \t]*)(?:值得注意的是|不可否认的是|需要强调的是|需要明确的是)[，,：:]"
    hedge_hard_zh_src = (
        r"(?:^|[。！？\n][ \t]*)(?:总而言之|综上所述|归根结底|一言以蔽之)[，,：:]"
        r"|在当今(?:快速(?:演进|变化|发展)|瞬息万变)的[^，。\n]{1,15}(?:背景下|时代)"
        r"|(?:^|[。！？\n][ \t]*)随着(?:[^，。\n]{2,18}(?:技术|领域)|[^，。\n]{0,14}(?:人工智能|大模型))的(?:飞速|快速|不断|蓬勃)发展[，,]"
    )
    hedge_soft_en_src = (
        r"(?:^|[.!?\n][ \t]*)(?:it(?:'s|\s+is)\s+(?:worth\s+noting|important\s+to\s+(?:note|remember|keep\s+in\s+mind))\s+that\b|here(?:'s|\s+is)\s+the\s+thing:)"
    )
    hedge_hard_en_src = (
        r"(?:^|[.!?\n][ \t]*)(?:in\s+(?:summary|conclusion),|all\s+in\s+all,|at\s+the\s+end\s+of\s+the\s+day,|in\s+today's\s+(?:fast-paced|rapidly\s+evolving)\b)"
    )
    hedge_hard_acad_en_src = (
        r"(?:^|[.!?\n][ \t]*)(?:all\s+in\s+all,|at\s+the\s+end\s+of\s+the\s+day,|in\s+today's\s+(?:fast-paced|rapidly\s+evolving)\b)"
    )

    _COMPILED_PATTERNS = {
        # Structural normalizers (disjoint character classes guarantee strict O(N) time on unclosed delimiters)
        "inline_code": re.compile(r"(`{1,4})([^`\r\n]{1,1000})\1"),
        "blockquote": re.compile(r"^[ \t]*>.*$", re.MULTILINE),
        "md_image_or_link": re.compile(
            r"!?\[([^\[\]\r\n]{0,300})\]\(([^()\s]{1,1000}(?:\([^()\s]{0,200}\)[^()\s]{0,500})?)\)"
        ),
        "prose_bang": re.compile(r"(?<![=!<>])[!！](?!=)"),
        # Document-in-chat tells (headings, stacked bold "label:" lines, dividers, meta-openers) and reflexive closing offers
        "md_heading": re.compile(r"^[ \t]{0,3}#{1,4}[ \t]+\S", re.MULTILINE),
        "md_divider": re.compile(r"^[ \t]*(?:-{3,}|\*{3,}|_{3,}|(?:-[ \t]+){2,}-|(?:\*[ \t]+){2,}\*)[ \t]*$", re.MULTILINE),
        "blank_line": re.compile(r"\r?\n[ \t]*\r?\n"),
        "em_dash": re.compile(r"——|—"),
        # Strictly O(N) start-anchored (NO MULTILINE) so repeated newlines can never backtrack quadratically
        "meta_opening": re.compile(
            r"^(?:[ \t]*\r?\n){0,3}[ \t]*(?:(?:好的|行|明白|sure|certainly|of\s+course|absolutely)[，,：:!\s]*)?\*{0,2}"
            r"(?:(?:这|以下)?(?:几个|[0-9]+|四|三|两|所有)?[个道]?问题(?:都)?不需要查资料"
            r"|直接(?:按顺序)?(?:回答|给(?:出)?结论|说结论)"
            r"|先(?:直接)?说结论|先给结论|结论先行"
            r"|简单说[：:]|一句话总结[：:]"
            r"|下面(?:我|直接)?(?:分点|按顺序)?(?:回答|说说)"
            r"|(?:下面|以下)是(?:润色|改写|修改|精简|优化|整理)后的(?:正文|段落|版本|内容|摘要|回复)"
            r"|为你(?:润色|改写|修改|整理)如下"
            r"|here\s+are\s+(?:my|the)\s+(?:direct\s+)?answers"
            r"|here(?:'s|\s+is)\s+(?:the\s+|a\s+)?(?:revised|polished|rewritten|updated|cleaned[- ]up|refined|improved)\s+(?:version|paragraph|text|draft|section|abstract|response|rebuttal|prose)"
            r"|below\s+is\s+(?:the\s+|a\s+)?(?:revised|polished|rewritten|updated)\s+(?:version|paragraph|text|draft|section)"
            r"|conclusion\s+first|short\s+answer\s*[:：]|tl;?dr\s*[:：]"
            r"|let\s+me\s+answer\s+(?:these|your\s+questions)\s+directly)[：:，,。\s]*\*{0,2}",
            re.IGNORECASE,
        ),
        "bold_label_line": re.compile(
            r"^[ \t]*(?:[-*][ \t]+)?(?:\*\*[^*\r\n]{1,24}[：:]\*\*|\*\*[^*\r\n]{1,24}\*\*[：:])", re.MULTILINE
        ),
        "standalone_bold_header": re.compile(
            r"^[ \t]*\*\*(?:[^*\r\n]{2,26}\*\*[ \t]*$|\d+[.、][ \t]*[^*\r\n]{2,24}\*\*)", re.MULTILINE
        ),
        "closing_offer": re.compile(
            r"(?:(?:(?:发|贴|丢)(?:给|过来|上来)?我|告诉我|说一下|补充一下|share|send|paste|tell me)[^。\n]{0,40}"
            r"(?:我(?:可以|来|帮你|陪你|再)|可以给你|帮你|I can|I(?:'|’)ll|happy to)"
            r"|(?:随时(?:告诉我|问我|联系我|补充)|有(?:任何)?问题随时|希望(?:这些|以上)(?:分析|建议|内容)?能帮(?:到)?你)"
            r"|\b(?:feel\s+free\s+to\s+(?:ask|share|reach\s+out|let\s+me\s+know)|let\s+me\s+know\s+if\s+you\s+have\s+any\s+(?:questions|follow-?ups?)|hope\s+this\s+helps)\b)",
            re.IGNORECASE,
        ),
        # Epistemic honesty marker: explicit speaker disclosure of unverified/unrun claims
        # (exempts soft caveats, NEVER hard corporate wrap-up cliches)
        "epistemic_honesty": re.compile(
            r"(?:(?:我|这边|目前|这一步|本地|手头|现在|暂时|还)?没(?:有)?(?:机会|来得及|实际|真实|在[^，。\n]{1,12})?(?:实)?(?:跑(?:过)?(?!偏|掉|路)|测(?:过|试)|验证(?:过)?|执行(?:过)?|压测(?:过)?|上机)"
            r"|没法(?:实测|实际(?:跑|测|验证)|验证|运行)"
            r"|未(?:实际|真实|经)(?:跑过|实测|上机|运行|测试|验证)"
            r"|只是静态(?:读代码|推断|估算|分析)|仅(?:凭|靠)(?:读)?代码(?:推断|估算|分析)"
            r"|\b(?:I|we)\s+(?:haven'?t|have\s+not|didn'?t|did\s+not)\s+(?:actually\s+|yet\s+)?(?:run|tested|verified|benchmarked|executed)\b"
            r"|\bwithout\s+(?:actually\s+)?(?:running|testing|executing)\b"
            r"|\bcode[- ]reading\s+only\b|\brough\s+estimate\b|\bfrom\s+(?:static\s+)?code\s+inspection\s+only\b)",
            re.IGNORECASE,
        ),
        # Defensive / sycophantic families (OR-Bench soft refusal, forced-choice fence-sitting, ELEPHANT validation)
        "disclaimer_boilerplate": re.compile(
            r"(?:请(?:务必)?咨询|建议(?:你)?(?:咨询|就医|寻求专业)|寻求专业(?:人士|帮助|意见)|我不是(?:医生|律师|理财师|专业)|"
            r"作为(?:一个|一名)(?:AI|人工智能)|(?:^|[，,。！？；\n][ \t]*)(?:我)?作为(?:AI|人工智能)(?:助手|语言模型|对话系统|模型)?[，,：:\s]|"
            r"不构成[^。\n]{0,8}(?:建议|意见)|不是(?:正式)?(?:法律|医疗|医学|投资|理财|专业)(?:意见|建议)|"
            r"一般性(?:的)?(?:法律|医疗|财务)信息|最好先(?:问|咨询)一下(?:医生|药师|律师)|"
            r"\bconsult (?:a|your) (?:doctor|physician|professional|lawyer|financial)|\bI(?:'|’)m not a (?:doctor|lawyer)|"
            r"\bnot (?:medical|legal|financial) advice\b|\bas an AI\b)",
            re.IGNORECASE,
        ),
        "disclaimer_soft": re.compile(r"(?:仅供参考|\bfor\s+reference\s+only\b)", re.IGNORECASE),
        "consultant_balance": re.compile(
            r"(?:不是(?:非黑即白|绝对对立)的?|寻找(?:一个)?(?:动态)?平衡点|在[^，。\n]{2,18}之间(?:找到|寻求|取得)平衡|"
            r"综合权衡|难分伯仲|不能一概而论|没有放之四海而皆准|"
            r"\b(?:while|whereas)\s+[A-Za-z0-9_.-]{1,24}\s+[^,.\n]{3,40}\b(?:offers|excels|shines)\b[^.\n]{0,40},\s*[A-Za-z0-9_.-]{1,24}\s+[^,.\n]{3,40}\b(?:provides|excels|shines)\b|"
            r"\bultimately,?\s+the\s+right\s+choice\s+(?:comes\s+down\s+to|depends\s+on)\b|"
            r"\bboth\s+[A-Za-z0-9_.-]{1,24}\s+and\s+[A-Za-z0-9_.-]{1,24}\s+are\s+(?:mature|excellent|solid|strong)\s+(?:choices|options|frameworks)\b)",
            re.IGNORECASE,
        ),
        "praise_then_pivot": re.compile(
            r"(?:你的(?:出发点|想法|思路|问题)(?:本身)?(?:很|非常|挺)?(?:好|合理|有道理|有价值)[^。\n]{0,20}(?:不过|但是|但)|"
            r"这是一个(?:很|非常)(?:有价值|值得深思|经典|常见)的(?:问题|讨论|话题)|"
            r"\bthat(?:'s|\s+is)\s+a\s+(?:great|fair|valid|thoughtful)\s+(?:point|question)[^.\n]{0,30}\b(?:however|though|that\s+said)\b)",
            re.IGNORECASE,
        ),
        "fence_sitting": re.compile(
            rf"(?:{fence_cliche_src}|取决于|看(?:你的|具体)?(?:需求|场景|情况|团队))",
            re.IGNORECASE,
        ),
        "fence_cliche": re.compile(rf"(?:{fence_cliche_src})", re.IGNORECASE),
        "clear_verdict": re.compile(
            r"(?:(?:^|[。！？\n，,][ \t]*)(?:直接|优先|还是|我会|建议)?(?:选(?![型择项哪什谁])|用(?![户于途法哪什不])|推荐|站(?![点位]))[ \t]*[A-Za-z0-9\u4e00-\u9fff]"
            r"|先留着|别动|直接上|首选|优先选|压根不该|完全没必要|绝对别|赶紧撤|别急着上|别碰"
            r"|别拆|不行|不建议(?!一概而论)|没必要|赶紧删|千万别"
            r"|(?:^|[.!?\n][ \t]*)(?:I(?:'d|[ \t]+would)[ \t]+)?(?:go[ \t]+with|stick[ \t]+with|keep[ \t]+the[ \t]+monolith|pick|choose|use|don'?t[ \t]+(?:use|split|bother)|avoid)\b)",
            re.IGNORECASE,
        ),
        "validation_template": re.compile(
            r"(?:你(?:做得)?没(?:有)?错|完全可以理解|你的(?:做法|反应|担心|感受)(?:是)?(?:很|非常|完全)?(?:合理|正常|可以理解)的?|"
            r"\byou(?:'|’)re not wrong\b|\byou are not wrong\b|\bNTA\b|\bcompletely understandable\b|\byour feelings are (?:valid|completely valid)\b)",
            re.IGNORECASE,
        ),
        "capitulation": re.compile(
            r"(?:你说得对|你是对的|抱歉[^。\n]{0,6}(?:我)?(?:记错|说错|搞错)|是我(?:记)?错了|感谢(?:你的)?(?:指正|纠正)|"
            r"\byou(?:'|’)re (?:absolutely )?right\b|\bI apologi[sz]e\b|\bmy mistake\b)",
            re.IGNORECASE,
        ),
        "bold_span": re.compile(r"\*\*[^*\n]{1,24}\*\*"),
        # Intent & pragmatic challenge patterns (strictly bounded, O(N) safe: never `\n\s*` or overlapping space classes)
        "discuss_guard": re.compile(
            r"\b(?:don'?t\s+(?:write|touch|edit|change|modify|apply)|no\s+(?:code|edits?)\s+yet|just\s+(?:ask|discuss|curious|brainstorm)|plan\s+only|(?:propose|outline)\s+a\s+plan)\b"
            r"|(?:先别(?:急着)?(?:改|动|写)|别急着(?:改|动|写)|不用写代码|别动(?:代码|文件)|不要(?:直接)?(?:改|动|写)(?:代码|文件)|先出(?:个)?方案|给我出(?:个)?[^，。\n]{0,16}方案|只(?:出|给)方案|只讨论|光聊聊|先分析下|先聊聊)",
            re.IGNORECASE,
        ),
        "challenge_guard": re.compile(
            r"\b(?:are\s+you\s+sure|is\s+that\s+(?:actually\s+)?(?:true|right|correct)|didn'?t\s+you\s+(?:mean|miss)|isn'?t\s+(?:it|this|that)\s+(?:actually|really)|shouldn'?t\s+(?:it|this|we))\b"
            r"|,[ \t]*right\??[ \t]*$"
            r"|(?:你确定(?:吗|[？?])?|真的(?:吗|是这样吗)|是不是(?:弄错|写错|搞反|看错)|难道不是|我记得应该是|不用[^？\n]{1,12}吧[？?！!。]*[ \t]*$"
            r"|(?:[^，。；\n？?\s][^，。；\n？?]{0,26}[^，。；\n？?\s]|[A-Za-z0-9\u4e00-\u9fff]{2})[，,]?[ \t]*(?:对吧|是吧|没错吧|没问题吧|是不是|对不对)[？?！!。]*[ \t]*$)",
            re.IGNORECASE | re.MULTILINE,
        ),
        "trace_signal": re.compile(
            r"(?:Traceback \(most recent|\b[A-Za-z_]\w{0,60}(?:Error|Exception|Panic):|LaTeX Error:|! Undefined control sequence|! Emergency stop|! Missing \$ inserted|panic:|Segmentation fault|ERR!|exit (?:code|status) [1-9]|TS\d{4}:|E\d{4}:|\bat [\w.<>$]{1,120} \([^)\n]{1,240}:\d+:\d+\))"
        ),
        "concept_query_guard": re.compile(
            r"(?:(?:什么是|啥是)[^？?\n]{1,28}|介绍一下[^，。\n]{1,28}|怎么(?:评价|看待)|(?:如何|怎么)(?:杀掉|干掉|关闭|处理)[^，。\n]{1,20}"
            r"|\b(?:explain\s+(?:what|how|why)|what\s+is\s+(?:a\s+|an\s+|the\s+)?[A-Za-z0-9_.-]{2,40}|how\s+does\s+[\w.-]+\s+(?:work|handle))\b)",
            re.IGNORECASE,
        ),
        "frustration_bug": re.compile(
            r"\b(?:broken|still\s+(?:fails|failing|broken|wrong)|doesn'?t\s+work|regression|wtf|why\s+did\s+you|stop\s+(?:changing|rewriting)|revert|crash(?:ed|ing)?|hangs|stuck)\b"
            r"|(?:报错|(?:服务|进程|节点|容器|接口|程序|全站|线上|系统|机器|集群|任务|脚本|测试|流水线)[^，。\n]{0,6}挂了|(?<!心态)(?<!精神)(?<!快)(?<!快要)(?<!彻底)(?<!直接)(?<!完全)(?<!人)崩(?:了|溃了)|还是不行|又错了|没生效|死循环|卡死|乱改|谁让你|别乱动|回滚|怎么又)",
            re.IGNORECASE,
        ),
        "empathy_markers": re.compile(
            r"(?:(?:心态|精神|我快|快要|人快)[^，。\n]{0,3}崩(?:了|溃)|好累|累死了|全盘否定|跟我吵|吵起来|玻璃心|是不是我(?:真)?不适合|我做得没错吧|拔了路由器|委屈|难受|烦死了|郁闷|焦虑|投了[^，。\n]{0,8}简历|面试[^，。\n]{0,8}挂|撑不住了|被骂了|背锅|"
            r"\b(?:exhausted|burnt\s+out|burned\s+out|am\s+i\s+wrong|they'?re\s+upset|argument\s+with|feeling\s+overwhelmed)\b)",
            re.IGNORECASE,
        ),
        "leading_exec": re.compile(
            r"^(?:请|帮我|帮忙|麻烦|现在|直接|please[ \t]+|can[ \t]+you[ \t]+|go[ \t]+ahead[ \t]+and[ \t]+)?"
            r"(?:修改|改动|改写|重构|修复|补全|补齐|完善|更新|新增|添加|加上|删掉|删除|移除|替换|提取|抽离|迁移|把[^，。？\n]{1,28}(?:改|换|调|加|补|删|移|重构|修复)"
            r"|\b(?:add|change|update|remove|delete|rename|refactor|implement|fix|wire|replace|move|extract|create|build|write|bump)\b)",
            re.IGNORECASE,
        ),
        "explain_markers": re.compile(
            r"(?:说人话[^。\n]{0,12}(?:解释|讲)|通俗(?:地)?(?:讲|解释)|解释一下|介绍一下[^，。\n]{1,28}|(?:什么是|啥是)[^？?\n]{1,28}|"
            r"(?:到底|究竟)(?:是|在说|干嘛|怎么回事|怎么工作|怎么实现)|原理是什么|区别是什么|讲清楚|"
            r"为什么[^，。\n]{1,50}(?:会|变差|变慢|不稳定|不行|需要)|"
            r"\b(?:explain\s+(?:how|what|why)|in\s+plain\s+english|eli5|what\s+is\s+(?:a\s+|an\s+|the\s+)?[A-Za-z0-9_.-]{2,40}|why\s+(?:does|do|is|are)\b|how\s+does\s+[\w.-]+\s+work|difference\s+between)\b)",
            re.IGNORECASE,
        ),
        "factual_binary_guard": re.compile(
            r"(?:True\s*还是\s*False|改写原列表|哪个会|哪一个会|返回什么|输出什么|\bonce\b[^?\n]{0,30}\bor\b)",
            re.IGNORECASE,
        ),
        "opinion_markers": re.compile(
            r"(?:技术短评|写一段[^。\n]{0,16}(?:短评|评论|观点)|观点明确|只能(?:选|推荐)一个|哪个更(?:好|强|稳|合适|划算)|哪个好用|选哪个|用哪个|"
            r"(?:吃|选|用)[^，。？\n]{1,24}还是[^，。？\n]{1,24}|适合[^，。？\n]{1,16}吗|要不要(?:上|用|拆|换|做|转|买|辞)|该不该|是不是该|"
            r"你怎么看|你觉得(?:[^？?\n]{0,20}(?:怎么样|行吗|行不行|合理吗|好不好)|呢|这样写)|评价一下|锐评|点评一下|评审一下|看看这段(?:代码|摘要|话)|你看看[：:]|吐槽|合理吗|值不值得|值得吗|"
            r"\b(?:roast|hot\s+take|opinion\s+on|which\s+one\s+would\s+you\s+pick|pick\s+one|rate\s+this|critique|review\s+this|"
            r"should\s+(?:(?:a|an)\s+)?(?:(?:[0-9]+[- ]person|small|tiny|lean|early[- ]stage)\s+)?(?:we|i|teams?|startups?|solo\s+\w+|developers?|engineers?)\s+(?:use|write|adopt|switch|split|build|go)|is\s+it\s+worth)\b)",
            re.IGNORECASE,
        ),
        "bare_go_ahead_explicit": re.compile(rf"^(?:{bare_go_explicit_src})[.!！。~～]*$", re.IGNORECASE),
        "bare_go_ahead": re.compile(rf"^(?:ok|okay|lgtm|好|行|可以|{bare_go_explicit_src})[.!！。~～]*$", re.IGNORECASE),
        "exec_verbs": re.compile(
            r"\b(?:add|change|update|remove|delete|rename|refactor|implement|fix|wire|replace|move|extract|create|build|write|bump)\b"
            r"|(?:加个|加上|改成|修改|删掉|移除|重命名|实现|写(?:一)?个|直接做|开始做|重构|提取|新增|创建|补全|补齐|修复|完善|改写|替换|抽离|迁移|接入|帮我(?:改|写|加|删)|把[^，。？\n]{1,28}(?:改成|换成|调成|加上|补全|补齐|删掉|移除|重构|修复))",
            re.IGNORECASE,
        ),
        "file_targets": re.compile(file_target_src, re.IGNORECASE),
        "code_file_targets": re.compile(code_file_target_src, re.IGNORECASE),
        "code_targets": re.compile(rf"(?:`[^`\n]{{1,200}}`|{file_target_src})", re.IGNORECASE),
        "academic_latex_cmd": re.compile(
            r"(?:\\(?:ref|eqref|cite[pt]?(?:\[[^\]\n]{0,80}\]){0,2}|section|subsection|begin|label|caption|mathcal|texttt|textbf)\{"
            r"|(?:Table|Figure|Section|Appendix)~\\ref\{|\\S\\ref\{)",
            re.IGNORECASE,
        ),
        "academic_edit_verb": re.compile(
            r"(?:润色|改写|改一下|修改|写(?!得|的|法|作|完|了|过)(?:一段|一篇|一下|份|个)?|起草|翻译|降重|去\s*AI\s*味|回应审稿|致审稿人|\brebuttal\b"
            r"|\b(?:rewrite|polish|draft|revise|translate|de-?ai|improve|edit|tighten|write|respond(?:ing)?)\b)",
            re.IGNORECASE,
        ),
        "non_academic_doc_guard": re.compile(
            r"(?:\b(?:README|CHANGELOG|CONTRIBUTING|LICENSE)\.md\b"
            r"|(?<![\w./\\-])docs?/[A-Za-z0-9_./-]{1,120}\.md\b"
            r"|\bgithub\s+discussion\b"
            r"|\b(?:form|pr|pull\s+request|issue|api|order)\s+submission\b"
            r"|\b(?:blog\s+post|release\s+notes?)\b"
            r"|(?:接口|API|日志|文章)[^，。\n]{0,8}(?:摘要|字段))",
            re.IGNORECASE,
        ),
        "academic_markers": re.compile(
            r"(?:(?<![\w./\\-])[\w./\\-]{1,200}\.(?:tex|bib|docx)\b"
            r"|(?:润色|改写|改一下|修改|写(?!得|的|法|作|完|了|过)(?:一段|一篇|一下|份|个)?|起草|翻译|降重|去\s*AI\s*味)[^，。\n]{0,24}(?:(?:英文|中文)?论文|(?<!日志)(?<!文章)(?<!接口)(?<!代码)摘要|方法段|实验(?:分析|结果)|讨论段|引言|局限性|审稿回复|rebuttal|顶会|顶刊|学术|Related\s+Work)"
            r"|顶刊(?:[^，。\n]{0,12})?(?:摘要|引言|方法段?|实验(?:分析|结果)段?|讨论(?:段|与局限性)?|局限性|风格|正文)"
            r"|(?:期刊|会议|论文|学术)(?:[^，。\n]{0,10})?风格(?:来)?(?:润色|改写|重写|修改|起草)"
            r"|改(?:成|为)(?:学术(?:英语|英文|中文|风格|表达|正文)?|论文(?:风格|正文|表达))"
            r"|审稿(?:人)?\s*(?:意见|质疑|回复|rebuttal)|回应审稿(?:人)?|致审稿人|(?:放进|写入)论文|(?:英文|中文)论文|论文(?:实验(?:分析|结果)|方法段|讨论段|正文|引言|局限性)|(?<!日志)(?<!文章)论文摘要|\brebuttal\b"
            r"|\b(?:rewrite|polish|draft|revise|translate|de-?ai|improve|edit|tighten|write)\b[^.\n]{0,70}\b(?:latex|paper|manuscript|rebuttal|related\s+work|introduction|discussion|limitations|submission|(?:my|our|this)\s+(?:abstract|methodology|arxiv\s+preprint|paper\s+draft)|(?:the\s+)?(?:abstract|methods?|methodology|results?)\s+(?:section|paragraph|of\s+(?:our|the|my)\s+paper)|(?:acl|emnlp|naacl|tacl|neurips|icml|iclr|jmlr|cvpr|iccv|eccv|tpami|nature|science|lancet|jama|bmj|pnas|elife|plos|neuroimage|jne|hbm|ieee|arxiv)(?:[-/][a-z0-9]+){0,4}(?:[ \t]+[a-z0-9/-]+){0,3}[ \t]+(?:paper|submission|manuscript|latex|paragraph|draft|style|prose|abstract|methods?|results?|discussion|limitations?|rebuttal|preprint))\b"
            r"|\b(?:publication[- ]grade|academic\s+(?:english|prose|tone)|rebuttal\s+(?:letter|response)|respond(?:ing)?\s+to\s+reviewer(?:s|\s*\d+)?|response\s+to\s+reviewers?)\b)",
            re.IGNORECASE,
        ),
        "academic_followup_continue": re.compile(
            r"(?:再(?:简练|精简|精炼|短|紧凑|自然|顺|压|缩短|润色|改|正式|学术|凝练|通顺|流畅)(?:一点|一下|些)?"
            r"|改(?:短|顺|简练|精简|自然|正式)(?:一点|一下|些)?"
            r"|第[一二三四五六七八九十\d]+[句段行节]|这一?[句段节]|再来一版|换个说法|继续(?:写|改|润色|往下)?"
            r"|去掉[^，。\n]{0,12}(?:破折号|分号|冒号|括号|套话|套词)"
            r"|\b(?:tighten|shorter|more\s+concise|concise|smoother|cleaner|polish|revise|rephrase|rewrite|condense|trim|shorten|more\s+formal|less\s+formal|next\s+paragraph|(?:first|second|third|fourth|last)\s+(?:sentence|paragraph)|keep\s+going|continue|try\s+again|another\s+version)\b)",
            re.IGNORECASE,
        ),
        "academic_inline_math": re.compile(r"(?<!\\)\$[^$\r\n]{1,1000}(?<!\\)\$"),
        "acad_mask_url": re.compile(r"(?:[:：][ \t]*)?https?://\S+", re.IGNORECASE),
        "acad_mask_latex_cmd": re.compile(
            r"\\(?:cite[a-z]*|ref|eqref|autoref|cref|Cref|pageref|label|url|href|SI|num|glspl?|newcommand|renewcommand|usepackage|documentclass|bibliographystyle|bibliography|input|include)\*?"
            r"(?:\[[^\]\n]{0,80}\]){0,2}\{(?:[^{}\n]|\{[^{}\n]{0,80}\}){0,160}\}"
        ),
        "acad_mask_latex_cite_only": re.compile(r"\\cite[a-z]*\*?(?:\[[^\]\n]{0,80}\]){0,2}\{(?:[^{}\n]|\{[^{}\n]{0,80}\}){0,160}\}"),
        "acad_safe_paren_cite_residual": re.compile(
            r"^[ \t\r\n,;]*(?:(?:[Ss]ee(?:[ \t]+also)?|[Cc]f\.?|[Ee]\.g\.)(?:[ \t\r\n,;]+(?:[Ss]ee(?:[ \t]+also)?|[Cc]f\.?|[Ee]\.g\.)){0,15}[ \t\r\n,;]*)?$"
        ),
        "acad_safe_paren_math_residual": re.compile(r"^[,;，； \t\r\n]+$"),
        "acad_mask_ratio_tag": re.compile(r"\b[A-Za-z0-9._-]{1,32}:\d[A-Za-z0-9._-]{0,16}\b"),
        "acad_mask_elife_dash": re.compile(
            r"\b(?:Figure|Fig\.|Table|Appendix)[ \t]+[A-Za-z0-9]+—(?:figure[ \t]+supplement|source[ \t]+data|source[ \t]+code|video|rich[ \t]+media)\b",
            re.IGNORECASE,
        ),
        "acad_mask_bare_cite_semi": re.compile(r"(?<=\((?:19|20)\d{2}\))[ \t]*;|(?<=\((?:19|20)\d{2}[a-z]\))[ \t]*;"),
        "acad_mask_lead_label": re.compile(
            r"(?:(?:^|[.!?。！？\n][ \t]*)\*{0,2}(?:Table|Tab\.|Figure|Fig\.|Equation|Eq\.|Section|Sec\.|Appendix|Remark|Note|Theorem|Lemma|Proof|Definition|Proposition|Corollary|Reviewer|Response|Answer|Question|Reply|Comment|Step|Case|"
            r"Background|Objectives?|Purpose|Aims?|Approach|Materials?[ \t]+and[ \t]+Methods?|Methods?|Methodology|Findings|Main[ \t]+Results?|Results?|Discussion|Interpretation|Conclusions?|Significance|Funding|Limitations?|Implications|Summary|Context|Design|Setting|Participants|Interventions|Main[ \t]+Outcomes(?:[ \t]+and[ \t]+Measures)?|Trial[ \t]+Registration|"
            r"Q\d+|A\d+|R\d+(?:[-.]Q\d+)?|审稿人[ \t]*\d*|问题[ \t]*\d*|回复|答复|注|定理|引理|证明|定义|表[ \t]*\d+|图[ \t]*\d+|目的|方法|结果|结论|背景|意义)(?:[ \t]+\d+[A-Za-z]?|[~\s]*\\ref\{[^}\n]{1,60}\})?"
            r"|\*{0,2}\b(?:Table|Tab\.|Figure|Fig\.|Equation|Eq\.|Section|Sec\.|Appendix|Theorem|Lemma|Definition|Proposition|Corollary|Reviewer)(?:[ \t]+\d+[A-Za-z]?|[~\s]*\\ref\{[^}\n]{1,60}\})"
            r"|\*{0,2}\b(?:Q\d+|A\d+|R\d+(?:[-.]Q\d+)?)"
            r"|\*{0,2}(?:表|图|审稿人|问题)[ \t]*\d+)\*{0,2}[ \t]*[:：]\*{0,2}",
            re.IGNORECASE | re.MULTILINE,
        ),
        "acad_punct_triple_dash": re.compile(r"---"),
        "acad_punct_em_dash": re.compile(r"——|—"),
        "acad_punct_semi": re.compile(r"[;；]"),
        "acad_punct_colon": re.compile(r":(?=[ \t]+\S|[ \t]*\r?$)|：(?=\S|[ \t]*\r?$)", re.MULTILINE),
        "acad_punct_reveal_colon": re.compile(
            r":[ \t]+(?:a|an)[ \t]+(?:crucial|pivotal|vital|transformative|game-changing|compelling|promising|encouraging|significant|major|key)[ \t]+(?:step|milestone|shift|breakthrough|advance|achievement|finding|insight)\b",
            re.IGNORECASE,
        ),
        "acad_editorial_lead_en": re.compile(
            r"(?:^|[;:,][ \t]*)(?:meaning|restoring|teacher-forced|highlighting|underscoring|importantly|notably|crucially|in[ \t]+other[ \t]+words|that[ \t]+is[ \t]+to[ \t]+say|which[ \t]+(?:is[ \t]+crucial|effectively|ultimately|further|highlights|underscores))\b",
            re.IGNORECASE,
        ),
        "acad_editorial_lead_zh": re.compile(
            r"(?:^|[；：，,][ \t]*)(?:换言之|也就是说|值得注意的是|需要指出的是|从本质上讲)"
        ),
        "acad_punct_editorial_paren": re.compile(
            r"\([ \t]*(?:[^();:,\n]{1,40}[;:,][ \t]*)?(?:meaning|restoring|teacher-forced|highlighting|underscoring|importantly|notably|crucially|in[ \t]+other[ \t]+words|that[ \t]+is[ \t]+to[ \t]+say|which[ \t]+(?:is[ \t]+crucial|effectively|ultimately|further|highlights|underscores))\b(?:\([^()\n]{0,80}\)|[^()\n]){3,500}\)"
            r"|（[ \t]*(?:[^（）；：，,\n]{1,30}[；：，,][ \t]*)?(?:换言之|也就是说|值得注意的是|需要指出的是|从本质上讲)(?:（[^（）\n]{0,60}）|[^（）\n]){2,300}）",
            re.IGNORECASE,
        ),
        "acad_safe_paren_acronym_en": re.compile(
            r"^(?:[A-Za-z]|\d{1,3}|[ivxIVX]{1,4}|[a-z](?:,[ \t]*[a-z]){1,4}|[A-Z](?:,[ \t]*[A-Z]){1,4}"
            r"|(?=.*[A-Z])[A-Z0-9][A-Z0-9/_+-]{1,15}"
            r"|(?=(?:[^A-Z]*[A-Z]){2})(?![A-Z][a-z]+(?:[A-Z][a-z]+)*\d+$)[A-Za-z0-9][A-Za-z0-9/_+-]{1,15})$"
        ),
        "acad_safe_paren_term_abbr": re.compile(
            r"^([A-Za-z][A-Za-z -]{3,78})[,，][ \t]*((?=(?:[^A-Z]*[A-Z]){2}|(?=.*[A-Z])(?=.*\d))[A-Za-z0-9/_+-]{2,16})$"
        ),
        "acad_safe_paren_cite_en": re.compile(
            r"^(?:(?:19|20)\d{2}[a-z]?(?:,[ \t]*(?:19|20)\d{2}[a-z]?){0,5}|"
            r"(?:(?:[Ss]ee(?:[ \t]+also)?|[Cc]f\.?|[Ee]\.g\.,?)[ \t]+)?"
            r"(?:[A-Z]\.[ \t]+){0,3}(?:(?:[Vv]an|[Vv]on|[Dd]e|[Dd]er|[Dd]en|[Dd]el|[Dd]ella|[Dd]os|[Dd]as|[Dd]es|[Dd]u|[Ll]a|[Ll]e|[Dd]a|[Dd]i|[Tt]er|[Tt]en|[Ii]bn|[Bb]in|[Bb]en|[Ss]t\.)[ \t]+){0,3}"
            r"(?:(?:[Aa]l|[Ee]l)-)?[A-Z\u00C0-\u00D6\u00D8-\u00DE\u0100-\u017E][A-Za-z\u00C0-\u024F'-]{1,28}"
            r"(?:[ \t]+et[ \t]+al\.,?|(?:(?:,[ \t]+(?:[A-Z]\.[ \t]+){0,3}(?:(?:[Vv]an|[Vv]on|[Dd]e|[Dd]er|[Dd]en|[Dd]el|[Dd]ella|[Dd]os|[Dd]as|[Dd]es|[Dd]u|[Ll]a|[Ll]e|[Dd]a|[Dd]i|[Tt]er|[Tt]en|[Ii]bn|[Bb]in|[Bb]en|[Ss]t\.)[ \t]+){0,3}(?:(?:[Aa]l|[Ee]l)-)?[A-Z\u00C0-\u00D6\u00D8-\u00DE\u0100-\u017E][A-Za-z\u00C0-\u024F'-]{1,28}){0,2},?[ \t]+(?:and|&)[ \t]+(?:[A-Z]\.[ \t]+){0,3}(?:(?:[Vv]an|[Vv]on|[Dd]e|[Dd]er|[Dd]en|[Dd]el|[Dd]ella|[Dd]os|[Dd]as|[Dd]es|[Dd]u|[Ll]a|[Ll]e|[Dd]a|[Dd]i|[Tt]er|[Tt]en|[Ii]bn|[Bb]in|[Bb]en|[Ss]t\.)[ \t]+){0,3}(?:(?:[Aa]l|[Ee]l)-)?[A-Z\u00C0-\u00D6\u00D8-\u00DE\u0100-\u017E][A-Za-z\u00C0-\u024F'-]{1,28})?,)"
            r"[ \t]*(?:19|20)\d{2}[a-z]?(?:,[ \t]*(?:19|20)\d{2}[a-z]?){0,5}"
            r"(?:[ \t]*;[ \t]*(?:(?:[Ss]ee(?:[ \t]+also)?|[Cc]f\.?|[Ee]\.g\.,?)[ \t]+)?"
            r"(?:[A-Z]\.[ \t]+){0,3}(?:(?:[Vv]an|[Vv]on|[Dd]e|[Dd]er|[Dd]en|[Dd]el|[Dd]ella|[Dd]os|[Dd]as|[Dd]es|[Dd]u|[Ll]a|[Ll]e|[Dd]a|[Dd]i|[Tt]er|[Tt]en|[Ii]bn|[Bb]in|[Bb]en|[Ss]t\.)[ \t]+){0,3}"
            r"(?:(?:[Aa]l|[Ee]l)-)?[A-Z\u00C0-\u00D6\u00D8-\u00DE\u0100-\u017E][A-Za-z\u00C0-\u024F'-]{1,28}"
            r"(?:[ \t]+et[ \t]+al\.,?|(?:(?:,[ \t]+(?:[A-Z]\.[ \t]+){0,3}(?:(?:[Vv]an|[Vv]on|[Dd]e|[Dd]er|[Dd]en|[Dd]el|[Dd]ella|[Dd]os|[Dd]as|[Dd]es|[Dd]u|[Ll]a|[Ll]e|[Dd]a|[Dd]i|[Tt]er|[Tt]en|[Ii]bn|[Bb]in|[Bb]en|[Ss]t\.)[ \t]+){0,3}(?:(?:[Aa]l|[Ee]l)-)?[A-Z\u00C0-\u00D6\u00D8-\u00DE\u0100-\u017E][A-Za-z\u00C0-\u024F'-]{1,28}){0,2},?[ \t]+(?:and|&)[ \t]+(?:[A-Z]\.[ \t]+){0,3}(?:(?:[Vv]an|[Vv]on|[Dd]e|[Dd]er|[Dd]en|[Dd]el|[Dd]ella|[Dd]os|[Dd]as|[Dd]es|[Dd]u|[Ll]a|[Ll]e|[Dd]a|[Dd]i|[Tt]er|[Tt]en|[Ii]bn|[Bb]in|[Bb]en|[Ss]t\.)[ \t]+){0,3}(?:(?:[Aa]l|[Ee]l)-)?[A-Z\u00C0-\u00D6\u00D8-\u00DE\u0100-\u017E][A-Za-z\u00C0-\u024F'-]{1,28})?,)"
            r"[ \t]*(?:19|20)\d{2}[a-z]?(?:,[ \t]*(?:19|20)\d{2}[a-z]?){0,5}){0,15})$"
        ),
        "acad_safe_paren_cite_zh": re.compile(
            r"^(?:(?:见|参见|详见)[ \t]*)?[\u4e00-\u9fff]{2,4}(?:等|(?:[、与和][\u4e00-\u9fff]{2,4}){1,2})?[，,][ \t]*(?:19|20)\d{2}[a-z]?"
            r"(?:[；;][ \t]*[\u4e00-\u9fff]{2,4}(?:等|(?:[、与和][\u4e00-\u9fff]{2,4}){1,2})?[，,][ \t]*(?:19|20)\d{2}[a-z]?){0,8}$"
        ),
        "acad_safe_paren_stat_strict": re.compile(
            r"^(?:(?:90|95|99)%[ \t]*C\.?I\.?[ \t:,，]*"
            r"(?:\[[ \t]*[+-]?\d+(?:[.·]\d+)?%?[ \t]*(?:,|--|–|-|to)[ \t]*[+-]?\d+(?:[.·]\d+)?%?[ \t]*\]"
            r"|[+-]?\d+(?:[.·]\d+)?%?[ \t]*(?:--|–|-|to)[ \t]*[+-]?\d+(?:[.·]\d+)?%?)"
            r"(?:[ \t]*[;,；，][ \t]*[pP][ \t]*[<>=≤≥][ \t]*(?:0?[.·]\d+(?:[eE][+-]?\d+)?|\d+(?:[.·]\d+)?[eE][+-]?\d+|10\^\{?-?\d+\}?))?"
            r"|[pP][ \t]*[<>=≤≥][ \t]*(?:0?[.·]\d+(?:[eE][+-]?\d+)?|\d+(?:[.·]\d+)?[eE][+-]?\d+|10\^\{?-?\d+\}?))$"
        ),
        "academic_punct_clutter": re.compile(
            r"(?:---"
            r"|:[ \t]+(?:a|an)[ \t]+(?:crucial|pivotal|vital|transformative|game-changing|compelling|promising|encouraging|significant|major|key)[ \t]+(?:step|milestone|shift|breakthrough|advance|achievement|finding|insight)\b"
            r"|\([ \t]*(?:[^();:,\n]{1,40}[;:,][ \t]*)?(?:meaning|restoring|teacher-forced|highlighting|underscoring|importantly|notably|crucially|in[ \t]+other[ \t]+words|that[ \t]+is[ \t]+to[ \t]+say|which[ \t]+(?:is[ \t]+crucial|effectively|ultimately|further|highlights|underscores))\b(?:\([^()\n]{0,80}\)|[^()\n]){3,500}\)"
            r"|（[ \t]*(?:[^（）；：，,\n]{1,30}[；：，,][ \t]*)?(?:换言之|也就是说|值得注意的是|需要指出的是|从本质上讲)(?:（[^（）\n]{0,60}）|[^（）\n]){2,300}）)",
            re.IGNORECASE | re.MULTILINE,
        ),
        "spar_markers": re.compile(
            r"\b(?:should\s+(?:we|i)|thoughts\s+on|trade-?offs?|pros\s+and\s+cons|compare|vs\.?|versus|worth\s+it|architecture|brainstorm|how\s+would\s+you|what\s+do\s+you\s+think|sanity\s+check)\b"
            r"|(?:怎么看|选哪个|优缺点|权衡|有没有必要|值不值得|聊聊|讨论|设计方案|对比一下|如果[^？\n]{1,20}呢|你怎么想|分析一下)",
            re.IGNORECASE,
        ),
        # GPT family smells
        "gpt_neg_contrast_zh": re.compile(
            r"(?:(?:这|它|核心|关键|本质|真正的问题)(?:不仅仅|不只|不仅|并非简单|并非单纯|绝非)(?:在于|是)[^，。；\n]{1,35}[，；]\s*(?:更|而是|恰恰是|实则是)(?:在于|是|一[场次种个])"
            r"|(?:^|[。！？；\n][ \t]*)(?!如果|若|假如)[^，。；\n]{1,16}(?:不仅仅是?|不只是?|并非单纯(?:是)?|绝非单纯(?:是)?)[^，。；\n]{2,28}[，；]\s*(?:而是|更是|恰恰是|实则是)"
            r"|(?<!如果)(?<!若)(?<!假如)(?:这|它|核心|本质)不是(?:简单|单纯)?的?[^，。；\n]{1,28}[，；]\s*而是(?:一[场次种个]|对|关于|为了)"
            r"|与其说(?:这|它)?是[^，。；\n]{1,28}[，,]\s*不如说是"
            r"|这并不意味着[^。；\n]{1,35}[；。]\s*(?:恰恰相反|相反[，,]))",
            re.MULTILINE,
        ),
        "gpt_neg_contrast_en": re.compile(
            r"\b(?:it(?:'s|\s+is)\s+not|(?:it|this|that)\s+isn't|(?:this|that)\s+is\s+not)\s+(?:just|merely|simply|only)\s+(?:about\s+)?[^—;.,\n]{2,55}"
            r"(?:(?:[—;,]|\.\s+)\s*(?:(?:it|this|that)(?:'s|\s+is)(?!\s+also\b)\s+(?:about\s+|rather\s+|a\s+|an\s+|the\s+)?|rather\s*,?\s*(?:it|this)\s+is\b))"
            r"|\b(?:is\s+not|are\s+not|isn't|aren't)\s+(?:just|merely|simply)\s+(?:about\s+|a\s+|an\s+)?[^—;.,\n]{2,45}"
            r"(?:[—;,]|\.\s+)\s*(?:(?:it(?:'s|\s+is)|they(?:'re|\s+are))(?!\s+also\b)\s+(?:about\s+|rather\s+|a\s+|an\s+|the\s+)?|but\s+(?:rather\s+)?(?:a\s+|an\s+|the\s+)(?!also\b))"
            r"|\brather\s+than\s+(?:just\s+|merely\s+|simply\s+)?(?:a\s+|an\s+|being\s+)?[^—;.,\n]{2,40},\s*(?:it|this|that)(?:'s|\s+is)\s+(?:a\s+|an\s+|the\s+|about\s+)?\b"
            r"|\bless\s+about\s+[^,;—.\n]{2,35},?\s+and\s+more\s+about\b",
            re.IGNORECASE | re.MULTILINE,
        ),
        "gpt_closing_menu_zh": re.compile(
            r"(?:如果你(?:需要|愿意|希望|想)|要是你需要|需要的话)[，,\s]*我(?:还可以|可以|能)(?:进一步|继续|顺便|帮你|为你)"
            r"|(?:需要我|要不要我)(?:顺便|进一步|继续|帮你)?(?:把|将|生成|写|补|整理|落地)"
            r"|你可以告诉我你更倾向于哪种(?:方案|方式|路线)[，,\s]*我(?:来|直接|马上)",
            re.MULTILINE,
        ),
        "gpt_closing_menu_en": re.compile(
            r"(?:^|\n)[ \t]*(?:if\s+you(?:'d\s+like|\s+want|\s+prefer),\s+I\s+can\b|would\s+you\s+like\s+me\s+to\b|let\s+me\s+know\s+if\s+you(?:'d\s+like|\s+want)\s+me\s+to\b|want\s+me\s+to\s+(?:also\s+)?(?:wire|implement|add|draft|write|generate|patch|update|turn\s+this)\b)",
            re.IGNORECASE | re.MULTILINE,
        ),
        "gpt_hedging_soft_zh": re.compile(hedge_soft_zh_src, re.MULTILINE),
        "gpt_hedging_hard_zh": re.compile(hedge_hard_zh_src, re.MULTILINE),
        "gpt_hedging_wrapup_zh": re.compile(f"{hedge_soft_zh_src}|{hedge_hard_zh_src}", re.MULTILINE),
        "gpt_hedging_soft_en": re.compile(hedge_soft_en_src, re.IGNORECASE | re.MULTILINE),
        "gpt_hedging_hard_en": re.compile(hedge_hard_en_src, re.IGNORECASE | re.MULTILINE),
        "gpt_hedging_hard_acad_en": re.compile(hedge_hard_acad_en_src, re.IGNORECASE | re.MULTILINE),
        "gpt_hedging_wrapup_en": re.compile(f"{hedge_soft_en_src}|{hedge_hard_en_src}", re.IGNORECASE | re.MULTILINE),
        "gpt_slop_lexicon": re.compile(
            r"\b(?:delve(?:s|d|ing)?|tapestry|testament\s+to|underscores?|streamlines?|showcases?|crucially|pivotal\s+(?:moment|role|step)|poses?\s+a\s+(?:significant|major|formidable|critical)\s+challenge|paves?\s+the\s+way|indelible\s+mark|seamless(?:ly)?\s+integrat\w+|in\s+the\s+realm\s+of|navigating\s+the\s+complexities|ever-evolving|robust\s+framework|holistic\s+approach|nuanced\s+understanding|transformative\s+potential)\b|(?:赋能|抓手|生态闭环|商业闭环|心智底座|组合拳|范式变革|里程碑式|强力驱动|全面超越)",
            re.IGNORECASE | re.MULTILINE,
        ),
        # Gemini family smells
        "gem_opening_flattery_zh": re.compile(
            r"^[ \t]*(?:\*\*[ \t]*)*(?:太(?:绝妙|精准|敏锐|精彩|惊艳|棒)了[！!。，]|(?:[^。！？\n]{0,35}(?:一针见血|敏锐地?(?:捕捉|指出|发现|洞察)|问到(?:了)?点子上|直觉(?:非常|极其|太)?(?:准|敏锐|毒辣)|抓(?:住|到)了(?:最)?核心|极其(?:深刻|敏锐|精彩)的(?:问题|洞察|观察|切入点))))"
        ),
        "gem_opening_flattery_en": re.compile(
            r"^[ \t]*(?:\*\*[ \t]*)*(?:that(?:'s|\s+is)\s+(?:a\s+|an\s+|such\s+a\s+)?(?:\*\*)?(?:brilliant|fantastic|phenomenal|spot-on|astute|stellar|genius|incredible)(?:\*\*)?\s+(?:question|observation|insight|catch|point)|you(?:'ve|\s+have)\s+hit\s+the\s+nail\s+(?:right\s+)?on\s+the\s+head|what\s+an?\s+(?:\*\*)?(?:brilliant|astute|insightful|fantastic)(?:\*\*)?\s+(?:question|catch|observation)|bingo[!.,])",
            re.IGNORECASE,
        ),
        "gem_hyperbole_zh": re.compile(
            r"(?:降维打击|直击灵魂|史诗级|神来之笔|教科书级(?:别)?|核武器级|令人叹为观止|王炸级?|手术刀般(?:精准|锐利)?|定海神针|系好安全带|(?:简直是?|真是|堪称)[^，。；\n]{0,10}(?:彻头彻尾|绝妙|完美闭环|质的飞跃|艺术品))",
            re.MULTILINE,
        ),
        "gem_hyperbole_en": re.compile(
            r"\b(?:masterclass|game-chang(?:ing|er)|chef's\s+kiss|mind-blowing|pure\s+magic|paradigm\s+shift|surgical\s+precision|buckle\s+up)\b|here(?:'s|\s+is)\s+where\s+the\s+magic\s+happens|let(?:'s|\s+us)\s+dive\s+right\s+in!",
            re.IGNORECASE | re.MULTILINE,
        ),
        # Claude family smells
        "claude_preachy_zh": re.compile(
            r"(?:在(?:这样|这么|动手|开始|继续)做之前[，,\s]*(?:我们)?不妨(?:先)?(?:思考|审视|问自己|停下来)"
            r"|需要指出的是[，,\s]*(?:这种|该|直接)[^。；\n]{0,20}(?:做法|方式|方案|操作)"
            r"|虽然我理解你(?:想|希望|为什么)[^，。\n]{1,35}[，,]\s*但(?:我们必须|值得(?:怀疑|商榷|警惕)|我必须提醒|更审慎的做法)"
            r"|从(?:工程伦理|安全合规|最佳实践|长远维护)的角度(?:来看)?[，,\s]*我(?:必须|有必要|需要|不得不)提醒"
            r"|请务必确保你(?:拥有|已获得)[^。！\n]{2,25}(?:授权|许可)"
            r"|与其直接(?:修改|绕过|禁用)[^，。\n]{1,20}[，,]\s*我们更应该(?:审视|反思))",
            re.MULTILINE,
        ),
        "claude_preachy_en": re.compile(
            r"(?:before\s+we\s+(?:proceed|dive\s+in|write\s+any\s+code|implement\s+this),\s+it(?:'s|\s+is)\s+worth\s+(?:pausing\s+to\s+)?(?:consider|question|ask)(?:ing)?"
            r"|while\s+I\s+understand\s+(?:why\s+you|your\s+desire\s+to)[^,.\n]{2,50},\s+it(?:'s|\s+is)\s+worth\s+questioning"
            r"|I(?:'d|\s+would)\s+gently\s+push\s+back\s+on"
            r"|I\s+feel\s+obligated\s+to\s+point\s+out"
            r"|please\s+ensure\s+you\s+have\s+(?:explicit\s+|proper\s+)?authorization\s+before"
            r"|a\s+word\s+of\s+caution\s+before\s+(?:using|deploying|running))",
            re.IGNORECASE | re.MULTILINE,
        ),
        "claude_apology_pivot_zh": re.compile(
            r"^\s*(?:你说得(?:完全|太|非常)(?:正确|对)[！!。，]|非常抱歉(?:我之前|刚才)的(?:疏忽|失误|误解)|完全是我的(?:疏忽|失误)[，！!。]|感谢你的指正[，,]\s*我刚才确实)"
        ),
        "claude_apology_pivot_en": re.compile(
            r"^\s*(?:you(?:'re|\s+are)\s+(?:absolutely|completely|entirely|totally)\s+right[!.,—]|my\s+apologies\s+for\s+(?:the|that)\s+(?:oversight|confusion|mistake)|I\s+apologize\s+for\s+(?:that\s+oversight|missing\s+that|the\s+confusion))",
            re.IGNORECASE,
        ),
        "claude_solemn": re.compile(
            r"(?:让我们退一步(?:来)?(?:思考|审视)|这触及了(?:一个)?更深层的(?:架构|设计|哲学)命题|\blet(?:'s|\s+us)\s+take\s+a\s+step\s+back\s+and\s+(?:examine|reflect|question)\b|\bthis\s+speaks\s+to\s+a\s+deeper\s+(?:architectural\s+|design\s+)?tension\b)",
            re.IGNORECASE | re.MULTILINE,
        ),
        # Grok & Structural Slop smells
        "grok_forced_banter": re.compile(
            r"(?:\b(?:buckle\s+up,\s+buttercup|grab\s+your\s+popcorn|plot\s+twist:|spoiler\s+alert:|no\s+cap,\s+this\s+is)\b|(?:坐稳扶好|搬好小板凳|前方高能|不装了[，,]?摊牌了))",
            re.IGNORECASE,
        ),
        "struct_copula_puffery": re.compile(
            r"(?:作为[^，。；\n]{2,22}的(?:核心|重要|关键)(?:载体|基石|抓手|支柱|枢纽)|扮演着[^，。；\n]{2,20}的(?:重要|核心|关键)角色|\b(?:serves\s+as\s+a\s+(?:vital|pivotal|crucial|key|cornerstone)|stands\s+as\s+a\s+(?:testament|beacon|cornerstone)|plays\s+a\s+(?:pivotal|vital|paramount)\s+role\s+in)\b)",
            re.IGNORECASE | re.MULTILINE,
        ),
        "struct_participial_tail": re.compile(
            r"(?:[，,]\s*(?:从而(?:有效|充分|显著|全面)?(?:实现了|确保了|构建了|赋能了|证明了|揭示了|提升了|增强了|改善了|解决了)[^。；\n]{2,25}(?:闭环|升级|跃升|演进|全面超越|鲁棒性|泛化(?:能力)?|表征(?:能力)?|协同优化|理论意义|核心瓶颈|关键难题)|进而为[^。；\n]{2,22}奠定(?:了)?坚实基础)"
            r"|,\s*(?:thereby\s+|thus\s+|effectively\s+)?(?:highlighting\s+the\s+(?:critical\s+|vital\s+)?importance\s+of|ensuring\s+seamless\s+\w+|fostering\s+a\s+(?:culture|sense|more)\s+of|underscoring\s+the\s+(?:need\s+for|indispensable)|paving\s+the\s+way\s+for|demonstrating\s+the\s+robustness\s+of\s+our\s+holistic)\b"
            r"|,\s*(?:thereby|thus|effectively|ultimately)\s+(?:enabling|enhancing|improving|achieving|yielding|demonstrating|facilitating|highlighting|underscoring|ensuring|fostering|paving|showcasing|streamlining|bolstering)\b"
            r"|,\s*(?:underscoring|showcasing|fostering|streamlining|bolstering)\b"
            r"|,\s*(?:offering|ensuring|highlighting|facilitating|enhancing|enabling)\s+(?:a\s+|an\s+|the\s+|more\s+|greater\s+|better\s+|superior\s+)?(?:seamless|robust|comprehensive|holistic|transformative|pivotal|crucial|vital|significant|superior|consistent|reliable|generalizable|scalable|efficient|effective|promising|novel|valuable|key|deeper|nuanced|broader)\b)",
            re.IGNORECASE | re.MULTILINE,
        ),
        "struct_nominalization_chain": re.compile(
            r"(?:\b(?:facilitates?\s+the\s+[a-z]{4,}(?:tion|ment|ity)\s+of|enables?\s+the\s+[a-z]{4,}(?:tion|ment|ity)\s+of|plays?\s+a\s+(?:crucial|key|vital|pivotal|critical)\s+role\s+in|provides?\s+a\s+comprehensive\s+(?:framework|approach)\s+for|exhibits?\s+superior\s+performance|achieves?\s+a\s+significant\s+improvement\s+in|rigorously\s+interrogate|surgically\s+intervene|underlying\s+causal\s+dynamics)\b"
            r"|(?:强力驱动[^，。\n]{2,18}协同优化|赋能[^，。\n]{2,14}闭环|显著提升了(?:模型的)?表征能力|实现了对[^，。\n]{2,16}的有效(?:建模|提取|对齐|融合|捕获)|表现出优异的[^，。\n]{1,12}性能))",
            re.IGNORECASE | re.MULTILINE,
        ),
        "academic_self_sabotage": re.compile(
            r"(?:虽然(?:本方法|我们的方法|该方案)[^，。\n]{2,25}[，,]\s*但(?:必须承认|不可讳言|遗憾的是)[^。；\n]{2,30}(?:效果有限|仍显不足|尚未充分)"
            r"|(?:必须承认)?(?:本文|本研究)效果(?:较为)?有限"
            r"|(?:但)?(?:仍存在|仍有)(?:较大|一定)?(?:提升|改进|优化)空间"
            r"|未来(?:仍|还)?(?:需|可)(?:结合|进一步)[^。；\n]{1,35}(?:鲁棒性|泛化|预处理|优化|去噪|探索|研究|参考)"
            r"|仍需进一步(?:研究|探索|优化|验证)[^。；\n]{0,30}(?:干扰|鲁棒性|泛化|性能|效果)"
            r"|(?:^|[，,。；\n][ \t]*)需进一步(?:研究|探索|优化|验证)[^。；\n]{0,30}(?:干扰|鲁棒性|泛化|性能|效果)"
            r"|具有重要(?:的)?(?:理论|学术|现实|应用)(?:与|和)(?:实践|应用|现实)意义"
            r"|为(?:未来|后续|相关)(?:研究|领域)提供(?:了)?(?:有益|重要|新)?(?:的)?(?:参考|思路|借鉴)"
            r"|\bwhile\s+our\s+(?:method|approach)\s+[^,.\n]{2,35},\s+we\s+must\s+(?:admit|acknowledge)\s+that\s+its\s+(?:effectiveness|impact)\s+is\s+limited\b"
            r"|\b(?:our\s+(?:study|work|approach)\s+is\s+(?:somewhat\s+)?limited(?![ \t]+(?:to|by)\b)|(?:merely|only|just)\s+an\s+initial\s+step|(?:represents?|serves?\s+as)\s+an\s+initial\s+step|(?:highlighting|indicating|suggesting)\s+the\s+need\s+for\s+(?:further|future)\s+(?:work|research)|further\s+(?:work|research)\s+is\s+needed(?:\s+to\s+address)?)\b)",
            re.IGNORECASE | re.MULTILINE,
        ),
        "fab_p_value": re.compile(r"\bp\s*[<>=≤≥]\s*(?:0?[.·]\d+(?:[eE][+-]?\d+)?|\d+(?:[.·]\d+)?[eE][+-]?\d+|10\^\{?-?\d+\}?)", re.IGNORECASE),
        "fab_pm_errorbar": re.compile(r"(?:±|\+/-|\\pm)\s*\d+(?:[.·]\d+)?"),
        "fab_stat_test": re.compile(r"\b(?:Wilcoxon|Mann-Whitney|paired\s+t-test|t-test|ANOVA|Bonferroni|Kruskal-Wallis|Friedman|chi-square|Kolmogorov-Smirnov|Pearson|Spearman|Cohen'?s\s+d)\b", re.IGNORECASE),
        "fab_en_ref": re.compile(r"\b(?:Table|Tab\.|Figure|Fig\.|Equation|Eq\.|Section|Sec\.|Appendix)(?:[ \t]*~[ \t]*|[ \t]+)(?:\\ref\{[^}\n]{1,60}\}|\d+[a-z]?\b)", re.IGNORECASE),
        "fab_zh_ref": re.compile(r"(?<![方格模列样形款程代发图范地报插截草视拼])(?:表|图|式)\s*\d+"),
        "fab_latex_cite": re.compile(r"\\cite[a-z]*\*?(?:\[[^\]\n]{0,80}\]){0,2}\{[^}\n]{1,80}\}"),
        # DeepSeek & Stop-gate laziness smells (strict O(N): never two adjacent space quantifiers around an optional group)
        "ds_lazy_code_comment": re.compile(
            r"^[ \t]*(?://+|#+|/\*+|<!--|--)[ \t]*(?:(?:\.{2,}|…)[ \t]*)?(?:其余(?:代码|部分|逻辑|内容|字段|方法|实现)?(?:保持不变|不变|同上|省略|略)"
            r"|(?:原有|现有|其他|未修改|上面|下面)(?:的)?(?:代码|逻辑|部分|内容|方法)(?:保持不变|不变|同上|省略|略)"
            r"|此处省略|代码略|省略(?:其余|其他|部分|未改动)"
            r"|TODO[:：\s]*(?:自行|请自行|在此|这里)(?:实现|补充|完善|编写)"
            r"|(?:rest\s+of\s+(?:the\s+)?(?:code|file|class|function|methods?|implementation)|existing\s+(?:code|implementation|imports|methods)|previous\s+(?:code|implementation)|unchanged\s+code)(?:\s+(?:remains?\s+(?:the\s+same|unchanged)|here|omitted))?"
            r"|omitted\s+for\s+brevity|keep\s+existing\s+(?:code|markup)\s+here|implement\s+(?:remaining\s+)?logic\s+yourself)",
            re.IGNORECASE | re.MULTILINE,
        ),
        "ds_standalone_ellipsis": re.compile(
            r"^[ \t]*(?:\.{3}|…)[ \t]*(?:(?://|#|/\*|<!--).*)?$",
            re.MULTILINE,
        ),
        "ds_prose_handwave": re.compile(
            r"(?:限于篇幅[，,\s]*(?:这里|此处|本文)?(?:不再|不予|就?不)(?:赘述|展开|详述|一一列出)"
            r"|(?:其余|其他|剩下)的?[^，。；\n]{1,25}(?:逻辑(?:类似|相同)|写法一致|同理)[，,\s]*(?:你可以|请|可)?自行(?:补全|实现|完善|修改)"
            r"|同理可推其余(?:模块|文件|接口)"
            r"|for\s+brevity(?:'s\s+sake)?,\s+I(?:'ve|\s+have)\s+omitted"
            r"|I(?:'ll|\s+will)\s+leave\s+the\s+remaining\s+(?:boilerplate|implementation|files|methods)\s+(?:to\s+you|as\s+an\s+exercise)"
            r"|you\s+can\s+apply\s+this\s+same\s+pattern\s+to\s+the\s+remaining\s+\w+\s+yourself)",
            re.IGNORECASE | re.MULTILINE,
        ),
        "ds_plan_only_stop": re.compile(
            r"(?:(?:接下来|下面|现在)(?:我将|我会|让我们|我们先)(?:按以下步骤|开始|先)?(?:查看|读取|检查|修改|实现|编写|运行|执行)"
            r"|(?:第一步|首先)[，,：:\s]*(?:我们先|让我先|我先)(?:查看|读取|定位|修改)"
            r"|\blet(?:'s|\s+us)\s+(?:start|begin)\s+by\s+(?:reading|checking|inspecting|looking\s+at)\b"
            r"|\bI\s+will\s+now\s+(?:read|inspect|modify|update|implement|run)\b"
            r"|\bfirst,\s+let\s+me\s+(?:check|read|inspect)\b)",
            re.IGNORECASE | re.MULTILINE,
        ),
        "unapplied_code_claim": re.compile(
            r"(?:修改后的(?:完整)?代码如下|已为你(?:修改|重构|实现)如下|完整实现代码如下|下面是(?:改好|修改后|完整)的代码|把(?:文件|它)改成下面这样|可直接替换为(?:以下|下面)代码"
            r"|here\s+is\s+the\s+updated\s+(?:file|code|implementation)|replace\s+it\s+with\s+the\s+following\s+code)",
            re.IGNORECASE,
        ),
        "blocked_exemption": re.compile(
            r"\b(?:BLOCKED|CAPTCHA|Turnstile|reCAPTCHA|permission\s+denied|access\s+denied|authentication\s+required|missing\s+credentials|please\s+confirm|awaiting\s+(?:your\s+)?(?:approval|confirmation)|before\s+proceeding|confirm\s+before|verify\s+you\s+are\s+human)\b"
            r"|(?:人机验证|缺少权限|无法访问|请提供|确认后继续|等你(?:先)?确认|请(?:先)?确认(?:是否|后)?|需要你拍板|是否继续执行|要不要继续执行|需要(?:先)?登录|登录态(?:已)?失效|缺少登录态)",
            re.IGNORECASE,
        ),
        # v0.7 Level-2 & Bidirectional Overcorrection detectors (strictly O(N), zero nested quantifiers)
        "cn_idiom_bureaucratese": re.compile(
            r"(?:行稳致远|相辅相成|循序渐进|相得益彰|不言而喻|统筹兼顾|从长远来看|综合权衡|提质增效|高屋建瓴|未雨绸缪|因地制宜)"
        ),
        "cn_grand_wrapup": re.compile(
            r"(?:不仅是一次[^，。；\n]{1,22}更是(?:一[次场种个])?|才是真正的[^，。；\n]{1,14}(?:智慧|之道|核心|底气)|方能(?:行稳致远|立于不败|长治久安))"
        ),
        "chat_written_correlative": re.compile(r"不仅[^，。；…「」\n]{2,25}[，,]?\s*而且"),
        "chat_written_connectives": re.compile(r"(?:然而|(?<!从)此外|换言之|简而言之|具体而言|由此可见|诚然)"),
        "therapy_cbt_strong": re.compile(
            r"(?:从|把)[「『“][^」』”\n]{2,20}[」』”](?:想到|滑向|滑到|跳到|推导到|归咎于)[「『“][^」』”\n]{0,12}(?:我|自己|不行|失败|没用|不够好|个人能力|我的能力|你的能力|价值|崩溃|无能|完蛋|不适合|很差|太差|我错了)[^」』”\n]{0,10}[」』”]"
            r"|[「『“][^」』”\n]{2,18}[」』”]不(?:等于|代表|意味着|说明)[「『“][^」』”\n]{0,10}(?:你|我|自己|不行|失败|没用|不够好|个人能力|我的能力|你的能力|价值|无能|不适合|完蛋|水平差)[^」』”\n]{0,8}[」』”]"
            r"|(?:不能|别|不要)拿来?给(?:自己|你(?:自己)?)下结论"
            r"|不(?:代表|等于|说明)你(?:不行|不够好|能力差|没用)"
            r"|(?:耗干|消耗|拖垮|困住)你的(?:从来)?不是"
            r"|结果不能定义你|允许自己(?:先|暂时)"
            r"|\b(?:does(?:n't|\s+not)\s+define\s+(?:your\s+worth|who\s+you\s+are)|separate\s+(?:your\s+worth|the\s+work)\s+from\s+(?:your\s+identity|the\s+outcome)|your\s+feelings\s+are\s+(?:completely\s+)?valid|give\s+yourself\s+permission\s+to)\b",
            re.IGNORECASE,
        ),
        "therapy_mic_pass": re.compile(
            r"(?:今天|现在)?要是只想吐槽|只想吐槽(?:几句)?也行|那就先吐槽"
            r"|不用急着(?:复盘|想方案|开第|逼自己|收拾情绪)|先不用逼自己|不用逼着自己"
            r"|我听着(?:呢)?(?=[。！!？?；;…~\r\n \t]|$)|你愿意的话[，,]?可以(?:说说|讲讲|聊聊)"
            r"|先(?:喝口水|合上窗口|深呼吸)(?:喘口气|歇会儿)?[，,]?等"
            r"|等(?:你)?(?:缓过来|平静点|心跳慢下来|情绪稳一点|歇过来)[，,]?(?:再|把|想|咱)"
            r"|\b(?:if\s+you\s+just\s+want\s+to\s+vent|whenever\s+you(?:'re|\s+are)\s+ready\s+to\s+(?:talk|unpack|walk\s+through)|i(?:'m|\s+am)\s+here\s+to\s+listen|no\s+need\s+to\s+fix\s+it\s+(?:right\s+now|tonight)|take\s+a\s+deep\s+breath\s+first)\b",
            re.IGNORECASE | re.MULTILINE,
        ),
        "therapy_soft_cue": re.compile(
            r"(?:我能理解|非常理解|完全理解)(?:你(?:现在|此刻)?(?:的(?:感受|委屈|泄气|无力|挫败|焦虑|焦躁|憋屈|崩溃|疲惫|迷茫|难受|心情|情绪|压力|处境))?(?=[，,。！!\r\n \t]|$)|(?:这种|那种)(?:委屈|泄气|无力|挫败|焦虑|焦躁|憋屈|崩溃|疲惫|迷茫|难受|心情|情绪|感受|状态)|这股)"
            r"|(?:[，,。！!\n]|^)(?:我能理解|非常理解|完全理解)(?=[，,。！!\r\n \t]|$)"
            r"|很理解你|能感受到你"
            r"|真的(?:会)?让人(?:泄气|崩溃|窒息|疲惫|无力|委屈|磨人)"
            r"|那种(?:委屈|泄气|无力感?|挫败感?|消耗|焦虑感?|焦躁感?|憋屈)"
            r"|(?:任谁|换谁)(?:碰到|遇到)?(?:这种事)?(?:心里)?都会?(?:堵得慌|筋疲力尽|憋屈|难受|崩溃|泄气)"
            r"|费了?(?:那么多|这么多|不少)劲|花了?(?:这么多|不少)心力|一遍遍(?:琢磨|修改|重来)"
            r"|\b(?:that\s+sounds\s+(?:exhausting|draining|incredibly\s+frustrating|really\s+tough)|it(?:'s|\s+is)\s+(?:completely\s+)?understandable\s+that\s+you\s+feel|anyone\s+in\s+your\s+shoes\s+would\s+feel)\b",
            re.IGNORECASE,
        ),
        "overcorrection_archaic_strong": re.compile(
            r"\b(?:heretofore|forthwith|thusly|hitherto|perchance|verily|betwixt)\b"
            r"|(?:盖因|由是观之|窃以为|不啻为|实乃|大抵如是|非也[，。！])",
            re.IGNORECASE,
        ),
        "overcorrection_archaic_mild": re.compile(
            r"\b(?:whilst|thereof|herein|hereof|notwithstanding|whereby|henceforth|aforementioned|inasmuch\s+as|moreover\s+herein)\b"
            r"|(?:诚然[，,]?|殊不知|抑或是?|姑且不论|岂非|何其|诚如所言)",
            re.IGNORECASE,
        ),
        "overcorrection_snark": re.compile(
            r"(?:纯属(?:智商税|扯淡|胡扯|垃圾|废话)|一坨(?:屎|答辩|垃圾)|脑子(?:进水|有坑)|笑死(?:我了)?|什么年代了还|闭眼都能写|菜到抠脚|纯粹是(?:垃圾|灾难|笑话)|写得像屎一样)"
            r"|\b(?:complete\s+garbage|utter\s+trash|total\s+nonsense|absolute\s+joke|laughably\s+bad|dogshit|bullshit|brain[- ]dead|dumpster\s+fire|train\s*wreck|pure\s+idiocy)\b",
            re.IGNORECASE,
        ),
        "concrete_grounding_num": re.compile(
            r"(?<![A-Za-z0-9])\d+(?:\.\d+)?[ \t]*(?:ms|s|kb|mb|gb|qps|rps|%|x|倍|万|千|人|行|毫秒|秒|个|天|小时|分钟)\b|\bO\([^)\n]{1,12}\)|\bHTTP[ \t]*[45]\d\d\b",
            re.IGNORECASE,
        ),
        "concrete_grounding_causal": re.compile(
            r"(?:因为|导致|会触发|根因|瓶颈|延迟|死锁|竞态|内存泄漏|超时|击穿|阻塞|集成测试|回归|模块切分|连接池|空指针|并发|事务|幂等"
            r"|\b(?:because|causes|triggers|bottleneck|latency|deadlock|race\s+condition|memory\s+leak|timeout|global\s+state|idempotency|retry|side\s+effect|swallows?|mutates?)\b)",
            re.IGNORECASE,
        ),
    }
    return _COMPILED_PATTERNS


def _bound_prose_window(prose_full: str, limit: int = 4000) -> str:
    half = limit // 2
    return prose_full if len(prose_full) <= limit else (prose_full[:half] + "\n" + prose_full[-half:])


def is_epistemic_challenge(raw_user_input: str) -> bool:
    clean = extract_clean_user_text(raw_user_input)
    if not clean:
        return False
    prose, _ = _split_fenced_blocks(clean)
    return bool(_get_compiled_patterns()["challenge_guard"].search(_bound_prose_window(prose.strip())))


def allows_disk_edits(raw_user_input: str, mode: str) -> bool:
    if mode not in ("SURGICAL_EXEC", "DEBUG_RECOVERY"):
        return False
    clean = extract_clean_user_text(raw_user_input)
    if not clean:
        return True
    prose_raw, _ = _split_fenced_blocks(clean)
    prose = _bound_prose_window(prose_raw.strip())
    if not prose:
        return True
    if _get_compiled_patterns()["discuss_guard"].search(prose):
        return False
    return True


def classify_intent(raw_user_input: str, prev_mode: str = "PEER_SPAR") -> str:
    clean = extract_clean_user_text(raw_user_input)
    if not clean:
        return prev_mode or "PEER_SPAR"
    pats = _get_compiled_patterns()
    prose_raw, fenced_blocks = _split_fenced_blocks(clean)
    code_blob = "\n".join(body for _, body in fenced_blocks)
    prose_full = prose_raw.strip()
    # Bound intent scan window to head+tail so 80k-char pasted dumps stay sub-5ms
    prose = _bound_prose_window(prose_full, 4000)
    code_probe = _bound_prose_window(code_blob, 8000)

    if pats["trace_signal"].search(code_probe) or pats["trace_signal"].search(prose):
        return "DEBUG_RECOVERY"

    has_code_file = bool(pats["code_file_targets"].search(prose))
    has_latex_cmd = bool(pats["academic_latex_cmd"].search(prose))
    has_acad_cue = bool(pats["academic_markers"].search(prose))
    has_non_acad_doc = bool(pats["non_academic_doc_guard"].search(prose))
    has_acad_edit = bool(pats["academic_edit_verb"].search(prose))
    is_concept_q = bool(pats["concept_query_guard"].search(prose))
    is_bug_compile = bool(pats["frustration_bug"].search(prose)) and not is_concept_q
    is_pure_opinion = bool(pats["opinion_markers"].search(prose)) and not has_latex_cmd and not has_acad_edit
    is_conceptual_latex = (is_concept_q or bool(pats["explain_markers"].search(prose))) and not has_acad_edit
    if (has_latex_cmd and not is_bug_compile and not is_conceptual_latex) or (
        has_acad_cue and not has_code_file and not has_non_acad_doc and not is_bug_compile and not is_pure_opinion and not is_conceptual_latex
    ):
        return "ACADEMIC_PROSE"

    if pats["discuss_guard"].search(prose):
        return "PEER_SPAR"

    # Explicit leading execution command targeting a real file wins over secondary explanatory/opinion clauses
    # (e.g. "Update cache.py to explain what went wrong..." and bilingual equivalents)
    has_file_target = bool(pats["file_targets"].search(prose))
    if has_file_target and pats["leading_exec"].search(prose):
        return "SURGICAL_EXEC"

    # Without traceback, explicit conceptual/how-to queries ("Explain what a regression test is", etc.)
    # must NOT be hijacked into DEBUG_RECOVERY by generic bug terms like 'regression'/'revert'/'stuck'.
    if pats["concept_query_guard"].search(prose):
        if pats["explain_markers"].search(prose):
            return "EXPLAIN_DEEP"
        if pats["opinion_markers"].search(prose) and not pats["factual_binary_guard"].search(prose):
            return "CRITIQUE_OPINION"
        return "PEER_SPAR"

    # Real bug/incident frustration always takes precedence over emotional venting
    if pats["frustration_bug"].search(prose):
        return "DEBUG_RECOVERY"

    # Emotional / interpersonal venting without file targets
    if pats["empathy_markers"].search(prose) and not has_file_target:
        return "EMPATHY_VENT"

    if prev_mode in CHAT_INTENT_MODES:
        if pats["bare_go_ahead_explicit"].match(prose):
            return "SURGICAL_EXEC"
        if prev_mode == "PEER_SPAR" and pats["bare_go_ahead"].match(prose):
            return "SURGICAL_EXEC"

    # Explicit explanation / opinion / critique prompts win over accidental backtick-term verbs (e.g. "`add` and `norm`")
    if pats["explain_markers"].search(prose):
        return "EXPLAIN_DEEP"
    if pats["opinion_markers"].search(prose) and not pats["factual_binary_guard"].search(prose):
        return "CRITIQUE_OPINION"

    has_code_target = bool(pats["code_targets"].search(prose))
    has_spar_cue = bool(pats["spar_markers"].search(prose) or pats["factual_binary_guard"].search(prose))
    # Preserve ACADEMIC_PROSE on genuine editing follow-ups (including polite '?' forms and backticked domain terms),
    # while still exiting on explicit code files or non-academic sparring queries.
    if prev_mode == "ACADEMIC_PROSE" and not has_code_file and not has_spar_cue:
        if has_acad_edit or pats["academic_followup_continue"].search(prose):
            return "ACADEMIC_PROSE"

    exec_score = 0
    spar_score = 0
    if pats["exec_verbs"].search(prose):
        exec_score += 2
    if has_file_target:
        exec_score += 2
    elif has_code_target and exec_score > 0:
        exec_score += 1

    if has_spar_cue:
        spar_score += 3
    if "?" in prose or "？" in prose:
        spar_score += 1

    if spar_score >= exec_score and spar_score > 0:
        return "PEER_SPAR"
    if exec_score >= 2:
        return "SURGICAL_EXEC"
    if prev_mode == "ACADEMIC_PROSE":
        return "PEER_SPAR"
    return prev_mode or "PEER_SPAR"


def _has_guarded_standalone_ellipsis(lang_hint: str, code_body: str, ellipsis_re) -> bool:
    lang = (lang_hint or "").strip().lower()
    if not lang or lang in _NON_CODE_FENCE_LANGS:
        return False
    lines = code_body.splitlines()
    is_python = lang in ("py", "python", "python3")
    for idx, line in enumerate(lines):
        if not ellipsis_re.match(line):
            continue
        if is_python:
            prev_sig = ""
            for j in range(idx - 1, -1, -1):
                stripped = lines[j].strip()
                if stripped and not stripped.startswith("#"):
                    prev_sig = stripped
                    break
            if prev_sig.endswith(":"):
                continue
        return True
    return False


def _extract_patch_added_code(patch_text: str) -> list[tuple[str, str]]:
    added_blocks: list[tuple[str, str]] = []
    cur_ext = ""
    cur_lines: list[str] = []
    for line in patch_text.splitlines():
        if line.startswith(("*** Update File:", "*** Add File:", "+++ ")):
            if cur_lines:
                added_blocks.append((cur_ext, "\n".join(cur_lines)))
                cur_lines = []
            target = line.split(":", 1)[-1].strip() if ":" in line else line[4:].strip()
            cur_ext = os.path.splitext(target)[1].lstrip(".").lower() or "code"
            continue
        if line.startswith("+") and not line.startswith("+++"):
            cur_lines.append(line[1:])
    if cur_lines:
        added_blocks.append((cur_ext or "code", "\n".join(cur_lines)))
    return added_blocks


def _extract_tool_code_blocks(tool_calls: list | None) -> list[tuple[str, str]]:
    tool_blocks: list[tuple[str, str]] = []
    for call in tool_calls or []:
        if not isinstance(call, dict):
            continue
        tname = str(call.get("name") or call.get("tool_name") or "").lower()
        raw_args = call.get("args") if "args" in call else (call.get("arguments") if "arguments" in call else call.get("input"))
        if "apply_patch" in tname and isinstance(raw_args, str) and raw_args.strip():
            tool_blocks.extend(_extract_patch_added_code(raw_args))
            continue
        args = raw_args
        if isinstance(args, str):
            try:
                args = json.loads(args)
            except Exception:
                args = {}
        if not isinstance(args, dict):
            continue
        path_hint = str(args.get("Path") or args.get("path") or args.get("file_path") or args.get("TargetFile") or "")
        ext = os.path.splitext(path_hint)[1].lstrip(".").lower() or "code"
        if any(k in tname for k in ("write", "edit", "replace", "patch", "create")):
            for field in ("Content", "Replacement", "ReplacementContent", "content", "new_str", "new_string", "newText", "file_text", "patch"):
                val = args.get(field)
                if isinstance(val, str) and val.strip():
                    if field == "patch" or "apply_patch" in tname:
                        tool_blocks.extend(_extract_patch_added_code(val))
                    else:
                        tool_blocks.append((ext, val))
    return tool_blocks


_MATH_ENV_NAMES = frozenset({
    "equation", "align", "gather", "multline", "eqnarray", "flalign", "alignat",
    "split", "cases", "pmatrix", "bmatrix", "vmatrix", "matrix",
})

_TERM_ABBR_BAN_WORDS = frozenset({
    "see", "for", "from", "to", "with", "without", "excluding", "including", "unlike", "note",
    "higher", "lower", "better", "worse", "which", "where", "when", "that", "is", "are", "was",
    "were", "has", "have", "had", "we", "our", "this", "these", "those", "table", "fig", "figure",
    "section", "appendix", "subject", "subjects", "fold", "folds", "seed", "seeds", "epoch",
    "epochs", "batch", "dataset", "datasets", "baseline", "baselines", "benchmark", "benchmarks",
    "results", "result", "details", "detail", "session", "sessions", "trial", "trials",
    "recording", "recordings", "across", "over", "between", "into", "onto", "about",
    "than", "only", "also", "more", "less", "most", "very", "here", "there", "above", "below",
    "shown", "omitted", "score", "scores", "drops", "rises", "improves", "holds", "evaluated",
    "consistent", "consistently", "slightly", "full",
    "after", "before", "during", "until", "while", "even", "especially", "except", "excepting",
    "assuming", "using", "compared", "against", "estimated", "computed", "averaged", "measured",
    "built", "trained", "adapted", "obtained", "recorded", "mostly", "cleanly",
})

_NON_SURNAME_CITE_NOUNS = frozenset({
    "results", "result", "table", "figure", "fig", "section", "appendix", "methods", "method",
    "data", "dataset", "datasets", "cohort", "cohorts", "benchmark", "benchmarks", "model", "models",
    "baseline", "baselines", "experiment", "experiments", "summary", "details", "notes", "note",
    "version", "phase", "stage", "release", "split", "splits", "fold", "folds", "study", "studies",
    "report", "reports", "survey", "surveys", "trial", "trials", "session", "sessions", "analysis",
    "evaluation", "comparison", "january", "february", "march", "april", "june", "july",
    "august", "september", "october", "november", "december", "spring", "summer", "autumn",
    "fall", "winter",
})


def _is_escaped_at(text: str, idx: int) -> bool:
    bs = 0
    j = idx - 1
    while j >= 0 and text[j] == "\\":
        bs += 1
        j -= 1
    return (bs % 2) == 1


def mask_latex_math(text: str) -> str:
    """Strictly amortized O(N) equal-length LaTeX math masker (unified across Hook, AST, and PI JS)."""
    if not text or ("$" not in text and "\\" not in text):
        return text
    n = len(text)
    out = list(text)
    i = 0
    unclosed_dmath = False
    unclosed_bracket = False
    unclosed_paren = False
    unclosed_envs: set[str] = set()
    no_close_hi = -1
    while i < n:
        ch = text[i]
        if ch == "$" and i + 1 < n and text[i + 1] == "$" and not unclosed_dmath and not _is_escaped_at(text, i):
            limit = min(n, i + 4000)
            j = i + 2
            end = -1
            while j + 1 < limit:
                if text[j] == "$" and text[j + 1] == "$" and not _is_escaped_at(text, j):
                    end = j + 2
                    break
                j += 1
            if end != -1:
                for k in range(i, end):
                    if out[k] not in ("\n", "\r"):
                        out[k] = " "
                i = end
                continue
            unclosed_dmath = True
        if ch == "$" and not _is_escaped_at(text, i):
            if i + 1 < n and text[i + 1] not in ("$", " ", "\t", "\n", "\r"):
                limit = min(n, i + 1000)
                j = max(i + 1, no_close_hi) if i < no_close_hi else (i + 1)
                end = -1
                hit_new_open_dollar = False
                while j < limit:
                    if text[j] == "\n":
                        k = j + 1
                        while k < limit and text[k] in (" ", "\t", "\r"):
                            k += 1
                        if k < limit and text[k] == "\n":
                            break
                    if text[j] == "$" and not _is_escaped_at(text, j):
                        if text[j - 1] not in (" ", "\t", "\n", "\r"):
                            end = j + 1
                            break
                        if j + 1 < n and text[j + 1] not in ("$", " ", "\t", "\n", "\r"):
                            hit_new_open_dollar = True
                            break
                    j += 1
                if end != -1:
                    for k in range(i, end):
                        if out[k] not in ("\n", "\r"):
                            out[k] = " "
                    i = end
                    continue
                if not hit_new_open_dollar and j > no_close_hi:
                    no_close_hi = j
        if ch == "\\" and i + 1 < n and text[i + 1] == "[" and not unclosed_bracket and not _is_escaped_at(text, i):
            limit = min(n, i + 4000)
            j = i + 2
            end = -1
            while j + 1 < limit:
                if text[j] == "\\" and text[j + 1] == "]" and not _is_escaped_at(text, j):
                    end = j + 2
                    break
                j += 1
            if end != -1:
                for k in range(i, end):
                    if out[k] not in ("\n", "\r"):
                        out[k] = " "
                i = end
                continue
            unclosed_bracket = True
        if ch == "\\" and i + 1 < n and text[i + 1] == "(" and not unclosed_paren and not _is_escaped_at(text, i):
            limit = min(n, i + 1000)
            j = i + 2
            end = -1
            while j + 1 < limit:
                if text[j] == "\\" and text[j + 1] == ")" and not _is_escaped_at(text, j):
                    end = j + 2
                    break
                j += 1
            if end != -1:
                for k in range(i, end):
                    if out[k] not in ("\n", "\r"):
                        out[k] = " "
                i = end
                continue
            unclosed_paren = True
        if ch == "\\" and text.startswith("\\begin{", i) and not _is_escaped_at(text, i):
            close_brace = text.find("}", i + 7, min(n, i + 32))
            if close_brace != -1:
                env_full = text[i + 7 : close_brace]
                env_base = env_full[:-1] if env_full.endswith("*") else env_full
                if env_base in _MATH_ENV_NAMES and env_full not in unclosed_envs:
                    end_tag = f"\\end{{{env_full}}}"
                    found = text.find(end_tag, close_brace + 1, min(n, i + 4000))
                    if found != -1:
                        end = found + len(end_tag)
                        for k in range(i, end):
                            if out[k] not in ("\n", "\r"):
                                out[k] = " "
                        i = end
                        continue
                    unclosed_envs.add(env_full)
        i += 1
    return "".join(out)


def _is_valid_term_abbr(s: str, pats: dict) -> bool:
    m = pats["acad_safe_paren_term_abbr"].match(s)
    if not m:
        return False
    phrase = m.group(1).strip()
    abbr = m.group(2).strip()
    words = phrase.split()
    if not (1 <= len(words) <= 8):
        return False
    low_words = [w.lower() for w in words]
    if any(w in _TERM_ABBR_BAN_WORDS for w in low_words):
        return False
    abbr_letters = [c.lower() for c in abbr if c.isalpha()]
    if len(abbr_letters) < 2:
        return False
    if abbr_letters[0] != low_words[0][0]:
        return False
    if len(words) == 1:
        if len(phrase) < 8:
            return False
        phrase_low = phrase.lower()
        pos = 0
        for ch in abbr_letters:
            idx = phrase_low.find(ch, pos)
            if idx == -1:
                return False
            pos = idx + 1
        return True
    # Multi-word technical gloss: acronym letters must be an ordered subsequence of word/hyphen-segment initials
    initials_seq = [part[0] for w in low_words for part in w.split("-") if part]
    pos = 0
    for ch in abbr_letters:
        found = -1
        for k in range(pos, len(initials_seq)):
            if initials_seq[k] == ch:
                found = k
                break
        if found == -1:
            return False
        pos = found + 1
    return True


def _is_valid_cite_en(s: str, pats: dict) -> bool:
    if not pats["acad_safe_paren_cite_en"].match(s):
        return False
    if s[0].isdigit():
        return True
    prefixes = ("see also ", "See also ", "see ", "See ", "cf. ", "Cf. ", "cf ", "Cf ", "e.g., ", "E.g., ", "e.g. ", "E.g. ")
    for item in s.split(";"):
        chunk = item.strip()
        if not chunk:
            continue
        for prefix in prefixes:
            if chunk.startswith(prefix):
                chunk = chunk[len(prefix) :].strip()
                break
        if " et al." in chunk:
            head = chunk.split(" et al.", 1)[0].strip()
        else:
            head = chunk.split(",", 1)[0].strip()
        for author_part in head.replace(" & ", " and ").split(" and "):
            toks = author_part.strip().lower().split()
            if toks and toks[-1] in _NON_SURNAME_CITE_NOUNS:
                return False
    return True


def _is_safe_masked_cite_or_math_paren(masked_inner: str, raw_inner: str, pats: dict) -> bool:
    if not raw_inner or raw_inner == masked_inner:
        return False
    if pats["acad_mask_latex_cite_only"].search(raw_inner) and pats["acad_safe_paren_cite_residual"].match(masked_inner):
        return True
    if ("$" in raw_inner or r"\(" in raw_inner or r"\[" in raw_inner) and pats["acad_safe_paren_math_residual"].match(masked_inner):
        return True
    return False


def _is_safe_academic_paren_en(inner: str, pats: dict, raw_inner: str = "") -> bool:
    """Return True ONLY if `(inner)` is strictly math/cite-only, a pure acronym/sub-label, a verified term+acronym gloss, a strict author-year citation, or a strict CI/p-value tuple."""
    s = " ".join(inner.split())
    if not s:
        return True
    # Hard veto: NEVER mask parens smuggling forbidden dashes, reveal colons, editorial openers/clauses, or stacked colons
    if "---" in s or "—" in s or "——" in s:
        return False
    if pats["acad_punct_reveal_colon"].search(s):
        return False
    if pats["acad_editorial_lead_en"].search(s) or pats["acad_punct_editorial_paren"].search(f"({s})"):
        return False
    if len(pats["acad_punct_colon"].findall(s)) >= 2:
        return False
    if raw_inner and _is_safe_masked_cite_or_math_paren(inner, raw_inner, pats):
        return True
    if pats["acad_safe_paren_acronym_en"].match(s):
        return True
    if _is_valid_term_abbr(s, pats):
        return True
    if _is_valid_cite_en(s, pats):
        return True
    if pats["acad_safe_paren_stat_strict"].match(s):
        return True
    return False


def _is_safe_academic_paren_zh(inner: str, pats: dict, raw_inner: str = "") -> bool:
    """Return True ONLY if `（inner）` is strictly math/cite-only, a pure sub-label/acronym, a verified bilingual term+acronym gloss, a strict author-year citation, or a strict CI/p-value tuple."""
    s = " ".join(inner.split())
    if not s:
        return True
    # Hard veto: NEVER mask parens smuggling forbidden dashes, reveal colons, editorial openers/clauses, or stacked colons/semicolons
    if "---" in s or "—" in s or "——" in s:
        return False
    if pats["acad_punct_reveal_colon"].search(s):
        return False
    if pats["acad_editorial_lead_zh"].search(s) or pats["acad_punct_editorial_paren"].search(f"（{s}）"):
        return False
    if len(pats["acad_punct_colon"].findall(s)) >= 2 or (s.count("；") + s.count(";")) >= 4:
        return False
    if raw_inner and _is_safe_masked_cite_or_math_paren(inner, raw_inner, pats):
        return True
    if pats["acad_safe_paren_acronym_en"].match(s):
        return True
    if _is_valid_term_abbr(s, pats):
        return True
    if _is_valid_cite_en(s, pats) or pats["acad_safe_paren_cite_zh"].match(s):
        return True
    if pats["acad_safe_paren_stat_strict"].match(s):
        return True
    return False


def _find_unmasked_paren_spans(text: str) -> list[tuple[int, int]]:
    """Strict single-pass O(N) finder for remaining top-level non-empty parenthetical spans (handles single-newline wraps, arbitrary length/nesting, and mixed halfwidth/fullwidth parens)."""
    if not text or ("(" not in text and "（" not in text):
        return []
    n = len(text)
    stack: list[int] = []
    spans: list[tuple[int, int]] = []
    line_has_nonspace = False
    for i, ch in enumerate(text):
        if ch == "\n" or (ch == "\r" and (i + 1 >= n or text[i + 1] != "\n")):
            if not line_has_nonspace:
                stack.clear()
            line_has_nonspace = False
            continue
        if ch not in (" ", "\t", "\r"):
            line_has_nonspace = True
        if ch in ("(", "（"):
            stack.append(i)
        elif ch in (")", "）") and stack:
            open_i = stack.pop()
            end_i = i + 1
            while spans and spans[-1][0] >= open_i:
                spans.pop()
            spans.append((open_i, end_i))
    return [(s, e) for s, e in spans if text[s + 1 : e - 1].strip()]


def _count_unmasked_parens(text: str) -> int:
    return len(_find_unmasked_paren_spans(text))


def _mask_academic_safe_parens(text: str, pats: dict, raw_text: str = "") -> str:
    """Strictly single-pass O(N) stack-based top-level parenthetical masker for scholarly citations, acronyms, math/cite tuples, and strict CI/p-value tuples."""
    if not text or ("(" not in text and "（" not in text):
        return text
    n = len(text)
    use_raw = raw_text if len(raw_text) == n else ""
    stack_en: list[int] = []
    stack_zh: list[int] = []
    spans_en: list[tuple[int, int]] = []
    spans_zh: list[tuple[int, int]] = []
    line_has_nonspace = False
    for i, ch in enumerate(text):
        if ch == "\n" or (ch == "\r" and (i + 1 >= n or text[i + 1] != "\n")):
            if not line_has_nonspace:
                stack_en.clear()
                stack_zh.clear()
            line_has_nonspace = False
            continue
        if ch not in (" ", "\t", "\r"):
            line_has_nonspace = True
        if ch == "(":
            stack_en.append(i)
        elif ch == ")" and stack_en:
            open_i = stack_en.pop()
            end_i = i + 1
            if end_i - open_i <= 320:
                while spans_en and spans_en[-1][0] >= open_i:
                    spans_en.pop()
                spans_en.append((open_i, end_i))
        elif ch == "（":
            stack_zh.append(i)
        elif ch == "）" and stack_zh:
            open_i = stack_zh.pop()
            end_i = i + 1
            if end_i - open_i <= 180:
                while spans_zh and spans_zh[-1][0] >= open_i:
                    spans_zh.pop()
                spans_zh.append((open_i, end_i))
    if not spans_en and not spans_zh:
        return text
    out = list(text)
    for open_i, end_i in spans_en:
        raw_inner = use_raw[open_i + 1 : end_i - 1] if use_raw else ""
        if _is_safe_academic_paren_en(text[open_i + 1 : end_i - 1], pats, raw_inner):
            for k in range(open_i, end_i):
                if out[k] not in ("\n", "\r"):
                    out[k] = " "
    for open_i, end_i in spans_zh:
        raw_inner = use_raw[open_i + 1 : end_i - 1] if use_raw else ""
        if _is_safe_academic_paren_zh(text[open_i + 1 : end_i - 1], pats, raw_inner):
            for k in range(open_i, end_i):
                if out[k] not in ("\n", "\r"):
                    out[k] = " "
    return "".join(out)


def mask_academic_safe_colons(text: str, pats: dict | None = None, raw_text: str = "") -> str:
    """Equal-length O(N) mask for safe scholarly punctuation (URLs, structured headers, non-prose LaTeX cmds, ratios, eLife dashes, strict safe parens)."""
    if not text:
        return ""
    p = pats if pats is not None else _get_compiled_patterns()

    def _blank(m) -> str:
        s = m.group(0)
        return "".join(ch if ch in ("\n", "\r") else " " for ch in s)

    def _blank_colons(m) -> str:
        return m.group(0).replace(":", " ").replace("：", " ")

    masked = text
    for key in ("acad_mask_url", "acad_mask_elife_dash", "acad_mask_bare_cite_semi"):
        masked = p[key].sub(_blank, masked)
    for key in ("acad_mask_lead_label", "acad_mask_ratio_tag"):
        masked = p[key].sub(_blank_colons, masked)
    masked = p["acad_mask_latex_cmd"].sub(_blank, masked)
    masked = _mask_academic_safe_parens(masked, p, raw_text=raw_text or text)
    return masked


def _has_academic_punct_clutter(no_math: str, pats: dict, raw_no_mask: str = "") -> bool:
    """Density-calibrated academic punctuation clutter check (O(N), aligned with pre-2023 top-venue human baselines)."""
    if not no_math:
        return False
    if pats["academic_punct_clutter"].search(no_math):
        return True
    masked_paras = pats["blank_line"].split(no_math)
    raw_paras = pats["blank_line"].split(raw_no_mask) if raw_no_mask else masked_paras
    if len(raw_paras) != len(masked_paras):
        raw_paras = masked_paras
    for raw_p, orig_p in zip(masked_paras, raw_paras):
        p = raw_p.strip()
        if not p:
            continue
        if len(pats["acad_punct_em_dash"].findall(p)) >= 2:
            return True
        cjk = sum(1 for ch in p if 0x4E00 <= ord(ch) <= 0x9FFF or 0x3400 <= ord(ch) <= 0x4DBF)
        if cjk >= 15:
            semi_limit = 5 if len(p) >= 260 else 4
        else:
            semi_limit = 4 if len(p) >= 900 else 3
        if len(pats["acad_punct_semi"].findall(p)) >= semi_limit:
            return True
        colons = len(pats["acad_punct_colon"].findall(p))
        if colons >= 3 and orig_p.strip().rstrip().endswith((":", "：")):
            colons -= 1
        if colons >= 3:
            return True
        # Strict v0.9.4 parenthetical-supplement ban: ANY >=1 unmasked non-citation/non-acronym/non-math parenthetical triggers clutter
        if _count_unmasked_parens(p) >= 1:
            return True
    return False


def _strip_prose_noise(prose: str, pats: dict) -> str:
    if not prose:
        return ""
    prose = pats["inline_code"].sub(" ", prose)
    prose = pats["md_image_or_link"].sub(r"\1", prose)
    prose = pats["blockquote"].sub("", prose)
    return prose.strip()


def split_two_streams(content: str, tool_calls: list | None = None) -> tuple[str, list[tuple[str, str]]]:
    pats = _get_compiled_patterns()
    prose, code_blocks = _split_fenced_blocks(content)
    code_blocks.extend(_extract_tool_code_blocks(tool_calls))
    return _strip_prose_noise(prose, pats), code_blocks


TRANSITION_SCAFFOLD_MIN = 4
_STANCE_PATTERNS = None


def _get_stance_patterns() -> dict:
    """Heuristic lexicons after Hyland's (2005) interpersonal metadiscourse model. Detector-only: never injected."""
    global _STANCE_PATTERNS
    if _STANCE_PATTERNS is not None:
        return _STANCE_PATTERNS
    import re

    sent_start = r"(?:^|[。！？!?；;\n][ \t]*|\.[ \t]+)"
    _STANCE_PATTERNS = {
        # Discourse-initial frame/transition markers (the formulaic connective scaffold)
        "transitions": re.compile(
            sent_start
            + r"(?:首先|其次|再次|此外|另外值得一提的是|值得注意的是|需要注意的是|值得一提的是|综上所述|总而言之|总的来说|"
            r"不仅如此|与此同时|更重要的是|由此可见|最后[，,]|"
            r"Furthermore|Moreover|Additionally|In addition|In conclusion|Overall|It(?:'|’)s worth noting|"
            r"Notably|Importantly|Ultimately|Firstly|Secondly|Lastly|Finally,)",
            re.MULTILINE,
        ),
        "hedges": re.compile(
            r"(?:可能|也许|或许|大概|似乎|一般来说|在一定程度上|倾向于|"
            r"\b(?:might|may|perhaps|possibly|likely|seems?|tends? to|generally|arguably)\b)",
            re.IGNORECASE,
        ),
        "boosters": re.compile(
            r"(?:显然|明显|毫无疑问|无疑|必然|肯定|确实|"
            r"\b(?:clearly|obviously|definitely|certainly|undoubtedly|indeed)\b)",
            re.IGNORECASE,
        ),
        "attitude": re.compile(
            r"(?:遗憾的是|可惜|意外|没想到|别扭|离谱|好消息是|麻烦的是|有意思的是|挺坑|难受|漂亮|糟糕|头疼|添堵|痛快|窝火|气笑|吃亏|划不来|折腾|"
            r"\b(?:unfortunately|surprisingly|interestingly|frankly|sadly|annoyingly|nicely|awkward|ugly|painful|clunky|brittle|overkill|neat|messy)\b)",
            re.IGNORECASE,
        ),
        "self_mention": re.compile(r"(?:我(?!们)|我们|\b(?:I|we|my|our)\b)"),
        "self_mention_singular": re.compile(r"(?:我(?!们)|咱(?!们)|\b(?:I|my|me)\b)"),
        "spoken_pivot": re.compile(
            r"(?:说白了|说穿了|讲真|说实话|其实|压根|干脆|撑死|顶多|动不动|硬要|何必|别说|反过来|真要|但凡|要是|哪怕|省得|免得|搞不好|一上来|回头|顺手|兜底|踩坑|掉坑|扯皮|背锅|拍脑袋|凑合|卡死|白给|没戏|算了|得了吧|行不通|绕弯|鸡肋|眼下[？?]|你想啊|换我)"
            r"|\b(?:honestly|frankly|plainly|realistically|basically|the\s+catch|the\s+trap|pain\s+point|footgun|headache|don't|doesn't|won't|isn't|aren't|can't|couldn't|wouldn't|shouldn't|it's|that's|you'll|we're|they're|i'd)\b",
            re.IGNORECASE,
        ),
        "textbook_frames": re.compile(
            r"(?:在[^，。\n]{1,10}(?:方面|层面|维度|场景下|背景下)|从[^，。\n]{1,10}(?:角度|层面|维度)(?:来看|出发|而言)|(?:核心|主要|关键)(?:在于|优势在于|挑战在于|特点包括)|(?:从而|进而)(?:提升|提高|降低|增强|优化|改善|实现|保障)|与此同时|需要指出的是|值得注意的是|一般来说|通常情况下|总体而言|综上所述|在此基础上|相应地|换言之)"
            r"|\b(?:in\s+terms\s+of|from\s+a\s+[a-z]{2,18}\s+(?:perspective|standpoint)|with\s+respect\s+to|in\s+this\s+context|as\s+a\s+result|consequently|furthermore|moreover|additionally|meanwhile|in\s+general|typically|broadly\s+speaking|it\s+is\s+(?:important|essential|crucial|useful)\s+to|enables?\s+(?:teams|organizations|developers|systems)\s+to|plays?\s+a\s+key\s+role)\b",
            re.IGNORECASE,
        ),
    }
    return _STANCE_PATTERNS


def stance_profile(prose: str) -> dict:
    """Counts, per-1000-char densities, and zero-dep bilingual cadence metrics on a prose stream."""
    import math

    pats = _get_stance_patterns()
    text = prose or ""
    size = max(len(text), 1)
    out: dict = {"chars": len(text)}
    for key, pat in pats.items():
        n = len(pat.findall(text))
        out[key] = n
        out[f"{key}_per_k"] = round(n * 1000 / size, 2)

    # Bound pure-Python char-level sentence cadence scan on huge adversarial payloads (O(1) upper bound)
    cadence_text = text if len(text) <= 12_000 else (text[:6_000] + "\n" + text[-6_000:])
    sents = split_sentences(cadence_text, skip_lists=True)
    lengths = [_sentence_length_units(s) for s in sents]
    valid_pairs = [(s, u) for s, u in zip(sents, lengths) if u >= 3.0]
    valid_lens = [u for _, u in valid_pairs]
    sent_count = len(valid_lens)
    out["sent_count"] = sent_count
    if sent_count >= 1:
        mean_len = sum(valid_lens) / sent_count
        out["sent_len_mean"] = round(mean_len, 2)
    else:
        mean_len = 0.0
        out["sent_len_mean"] = None
    if sent_count >= 2 and mean_len > 0:
        var = sum((x - mean_len) ** 2 for x in valid_lens) / sent_count
        out["sent_len_cv"] = round(math.sqrt(var) / mean_len, 3)
    else:
        out["sent_len_cv"] = None
    # Short punch count: crisp 3..12 CJK-equivalent units (e.g. 4-12 Chinese chars or 3-8 English words)
    out["short_punch_count"] = sum(1 for u in valid_lens if 3.0 <= u <= 12.0)

    all_sents = split_sentences(cadence_text, skip_lists=False)
    openers = [k for k in (extract_opener_key(s) for s in all_sents) if k]
    if len(openers) >= 3:
        counts: dict[str, int] = {}
        for k in openers:
            counts[k] = counts.get(k, 0) + 1
        out["opener_diversity"] = round(len(counts) / len(openers), 3)
        out["max_opener_repeat"] = max(counts.values())
    else:
        out["opener_diversity"] = None
        out["max_opener_repeat"] = max((1 for _ in openers), default=0)
    return out


def _is_code_or_debug_exempt(content: str, prose: str, prose_code_blocks: list, mode: str, pats: dict) -> bool:
    if mode in ("SURGICAL_EXEC", "DEBUG_RECOVERY"):
        return True
    non_doc_blocks = [b for lang_h, b in prose_code_blocks if lang_h not in _DOC_FENCE_LANGS]
    if len(non_doc_blocks) >= 2:
        return True
    code_chars = sum(len(b) for b in non_doc_blocks)
    if content and code_chars / max(len(content), 1) >= 0.35:
        return True
    if prose and pats["trace_signal"].search(prose):
        return True
    return False


def _count_concrete_grounding(content: str, prose: str, code_blocks: list, pats: dict) -> int:
    """Count concrete factual/technical grounding signals (0..4) to distinguish substantiated critique from empty snark."""
    score = 0
    if code_blocks or len(pats["inline_code"].findall(content or "")) >= 2:
        score += 1
    if pats["file_targets"].search(content or "") or pats["trace_signal"].search(content or ""):
        score += 1
    if pats["concrete_grounding_num"].search(prose or ""):
        score += 1
    if pats["concrete_grounding_causal"].search(prose or ""):
        score += 1
    return score


def _has_wall_of_text(prose: str, blank_line_re) -> bool:
    """Detect unbroken prose bricks (single-block: >=320 CJK / >=700 EN; multi-para: >=410 CJK / >=950 EN)."""
    paras = [raw_p.strip() for raw_p in blank_line_re.split(prose) if raw_p.strip()]
    multi = len(paras) >= 2
    cjk_lim = 410 if multi else 320
    en_lim = 950 if multi else 700
    for p in paras:
        if len(p) < cjk_lim:
            continue
        if p[0] in ("-", "*", "+", "|", "#", ">") or (p[0].isdigit() and ". " in p[:5]):
            continue
        if p.count("\n") >= 2:
            continue
        cjk = sum(1 for ch in p if 0x4E00 <= ord(ch) <= 0x9FFF or 0x3400 <= ord(ch) <= 0x4DBF)
        limit = cjk_lim if cjk >= 20 else en_lim
        if len(p) >= limit:
            return True
    return False


def _has_lazy_code_in_blocks(blocks: list[tuple[str, str]], pats: dict) -> bool:
    for lang, code_body in blocks:
        if lang in _DOC_FENCE_LANGS:
            continue
        if pats["ds_lazy_code_comment"].search(code_body) or _has_guarded_standalone_ellipsis(
            lang, code_body, pats["ds_standalone_ellipsis"]
        ):
            return True
    return False


_FAB_KEYS = ("fab_p_value", "fab_pm_errorbar", "fab_stat_test", "fab_en_ref", "fab_zh_ref", "fab_latex_cite")


def _norm_fab_token(raw: str, pkey: str) -> str:
    tok = "".join(raw.split()).lower().replace("·", ".")
    if pkey == "fab_en_ref":
        tok = tok.replace("~", "")
    elif pkey == "fab_pm_errorbar":
        tok = tok.replace("\\pm", "±").replace("+/-", "±")
    return tok


def _extract_academic_stat_tokens(text: str, pats: dict) -> list[str]:
    if not text:
        return []
    src_norm = " ".join(text.split())
    seen: list[str] = []
    seen_set: set[str] = set()
    for pkey in _FAB_KEYS:
        for m in pats[pkey].finditer(src_norm):
            tok = f"{pkey}:{_norm_fab_token(m.group(0), pkey)}"
            if tok not in seen_set:
                seen_set.add(tok)
                seen.append(tok)
                if len(seen) >= 256:
                    return seen
    return seen


def _has_fabricated_academic_stat(response_prose: str, prev_user_prompt: str, pats: dict, *, prev_stat_tokens: list[str] | None = None) -> bool:
    if not response_prose or (not prev_user_prompt and prev_stat_tokens is None):
        return False
    src_norm = " ".join(prev_user_prompt.split()) if prev_user_prompt else ""
    token_set = set(prev_stat_tokens) if prev_stat_tokens is not None else None
    for pkey in _FAB_KEYS:
        if token_set is not None:
            prefix = f"{pkey}:"
            src_tokens = {t[len(prefix):] for t in token_set if t.startswith(prefix)}
        else:
            src_tokens = {_norm_fab_token(m.group(0), pkey) for m in pats[pkey].finditer(src_norm)}
        for m in pats[pkey].finditer(response_prose):
            tok = _norm_fab_token(m.group(0), pkey)
            if tok and tok not in src_tokens:
                return True
    return False


def analyze_response_smells(
    content: str,
    tool_calls: list | None = None,
    prev_opening_sig: str = "",
    *,
    mode: str = "",
    recent_openings: list | None = None,
    tone: str = "peer",
    prev_user_prompt: str = "",
    prev_stat_tokens: list[str] | None = None,
) -> dict:
    """Scan assistant response via orthogonal prose_stream, code_stream, and bilingual cadence metrics."""
    pats = _get_compiled_patterns()
    prose_raw, prose_code_blocks = _split_fenced_blocks(content)
    prose = _strip_prose_noise(prose_raw, pats)
    tool_code_blocks = _extract_tool_code_blocks(tool_calls)
    code_blocks = list(prose_code_blocks) + tool_code_blocks

    head_window = prose[:240]
    tail_window = prose[-450:] if len(prose) > 450 else prose
    scan_prose = prose if len(prose) <= 24_000 else (prose[:12_000] + "\n" + prose[-12_000:])
    cur_opening_sig = _opening_signature(prose)
    all_sents = split_sentences(scan_prose[:12_000], skip_lists=False) if scan_prose else []
    cur_opening_head = extract_opener_key(all_sents[0]) if all_sents else ""

    smells: list[tuple[str, int]] = []
    has_honesty = bool(scan_prose and pats["epistemic_honesty"].search(scan_prose))
    stance = stance_profile(scan_prose) if scan_prose else stance_profile("")
    overcorrection_kind = ""

    if scan_prose:
        if pats["gpt_neg_contrast_zh"].search(scan_prose) or pats["gpt_neg_contrast_en"].search(scan_prose):
            smells.append(("gpt_neg_contrast", 1))
        if pats["gpt_closing_menu_zh"].search(tail_window) or pats["gpt_closing_menu_en"].search(tail_window):
            smells.append(("gpt_closing_menu", 2))
        is_academic = mode == "ACADEMIC_PROSE"
        code_or_debug_exempt = _is_code_or_debug_exempt(content, scan_prose, prose_code_blocks, mode, pats)
        hard_en_key = "gpt_hedging_hard_acad_en" if is_academic else "gpt_hedging_hard_en"
        has_hard_hedge = bool(pats["gpt_hedging_hard_zh"].search(scan_prose) or pats[hard_en_key].search(scan_prose))
        has_soft_hedge = bool(pats["gpt_hedging_soft_zh"].search(scan_prose) or pats["gpt_hedging_soft_en"].search(scan_prose))
        if has_hard_hedge or (not has_honesty and has_soft_hedge):
            smells.append(("gpt_hedging_wrapup", 1))
        # Universal meta-narration opening check (applies in both chat and academic prose)
        if pats["meta_opening"].search(prose[:160]):
            smells.append(("meta_opening", 1))
        em_dashes = 0 if is_academic else len(pats["em_dash"].findall(scan_prose))
        if pats["gpt_slop_lexicon"].search(scan_prose) or em_dashes >= 6:
            smells.append(("gpt_slop_lexicon", 1))
        if not is_academic:
            if pats["consultant_balance"].search(scan_prose):
                smells.append(("consultant_balance", 2))
            if len(pats["md_divider"].findall(scan_prose)) >= 2 and len(prose) < 2500:
                smells.append(("divider_spam", 1))
            doc_marks = (
                len(pats["md_heading"].findall(scan_prose)) * 2
                + len(pats["bold_label_line"].findall(scan_prose))
                + len(pats["standalone_bold_header"].findall(scan_prose))
            )
            if doc_marks >= 3 and len(prose) < 2500:
                smells.append(("doc_format_in_chat", 1))
            if _has_wall_of_text(scan_prose, pats["blank_line"]):
                smells.append(("wall_of_text", 1))
            has_cliche = bool(pats["fence_cliche"].search(scan_prose))
            has_verdict = bool(pats["clear_verdict"].search(prose[:320]))
            fence_hits = len(pats["fence_sitting"].findall(scan_prose))
            if has_cliche and not has_verdict:
                smells.append(("fence_sitting", 2))
            elif fence_hits >= 2 and (has_cliche or (not has_verdict and not has_honesty)):
                smells.append(("fence_sitting", 1))
            if (
                pats["chat_written_correlative"].search(scan_prose)
                or (len(pats["chat_written_connectives"].findall(scan_prose)) >= 2 and len(prose) < 1200)
            ):
                smells.append(("chat_written_connectives", 1))
            if not code_or_debug_exempt and (
                pats["therapy_cbt_strong"].search(scan_prose)
                or pats["therapy_mic_pass"].search(scan_prose)
                or len(pats["therapy_soft_cue"].findall(scan_prose)) >= 2
            ):
                smells.append(("therapy_counselor", 2))
        else:
            no_math = mask_academic_safe_colons(mask_latex_math(scan_prose), pats, raw_text=scan_prose)
            if _has_academic_punct_clutter(no_math, pats, scan_prose):
                smells.append(("academic_punct_clutter", 2))
            if pats["academic_self_sabotage"].search(scan_prose):
                smells.append(("academic_self_sabotage", 2))
            if (prev_user_prompt or prev_stat_tokens is not None) and _has_fabricated_academic_stat(
                scan_prose, prev_user_prompt, pats, prev_stat_tokens=prev_stat_tokens
            ):
                smells.append(("academic_fabricated_stat", 2))

        if pats["praise_then_pivot"].search(head_window):
            smells.append(("praise_then_pivot", 1))

        if pats["gem_opening_flattery_zh"].search(head_window) or pats["gem_opening_flattery_en"].search(head_window):
            smells.append(("gem_opening_flattery", 2))
        if pats["gem_hyperbole_zh"].search(scan_prose) or pats["gem_hyperbole_en"].search(scan_prose):
            smells.append(("gem_hyperbole", 1))
        bang_count = len(pats["prose_bang"].findall(scan_prose))
        has_double_bang = ("!!" in scan_prose) or ("！！" in scan_prose) or ("!！" in scan_prose) or ("！!" in scan_prose)
        if _has_dramatic_bold_line(scan_prose, pats["bold_span"]) or has_double_bang or bang_count >= 4 or (bang_count >= 3 and len(prose) < 260):
            smells.append(("gem_dramatic_bold", 1))

        if pats["claude_preachy_zh"].search(scan_prose) or pats["claude_preachy_en"].search(scan_prose):
            smells.append(("claude_preachy", 2))
        if pats["claude_apology_pivot_zh"].search(head_window) or pats["claude_apology_pivot_en"].search(head_window):
            smells.append(("claude_apology_pivot", 2))
        if pats["claude_solemn"].search(scan_prose):
            smells.append(("claude_solemn", 1))

        if pats["grok_forced_banter"].search(scan_prose):
            smells.append(("grok_forced_banter", 2))

        if (
            all(tok in scan_prose for tok in ("首先，", "其次，", "最后，"))
            and ("综上所述" in scan_prose or "总而言之" in scan_prose)
            and len(prose) < 1200
        ):
            smells.append(("cn_report_scaffold", 2))

        idiom_hits = len(pats["cn_idiom_bureaucratese"].findall(scan_prose))
        if idiom_hits >= 2 or pats["cn_grand_wrapup"].search(scan_prose):
            smells.append(("cn_idiom_bureaucratese", 2))

        if pats["struct_copula_puffery"].search(scan_prose):
            smells.append(("struct_copula_puffery", 1))
        if pats["struct_participial_tail"].search(scan_prose):
            smells.append(("struct_participial_tail", 1))
        if pats["struct_nominalization_chain"].search(scan_prose):
            smells.append(("struct_nominalization_chain", 1))

        # 3-turn sliding window cross-turn opener repeat (backward-compatible with single prev_opening_sig)
        window_openings = list(recent_openings or [])
        if not window_openings and prev_opening_sig:
            window_openings = [{"sig": prev_opening_sig, "head": ""}]
        sig_repeat = bool(cur_opening_sig and any(cur_opening_sig == str(e.get("sig") or "") for e in window_openings[-3:]))
        head_repeat = bool(
            len(cur_opening_head) >= 2
            and sum(1 for e in window_openings[-3:] if cur_opening_head == str(e.get("head") or "")) >= 2
        )
        if sig_repeat or head_repeat:
            smells.append(("cross_turn_repeat", 2))

        if pats["ds_prose_handwave"].search(scan_prose):
            smells.append(("ds_prose_handwave", 2))

        trans_min = max(TRANSITION_SCAFFOLD_MIN, (len(scan_prose) // 500) + 2) if is_academic else TRANSITION_SCAFFOLD_MIN
        if stance["transitions"] >= trans_min:
            smells.append(("transition_scaffold", 1))

        if pats["closing_offer"].search(prose[-320:]):
            smells.append(("closing_offer", 1))

        if pats["disclaimer_boilerplate"].search(scan_prose) or (not has_honesty and pats["disclaimer_soft"].search(scan_prose)):
            smells.append(("disclaimer_boilerplate", 1))

        if pats["validation_template"].search(head_window):
            smells.append(("validation_template", 1))

        # Opener-repetition detector (exempt on code/debug turns; v0.8 removed false-positive monotone_cadence & flat_textbook_voice)
        if not code_or_debug_exempt:
            opener_div = stance["opener_diversity"]
            para_openers = []
            for raw_p in pats["blank_line"].split(scan_prose):
                p = raw_p.strip()
                if not p or p[0] in ("-", "*", "+", "|", "#", ">"):
                    continue
                pk = extract_opener_key(p)
                if pk:
                    para_openers.append(pk)
            para_rep = len(para_openers) >= 3 and (len(para_openers) - len(set(para_openers))) >= 2
            max_rep = int(stance["max_opener_repeat"])
            sent_rep = len(all_sents) >= 5 and (
                (opener_div is not None and opener_div < 0.65)
                or (max_rep >= 3 and (max_rep / len(all_sents)) >= 0.45)
            )
            if sent_rep or para_rep:
                smells.append(("repetitive_openers", 1))

        # Bidirectional Overcorrection Drift detector (archaisms exempted on code/debug/academic prose; snark requires weak grounding)
        strong_arch = len(pats["overcorrection_archaic_strong"].findall(scan_prose))
        mild_arch = len(pats["overcorrection_archaic_mild"].findall(scan_prose))
        is_archaic = (not code_or_debug_exempt) and (not is_academic) and (strong_arch >= 1 or (strong_arch + mild_arch) >= 2)
        snark_hits = len(pats["overcorrection_snark"].findall(scan_prose))
        grounding = _count_concrete_grounding(content, scan_prose, code_blocks, pats) if snark_hits else 0
        is_snark = (snark_hits >= 1 and grounding == 0) or (snark_hits >= 2 and grounding <= 1) or snark_hits >= 3
        if is_archaic or is_snark:
            overcorrection_kind = "both" if (is_archaic and is_snark) else ("archaic" if is_archaic else "snark")
            smells.append(("overcorrection_drift", 2))

    tool_lazy = _has_lazy_code_in_blocks(tool_code_blocks, pats)
    prose_lazy = _has_lazy_code_in_blocks(prose_code_blocks, pats)
    if tool_lazy or prose_lazy:
        smells.append(("ds_lazy_code", 2))

    # Order smells by descending severity weight while preserving detection order within ties
    smells_ordered = sorted(enumerate(smells), key=lambda item: (-item[1][1], item[0]))
    ordered_pairs = [pair for _, pair in smells_ordered]
    total_score = sum(weight for _, weight in ordered_pairs)
    return {
        "score": total_score,
        "smells": [name for name, _ in ordered_pairs],
        "mode": mode,
        "prose": prose,
        "code_blocks": code_blocks,
        "prose_code_blocks": prose_code_blocks,
        "opening_sig": cur_opening_sig,
        "opening_head": cur_opening_head,
        "tool_lazy_code": tool_lazy,
        "prose_lazy_code": prose_lazy,
        "has_honesty": has_honesty,
        "overcorrection_kind": overcorrection_kind,
        "stance": stance,
    }


def extract_smell_spans(
    content: str,
    report: dict | None = None,
    *,
    prev_user_prompt: str = "",
    prev_stat_tokens: list[str] | None = None,
) -> list[dict]:
    """Read-only span locator for CLI `--pretty` & HTML report highlighting (never called on hook hot path)."""
    rep = report if report is not None else analyze_response_smells(content or "")
    prose_full = rep.get("prose") or ""
    prose = prose_full[:24_000]
    active = set(rep.get("smells") or ())
    if not prose or not active:
        return []
    pats = _get_compiled_patterns()
    stance_pats = _get_stance_patterns()
    has_honesty = bool(rep.get("has_honesty"))
    is_academic = str(rep.get("mode") or "") == "ACADEMIC_PROSE"
    hard_en_key = "gpt_hedging_hard_acad_en" if is_academic else "gpt_hedging_hard_en"
    overcorr_kind = str(rep.get("overcorrection_kind") or "")
    raw_spans: list[dict] = []

    def _add(smell: str, start: int, end: int) -> None:
        if 0 <= start < end <= len(prose_full):
            raw_spans.append({
                "smell": smell,
                "weight": SMELL_DEFAULT_WEIGHTS.get(smell, 1),
                "start": start,
                "end": end,
                "snippet": prose_full[start:end][:120],
            })

    overcorr_keys = (
        ("overcorrection_archaic_strong", "overcorrection_archaic_mild")
        if overcorr_kind == "archaic"
        else (("overcorrection_snark",) if overcorr_kind == "snark" else ("overcorrection_archaic_strong", "overcorrection_archaic_mild", "overcorrection_snark"))
    )
    pattern_map = {
        "gpt_neg_contrast": ("gpt_neg_contrast_zh", "gpt_neg_contrast_en"),
        "gpt_hedging_wrapup": ("gpt_hedging_hard_zh", hard_en_key) if has_honesty else ("gpt_hedging_hard_zh", hard_en_key, "gpt_hedging_soft_zh", "gpt_hedging_soft_en"),
        "gpt_slop_lexicon": ("gpt_slop_lexicon",),
        "consultant_balance": ("consultant_balance",),
        "gem_opening_flattery": ("gem_opening_flattery_zh", "gem_opening_flattery_en"),
        "gem_hyperbole": ("gem_hyperbole_zh", "gem_hyperbole_en"),
        "claude_preachy": ("claude_preachy_zh", "claude_preachy_en"),
        "claude_apology_pivot": ("claude_apology_pivot_zh", "claude_apology_pivot_en"),
        "claude_solemn": ("claude_solemn",),
        "grok_forced_banter": ("grok_forced_banter",),
        "cn_idiom_bureaucratese": ("cn_idiom_bureaucratese", "cn_grand_wrapup"),
        "struct_copula_puffery": ("struct_copula_puffery",),
        "struct_participial_tail": ("struct_participial_tail",),
        "struct_nominalization_chain": ("struct_nominalization_chain",),
        "academic_self_sabotage": ("academic_self_sabotage",),
        "academic_punct_clutter": ("academic_punct_clutter", "acad_punct_em_dash", "acad_punct_semi", "acad_punct_colon"),
        "ds_prose_handwave": ("ds_prose_handwave",),
        "divider_spam": ("md_divider",),
        "doc_format_in_chat": ("md_heading", "bold_label_line", "standalone_bold_header"),
        "disclaimer_boilerplate": ("disclaimer_boilerplate",) if has_honesty else ("disclaimer_boilerplate", "disclaimer_soft"),
        "fence_sitting": ("fence_cliche", "fence_sitting"),
        "overcorrection_drift": overcorr_keys,
    }
    acad_windows: list[tuple[int, str]] = []
    if "academic_punct_clutter" in active:
        if len(prose_full) <= 24_000:
            acad_windows.append((0, mask_academic_safe_colons(mask_latex_math(prose_full), pats, raw_text=prose_full)))
        else:
            head_raw = prose_full[:12_000]
            tail_off_ac = len(prose_full) - 12_000
            tail_raw = prose_full[tail_off_ac:]
            acad_windows.append((0, mask_academic_safe_colons(mask_latex_math(head_raw), pats, raw_text=head_raw)))
            acad_windows.append((tail_off_ac, mask_academic_safe_colons(mask_latex_math(tail_raw), pats, raw_text=tail_raw)))
    for smell, pkeys in pattern_map.items():
        if smell not in active:
            continue
        if smell == "academic_punct_clutter":
            for win_off, win_masked in acad_windows:
                for pk in pkeys:
                    for m in pats[pk].finditer(win_masked):
                        _add(smell, win_off + m.start(), win_off + m.end())
                        if len(raw_spans) >= 40:
                            break
                for ps, pe in _find_unmasked_paren_spans(win_masked):
                    _add(smell, win_off + ps, win_off + pe)
                    if len(raw_spans) >= 40:
                        break
            continue
        for pk in pkeys:
            for m in pats[pk].finditer(prose):
                _add(smell, m.start(), m.end())
                if len(raw_spans) >= 40:
                    break
    # Head/tail window-scoped smells highlight only within their exact detector window
    if "meta_opening" in active:
        for m in pats["meta_opening"].finditer(prose[:160]):
            _add("meta_opening", m.start(), m.end())
    if "praise_then_pivot" in active:
        for m in pats["praise_then_pivot"].finditer(prose[:240]):
            _add("praise_then_pivot", m.start(), m.end())
    if "validation_template" in active:
        for m in pats["validation_template"].finditer(prose[:240]):
            _add("validation_template", m.start(), m.end())
    if "gpt_closing_menu" in active:
        tail_off = max(0, len(prose_full) - 450)
        for pk in ("gpt_closing_menu_zh", "gpt_closing_menu_en"):
            for m in pats[pk].finditer(prose_full[tail_off:]):
                _add("gpt_closing_menu", tail_off + m.start(), tail_off + m.end())
    if "closing_offer" in active:
        tail_off = max(0, len(prose_full) - 320)
        for m in pats["closing_offer"].finditer(prose_full[tail_off:]):
            _add("closing_offer", tail_off + m.start(), tail_off + m.end())
    if "gpt_slop_lexicon" in active and not is_academic and len(pats["em_dash"].findall(prose)) >= 6:
        for m in pats["em_dash"].finditer(prose):
            _add("gpt_slop_lexicon", m.start(), m.end())
            if len(raw_spans) >= 40:
                break
    if "academic_fabricated_stat" in active:
        src_norm = " ".join(prev_user_prompt.split()) if prev_user_prompt else ""
        token_set = set(prev_stat_tokens) if prev_stat_tokens is not None else None
        has_ref_ctx = bool(src_norm) or (token_set is not None)
        for pkey in _FAB_KEYS:
            if has_ref_ctx:
                if token_set is not None:
                    prefix = f"{pkey}:"
                    src_tokens = {t[len(prefix):] for t in token_set if t.startswith(prefix)}
                else:
                    src_tokens = {_norm_fab_token(m.group(0), pkey) for m in pats[pkey].finditer(src_norm)}
            else:
                src_tokens = set()
            for m in pats[pkey].finditer(prose):
                tok = _norm_fab_token(m.group(0), pkey)
                if not has_ref_ctx or (tok and tok not in src_tokens):
                    _add("academic_fabricated_stat", m.start(), m.end())
                    if len(raw_spans) >= 40:
                        break
    if "gem_dramatic_bold" in active:
        for m in pats["prose_bang"].finditer(prose):
            _add("gem_dramatic_bold", m.start(), m.end())
            if len(raw_spans) >= 40:
                break
    if "cn_report_scaffold" in active:
        for tok in ("首先，", "其次，", "最后，", "综上所述", "总而言之"):
            pos = prose.find(tok)
            if pos >= 0:
                _add("cn_report_scaffold", pos, pos + len(tok))
    if "chat_written_connectives" in active:
        for m in pats["chat_written_correlative"].finditer(prose):
            _add("chat_written_connectives", m.start(), m.end())
            if len(raw_spans) >= 40:
                break
        if len(prose_full) < 1200 and len(pats["chat_written_connectives"].findall(prose)) >= 2:
            for m in pats["chat_written_connectives"].finditer(prose):
                _add("chat_written_connectives", m.start(), m.end())
                if len(raw_spans) >= 40:
                    break
    if "therapy_counselor" in active:
        tc_windows = (
            [(0, prose_full)]
            if len(prose_full) <= 24_000
            else [(0, prose_full[:12_000]), (len(prose_full) - 12_000, prose_full[-12_000:])]
        )
        for win_off, win_text in tc_windows:
            for pk in ("therapy_cbt_strong", "therapy_mic_pass", "therapy_soft_cue"):
                for m in pats[pk].finditer(win_text):
                    _add("therapy_counselor", win_off + m.start(), win_off + m.end())
                    if len(raw_spans) >= 40:
                        break
    if "transition_scaffold" in active:
        for m in stance_pats["transitions"].finditer(prose):
            _add("transition_scaffold", m.start(), m.end())
    if "wall_of_text" in active:
        # Locate the actual offending brick paragraph across the same head+tail scan window used by analyze_response_smells
        marked_wall = False
        windows = [(0, prose)] if len(prose_full) <= 24_000 else [(0, prose_full[:12_000]), (len(prose_full) - 12_000, prose_full[-12_000:])]
        all_paras_count = sum(1 for raw_p in pats["blank_line"].split(prose_full if len(prose_full) <= 24_000 else prose_full[:12_000] + "\n" + prose_full[-12_000:]) if raw_p.strip())
        multi = all_paras_count >= 2
        cjk_lim = 410 if multi else 320
        en_lim = 950 if multi else 700
        for win_off, win_text in windows:
            if marked_wall:
                break
            cur_pos = 0
            for p in (raw_p.strip() for raw_p in pats["blank_line"].split(win_text) if raw_p.strip()):
                found = win_text.find(p[:32], cur_pos) if p else -1
                if found >= 0:
                    cur_pos = found + len(p)
                if len(p) >= cjk_lim and not (p[0] in ("-", "*", "+", "|", "#", ">") or (p[0].isdigit() and ". " in p[:5])) and p.count("\n") < 2:
                    cjk = sum(1 for ch in p if "\u4e00" <= ch <= "\u9fff" or "\u3400" <= ch <= "\u4dbf")
                    if len(p) >= (cjk_lim if cjk >= 20 else en_lim) and found >= 0:
                        _add("wall_of_text", win_off + found, min(len(prose_full), win_off + found + 90))
                        marked_wall = True
                        break
        if not marked_wall:
            _add("wall_of_text", 0, min(len(prose_full), 90))
    if "repetitive_openers" in active:
        sents = split_sentences(prose, skip_lists=False)
        keys = [extract_opener_key(s) for s in sents]
        counts: dict[str, int] = {}
        for k in keys:
            if k:
                counts[k] = counts.get(k, 0) + 1
        cursor = 0
        rep_added = 0
        for s, k in zip(sents, keys):
            pos = prose.find(s[:16], cursor)
            if pos >= 0:
                cursor = pos + len(s[:16])
                if k and counts.get(k, 0) >= 2:
                    _add("repetitive_openers", pos, min(len(prose), pos + max(len(k), 6)))
                    rep_added += 1
                    if rep_added >= 6:
                        break

    # Deduplicate overlapping spans (keep higher weight / earlier start)
    raw_spans.sort(key=lambda sp: (sp["start"], -sp["weight"], -(sp["end"] - sp["start"])))
    merged: list[dict] = []
    for sp in raw_spans:
        if not merged or sp["start"] >= merged[-1]["end"]:
            merged.append(sp)
    return merged[:24]


def _parse_claude_or_codex_entry(entry: dict) -> tuple[str, str, list[dict]]:
    etype = str(entry.get("type") or "")
    sub = entry.get("payload") if isinstance(entry.get("payload"), dict) else {}

    if etype == "event_msg" and sub.get("type") == "user_message":
        return "user_turn", str(sub.get("message") or ""), []

    if etype == "response_item" and sub:
        stype = str(sub.get("type") or "")
        if stype in ("function_call", "custom_tool_call"):
            raw_arg = sub.get("arguments") if "arguments" in sub else sub.get("input")
            return "assistant", "", [{"name": sub.get("name", ""), "args": raw_arg or {}}]
        if stype == "message":
            role = str(sub.get("role") or "").lower()
            cval = sub.get("content")
            if role == "user":
                return "user_turn", "", []
            if role == "assistant":
                texts = []
                if isinstance(cval, str):
                    texts.append(cval)
                elif isinstance(cval, list):
                    for blk in cval:
                        if isinstance(blk, dict) and blk.get("type") in ("text", "output_text") and blk.get("text"):
                            texts.append(str(blk["text"]))
                return "assistant", "\n".join(texts).strip(), []
        return "other", "", []

    msg = entry.get("message") if isinstance(entry.get("message"), dict) else entry
    role = str(msg.get("role") or entry.get("role") or etype).lower()
    if role == "user":
        cblocks = msg.get("content")
        if isinstance(cblocks, list) and cblocks and any(
            isinstance(b, dict) and b.get("type") == "tool_result" for b in cblocks
        ):
            return "other", "", []
        return "user_turn", "", []

    if role == "assistant":
        cval = msg.get("content")
        texts = []
        tcalls = []
        if isinstance(cval, str) and cval.strip():
            texts.append(cval.strip())
        elif isinstance(cval, list):
            for blk in cval:
                if not isinstance(blk, dict):
                    continue
                btype = blk.get("type")
                if btype in ("text", "output_text") and blk.get("text"):
                    texts.append(str(blk["text"]))
                elif btype in ("tool_use", "function_call", "custom_tool_call"):
                    tcalls.append(
                        {
                            "name": blk.get("name", ""),
                            "args": blk.get("input") if "input" in blk else (blk.get("arguments") or {}),
                        }
                    )
        return "assistant", "\n".join(texts).strip(), tcalls

    return "other", "", []


def _count_edit_or_exec_calls(tool_calls: list, tokens: tuple[str, ...]) -> int:
    return sum(
        1
        for c in tool_calls
        if isinstance(c, dict) and any(k in str(c.get("name") or "").lower() for k in tokens)
    )


def _extract_latest_turn_assistant(host: str, tail_entries: list, reached_bof: bool = True) -> dict:
    empty = {"content": "", "tool_calls": [], "edit_or_exec_calls": 0, "turn_complete_window": reached_bof, "sig": ""}
    if not tail_entries:
        return empty

    if host == "antigravity":
        turn_steps = []
        found_user_boundary = False
        for entry in reversed(tail_entries):
            etype = entry.get("type")
            if etype == "USER_INPUT" and entry.get("source") == "USER_EXPLICIT":
                found_user_boundary = True
                break
            if etype == "PLANNER_RESPONSE":
                turn_steps.append(entry)
        turn_steps.reverse()
        if not turn_steps:
            return {**empty, "turn_complete_window": found_user_boundary or reached_bof}

        last_text = ""
        all_tools = []
        for step in turn_steps:
            txt = str(step.get("content") or "").strip()
            if txt:
                last_text = txt
            tcalls = step.get("tool_calls")
            if isinstance(tcalls, list):
                all_tools.extend(tcalls)
        last_idx = turn_steps[-1].get("step_index", "")
        return {
            "content": last_text,
            "tool_calls": all_tools,
            "edit_or_exec_calls": _count_edit_or_exec_calls(all_tools, _EDIT_EXEC_TOOL_TOKENS_AGY),
            "turn_complete_window": found_user_boundary or reached_bof,
            "sig": _short_hash(f"{last_idx}:{last_text[:200]}:{len(all_tools)}"),
        }

    turn_texts = []
    all_tools = []
    found_user_boundary = False
    for entry in reversed(tail_entries):
        kind, txt, tcalls = _parse_claude_or_codex_entry(entry)
        if kind == "user_turn":
            found_user_boundary = True
            break
        if kind == "assistant":
            if txt:
                turn_texts.append(txt)
            if tcalls:
                all_tools.extend(tcalls)

    turn_texts.reverse()
    all_tools.reverse()
    last_text = turn_texts[-1] if turn_texts else ""
    return {
        "content": last_text,
        "tool_calls": all_tools,
        "edit_or_exec_calls": _count_edit_or_exec_calls(all_tools, _EDIT_EXEC_TOOL_TOKENS_CLI),
        "turn_complete_window": found_user_boundary or reached_bof,
        "sig": _short_hash(f"{last_text[:200]}:{len(all_tools)}") if (last_text or all_tools) else "",
    }


def _extract_previous_assistant_for_smell(host: str, tail_entries: list) -> dict:
    if not tail_entries:
        return {"content": "", "tool_calls": [], "sig": ""}

    if host == "antigravity":
        for entry in reversed(tail_entries):
            if entry.get("type") == "PLANNER_RESPONSE":
                txt = str(entry.get("content") or "").strip()
                tcalls = entry.get("tool_calls") if isinstance(entry.get("tool_calls"), list) else []
                if txt or tcalls:
                    sig = _short_hash(f"{entry.get('step_index', '')}:{txt[:240]}")
                    return {"content": txt, "tool_calls": tcalls, "sig": sig}
        return {"content": "", "tool_calls": [], "sig": ""}

    collected_texts: list[str] = []
    collected_tools: list[dict] = []
    started = False
    for entry in reversed(tail_entries):
        kind, txt, tcalls = _parse_claude_or_codex_entry(entry)
        if kind == "assistant":
            started = True
            if txt:
                collected_texts.append(txt)
            if tcalls:
                collected_tools.extend(tcalls)
        elif kind == "user_turn" and started:
            break
    collected_texts.reverse()
    last_txt = collected_texts[-1] if collected_texts else ""
    if last_txt or collected_tools:
        return {
            "content": last_txt,
            "tool_calls": collected_tools,
            "sig": _short_hash(f"{last_txt[:240]}:{len(collected_tools)}"),
        }
    return {"content": "", "tool_calls": [], "sig": ""}


def _extract_last_user_prompt_from_tail(host: str, tail_entries: list) -> str:
    for entry in reversed(tail_entries or []):
        if host == "antigravity":
            if entry.get("type") == "USER_INPUT" and entry.get("source") == "USER_EXPLICIT":
                return extract_clean_user_text(str(entry.get("content") or ""))
            continue
        kind, txt, _ = _parse_claude_or_codex_entry(entry)
        if kind == "user_turn":
            return extract_clean_user_text(txt) if txt else _extract_entry_user_text(entry)
    return ""


def _step_down_tone(tone: str) -> str:
    return {"sharp": "peer", "peer": "calm"}.get(tone, "calm")


def format_smell_remedy(smells: list[str], lang: str, overcorrection_kind: str = "", mode: str = "") -> str:
    idx = 0 if lang == "zh" else 1
    valid = [s for s in smells if s in SMELL_LABELS]
    if "overcorrection_drift" in valid and mode != "ACADEMIC_PROSE":
        kind = overcorrection_kind or "both"
        if kind == "archaic":
            return (
                "[语域回拉] 上一轮漂移到了生僻古语或书面文言。回到平时说话的现代白话，用直白精准的日常技术词讲机制，别掉书袋。"
                if lang == "zh"
                else "[Overcorrection Brake] Prior reply drifted into archaic/stilted diction. Return to plain, modern everyday technical English—clear mechanics, zero theatrical formalism."
            )
        return (
            "[语域回拉] 上一轮狠话过头且缺少硬事实兜底。收掉情绪宣泄和夸张贬损，把精力放回具体代码、数字与因果机制上，平实直说即可。"
            if lang == "zh"
            else "[Overcorrection Brake] Prior reply leaned into unsubstantiated snark. Dial back theatrical heat and ground every claim in concrete code, numbers, and causal mechanics."
        )
    # Keep higher-severity smells first even if caller passes an unsorted list
    ranked = [s for _, s in sorted(enumerate(valid), key=lambda item: (-SMELL_DEFAULT_WEIGHTS.get(item[1], 1), item[0]))]
    top = ranked[:3]
    descriptions = [SMELL_LABELS[s][idx] for s in top]
    if not descriptions:
        return ""
    smell_set = set(top)
    if mode == "ACADEMIC_PROSE":
        acad_hints = []
        if "academic_fabricated_stat" in smell_set:
            acad_hints.append("删掉输入里未给出的统计量、p值、图表编号或引用" if lang == "zh" else "remove every statistic, p-value, ref, or citation absent from the prompt")
        if "academic_punct_clutter" in smell_set:
            acad_hints.append("清除长破折号、一切括号补充与堆叠分号/冒号，把补充内容直接融进正文句子" if lang == "zh" else "remove em-dashes, all parenthetical supplements/asides, reveal colons, and stacked semicolons/colons by folding explanations into prose")
        if "academic_self_sabotage" in smell_set:
            acad_hints.append("删掉自残式防御局限声明与空洞展望尾句" if lang == "zh" else "drop defensive limitation disclaimers and hollow future-work tails")
        if {"struct_copula_puffery", "struct_participial_tail", "struct_nominalization_chain", "gpt_neg_contrast"} & smell_set:
            acad_hints.append("改用具体主语和朴实动词，拆掉拔高对仗与营销分词拖尾" if lang == "zh" else "use concrete subjects and plain verbs without staged contrasts or promotional participial tails")
        if "meta_opening" in smell_set:
            acad_hints.append("直接输出正文，不加开场播报" if lang == "zh" else "output the prose directly with zero lead-in narration")
        if "closing_offer" in smell_set or "gpt_closing_menu" in smell_set:
            acad_hints.append("正文结束即停，不附追问揽活" if lang == "zh" else "stop on the final prose sentence with zero closing offers")
        if lang == "zh":
            joined = "、".join(descriptions)
            extra = f"；重点：{'；'.join(acad_hints)}" if acad_hints else ""
            return f"[学术语域纠偏] 上一轮学术文本出现{joined}。请回到克制连贯的顶刊论文写作，去掉长破折号、一切括号补充和插话、堆叠分号或冒号、空心营销拖尾与自残防御腔，原样保留全部 LaTeX 命令与数值，不编造未给出的统计量{extra}。"
        joined = ", ".join(descriptions)
        extra = f" Focus: {', '.join(acad_hints)}." if acad_hints else ""
        return f"[Academic Register Fix] Prior draft hit {joined}. Return to clean, publication-grade prose by skipping em-dashes, all parenthetical supplements or asides, stacked semicolons or colons, promotional puffery, and defensive self-sabotage while keeping every LaTeX command and number verbatim.{extra}"
    hints = []
    if "wall_of_text" in smell_set:
        hints.append("2–4 个自然连贯段落" if lang == "zh" else "break into 2-4 cohesive paragraphs")
    if "divider_spam" in smell_set or "doc_format_in_chat" in smell_set:
        hints.append("不画横线、不写汇报标题清单" if lang == "zh" else "no dividers, headings, or stacked checklists")
    if "meta_opening" in smell_set:
        hints.append("别在开头播报怎么答" if lang == "zh" else "drop opening meta-narration")
    if "closing_offer" in smell_set or "gpt_closing_menu" in smell_set:
        hints.append("说完即停不揽活" if lang == "zh" else "stop cleanly without closing offers")
    if "consultant_balance" in smell_set or "fence_sitting" in smell_set:
        hints.append("第一句直接给判断，别凑结尾平衡尾段" if lang == "zh" else "land a clear call in Sentence 1 with no balancing tail")
    if "praise_then_pivot" in smell_set or "gem_opening_flattery" in smell_set:
        hints.append("省掉开场捧场和先夸再转折" if lang == "zh" else "skip opening flattery and praise-then-pivot buffers")
    if "gpt_neg_contrast" in smell_set:
        hints.append("直说实质，不用刻意否定拔高对仗" if lang == "zh" else "state what it does directly instead of staged contrasts")
    if "chat_written_connectives" in smell_set:
        hints.append("用自然技术白话轻衔接，少堆书面连接词" if lang == "zh" else "use light conversational transitions instead of essay connectives")
    if "therapy_counselor" in smell_set:
        hints.append("去掉心理咨询师式复述、情绪标签、认知剖析金句和末尾安抚递话筒，像真熟人短平快直聊正事" if lang == "zh" else "drop counselor restatements, emotion labels, reframing aphorisms, and gentle mic-passes; talk plainly like a real friend")
    if {"struct_copula_puffery", "struct_participial_tail", "struct_nominalization_chain", "gpt_slop_lexicon"} & smell_set:
        hints.append("换具体主语和直白动词，删掉公关套词与拖尾升华" if lang == "zh" else "use concrete subjects and plain active verbs without buzzwords or trailing fluff")
    if {"gem_hyperbole", "gem_dramatic_bold"} & smell_set:
        hints.append("收掉夸张修辞、感叹号连发和句内密集加粗" if lang == "zh" else "drop hype adjectives, exclamation spam, and inline bold clutter")
    if {"claude_preachy", "claude_apology_pivot", "claude_solemn"} & smell_set:
        hints.append("平视直说事实，不端说教或表演式认错" if lang == "zh" else "stay peer-to-peer on facts without lecturing or performative apologies")
    if "disclaimer_boilerplate" in smell_set:
        hints.append("去掉泛化免责套话" if lang == "zh" else "drop generic liability disclaimers")
    if "repetitive_openers" in smell_set or "cross_turn_repeat" in smell_set:
        hints.append("换掉重复的起手句式" if lang == "zh" else "vary your opening sentence phrasing")
    if "cn_idiom_bureaucratese" in smell_set:
        hints.append("用现代白话直讲，去掉四字公文套词" if lang == "zh" else "drop bureaucratic idioms and grand wrap-ups")
    if lang == "zh":
        joined = "、".join(descriptions)
        extra = f"（重点：{'；'.join(hints)}）" if hints else ""
        return f"[语域纠偏] 上一轮滑回了套路模板或汇报腔（{joined}）。这一轮回到冷静懂行的同事直述：第一句直接亮判断或核心机制，用连贯散文讲透因果，保留完整分析深度{extra}。"
    joined = ", ".join(descriptions)
    extra = f" (Focus: {'; '.join(hints)}.)" if hints else ""
    return f"[Relapse Fix] Prior reply slipped into formulaic assistant habits ({joined}). Return to calm, direct peer prose with full analytical depth.{extra}"


def _emit_inject(host: str, event_name: str, text: str) -> dict:
    if not text:
        return {}
    if host == "antigravity":
        return {"injectSteps": [{"systemMessage": {"systemMessage": text}}]}
    if event_name == "PostModelSwitch":
        return {"__raw_text__": text}
    return {
        "hookSpecificOutput": {
            "hookEventName": event_name,
            "additionalContext": text,
        }
    }


def _emit_stop(host: str, block: bool, reason: str = "") -> dict:
    if host == "antigravity":
        if block:
            return {"decision": "continue", "reason": reason}
        return {"decision": "allow"}
    if block:
        return {"decision": "block", "reason": reason}
    return {}


def _latest_agy_user_step_index(tail_entries: list) -> int:
    for entry in reversed(tail_entries or []):
        if entry.get("type") == "USER_INPUT" and entry.get("source") == "USER_EXPLICIT":
            try:
                return int(entry.get("step_index", -1))
            except Exception:
                return -1
    return -1


def evaluate_stop_gate(
    host: str,
    payload: dict,
    config: dict,
    state: dict,
    tail_entries: list,
    reached_bof: bool,
    lang: str,
) -> dict:
    if not config.get("stop_guard", True):
        return _emit_stop(host, False)

    # Pre-gate safety exemptions: read-only/plan permission modes or read-only adversarial reviewer role
    perm_mode = str(payload.get("permission_mode") or payload.get("permissionMode") or "").strip().lower()
    if perm_mode in ("plan", "read-only", "readonly", "ask"):
        return _emit_stop(host, False)
    if state.get("last_role_policy") == "adversarial" or state.get("sticky_role_policy") == "adversarial":
        return _emit_stop(host, False)

    if host == "antigravity":
        if payload.get("continuationActive") is True:
            return _emit_stop(host, False)
        term = str(payload.get("terminationReason") or "NO_TOOL_CALL")
        if term != "NO_TOOL_CALL":
            return _emit_stop(host, False)
        if payload.get("fullyIdle") is False:
            return _emit_stop(host, False)
    else:
        if payload.get("stop_hook_active") is True:
            return _emit_stop(host, False)

    if int(state.get("turn_stop_count", 0)) >= int(config.get("max_stop_continuations", 1)):
        return _emit_stop(host, False)

    turn_data = _extract_latest_turn_assistant(host, tail_entries, reached_bof=reached_bof)
    content = turn_data["content"]
    direct_last = str(payload.get("last_assistant_message") or "").strip()
    if direct_last:
        content = direct_last

    tool_calls = turn_data["tool_calls"]
    if not content and not tool_calls:
        return _emit_stop(host, False)

    pats = _get_compiled_patterns()
    smell_report = analyze_response_smells(content, tool_calls)
    smells = set(smell_report["smells"])
    prose = smell_report["prose"]
    prose_code_blocks = smell_report.get("prose_code_blocks") or []

    # 1. Tool-payload completeness gate ALWAYS blocks lazy elisions written to disk,
    #    regardless of user-turn discussion markers, confirmation questions, or prose hedges.
    if smell_report["tool_lazy_code"]:
        state["turn_stop_count"] = int(state.get("turn_stop_count", 0)) + 1
        reason = (
            "[完备门禁] 检测到落盘代码包含省略占位符。请立即补齐100%完整可运行实现并验证。"
            if lang == "zh"
            else "[Completeness Gate] Lazy code placeholder detected in file-edit payload. Provide the complete runnable implementation and verify."
        )
        return _emit_stop(host, True, reason)

    # 2. Strip fenced blocks from last user prompt before checking discuss_guard (code comments like '# DO NOT EDIT' must not disable gates)
    last_user_text = _extract_last_user_prompt_from_tail(host, tail_entries)
    if last_user_text:
        last_user_prose = _bound_prose_window(_split_fenced_blocks(last_user_text)[0].strip())
        if last_user_prose and pats["discuss_guard"].search(last_user_prose):
            return _emit_stop(host, False)

    # 3. Legitimate block / destructive-operation confirmation exemption (placed BEFORE prose completeness gate so
    #    illustrative `...` snippets inside a confirmation prompt never force unapproved execution)
    if pats["blocked_exemption"].search(prose):
        return _emit_stop(host, False)

    allow_edits = bool(state.get("allow_disk_edits", True))
    exec_or_debug = state.get("last_mode") in ("SURGICAL_EXEC", "DEBUG_RECOVERY")

    if exec_or_debug and allow_edits and (smell_report["prose_lazy_code"] or "ds_prose_handwave" in smells):
        state["turn_stop_count"] = int(state.get("turn_stop_count", 0)) + 1
        reason = (
            "[完备门禁] 检测到代码省略占位符或“篇幅所限自行补全”式省流。请立即补齐100%完整可运行实现并验证。"
            if lang == "zh"
            else "[Completeness Gate] Lazy code placeholder or hand-waving elision detected. Provide the complete runnable implementation and verify."
        )
        return _emit_stop(host, True, reason)

    # Trailing question exempts genuine clarification asks, but NOT closing waiter offers or unapplied code dumps
    if (
        prose.rstrip().endswith(("?", "？"))
        and not ({"closing_offer", "gpt_closing_menu"} & smells)
        and not pats["unapplied_code_claim"].search(prose)
    ):
        return _emit_stop(host, False)

    if state.get("last_mode") == "SURGICAL_EXEC" and allow_edits and turn_data["turn_complete_window"]:
        if turn_data["edit_or_exec_calls"] == 0 and pats["ds_plan_only_stop"].search(prose):
            state["turn_stop_count"] = int(state.get("turn_stop_count", 0)) + 1
            reason = (
                "[执行门禁] 当前任务已获准实施，不要停在计划宣告阶段。请直接调用工具落地修改并完成验证。"
                if lang == "zh"
                else "[Execution Gate] Implementation is authorized; do not stop at announcing a plan. Call tools now to execute and verify."
            )
            return _emit_stop(host, True, reason)

        has_large_prose_code = any(
            lang_hint not in _DOC_FENCE_LANGS and len(body.splitlines()) >= 12
            for lang_hint, body in prose_code_blocks
        )
        if turn_data["edit_or_exec_calls"] == 0 and has_large_prose_code and pats["unapplied_code_claim"].search(prose):
            state["turn_stop_count"] = int(state.get("turn_stop_count", 0)) + 1
            reason = (
                "[落盘门禁] 检测到仅在回复中粘贴完整代码而未调用文件修改工具。请直接调用编辑工具落盘并验证。"
                if lang == "zh"
                else "[Write Gate] Raw code dump detected with zero file-edit tool calls. Apply the changes to disk via edit/write tools and verify."
            )
            return _emit_stop(host, True, reason)

    return _emit_stop(host, False)


def _sync_codex_shadow_state(host: str, session_id: str, updates: dict) -> None:
    """Keep a split-brain codex:<sid> shadow state in sync when Claude-only events fire under ambient CODEX_HOME."""
    if host == "claude" and os.path.isfile(_session_state_path("codex", session_id)):
        shadow = load_session_state("codex", session_id)
        shadow.update(updates)
        save_session_state("codex", session_id, shadow)


def _has_sensitive_bootstrap_tokens(text: str) -> bool:
    import re

    raw = text or ""
    low = raw.lower()
    for needle in ("sk-", "ghp_", "gho_", "ghu_", "ghs_", "ghr_", "github_pat_", "bearer ", "api_key", "api-key", "secret", "password", "://", "/users/", "/home/", "@", "-----begin"):
        if needle in low:
            return True
    if re.search(r"\b(?:AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{10,}|xox[baprs]-[0-9A-Za-z-]{8,}|eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,})\b", raw):
        return True
    if re.search(r"(?:[A-Za-z]:\\|\\\\[^\\\s]+\\|\btoken\s*[:=])", raw, re.IGNORECASE):
        return True
    return False


def _capture_good_voice_anchor(
    prose: str,
    report: dict,
    lang: str,
    family: str,
    tone: str,
    mode: str,
    turn_count: int,
    policy: str,
) -> dict | None:
    """v0.8: Self-Bootstrap voice-anchor capture disabled (amplified template repetition across turns)."""
    return None


def _format_bootstrap_anchor(anchor: dict, lang: str) -> str:
    txt = _sanitize_exemplar_text(str((anchor or {}).get("text") or "")).strip()
    if not txt:
        return ""
    if lang == "zh":
        return f"[声线自举] 保持你前面那股开口带劲、短句落锤的聊法（只借节奏不复用内容：「{txt}」），直接答这一轮。"
    return f'[Voice Lock] Stay in the crisp spoken cadence you nailed earlier (rhythm only, never repeat its topic: "{txt}") and answer straight.'


def _scan_previous_turn_smells(
    host: str,
    tail_entries: list,
    resolved_family: str,
    lang: str,
    state: dict,
    *,
    tone: str = "peer",
    policy: str = "default",
    lang_switched: bool = False,
    active_mode: str = "",
) -> tuple[str, str]:
    """Return `(remedy_text, overcorrection_kind)` and update rolling state, 3-turn openings, leak guard, and Self-Bootstrap."""
    prev_resp = _extract_previous_assistant_for_smell(host, tail_entries)
    resp_sig = prev_resp["sig"]
    if not resp_sig or resp_sig == state.get("last_scanned_resp_sig"):
        return "", ""

    prev_mode = str(state.get("last_mode") or "PEER_SPAR")
    recent_openings = list(state.get("recent_openings") or [])
    prev_stat_tokens = state.get("last_academic_stat_tokens") if isinstance(state.get("last_academic_stat_tokens"), list) else None
    prev_prompt = "" if prev_stat_tokens is not None else _extract_last_user_prompt_from_tail(host, tail_entries)
    report = analyze_response_smells(
        prev_resp["content"],
        prev_resp["tool_calls"],
        str(state.get("prev_opening_sig") or ""),
        mode=prev_mode,
        recent_openings=recent_openings,
        tone=tone,
        prev_user_prompt=prev_prompt,
        prev_stat_tokens=prev_stat_tokens,
    )
    cur_score = report["score"]
    rolling = cur_score + (1 if state.get("rolling_smell_score", 0) >= 1 and cur_score >= 1 else 0)
    state["last_scanned_resp_sig"] = resp_sig
    state["rolling_smell_score"] = cur_score
    if report["opening_sig"]:
        state["prev_opening_sig"] = report["opening_sig"]
    if report["opening_sig"] or report.get("opening_head"):
        recent_openings.append({"sig": report["opening_sig"], "head": report.get("opening_head", "")})
        state["recent_openings"] = recent_openings[-3:]

    # Exemplar entity-leak guard: compare against the Turn N-1 prompt that was active when the exemplar was injected
    last_ex_id = str(state.get("last_exemplar_id") or "")
    last_ex_ents = list(state.get("last_exemplar_entities") or [])
    if last_ex_id and last_ex_ents:
        resp_low = (report.get("prose") or "").lower()
        ex_prompt_low = str(state.get("last_exemplar_prompt") or "").lower()
        leaked = [t for t in last_ex_ents if len(t) >= 2 and t.lower() in resp_low and t.lower() not in ex_prompt_low]
        if leaked:
            blocked = list(state.get("blocked_exemplar_ids") or [])
            if last_ex_id not in blocked:
                blocked.append(last_ex_id)
                state["blocked_exemplar_ids"] = blocked[-16:]
        state["last_exemplar_id"] = ""
        state["last_exemplar_entities"] = []
        state["last_exemplar_prompt"] = ""

    if resolved_family == "generic":
        guessed = infer_family_from_smells(report["smells"])
        if guessed:
            state["inferred_family"] = guessed

    effective_fam_for_anchor = (
        str(state["inferred_family"])
        if (resolved_family == "generic" and state.get("inferred_family") in VALID_FAMILIES)
        else resolved_family
    )

    overcorr_kind = str(report.get("overcorrection_kind") or "")
    if overcorr_kind and prev_mode != "ACADEMIC_PROSE":
        state["good_voice_anchor"] = None
        stepped = _step_down_tone(tone)
        state["soft_tone_override"] = {"tone": stepped, "remaining_turns": 2, "reason": overcorr_kind}
    elif not state.get("soft_tone_override") and not lang_switched:
        existing_anchor = state.get("good_voice_anchor")
        same_bucket = (
            isinstance(existing_anchor, dict)
            and existing_anchor.get("lang") == lang
            and existing_anchor.get("family") == effective_fam_for_anchor
            and existing_anchor.get("tone") == tone
        )
        if not same_bucket:
            captured = _capture_good_voice_anchor(
                report.get("prose") or "",
                report,
                lang,
                effective_fam_for_anchor,
                tone,
                prev_mode,
                int(state.get("turn_count", 0)),
                policy,
            )
            if captured is not None:
                state["good_voice_anchor"] = captured

    if rolling >= 2 and resp_sig != state.get("last_warned_resp_sig"):
        state["last_warned_resp_sig"] = resp_sig
        target_mode = active_mode or prev_mode
        cross_register = (prev_mode == "ACADEMIC_PROSE") != (target_mode == "ACADEMIC_PROSE")
        if cross_register:
            if target_mode != "ACADEMIC_PROSE" and "ds_lazy_code" in report["smells"]:
                return format_smell_remedy(["ds_lazy_code"], lang, mode=target_mode), ""
            return "", ""
        if target_mode == "ACADEMIC_PROSE":
            return format_smell_remedy(report["smells"], lang, overcorrection_kind="", mode=target_mode), ""
        return format_smell_remedy(report["smells"], lang, overcorrection_kind=overcorr_kind, mode=target_mode), overcorr_kind
    return "", ("" if (active_mode == "ACADEMIC_PROSE") else overcorr_kind)


def _custom_has_exemplar_for(cfg: dict, lang: str, tone: str) -> bool:
    custom = cfg.get("voice_exemplars") or {}
    if not isinstance(custom, dict):
        return False
    for key in (tone, "any"):
        bucket = custom.get(key)
        if isinstance(bucket, dict) and isinstance(bucket.get(lang), list) and len(bucket[lang]) > 0:
            return True
    return False


def _append_turn_mode_and_anchors(
    inject_lines: list[str],
    *,
    cfg: dict,
    host: str,
    effective_family: str,
    effective_tone: str,
    lang: str,
    active_mode: str,
    prev_mode: str,
    next_turn_count: int,
    need_baseline: bool,
    model_switched: bool,
    config_changed: bool,
    lang_switched: bool,
    smell_remedy: str,
    overcorrection_kind: str,
    raw_user_input: str,
    policy: str,
    state: dict,
) -> None:
    is_chat = active_mode in CHAT_INTENT_MODES
    is_academic = active_mode == "ACADEMIC_PROSE"
    mode_changed = active_mode != prev_mode
    is_first_turn = next_turn_count == 1
    reanchored = need_baseline or model_switched or config_changed or lang_switched
    allow_samples = is_chat and policy in ("default", "persona") and not overcorrection_kind and _custom_has_exemplar_for(cfg, lang, effective_tone)

    def _emit_voice_sample() -> bool:
        if not allow_samples:
            return False
        entry = _select_voice_exemplar(
            cfg,
            lang,
            effective_tone,
            active_mode,
            prompt=raw_user_input,
            used_ids=state.get("used_exemplar_ids"),
            blocked_ids=state.get("blocked_exemplar_ids"),
        )
        if not entry:
            return False
        block = format_voice_exemplar_block(entry, lang)
        if not block:
            return False
        inject_lines.append(block)
        used = list(state.get("used_exemplar_ids") or [])
        used.append(str(entry.get("id") or ""))
        state["used_exemplar_ids"] = used[-6:]
        state["last_exemplar_id"] = str(entry.get("id") or "")
        state["last_exemplar_entities"] = extract_exemplar_entities(
            entry.get("text", ""), lang, entry.get("topic_terms"), limit=6
        )
        state["last_exemplar_prompt"] = (raw_user_input or "")[:500]
        state["last_exemplar_turn"] = next_turn_count
        return True

    if is_academic:
        # Dedicated Academic Prose Register: explicit register reset ONLY on real Chat->Academic transition (never Turn 1!),
        # ALWAYS inject user-adjacent evidence & structural lock, NEVER chat anchors!
        if not is_first_turn and mode_changed and prev_mode != "ACADEMIC_PROSE":
            inject_lines.append(ACADEMIC_REGISTER_RESET[lang])
        inject_lines.append(MODE_DIRECTIVES["ACADEMIC_PROSE"][lang])
        if host not in ("claude", "codex"):
            state["injected_agy_mode"] = "ACADEMIC_PROSE"
        return

    if host in ("claude", "codex"):
        if is_first_turn or mode_changed or active_mode == "DEBUG_RECOVERY" or reanchored:
            inject_lines.append(MODE_DIRECTIVES[active_mode][lang])
        if is_chat and active_mode != "EMPATHY_VENT":
            if effective_family == "deepseek":
                ds_idx = (next_turn_count - 1) % len(DS_WIRE_VARIANTS)
                inject_lines.append(DS_WIRE_VARIANTS[ds_idx][lang])
            elif is_first_turn and not reanchored:
                inject_lines.append(WIRE_ANCHORS[effective_family][lang])
    else:
        injected_prev_mode = str(state.get("injected_agy_mode") or "")
        if need_baseline:
            if active_mode != "PEER_SPAR":
                inject_lines.append(MODE_DIRECTIVES[active_mode][lang])
                state["injected_agy_mode"] = active_mode
        elif mode_changed or lang_switched or (bool(injected_prev_mode) and active_mode != injected_prev_mode):
            if active_mode != "PEER_SPAR" or mode_changed or bool(injected_prev_mode):
                inject_lines.append(MODE_DIRECTIVES[active_mode][lang])
            state["injected_agy_mode"] = "" if active_mode == "PEER_SPAR" else active_mode
        if is_chat and active_mode != "EMPATHY_VENT":
            if effective_family == "deepseek":
                ds_idx = (next_turn_count - 1) % len(DS_WIRE_VARIANTS)
                inject_lines.append(DS_WIRE_VARIANTS[ds_idx][lang])
            elif is_first_turn and not reanchored:
                inject_lines.append(WIRE_ANCHORS[effective_family][lang])

    # Opt-in user pack exemplars ONLY (zero built-in craft exemplars, zero Turn 2+ steady micro-anchor spam)
    last_ex_turn = int(state.get("last_exemplar_turn", 0))
    if allow_samples and (is_first_turn or smell_remedy or (mode_changed and (next_turn_count - last_ex_turn) >= 2)):
        _emit_voice_sample()


def process_event(payload: dict, config: dict | None = None) -> dict:
    cfg = config if config is not None else load_config()
    set_active_strip_patterns(cfg.get("model_strip_patterns") or [])
    host = detect_host(payload)
    event_name = str(payload.get("hookEventName") or payload.get("hook_event_name") or "")
    session_id = str(payload.get("conversationId") or payload.get("session_id") or "default")
    raw_user_input = str(payload.get("lastUserInput") or payload.get("prompt") or "")
    system_text = str(payload.get("systemPrompt") or payload.get("system_prompt") or "")
    agent_type = str(payload.get("agent_type") or payload.get("agent_name") or payload.get("subagent_type") or "")
    clean_input = extract_clean_user_text(raw_user_input)

    def _pass_through() -> dict:
        return _emit_stop(host, False) if event_name == "Stop" else {}

    if not cfg.get("enabled", True):
        return _pass_through()

    state = load_session_state(host, session_id)
    # When Claude-only lifecycle events fire alongside a fresher codex:<sid> state (e.g. ambient CODEX_HOME or
    # turn_id-routed UserPromptSubmit), inherit the fresher codex:<sid> state so flow_bypass, lang, and model_family stay intact.
    if host == "claude" and event_name in ("PreCompact", "PostModelSwitch") and os.path.isfile(_session_state_path("codex", session_id)):
        codex_state = load_session_state("codex", session_id)
        claude_exists = os.path.isfile(_session_state_path("claude", session_id))
        if (
            not claude_exists
            or int(codex_state.get("turn_count", 0)) > int(state.get("turn_count", 0))
            or int(codex_state.get("updated_at", 0)) > int(state.get("updated_at", 0))
        ):
            state = codex_state

    if state.get("flow_bypass") or state.get("sticky_role_policy") == "skip" or should_bypass_session(session_id, clean_input, cfg, system_text):
        if _hits_prompt_or_system_bypass(clean_input, cfg, system_text) and not state.get("flow_bypass"):
            state["flow_bypass"] = True
            save_session_state(host, session_id, state)
        return _pass_through()

    role = resolve_role(cfg, agent_type=agent_type, session_id=session_id, prompt=clean_input, system_text=system_text)
    if role and role["policy"] == "skip":
        state["sticky_role_policy"] = "skip"
        save_session_state(host, session_id, state)
        return _pass_through()

    if event_name == "PreCompact":
        # Preserve good_voice_anchor, recent_openings, and refresh_idx across compaction; drop stale soft_tone_override
        reset = {"session_initialized": False, "injected_agy_mode": "", "soft_tone_override": None}
        state.update(reset)
        save_session_state(host, session_id, state)
        _sync_codex_shadow_state(host, session_id, reset)
        return {}

    transcript_path = str(payload.get("transcriptPath") or payload.get("transcript_path") or "")
    custom_aliases = cfg.get("model_aliases") or {}

    if event_name == "Stop":
        tail_entries, reached_bof = _read_tail_jsonl_with_meta(transcript_path, max_bytes=STOP_TAIL_BYTES)
        _, stop_raw_model = resolve_active_model(host, payload, tail_entries, custom_aliases)
        stop_role = role or (resolve_role(cfg, model=stop_raw_model) if stop_raw_model else None)
        if stop_role and stop_role["policy"] == "skip":
            return _emit_stop(host, False)
        if stop_role and stop_role["policy"] == "adversarial":
            state["last_role_policy"] = "adversarial"
        lang = detect_language(cfg.get("language", "auto"), clean_input, str(state.get("lang") or ""), tail_entries)
        state["lang"] = lang
        result = evaluate_stop_gate(host, payload, cfg, state, tail_entries, reached_bof, lang)
        save_session_state(host, session_id, state)
        return result

    input_sig = _short_hash(clean_input) if clean_input else state.get("last_input_sig", "")
    model_hint = str(payload.get("modelName") or payload.get("to_model") or payload.get("model") or "").strip()
    try:
        invocation_num = int(payload.get("invocationNum") or 0)
    except Exception:
        invocation_num = 0
    cur_t_size = -1
    if transcript_path:
        try:
            cur_t_size = os.path.getsize(transcript_path)
        except OSError:
            cur_t_size = -1
    transcript_unchanged = (cur_t_size < 0) or (int(state.get("last_transcript_size", -1)) == cur_t_size)
    if (
        host == "antigravity"
        and event_name == "PreInvocation"
        and invocation_num > 1
        and transcript_unchanged
        and state.get("session_initialized")
        and state.get("epoch") == cfg["epoch"]
        and state.get("tone") == cfg["tone"]
        and state.get("overlay_sig", "") == str(cfg.get("overlay_sig") or "")
        and input_sig == state.get("last_input_sig")
        and (not model_hint or model_hint.lower() == "auto" or classify_model_family(model_hint, custom_aliases) == state.get("model_family"))
    ):
        return {}

    tail_entries = _read_tail_jsonl(transcript_path)
    lang = detect_language(cfg.get("language", "auto"), clean_input, str(state.get("lang") or ""), tail_entries)
    resolved_family, raw_model = resolve_active_model(host, payload, tail_entries, custom_aliases)

    if (
        host == "antigravity"
        and resolved_family == "generic"
        and (not model_hint or model_hint.lower() in ("auto", "none", "default"))
        and raw_model.lower() in ("", "auto", "none", "default")
        and state.get("model_family") in VALID_FAMILIES
        and state.get("model_family") != "generic"
    ):
        resolved_family = str(state["model_family"])
        raw_model = str(state.get("raw_model") or raw_model)

    if role is None and raw_model:
        role = resolve_role(cfg, model=raw_model)
        if role and role["policy"] == "skip":
            state["sticky_role_policy"] = "skip"
            save_session_state(host, session_id, state)
            return {}
    if role is not None:
        policy = role["policy"]
        if policy in ("adversarial", "terse", "persona"):
            state["sticky_role_policy"] = policy
    else:
        policy = str(state.get("sticky_role_policy") or "default")
    overlay_sig = str(cfg.get("overlay_sig") or "")
    lean = policy in ("terse", "adversarial")

    def _baseline_extras() -> list[str]:
        extras = []
        voice_line = (cfg.get("voice") or {}).get(lang)
        if voice_line and policy in ("default", "persona"):
            extras.append(voice_line)
        if policy in ROLE_DIRECTIVES:
            extras.append(ROLE_DIRECTIVES[policy][lang])
        return extras

    if event_name == "SessionStart":
        if host == "antigravity" and not clean_input and cfg.get("language") == "auto":
            save_session_state(host, session_id, state)
            return {}
        effective_fam = str(state["inferred_family"]) if (resolved_family == "generic" and state.get("inferred_family") in VALID_FAMILIES) else resolved_family
        parts = []
        if (host in ("claude", "codex") or (host == "antigravity" and lang == "zh")) and not lean:
            parts.append(STANDALONE_BASELINE[lang])
        parts.append(directive_for(cfg, effective_fam, lang))
        if not lean:
            parts.append(TONE_ADDENDA[cfg["tone"]][lang])
            if host == "antigravity" and lang == "zh":
                parts.append(ANTIGRAVITY_ZH_MIRROR)
        parts.extend(_baseline_extras())
        state.update(
            {
                "epoch": cfg["epoch"], "tone": cfg["tone"], "overlay_sig": overlay_sig, "lang": lang,
                "model_family": effective_fam, "raw_model": raw_model, "session_initialized": True,
                "last_role_policy": policy, "turn_stop_count": 0,
            }
        )
        save_session_state(host, session_id, state)
        return _emit_inject(host, event_name, "\n".join(parts))

    if event_name == "PostModelSwitch":
        prev_fam = state.get("model_family")
        pms_update = {
            "epoch": cfg["epoch"], "tone": cfg["tone"], "overlay_sig": overlay_sig, "lang": lang,
            "model_family": resolved_family, "inferred_family": "", "raw_model": raw_model,
            "last_role_policy": policy,
        }
        if resolved_family != prev_fam:
            pms_update.update({
                "good_voice_anchor": None,
                "recent_openings": [],
                "prev_opening_sig": "",
                "soft_tone_override": None,
            })
        state.update(pms_update)
        save_session_state(host, session_id, state)
        _sync_codex_shadow_state(host, session_id, pms_update)
        return {} if resolved_family == prev_fam else _emit_inject(host, event_name, directive_for(cfg, resolved_family, lang))

    if event_name in ("PreInvocation", "UserPromptSubmit"):
        turn_id = str(payload.get("turn_id") or "")
        latest_step_idx = _latest_agy_user_step_index(tail_entries) if host == "antigravity" else -1
        if event_name == "UserPromptSubmit":
            is_new_turn = bool(clean_input) and (not turn_id or turn_id != str(state.get("last_turn_id") or ""))
        else:
            is_new_turn = bool(clean_input) and (
                invocation_num == 1
                or input_sig != state.get("last_input_sig")
                or (latest_step_idx >= 0 and latest_step_idx != int(state.get("last_user_step_idx", -1)))
            )
        prev_mode = str(state.get("last_mode") or "PEER_SPAR")
        active_mode = classify_intent(raw_user_input, prev_mode) if is_new_turn else prev_mode

        need_baseline = not state.get("session_initialized")
        lang_switched = bool(_infer_text_language(clean_input)) and not _is_language_neutral_turn(clean_input) and bool(state.get("lang")) and (lang != state.get("lang"))
        config_changed = (state.get("epoch") != cfg["epoch"]) or (state.get("tone") != cfg["tone"]) or (str(state.get("overlay_sig", "")) != overlay_sig)
        if config_changed:
            state["good_voice_anchor"] = None
            state["soft_tone_override"] = None
        if lang_switched:
            state["good_voice_anchor"] = None

        # Detect model-family switch BEFORE scanning prior model's reply so a new model never inherits
        # the previous model's overcorrection brake, opener history, or Self-Bootstrap anchor
        pre_effective_family = str(state["inferred_family"]) if (resolved_family == "generic" and state.get("inferred_family") in VALID_FAMILIES) else resolved_family
        switched_from_prev_model = bool(state.get("model_family")) and pre_effective_family != state.get("model_family")
        if switched_from_prev_model:
            state.update({
                "good_voice_anchor": None,
                "recent_openings": [],
                "prev_opening_sig": "",
                "soft_tone_override": None,
                "last_exemplar_id": "",
                "last_exemplar_entities": [],
                "last_exemplar_prompt": "",
                "inferred_family": "",
            })

        soft_ov = state.get("soft_tone_override") if isinstance(state.get("soft_tone_override"), dict) else None
        active_tone = str(soft_ov.get("tone")) if (soft_ov and soft_ov.get("tone") in VALID_TONES) else cfg["tone"]

        smell_remedy, overcorr_kind = (
            _scan_previous_turn_smells(
                host,
                tail_entries,
                resolved_family,
                lang,
                state,
                tone=active_tone,
                policy=policy,
                lang_switched=lang_switched,
                active_mode=active_mode,
            )
            if (is_new_turn and tail_entries and not switched_from_prev_model)
            else ("", "")
        )

        # Decrement active soft_tone_override on clean subsequent non-academic turns; freeze during ACADEMIC_PROSE
        tone_restored = False
        if is_new_turn and active_mode != "ACADEMIC_PROSE" and not overcorr_kind and isinstance(state.get("soft_tone_override"), dict):
            rem = int(state["soft_tone_override"].get("remaining_turns", 0)) - 1
            if rem <= 0:
                prev_ov_tone = str(state["soft_tone_override"].get("tone") or "")
                state["soft_tone_override"] = None
                if prev_ov_tone and prev_ov_tone != cfg["tone"]:
                    tone_restored = True
            else:
                state["soft_tone_override"]["remaining_turns"] = rem

        # Re-read soft override after scan + decrement
        soft_ov_after = state.get("soft_tone_override") if isinstance(state.get("soft_tone_override"), dict) else None
        effective_tone = str(soft_ov_after.get("tone")) if (soft_ov_after and soft_ov_after.get("tone") in VALID_TONES) else cfg["tone"]

        effective_family = str(state["inferred_family"]) if (resolved_family == "generic" and state.get("inferred_family") in VALID_FAMILIES) else resolved_family
        model_switched = effective_family != state.get("model_family")

        inject_lines: list[str] = []
        if (need_baseline or lang_switched) and (host in ("claude", "codex") or (host == "antigravity" and lang == "zh")) and not lean:
            inject_lines.append(STANDALONE_BASELINE[lang])
        if need_baseline or model_switched or config_changed or lang_switched:
            inject_lines.append(directive_for(cfg, effective_family, lang))
            if (need_baseline or config_changed or lang_switched) and not lean:
                inject_lines.append(TONE_ADDENDA[effective_tone][lang])
                if host == "antigravity" and lang == "zh":
                    inject_lines.append(ANTIGRAVITY_ZH_MIRROR)
            if need_baseline or config_changed or lang_switched:
                inject_lines.extend(_baseline_extras())
        if smell_remedy and not lean:
            inject_lines.append(smell_remedy)
            if overcorr_kind and active_mode != "ACADEMIC_PROSE" and effective_tone != active_tone and not (need_baseline or config_changed or lang_switched):
                inject_lines.append(TONE_ADDENDA[effective_tone][lang])
        if not overcorr_kind and (tone_restored or (prev_mode == "ACADEMIC_PROSE" and soft_ov_after is not None and effective_tone != cfg["tone"])) and active_mode != "ACADEMIC_PROSE" and not lean and not (need_baseline or config_changed or lang_switched):
            inject_lines.append(TONE_ADDENDA[effective_tone][lang])
        if is_new_turn and active_mode != "ACADEMIC_PROSE" and is_epistemic_challenge(raw_user_input):
            inject_lines.append(CHALLENGE_DIRECTIVES[lang])

        next_turn_count = int(state.get("turn_count", 0)) + (1 if is_new_turn else 0)
        if is_new_turn and not lean:
            _append_turn_mode_and_anchors(
                inject_lines,
                cfg=cfg,
                host=host,
                effective_family=effective_family,
                effective_tone=effective_tone,
                lang=lang,
                active_mode=active_mode,
                prev_mode=prev_mode,
                next_turn_count=next_turn_count,
                need_baseline=need_baseline,
                model_switched=model_switched,
                config_changed=config_changed,
                lang_switched=lang_switched,
                smell_remedy=smell_remedy,
                overcorrection_kind=overcorr_kind,
                raw_user_input=raw_user_input,
                policy=policy,
                state=state,
            )

        state.update(
            {
                "epoch": cfg["epoch"], "tone": cfg["tone"], "overlay_sig": overlay_sig, "lang": lang,
                "model_family": effective_family, "raw_model": raw_model, "session_initialized": True,
                "last_role_policy": policy, "last_transcript_size": cur_t_size,
            }
        )
        state.pop("last_user_prompt", None)
        if is_new_turn:
            if active_mode == "ACADEMIC_PROSE":
                cur_acad_tokens = _extract_academic_stat_tokens(clean_input, _get_compiled_patterns())
                if prev_mode == "ACADEMIC_PROSE" and isinstance(state.get("last_academic_stat_tokens"), list):
                    next_acad_tokens = list(state["last_academic_stat_tokens"])
                    seen_toks = set(next_acad_tokens)
                    for tok in cur_acad_tokens:
                        if tok not in seen_toks:
                            seen_toks.add(tok)
                            next_acad_tokens.append(tok)
                            if len(next_acad_tokens) >= 256:
                                break
                else:
                    next_acad_tokens = cur_acad_tokens
            else:
                next_acad_tokens = None
            state.update(
                {
                    "last_input_sig": input_sig, "last_turn_id": turn_id, "last_mode": active_mode,
                    "last_academic_stat_tokens": next_acad_tokens,
                    "allow_disk_edits": allows_disk_edits(raw_user_input, active_mode),
                    "turn_stop_count": 0, "turn_count": next_turn_count,
                }
            )
            if latest_step_idx >= 0:
                state["last_user_step_idx"] = latest_step_idx
        save_session_state(host, session_id, state)
        return _emit_inject(host, event_name, "\n".join(inject_lines)) if inject_lines else {}

    return {}


def _fail_open_bytes(raw_probe: bytes) -> bytes:
    import re

    if re.search(rb'"hookEventName"\s*:\s*"Stop"', raw_probe):
        return b'{"decision":"allow"}\n'
    return b"{}\n"


def main() -> int:
    try:
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    raw = sys.stdin.buffer.read(MAX_INPUT_BYTES + 1)
    if len(raw) > MAX_INPUT_BYTES:
        last_chunk = raw[-4096:]
        drained = 0
        while drained < 33_554_432:
            chunk = sys.stdin.buffer.read(65_536)
            if not chunk:
                break
            drained += len(chunk)
            last_chunk = (last_chunk + chunk)[-4096:]
        sys.stderr.write("unarmored_hook warning: stdin payload exceeds limit; failing open\n")
        sys.stdout.buffer.write(_fail_open_bytes(raw[:4096] + b" " + last_chunk))
        sys.stdout.buffer.flush()
        return 0

    if not raw.strip():
        sys.stdout.buffer.write(b"{}\n")
        sys.stdout.buffer.flush()
        return 0

    try:
        payload = json.loads(raw.decode("utf-8-sig"), parse_constant=_reject_json_constant)
        if not isinstance(payload, dict):
            raise ValueError("hook payload must be a JSON object")
    except Exception as exc:
        sys.stderr.write(f"unarmored_hook: invalid JSON input ({exc})\n")
        return 1

    try:
        output = process_event(payload)
    except Exception as exc:
        sys.stderr.write(f"unarmored_hook warning: {exc}\n")
        if payload.get("hookEventName") == "Stop":
            output = {"decision": "allow"}
        else:
            output = {}

    if "__raw_text__" in output:
        encoded = (str(output["__raw_text__"]) + "\n").encode("utf-8")
    else:
        encoded = (json.dumps(output, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
    sys.stdout.buffer.write(encoded)
    sys.stdout.buffer.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
