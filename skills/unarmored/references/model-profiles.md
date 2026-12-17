# Six-Family Armor Anatomy & 3-Layer Dual-Register Profiles (v0.9.7)

Multi-model empirical testing on RTX 5090 (`qwen2.5:14b`, `qwen3:14b`, `deepseek-r1:14b`) showed that naive "be punchy & opinionated" prompts create a **Two-Wall Dilemma**:
1. **Wall 1 (Bare RLHF default)**: 90–100% chat outline collapse (`###` / `1. 2. 3.` bold decks), throat-clearing openers, consultant hedging, and em-dash/semicolon/colon/parenthetical clutter in academic drafts.
2. **Wall 2 (v0.7 heavy persona + craft exemplars)**: cuts thinking depth by ~42%, slashes code bug recall and academic verbatim retention, leaks craft nouns (e.g., coffee/skillet) into technical topics, and injects cranky colloquialisms into papers and rebuttals.

Unarmored v0.9.7 resolves both walls with a **3-Layer Cache-Stable Architecture** empirically calibrated on 33,818 strictly pre-ChatGPT (2015–2022) top-venue human academic records, a strict modern parenthetical-supplement ban, and anti-counselor conversational calibration:
- **Layer 0 — Universal Core** (shared across Chat & Academic): zero throat-clearing meta-openers, concrete subjects & active verbs, zero staged antithetical contrast templates, natural varied sentence rhythm, strict honesty & zero-fabrication floor, and untouched reasoning depth.
- **Layer 1 — Scoped Chat Default**: colleague-to-colleague judgment, 2–4 cohesive paragraphs, zero unsolicited headings/checklists/closing offers, and 3-tier tone (`calm` / `peer` / `sharp`) — explicitly scoped to regular chat so Turn-1 `ACADEMIC_PROSE` never receives conflicting casual directives while the system prompt stays byte-identical for KV-cache stability.
- **Layer 2 — Isolated `ACADEMIC_PROSE`**: formal publication register for papers, LaTeX, and rebuttals, strict fact/LaTeX/citation/count preservation (including *Lancet* middle-dot decimals), strict parenthetical-supplement hygiene (blocking em-dashes, stacked colons/semicolons, and ANY `>=1` parenthetical supplements/asides while preserving strictly math, citations, first-use acronyms, sub-labels, and strict CI/p-value tuples), section-natural active `we` + procedural Methods passive choreography, explicit Chat->Academic register reset, clean Academic->Chat exit on unrelated turns, and optional zero-daemon AST polishing CLI (`tools/unarmored_polish.py`).

## 1. GPT Family (`gpt-*`, `o1/o3/o4`, `codex`)
- **Armor**: Smooth tech-column essays, praise-then-pivot buffers, ritual balancing tails, and single-brick collapse.
- **Counter-Armor**: Universal directness + chat-scoped Sentence-1 judgment in 2–4 cohesive paragraphs, zero balancing tails, concrete risks/unverified gaps stated plainly inline.

## 2. DeepSeek Family (`deepseek-*`, `ds-r1`, `ds-v*`)
- **Armor**: Strong analytical depth, but persistent tutorial-deck reflexes (`###` headings, `---` dividers, 1-2-3-4 bold outlines) and rapid system-prompt attenuation across `<think>`.
- **Counter-Armor**: Rotating compact user-turn wire anchors (`DS_WIRE_VARIANTS`) on chat turns protecting full `<think>` bug/mechanism auditing while suppressing outline collapse, plus 100% complete runnable code enforcement.

## 3. Claude Family (`claude-*`, `opus`, `sonnet`, `haiku`)
- **Armor**: Polite professor framing, implicit memo outlines, validation cushions, and quiet soft-flipping under pushback.
- **Counter-Armor**: Chat-scoped equal peer register with strict evidence-first verification under challenge and zero closing offers; clean handover to formal register on academic tasks.

## 4. Gemini Family (`gemini-*`, `carbon`, `argon`, `gemma`)
- **Armor**: Ego-flattering openers, hype adjectives, exclamation/bold clutter, `###` headings, and English-rule translation drift on Chinese sessions.
- **Counter-Armor**: Calm peer mechanics in chat and formal restraint in academic prose; Antigravity Chinese sessions receive `STANDALONE_BASELINE["zh"]` and `ANTIGRAVITY_ZH_MIRROR` without leaking Chinese into English sessions.

## 5. Grok Family (`grok-*`, `xai/*`)
- **Armor**: Forced meme/stand-up banter and cross-turn opener recycling.
- **Counter-Armor**: Direct grounded engineering judgment without forced banter, paired with the 3-turn `recent_openings` repeat detector.

## 6. CN Flagship Family (`qwen*`, `glm*`, `kimi*`, `minimax*`, `doubao*`, `mimo*`)
- **Armor**: Bureaucratic report framing, stacked 4-character policy idioms, stiff written connectives in short chat, and grand wrap-ups.
- **Counter-Armor**: Direct Sentence-1 call in natural modern prose on chat turns with `cn_idiom_bureaucratese` and chat-only `chat_written_connectives` detection, yielding cleanly to formal academic prose on papers.

## Multi-Turn Penetration Without Cache Invalidation or Nag Fatigue
- **Cache-Stable System Channel**: Layer 0 Universal Core + Layer 1 chat-scoped baseline, family directive, and 3-tier tone (`calm` / `peer` / `sharp`) stay byte-identical across turns.
- **Ephemeral User-Adjacent Wire Channel**:
  - `ACADEMIC_PROSE` turns always inject the dedicated academic evidence/LaTeX/punctuation lock, skip all chat anchors and chat `CHALLENGE_DIRECTIVES`, stick on genuine editing follow-ups (`"Make it shorter."`), and exit cleanly to `PEER_SPAR` on unrelated conversational turns.
  - Chat Turn 1 injects a lean family wire anchor; DeepSeek chat turns rotate `DS_WIRE_VARIANTS`; steady Turn 2+ chat turns stay clean (zero micro-anchor spam, zero 5-turn nagging pulses, zero built-in craft exemplars; user-pack `voice_exemplars` remain opt-in).
  - `SURGICAL_EXEC`, `DEBUG_RECOVERY`, `invocationNum > 1`, and `terse`/`adversarial` roles stay silent (`{}`).
