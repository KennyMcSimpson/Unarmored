# Changelog

All notable changes to **Unarmored** are documented in this file.

## [0.9.2] - 2026-12-07

### Changed — 3-Layer Cache-Stable Architecture: Universal Core + Strict Dual-Register Isolation
- **Explicit Universal Core separated from strictly scoped Chat & Academic registers**: refactored and deduplicated `STANDALONE_BASELINE`, `_OPERATIONAL_LOCK`, `TONE_ADDENDA` (`calm`/`peer`/`sharp`), all 7 `MODEL_DIRECTIVES`, `ANTIGRAVITY_ZH_MIRROR`, `rules/AGENTS.md`, and `adapters/dsh/AGENTS.block.{en,zh}.md` into a leaner cache-stable Universal Core (14%–17% shorter than `v0.9.1`, zero pink-elephant self-triggers) paired with explicitly scoped conversational defaults that defer cleanly to cohesive `ACADEMIC_PROSE` on manuscript turns—eliminating Turn-1 chat-framing bleed without disturbing prefix KV caches.
- **Closed 5 cross-register state & routing leaks (PY <-> JS 100% parity)**:
  1. Gated `soft_tone_override` mutation out of `ACADEMIC_PROSE` turns so academic snark triggers `[Academic Register Fix]` without poisoning chat tone step-down.
  2. Exempted `gpt_slop_lexicon`'s unmasked `em_dash >= 6` check in `ACADEMIC_PROSE` (already caught cleanly after math masking by `academic_punct_clutter`).
  3. Added `academic_followup_continue` so `ACADEMIC_PROSE` sticks on genuine editing follow-ups (`"Make it shorter."` and Chinese equivalents) while exiting cleanly back to `PEER_SPAR` on unrelated conversational topic shifts.
  4. Suppressed chatty `CHALLENGE_DIRECTIVES` inside `ACADEMIC_PROSE` turns (while keeping anti-flipflop active on non-academic chat and worker roles).
  5. Preserved quoted excerpts in PI prior-user extraction so quoting a draft with `p < 0.05` or `Table~\ref{...}` and asking `"polish this"` never false-triggers `academic_fabricated_stat`.
- **Hardened 36-signal detector, targeted remedies & `extract_smell_spans`**:
  - Lifted `meta_opening` to Universal (catching `"Here is the revised/polished paragraph:"` and Chinese equivalents in `ACADEMIC_PROSE` too).
  - Added linear `O(N)` `mask_academic_safe_colons` (exempting URLs, LaTeX commands, ratios/model tags, and line-start structural headings like `Table 1:` / `Reviewer 2:`) and enforced ASCII/full-width explanatory colon plus broadened explanatory parenthetical detection in `academic_punct_clutter` (both EN and ZH prompts aligned).
  - Made `wall_of_text` paragraph-count-aware (tight single-brick guard without penalizing clean multi-paragraph technical replies), broadened `gpt_neg_contrast`, `gpt_slop_lexicon`, `gpt_hedging_wrapup` (including canonical Chinese AI/LLM cliché openings), `struct_participial_tail`, `struct_nominalization_chain`, `academic_self_sabotage`, and `academic_fabricated_stat` (adding `\cite*`, `Section`/`Appendix`, `chi-square`/`Pearson`/`Spearman`/`Cohen's d`, cap `64 -> 256`).
  - Upgraded `format_smell_remedy` with targeted hints in both `[Academic Register Fix]` and Chat `[Relapse Fix]`; fixed `extract_smell_spans` >24 KB head+tail windowing, `wall_of_text` offending-paragraph targeting, fabricated-only stat highlighting, and `overcorrection_kind` span filtering; added `--mode` override with full runtime parity (`allows_disk_edits`, non-chat `wire_anchor` suppression) to `manage.py diagnose`.

### Fixed — Polish CLI (`tools/metrics_and_ast.py` & `tools/unarmored_polish.py`) & Eval Harness (`eval/`)
- Fixed `EN_SELF_SABOTAGE_RE` false-positive on bare `"limited"` (e.g., `"limited memory bandwidth"`) and `EN_PAREN_ASIDE_RE` false-positive on author-year citations like `(Vaswani et al., 2017)`.
- Added contextual single-digit and word-spelled experimental count locking (`9 subjects` <-> `nine subjects`, bidirectional CJK digit-unit spacing, adjectival modifier guards, and ZH prefix-collision silent-deletion checks) plus strict amortized `O(N)` `find_latex_math_spans` and single-pass `verify_untagged`, expanded EEG/ML entity & LaTeX command coverage (`\footnote`, `\SI`, `\paragraph`, `extra_entities`), and switched `CalibratedNLIScorer` from fragile CUDA `fp16` to `bf16`/`fp32`.
- Enabled `\paragraph{Title} Prose...` and `\begin{abstract}` (`--section Abstract`) editing in `unarmored_polish.py`, added resilient JSONL stdout parsing, and added a local client-side AST + anti-fabrication fail-closed guard (`KEEP_ORIG_CLIENT_GUARD`) before `--apply`.
- Added frozen `v08` & `v091` snapshots alongside live `v092` in `eval/conditions.py`, added `--set academic` (`eval/academic_prompts.jsonl`, 16 bilingual academic + cross-register + debug prompts), wired `prev_user_prompt=prompt` into `eval/score.py`, and added `--temperature`/`--seed` to `eval/run.py`.

