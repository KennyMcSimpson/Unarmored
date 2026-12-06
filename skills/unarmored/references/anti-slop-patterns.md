# Two-Stream Structural, Academic & Bidirectional Anti-Slop Engine (v0.9)

## 1. Orthogonal Stream Splitting & Bilingual Structure Analysis
Every assistant turn is split in linear `O(N)` time into:
1. **`prose_stream`**: CommonMark state machine strips fenced blocks, inline code spans, Markdown image/link targets, and blockquotes.
2. **`code_stream`**: Tracks fenced code blocks separately from file-edit tool payloads (`write_file`, `edit_file`, `apply_patch`), letting `Stop` gates block lazy tool-edit payloads unconditionally while exempting illustrative code snippets in explanation/review turns.
3. **Bilingual Structure (`stance_profile`)**: Zero-dependency `split_sentences()` (protecting decimals, versions, file paths, domains, and English abbreviations like `e.g.`/`Fig.`/`et al.`) computes `opener_diversity`, `max_opener_repeat`, and 3-turn sliding `recent_openings` in <1 ms.

## 2. Detector Categories (36 Signals, Honesty-Aware, Academic-Aware, Bidirectional)
All regex patterns stay strictly bounded `O(N)` in background detectors and are never fed into model prompts:
- **Honesty Exemption**: Explicit unverified disclosures (`haven't tested`, `code-reading only`, and Chinese equivalents) exempt soft caveats (`for reference only`, `worth noting`, and Chinese equivalents) while still catching hard liability boilerplate (`as an AI`, medical/legal disclaimers) and corporate wrap-ups (`in conclusion`, `in today's fast-paced...`).
- **Academic Prose Protection (`ACADEMIC_PROSE` mode)**:
  - **`academic_punct_clutter`** (weight 2): detects prohibited em-dashes (`---`, `——`, `—`), semicolons (`;`, `；`), and explanatory prose parentheticals (`(with ...)`, `(see ...)`, etc.) outside LaTeX math (`$...$`, `$$...$$`, `\(...\)`, `\[...\]`, and math environments).
  - **`academic_self_sabotage`** (weight 2): detects defensive self-undermining limitation boilerplate and hollow boilerplate closing tails.
  - **`academic_fabricated_stat`** (weight 2): flags ungrounded `p`-values, error bars (`±`/`+/-`/`\pm`), statistical tests, or Table/Figure/Equation references introduced in assistant prose when absent from the prior user prompt.
  - **`struct_nominalization_chain`** (weight 1): flags inflated academic filler and stacked nominalization constructions (`plays a crucial role in ...`, `facilitates the ... of ...`, `provides a comprehensive ...`).
  - **Academic-Mode Exemption**: chat-only layout signals (`doc_format_in_chat`, `wall_of_text`, `fence_sitting`, `consultant_balance`, `meta_opening`, `divider_spam`, and archaic-formalism false positives) are cleanly exempted on `ACADEMIC_PROSE` turns, and academic relapses trigger `[Academic Register Fix]` instead of casual chat nudges.
- **Anti-Repetition & Bureaucratese Signals**:
  - **`repetitive_openers`** (weight 1, exempt on code/debug): repeated sentence/paragraph openings (`opener_diversity < 0.65` or `max_opener_repeat >= 3`).
  - **`cn_idiom_bureaucratese`** (weight 2 -> `cn_flagship`): stacked Chinese 4-character bureaucratic idioms and grand policy wrap-ups.
  - **`chat_written_connectives`** (weight 1 -> `cn_flagship`, strictly chat-only and exempted in `ACADEMIC_PROSE`): stiff written-essay connectives and correlative boilerplate in short conversational replies.
  - **3-Turn `cross_turn_repeat`** (weight 2): sliding 3-turn `recent_openings` window catching both exact opening repeats and A-B-A template collapses.
- **Bidirectional Overcorrection Brake**:
  - **`overcorrection_drift`** (weight 2): catches archaic/stilted drift (`whilst`, `thereof`, `herein`, `heretofore`, `notwithstanding`, and literary Chinese equivalents, exempt on code/debug/academic) OR unsubstantiated abusive snark lacking concrete code/numeric/causal grounding. Triggers `[Overcorrection Brake]` (localized per session language) and temporarily steps tone down 1 tier (`sharp -> peer -> calm`) for 2 turns.
- **Consultant Hedging, Formatting & Code Completeness**:
  - `consultant_balance`, `praise_then_pivot`, verdict-aware `fence_sitting`, `disclaimer_boilerplate`, `validation_template`, `closing_offer`, `gpt_closing_menu`, `claude_apology_pivot`, `doc_format_in_chat`, `meta_opening`, `divider_spam`, `wall_of_text`, density-aware `gem_dramatic_bold`, `transition_scaffold`, `struct_copula_puffery`, `struct_participial_tail`, `ds_lazy_code`, `ds_prose_handwave`.
- *(Removed in v0.8)*: `monotone_cadence` and `flat_textbook_voice` false-positive cadence nag detectors, built-in craft exemplars, and Self-Bootstrap voice-anchor capture.
