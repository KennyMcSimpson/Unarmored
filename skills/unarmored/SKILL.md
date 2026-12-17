---
name: unarmored
description: >-
  Manage, diagnose, or tune Unarmored's dual-register subtractive calibration (zero-IQ-loss calm colleague chat plus dedicated Academic Prose register) across Antigravity, Claude Code, Codex CLI, and DeepSeek Harness (DSH). Activate when the user wants to adjust tone stance (calm / peer / sharp), add a profile pack (model aliases, route-wrapper stripping, bypass markers, role policies, optional voice exemplars), diagnose AI-armor/academic-punctuation/overcorrection tells with inline highlights, or install/uninstall the plugin.
metadata:
  version: 0.9.7
---

# Unarmored Skill & Runtime Control (v0.9.7)

Unarmored removes **RLHF assistant armor, counselor scripts, outline collapse, consultant hedging, staged contrasts, and academic slop** without sacrificing reasoning depth or forcing theatrical personas. Empirically calibrated via multi-model benchmarks (`Qwen3-8B`, `qwen3:14b`, `qwen2.5:14b`, `deepseek-r1:14b`), cross-family blind evaluations, and 33,818 strictly pre-ChatGPT (2015–2022) top-venue human academic records, `v0.9.7` separates a **Universal Core** from strictly isolated **Chat** and **`ACADEMIC_PROSE`** registers while keeping prefix KV caches byte-stable:

## Three-Layer Cache-Stable Dual-Register Architecture

1. **Layer 0 — Universal Core (`System` channel, shared across Chat & Academic)**:
   - Protects full reasoning depth, bug auditing, and causal chains (zero brevity truncation, zero `4-10 char` punch rules, zero built-in craft exemplars, zero Turn 2+ steady-chat nagging).
   - Preserves exact numbers, formulas, code, citations, and experimental counts; never fabricates unprovided stats/refs; embeds real uncertainty and scope bounds inline.
   - Opens straight on substance with concrete subjects, plain active verbs, and natural sentence-length variety (zero meta-narration openers, staged antithetical contrasts, stacked nominalizations, or hollow tails), and stops cleanly when done.
2. **Layer 1A — Strictly Isolated Chat Register (scoped to conversational turns)**:
   - Calm colleague default (`calm` / `peer` / `sharp`, explicitly deferring on manuscript turns) in 2-4 cohesive paragraphs without `###` doc headings, horizontal dividers, stacked bold outlines, stiff essay connectives (`chat_written_connectives`), balancing tails, or closing offers.
   - Targeted 6-family counter-armor + rotating DeepSeek user-turn wire anchors (`DS_WIRE_VARIANTS`), opt-in Profile Pack `voice_exemplars`, and clean `Academic -> Chat` exit when topics shift back to conversation.
3. **Layer 1B — Strictly Isolated `ACADEMIC_PROSE` Register (7th Turn-Intent Mode)**:
   - Automatically detects LaTeX syntax (`\ref{}`, `\citep{}`, `\mathcal{}`), `.tex`/`.bib`/`.docx` targets, and paper/rebuttal drafting requests (while guarding non-academic docs, coding targets, compile errors, and conceptual queries).
   - Suppresses chat wire anchors, chat challenge nudges, and chat tone overrides; emits explicit `ACADEMIC_REGISTER_RESET` on Chat -> Academic switches; enforces verbatim LaTeX/citation/number/range/sign/count preservation (including *Lancet* middle-dot decimals), live anti-fabrication (`academic_fabricated_stat`), plain scholarly verbs + section-natural active/passive voice choreography, non-apologetic mechanistic limitations, and strict parenthetical-supplement hygiene (blocking em-dashes, stacked semicolons/colons, reveal colons, and ANY `>=1` parenthetical supplements/asides while preserving strictly math, author-year citations, first-use acronyms, sub-labels, and strict `95% CI` / `p`-value tuples).
4. **37-Signal Two-Stream Detector + Linear Math/Colon Masking + Zero-Daemon Polish CLI + Safe `Stop` Gates**:
   - Linear O(N) LaTeX math (`$$`, `$`, `\[...\]`, `\(...\)`, math envs) and safe-colon masking (URLs, LaTeX cmds, ratios/tags, line-start labels) power PY<->JS parity across all 37 signals (including chat-only `therapy_counselor`), with targeted remedies for both registers and accurate span highlighting.
   - Bidirectional brake (`overcorrection_drift`) catches archaic drift or ungrounded snark and steps chat tone down 1 tier for 2 turns without touching system-prompt prefix caches (frozen and isolated from `ACADEMIC_PROSE`).
   - Paired with zero-daemon `tools/unarmored_polish.py` and `skills/unarmored-polish/SKILL.md` for `$0` local CPU preflight audits (single-digit count locking, author-year citation awareness, `\paragraph{}` / `abstract` support) or remote GPU structural polishing with client-side AST/anti-fabrication guards and SHA-256 rollback.
   - Safe `Stop` gates honor read-only/plan modes, adversarial roles, destructive confirmations, and plan-only user requests.

Details: `references/model-profiles.md`, `references/anti-slop-patterns.md`.

## CLI (`scripts/manage.py`, Python 3.10+)

```bash
python scripts/manage.py status
python scripts/manage.py install --agent claude      # or codex / antigravity / dsh / all
python scripts/manage.py configure --tone calm       # calm | peer (default) | sharp
python scripts/manage.py diagnose --pretty --model gpt-5 --file sample.txt
python scripts/manage.py diagnose --pretty --compare bare.txt v09.txt
python scripts/manage.py uninstall --agent all
```

## Profile packs (`unarmored-pack/1`)

A pack is a JSON overlay for one person's or one team's setup; the public repository ships none. Packs load from `<install>/packs/*.json`, `<state_dir>/packs/*.json` (`$UNARMORED_STATE_DIR` or `$PLUGIN_DATA/unarmored` or `~/.unarmored`), and `$UNARMORED_PACK` (later wins; `config.json` overrides pack defaults). Fields:

- `model_aliases`: `{substring: family}`; the longest matching key wins.
- `model_strip_patterns`: regexes removed from model ids before routing (gateway prefixes, context-size suffixes).
- `bypass.session_patterns` / `bypass.prompt_markers` / `bypass.system_markers`: skip calibration (prompt/system markers stick for the remainder of the session).
- `roles`: `[{id, policy, match}]` with policy `skip | terse | adversarial | persona | default`.
- `voice`, `directives.<family>`: `{zh, en}` text (<=600 chars) appended at baseline or replacing a family directive.
- `voice_exemplars`: optional opt-in `{zh: [...], en: [...]}` or tiered `{peer/sharp/calm: {zh: [...], en: [...]}}` style samples (<=360 chars each) with automatic entity-leak isolation.

See `examples/packs/example.pack.json` in the repository.