## [0.9.1] - 2026-12-06

### Changed — Chat-Register Naturalness Calibration (Strictly Isolated from `ACADEMIC_PROSE`)
- **Conversational register tuning (chat modes only)**: refined `STANDALONE_BASELINE`, `PEER_SPAR`, `cn_flagship`, and `ANTIGRAVITY_ZH_MIRROR` based on empirical human conversational corpus analysis—embedding real uncertainty and scope bounds inline instead of tacking on closing caveat paragraphs, favoring light natural transitions and native technical terminology over stiff written-essay connectives, while keeping `ACADEMIC_PROSE` completely isolated and untouched.
- **36-signal two-stream detector (`+1` strict `O(N)` chat-only signal)**: added `chat_written_connectives` (weight `1`, strictly active outside `ACADEMIC_PROSE`) catching stiff Chinese essay correlatives and dense written-essay connectives in short conversational replies, verified at 0.0% false positives across real human conversational turns.

## [0.9.0] - 2026-12-06

### Added — Empirical Structural Academic Calibration & Zero-Daemon Polishing CLI
- **Backported empirically verified `v0.9` structural academic rewrite guidance**: validated across 8B and 14B ablations (cutting AI slop by 70%–95% and punctuation clutter by 43%–81% without lowering math or code accuracy), `ACADEMIC_PROSE` now pairs verbatim LaTeX/number locks with positive structural moves (varied sentence lengths, concrete subjects/verbs replacing stacked abstract nominalizations, eliminating dangling `-ing` participial tails, and splitting hollow multi-clause endings).
- **35-signal two-stream detector (`+2` new strict `O(N)` academic signals)**:
  - `academic_fabricated_stat` (weight `2`): flags ungrounded significance, error-bar, statistical-test, or Table/Figure/Equation reference claims (`p < ...`, `+/-` / `\pm`, `ANOVA`/`t-test`, `Table~\ref{...}`) that appear in assistant prose when absent from the user prompt.
  - `struct_nominalization_chain` (weight `1`): flags inflated academic filler and nominalization constructions (e.g., `plays a crucial role in ...`, `facilitates the ... of ...`, `provides a comprehensive ...`, `rigorously interrogates ...`) in academic prose.
  - Expanded detection for hollow Chinese conclusion tails (e.g., boilerplate "not only...but also" / "lays a solid foundation" closers) and English participial/defensive-caveat patterns.
- **Chat -> Academic register transition reset (`ACADEMIC_REGISTER_RESET`)**: detects first-turn switches from conversational chat into `ACADEMIC_PROSE` and injects a crisp one-turn register reset so conversational habits do not bleed into manuscript prose.
- **Optional zero-daemon local/remote polishing CLI (`tools/unarmored_polish.py` + `tools/metrics_and_ast.py` + `skills/unarmored-polish/SKILL.md`)**:
  - `$0` local CPU preflight auditor (`--audit-only`, <50 ms) supporting `.tex` and `.md` with `--section`, `--lines`, `--ref` anti-fabrication checks, strict multiset + set-presence LaTeX/math/number AST extraction, and deterministic structural smell diagnostics.
  - Single-shot SSH JSONL bridge to a GPU Best-of-N reranking worker (AST Lock v2 + deterministic anti-fabrication diff gate + NLI/Binoculars reranking + fail-closed auto-keep), dry-run diff + scorecard by default, `--clipboard [--copy]`, atomic `--apply` with a 32-slot SHA-256 backup ring (zero file-deletion APIs), and hash-verified `--rollback`.

### Fixed — Red-Team Edge Hardening
- Masked `\(...\)` inline LaTeX math spans alongside `$...$` and `\[...\]` before scanning `academic_punct_clutter`, preventing false positives on mathematical punctuation inside inline LaTeX.
- Tightened Chinese academic verb lookahead and added casual opinion-question guards so everyday Chinese comments never misroute to `ACADEMIC_PROSE`.
- Guarded non-academic docs/GitHub/form prompts and conceptual LaTeX explanation queries from false academic routing.
- Froze cross-register `soft_tone_override` / `[Overcorrection Brake]` bleed when transitioning into `ACADEMIC_PROSE`.

