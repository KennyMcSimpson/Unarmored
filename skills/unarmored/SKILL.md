---
name: unarmored
description: >-
  Manage, diagnose, or tune Unarmored's dual-register subtractive calibration (zero-IQ-loss calm colleague chat plus dedicated Academic Prose register) across Antigravity, Claude Code, Codex CLI, and DeepSeek Harness (DSH). Activate when the user wants to adjust tone stance (calm / peer / sharp), add a profile pack (model aliases, route-wrapper stripping, bypass markers, role policies, optional voice exemplars), diagnose AI-armor/academic-punctuation/overcorrection tells with inline highlights, or install/uninstall the plugin.
metadata:
  version: 0.9.0
---

# Unarmored Skill & Runtime Control (v0.9)

Unarmored removes **RLHF assistant armor, outline collapse, consultant hedging, and academic slop** without sacrificing reasoning depth or forcing theatrical personas. Empirically redesigned via multi-model benchmarks (`Qwen3-8B`, `qwen3:14b`, `qwen2.5:14b`, `deepseek-r1:14b`) and cross-family blind evaluations, `v0.9` replaces v0.7's brevity/persona gimmicks with **Dual-Register Subtractive Calibration + Structural Academic Polishing**:

## Four-Layer Dual-Register Architecture

1. **Zero-IQ-Loss Reasoning & Prose Lock (`System` + `Wire` channels)**:
   - Explicitly protects full reasoning depth, bug auditing, and causal chains (zero brevity truncation, zero `4-10 char` punch rules, zero built-in craft exemplars that leak nouns, zero Turn 2+ steady-chat nagging).
   - Opens directly on concrete judgment or root cause in 2-4 cohesive paragraphs without `###` doc headings, horizontal dividers, stacked bold outlines, or closing offers.
   - Clean 3-tier tone separation (`calm` / `peer` / `sharp`) plus opt-in Profile Pack `voice_exemplars`.
2. **Dedicated `ACADEMIC_PROSE` Register (7th Turn-Intent Mode)**:
   - Automatically detects LaTeX syntax (`\ref{}`, `\citep{}`, `\mathcal{}`), `.tex`/`.bib`/`.docx` targets, and paper/rebuttal drafting requests.
   - Suppresses chat wire anchors and enforces publication-grade rules: verbatim preservation of all LaTeX commands, citations, numbers, `--` ranges, and signs; anti-fabrication guard (never invent p-values or statistics not in the input); strict claim-strength fidelity without self-sabotaging caveats; zero em-dashes, semicolons, explanatory colons, parenthetical asides, or AI cliches.
3. **Six-Family Targeted Counter-Armor + DeepSeek User-Turn Wire Anchors**:
   - **GPT / Claude / Gemini / Grok / CN Flagships**: targeted per-family subtractive fixes with clean Turn-1 anchoring and zero steady-turn spam.
   - **DeepSeek**: rotating compact user-turn wire anchors (`DS_WIRE_VARIANTS`) because reasoning-distilled checkpoints attenuate long system prompts, plus zero-elision code enforcement.
4. **35-Signal Two-Stream Detector + Live Anti-Fabrication + Academic Exemption + Safe `Stop` Gates**:
   - Adds live `academic_fabricated_stat` (catches invented `p`-values, error bars, statistical tests, or Table/Fig refs absent from the user's prompt) and `struct_nominalization_chain`, plus linear O(N) LaTeX math masking covering `$$`, `$`, `\[...\]`, `\(...\)`, and math environments.
   - Bidirectional brake (`overcorrection_drift`) catches archaic drift or ungrounded snark and steps tone down 1 tier for 2 turns without touching system-prompt prefix caches (and freezes cleanly across `ACADEMIC_PROSE` turns).
   - Paired with zero-daemon `tools/unarmored_polish.py` and `skills/unarmored-polish/SKILL.md` for `$0` local CPU preflight audits or remote GPU structural polishing with SHA-256 rollback.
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