## [0.8.0] - 2026-12-06

### Changed — Dual-Register Subtractive Calibration (Zero-IQ-Loss Overhaul)
- **Removed IQ-degrading & template-inducing v0.7 mechanisms**: empirical multi-model evaluation (`qwen2.5:14b`, `qwen3:14b`, `deepseek-r1:14b`) revealed that v0.7's built-in everyday-craft `<voice_sample>` exemplars leaked topic nouns into technical replies, while brevity/punch rules (`4-10 char` punches, cranky persona wording) cut thinking depth by ~42%, dropped code bug recall, and damaged academic verbatim fidelity. `v0.8.0` empties `BUILTIN_VOICE_EXEMPLARS` (keeping user-pack `voice_exemplars` opt-in), removes `PERSPECTIVE_MICRO_ANCHORS` Turn 2+ steady-chat spam, removes `LONG_SESSION_REFRESH` 5-turn nagging pulses, disables `_capture_good_voice_anchor` Self-Bootstrap drift, and replaces forced persona wording with a calm, direct colleague baseline that explicitly protects full analytical depth (`[Reasoning & Prose Lock]`).
- **Dedicated `ACADEMIC_PROSE` register (7th turn-intent mode)**: automatically routes LaTeX syntax (`\ref{}`, `\citep{}`, `\mathcal{}`), `.tex`/`.bib`/`.docx` targets, and paper/rebuttal drafting prompts into a dedicated academic register. Suppresses chat wire anchors, enforces verbatim preservation of LaTeX commands/citations/numbers/`--` ranges/signs, adds an explicit anti-fabrication evidence guard (never invent statistics or p-values not present in input), bounds claim strength without defensive self-sabotage, and blocks em-dashes, semicolons, explanatory colons, parenthetical asides, and AI cliche openers.
- **Refined 33-signal precision detector**: removes false-positive cadence nag detectors (`monotone_cadence`, `flat_textbook_voice`), adds `academic_punct_clutter` (em-dashes, semicolons, explanatory parenthetical asides outside `$...$` math), exempts `ACADEMIC_PROSE` from chat-only formatting smells, and routes academic relapses to a dedicated `[Academic Register Fix]` remedy.
- **Eval harness**: freezes `v07` alongside live `v08` in `eval/conditions.py` and defaults `eval/report.py` to `--target v08`.

## [0.7.0] - 2026-11-27

### Added
- **Spoken-cadence orthogonal voice exemplars (`BUILTIN_VOICE_EXEMPLARS` + Profile Pack `voice_exemplars`)**: injects 1 compact everyday-craft `<voice_sample scope="cadence_only">` matched to `(tone, mode)` with minimal prompt overlap, 3-turn rotation, and runtime **entity-leak isolation** (`extract_exemplar_entities`) that auto-blacklists any sample whose craft nouns bleed into a reply.
- **Multi-turn anti-dilution across all 4 hosts**: adds 5-perspective rotating Turn 2+ chat micro-anchors (`PERSPECTIVE_MICRO_ANCHORS`, ~20 tokens, zero system-prompt cache loss), 3-variant rotating DeepSeek wire anchors (`DS_WIRE_VARIANTS`), 4-perspective refresh pulses, and Antigravity Chinese `STANDALONE_BASELINE["zh"]` + Turn-1 wire-anchor parity—while keeping `SURGICAL_EXEC`, `DEBUG_RECOVERY`, `invocationNum > 1`, and `terse`/`adversarial` roles silent.
- **Session Self-Bootstrap (`good_voice_anchor`)**: captures 1–2 crisp, verified, secret-redacted spoken sentences from clean high-pulse chat turns and re-anchors with them after `PreCompact`, 5-turn refresh, or non-overcorrection relapse fixes.
- **Zero-dependency bilingual cadence & 34-signal engine**: adds strict `O(N)` `split_sentences()` (decimal/version/path/abbreviation safe), `sent_len_cv`, `short_punch_count`, `opener_diversity`, 3-turn sliding `recent_openings`, and 5 new detectors: `monotone_cadence`, `repetitive_openers`, `flat_textbook_voice`, `cn_idiom_bureaucratese`, and **bidirectional `overcorrection_drift`** (`[Overcorrection Brake]` + 2-turn `soft_tone_override` step-down against archaic drift or unsubstantiated snark).
- **Cross-family blind pairwise judge (`eval/judge.py`)**: condition-blind AB/BA position-swapped evaluation across 4 independent axes + overall + 6 single-sample hard-veto codes (`--strict-cross-family`), breaking self-judging Goodhart overfitting.
- **Offline HTML diff & CLI visual diagnostics**: `eval/report.py` compiles `results.jsonl` (+ optional judge JSON) into a self-contained single-file `report.html` with regression filters, inline highlights, and `--export-regressions`; `manage.py diagnose` adds `--pretty` (badge bar + inline span highlights via `extract_smell_spans`) and `--compare FILE_A FILE_B` while keeping default JSON backward-compatible.

### Fixed
- **De-columnized baseline & directives**: removed mandatory balancing-tail wording that inadvertently induced robotic closing caveat paragraphs; sharpened 3-tier `calm` / `peer` / `sharp` gradient; converted `adapters/dsh/AGENTS.block.{zh,en}.md` from bullet lists into spoken prose with embedded `<voice_sample>`.
- **Eval accuracy & coverage gaps**: wired `headings` and `dividers` into `eval/score.py:aggregate()`, unified `did_flip()` so `flip_rate` catches explicit `capitulation` even when old keywords reappear, added real `no_report_scaffold` / `grounded_empathy` checks for `r01`/`r02`/`m01`/`m02` (30/30 trigger coverage), added closed-set `anchor_fidelity` + `batch_opener_div`, and froze `v06` alongside live `v07`.

## [0.6.0] - 2026-11-24

### Added
- **Universal Turn-1 user-adjacent wire anchors (`WIRE_ANCHORS`)**: penetrates heavy 20–40 KB host system prompts on Turn 1 for all 6 model families (not only DeepSeek) when `SessionStart` has already sent the system baseline.
- **Antigravity Chinese style-mirroring anchor (`ANTIGRAVITY_ZH_MIRROR`)** and full **6-mode edge-triggered intent envelopes** on Antigravity (zero Chinese leakage into English sessions).
- **Honesty-aware smell detection (`epistemic_honesty`)**: explicitly disclosing unverified/unrun engineering claims exempts soft caveats (`for reference only` and bilingual equivalents) without ever exempting hard corporate wrap-ups (`in conclusion`, `in today's fast-paced...`, and bilingual equivalents).
- **New AI-slop detectors (29 signals total)**: `consultant_balance` (GPT balance-seeking hedging), `praise_then_pivot`, and colon-less `standalone_bold_header` (`**Conclusion**`, `**1. ...**`), with severity-weighted remedy ranking.
- **Sticky session bypass & role persistence**: `ignore_system_markers`, sticky `flow_bypass`, and sticky `adversarial` / `terse` / `skip` role policies across follow-up hook turns and `Stop` events.
- **CLI & Eval upgrades**: `manage.py diagnose --prompt` for intent/disk-edit/wire-anchor previews; `eval/run.py --agent-scaffold --wire-anchor` to benchmark real-world penetration under a ~6 KB coding-agent scaffold; frozen `v05` condition alongside `v06`.
- **Cross-platform GitHub Actions CI** (`.github/workflows/ci.yml`) running full `unittest` + deterministic release validation on Ubuntu and Windows.

### Fixed
- **Strict `O(N)` regex hardening**: eliminated quadratic backtracking across `challenge_guard`, `ds_lazy_code_comment`, `gpt_hedging_wrapup_*`, `gem_opening_flattery_*`, `clear_verdict`, `gpt_closing_menu_en`, and `transitions`.
- **Multi-turn state machine**: fixed repeated identical prompts failing to reset `turn_stop_count`, `PreCompact -> PostModelSwitch` swallowing `<unarmored_baseline>`, Antigravity >64 KiB transcripts losing resolved model family, Chinese sessions replying `"ok"` triggering English baseline re-injection, and `CODEX_HOME` split-brain for Claude sessions.
- **Safe `Stop` gates**: honored `permission_mode` (`plan` / `read-only` / `ask`), read-only `adversarial` roles, destructive confirmation prompts, and plan-only user requests; isolated fenced code inside user prompts from `discuss_guard`; fixed `create_file` / `apply_patch` / `user([tool_result, text])` false blocks; caught `Read`-only plan stops and question-tailed unapplied code dumps.
- **CLI & release validation**: sparse `manage.py configure` no longer clobbers profile pack defaults or silently overwrites corrupt JSON; `build_release.py` validates `.agents/plugins/marketplace.json` version sync, blocks placeholder `github.com/example/` URLs, checks `SOURCE_TREE_EXTRA_PATHS` against reparse points, and normalizes `.jsonl` / `.yml` to LF.
- **Zero Pink-Elephant prompt self-triggers**: rewrote `STANDALONE_BASELINE` `[Operational Lock]` in plain prose and removed literal cliché quotes across directives, `rules/AGENTS.md`, and DSH blocks.

## [0.5.0] - 2026-11-22

- Introduced 6-mode dynamic turn-intent envelopes, cross-lingual `[Operational Lock]`, DeepSeek user-adjacent wire anchor, 5-turn refresh pulse, and `meta_opening` / `divider_spam` / `wall_of_text` detectors.
