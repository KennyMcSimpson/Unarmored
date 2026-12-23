<p align="center">
  <img src="assets/banner.svg" alt="Unarmored — Cross-family register de-armoring and grounded peer voice for Coding Agents" width="100%" />
</p>

<p align="center">
  <a href=".github/workflows/ci.yml"><img src="https://img.shields.io/badge/CI-Ubuntu%20%26%20Windows%20%7C%20Py%203.10%2F3.12-22c55e?style=flat" alt="CI" /></a>
  <img src="https://img.shields.io/badge/Version-v0.9.8-38bdf8?style=flat" alt="Version v0.9.8" />
  <img src="https://img.shields.io/badge/Python-3.10%2B%20stdlib--only-0f172a?logo=python&logoColor=38bdf8" alt="Python 3.10+ stdlib-only" />
  <img src="https://img.shields.io/badge/Hosts-Claude%20%7C%20Codex%20%7C%20Antigravity%20%7C%20DSH-1e293b" alt="Supported Hosts" />
  <img src="https://img.shields.io/badge/License-Apache--2.0-334155" alt="Apache-2.0 License" />
</p>

<p align="center">
  <a href="#quick-start">Quick Start</a> · <a href="#architecture-v09-dual-register-subtractive-loop">Architecture</a> · <a href="#empirical-validation-v098">Validation</a> · <a href="#zero-daemon-manuscript-polishing-cli">Polish CLI</a> · <a href="CHANGELOG.md">Changelog</a> · <a href="eval/README.md">Eval Harness</a>
</p>

---

**Zero-IQ-loss 3-layer dual-register calibration (Universal Core + strictly isolated Chat & Pre-2023 Top-Venue Calibrated Academic Prose) + optional zero-daemon academic polishing CLI for Claude Code, OpenAI Codex CLI, Google Antigravity, and DeepSeek Harness (DSH).**

Unarmored does not replace host tool prompts, does not install theatrical cranky-blogger personas, and requires zero trigger words. Grounded in multi-model benchmarks (`Qwen3-8B`, `qwen3:14b`, `qwen2.5:14b`, `deepseek-r1:14b`) and empirically calibrated against **33,818 strictly pre-ChatGPT (2015–2022) top-venue human academic records** (*Nature*/*Science*, NeurIPS/ICML, ICLR/JMLR, CVPR/ICCV/TPAMI, ACL/EMNLP/TACL, NeuroImage/JNE/IEEE TNSRE-TBME/HBM, *Lancet*/*npj*/JAMIA/PLOS/*eLife*, and 8 Chinese CCF-A/EI/SCI journals), `v0.9.8` separates a cache-stable **Universal Core** from strictly isolated **Chat** (holistic anti-explainer everyday dialogue unlock + `EMPATHY_VENT` wire decoupling + chat-only `therapy_counselor` detection) and **`ACADEMIC_PROSE`** registers—enforcing a strict ban on parenthetical supplements in modern academic prose while removing RLHF boilerplate, outline collapse (`###` / `1. 2. 3.` decks), consultant hedging, restrained therapist scripts, promotional participial tails, and AI slop without losing reasoning depth or verbatim technical fidelity. Bilingual English and Chinese sessions are auto-detected per turn.

---

## At a Glance: Before vs. After

> **Prompt**: *"Should a 6-person team split into microservices?"*

| Default Coding-Agent Output | With Unarmored v0.9 |
|---|---|
| *"That's a great question! Both monoliths and microservices are **mature choices**—it's **not black-and-white**, and the right choice **comes down to finding a balance**.<br>---<br>**### Pros of Microservices**<br>…(numbered outline deck)…<br>**Feel free to share your architecture diagram if you'd like me to help!**"* | **Keep the monolith for now—at six engineers, microservices usually cost more in coordination than they save in scaling.**<br><br>Independent services pay off once separate teams collide on deploy trains or a single workload needs isolated scaling. When the same small team owns both code and on-call, splitting replaces one database transaction with retries, idempotency, and distributed debugging.<br><br>Enforce clean module boundaries inside the monolith first, and extract a service only when a concrete throughput or deployment bottleneck proves it necessary. |

---

## Why Dual-Register Subtractive Calibration Beats Heavy Persona Prompts

| Real-World Failure Mode | Abstract System Prompt | Theatrical Persona / Few-Shot | **Unarmored v0.9** |
|---|---|---|---|
| **Brevity & persona gimmicks cut reasoning depth** | Leaves outline collapse intact | Drops `<think>` length & bug recall; leaks few-shot nouns | **Zero-IQ-loss `[Reasoning & Prose Lock]`**: zero built-in craft exemplars, zero `4-10 char` rules |
| **Chat rules ruin academic papers & LaTeX** | Generic prose leaks em-dashes & parens | Turns papers into casual blogger rants | **Top-Venue `ACADEMIC_PROSE` + Strict Parenthetical-Supplement Ban + Chat->Academic Reset**: verbatim LaTeX/number/middle-dot/count lock, anti-fabrication guard, section-natural voice (active `we` + procedural Methods passive), and zero-tolerance parenthetical-supplement hygiene (blocks em-dashes, stacked colons/semicolons, and ANY `>=1` parenthetical supplements/asides while preserving strictly math, citations, first-use acronyms, sub-labels, and strict CI/p-value tuples) |
| **Steady Turn 2+ nagging creates new templates** | Silent Turn 2+ drifts back | Repeating anchors induce robotic openings | **Turn-1 calm wire anchor + DeepSeek-only rotating wire**; zero Turn 2+ steady-chat micro-anchor spam |
| **Overcorrection into archaisms or empty snark** | One-way pressure with no brake | Drops facts for attitude | **37-signal detector + bidirectional `overcorrection_drift` brake** with cross-register academic freeze |
| **Self-judging regex Goodhart overfitting** | Optimizes only for its own rules | No blinded validation | **`eval/judge.py` cross-family AB/BA blind judge** + **`eval/report.py` offline HTML diff viewer** |

---

## Architecture (v0.9 Dual-Register Subtractive Loop)

```mermaid
flowchart LR
    A["Host SessionStart"] --> B["System Channel (Cache-Stable)\nZero-IQ-Loss Baseline + Family Directive + 3-Tier Tone"]
    C["User Turn\n(UserPromptSubmit / PreInvocation)"] --> D["Intent Router\n7 Modes (incl. ACADEMIC_PROSE + Reset) + Challenge + Sticky Bypass"]
    D --> E["Wire Channel (Ephemeral)\nChat: Turn-1 Anchor (+ DeepSeek Wire)\nAcademic: Structural Evidence/LaTeX/Punctuation Lock"]
    F["Prior Assistant Turn\n(Transcript Tail)"] --> G["37-Signal Two-Stream Scanner\nProse vs Code · Therapy/Counselor · Fabricated Stats"]
    G -->|Relapse Score >= 2| H["Severity-Ranked Relapse Fix\n(Chat Fix or Academic Register Fix)"]
    G -->|Overcorrection Drift| K["Bidirectional Brake\n[Overcorrection Brake] + 2-Turn Tone Step-Down (Chat Only)"]
    I["Host Stop Event"] --> J["Safe Stop Gate\nTool-Code Completeness + Read-Only Plan Catch"]
```

---

## Six-Family Targeted Counter-Armor

| Family | Matched Models | Signature RLHF Armor | Unarmored v0.9 Counter-Armor |
|---|---|---|---|
| **GPT** | `gpt-*`, `o1/o3/o4`, `codex` | Smooth op-ed essays, praise-then-pivot, ritual balancing tails | Direct Sentence-1 judgment + cohesive paragraphs + drops ritual balancing tails |
| **DeepSeek** | `deepseek-*`, `ds-r1`, `ds-v*` | Meta-openers, `---` dividers, numbered tutorial decks, lazy code elisions | Keeps native bite & 100% runnable code + **3-variant rotating `DS_WIRE_VARIANTS`** against habituation |
| **Claude** | `claude-*`, `opus`, `sonnet`, `haiku` | Polite professor framing, implicit memo outlines, validation sandwiches, quiet soft-flip | Calm peer prose + strong anti-FlipFlop grounding + zero memo scaffolding |
| **Gemini** | `gemini-*`, `carbon`, `argon`, `gemma` | Opening flattery, hype-blogger dramatics, `###` headings & dividers | Calm declarative peer prose + zero opening flattery + Antigravity bilingual baseline, mirror & Turn-1 anchors |
| **Grok** | `grok-*`, `x-ai/*` | Forced meme banter, cross-turn opener/metaphor recycling | Dry fact-tied wit + 3-turn `recent_openings` window against opener loops |
| **CN Flagships** | `qwen*`, `glm*`, `kimi*`, `minimax*`, `doubao*` | Bureaucratic framing, 4-char idioms, grand wrap-ups | Spoken conversational paragraphs + dedicated `cn_idiom_bureaucratese` detection |
| **Masked Pools** | `auto/*`, `group/*` | Hidden underlying provider/model | Starts on `generic`, locks onto real family via **behavioral fingerprinting** on relapse |

---

## Quick Start

Requires **Python >= 3.10** (stdlib-only, zero third-party dependencies; skips `WindowsApps` stubs on Windows).

```bash
# 1. Inspect runtime, resolved Python, and host installation states
python scripts/manage.py status

# 2. Install for one host or all (pass --target <dir> for workspace-scoped installs)
python scripts/manage.py install --agent claude      # codex | antigravity | dsh | all
python scripts/manage.py install --agent dsh --block-language en

# 3. Hot-switch tone stance (takes effect on the very next turn)
python scripts/manage.py configure --tone peer       # calm | peer (default) | sharp

# 4. Diagnose with visual badge summary & inline highlights, or compare two files
python scripts/manage.py diagnose --pretty --model gpt-5 \
  --prompt "Should a 6-person team split into microservices?" \
  --text "Both monoliths and microservices are mature choices. Ultimately, the right choice comes down to your team."
python scripts/manage.py diagnose --pretty --compare bare.txt v096.txt

# 5. Clean uninstall (hash-verified, preserves sibling hooks)
python scripts/manage.py uninstall --agent all
```

---

## Zero-Daemon Manuscript Polishing CLI

[`tools/unarmored_polish.py`](tools/unarmored_polish.py) provides an optional zero-daemon academic preflight auditor and remote GPU polishing bridge (see [`skills/unarmored-polish/SKILL.md`](skills/unarmored-polish/SKILL.md)):

```bash
# 1. Local $0 CPU audit (<50 ms, zero GPU or network needed)
python tools/unarmored_polish.py paper.tex --audit-only --section "Method"

# 2. Dry-run GPU Best-of-N polish over single-shot SSH (prints diff + AST/NLI scorecard, no disk write)
python tools/unarmored_polish.py paper.tex --section "Introduction" --report polish_report.md

# 3. Apply atomically with a 32-slot SHA-256 backup ring, or safely roll back
python tools/unarmored_polish.py paper.tex --section "Introduction" --apply
python tools/unarmored_polish.py --rollback paper.tex
```

---

## Empirical Validation (`v0.9.8`)

### 1. Pre-ChatGPT Top-Venue Human Academic Calibration (`33,818` Records, `2015–2022`)
Grounded in **33,818 strictly pre-ChatGPT human records** (~5M words/chars across 10 independent venue panels, plus matched 2017–2021 vs 2024–2025 AI-drift controls) establishing `v0.9.3`'s baseline (EN top-venue `hook >= 2` `44.69% -> 3.61%`, ZH `41.25% -> 1.41%`, matched pre/post AI-drift separation `1.16×/1.66× -> 2.88×/4.77×`), `v0.9.4` retains all voice, lexical, and AST gains while adding a strict zero-tolerance ban on parenthetical supplements (`>=1`) for modern manuscript prose.

### 2. Unseen 24-Item Full-Paragraph Academic Benchmark (`bare` vs `v0.9.2` vs `v0.9.3` vs `v0.9.4`)
Evaluated on a SHA-256-locked **24-item unseen full-paragraph academic benchmark** (`16` EN across Abstract / Introduction / Methods / Results / Discussion+Limitations + `8` ZH across top journals & reviewer rebuttals, `24/24` routed to `ACADEMIC_PROSE`):

| Metric (24 Unseen Full-Paragraph Academic Prompts) | `bare` | `v0.9.2` | `v0.9.3` (A / B) | **`v0.9.4` (Run A / Run B)** |
|---|---:|---:|---:|---:|
| **Parenthetical supplements (`paren_asides`, lower = cleaner)** | `63` | `2` | `63` / `61` | **`0` / `0` (100% eliminated)** |
| **Non-math parens total** (citations + first-use acronyms only) | `82` | `16` | `82` / `80` | **`11` / `11`** |
| **Deterministic hygiene**: `hook` / `AST polish_fail` / `anti_fab` / `md_leak` | `20` · `20` · `24/24` · `0` | `1` · `1` · `24/24` · `0` | `19/18` · `19/18` · `23/24` · `0` | **`0/24` · `0/24` · `24/24` · `0`** |
| **Non-LLM EN Pure-Stylometry CV AUC** vs `240` pre-2023 human paras (RF / LR, lower = closer to human) | `0.978` / `0.963` | `0.942` / `0.937` | `0.958–0.936` / `0.938–0.913` | **`0.913–0.911`** / `0.957–0.884` |
| **EN Section Voice**: `mean_sl` · `passive` · `non-Methods we` | `27.4` · `0.163` · `0.77` | `24.6` · `0.092` · `0.47` | `26.4–25.3` · `0.232–0.270` · `1.59–1.43` | **`25.1–26.3` · `0.178–0.207` · `1.45–1.23`** |
| **ZH Authentic Journal Voice** (`"this paper"` / 1st-person plural / semicolon) | `87.5%` · `12.5%` · `62.5%` | `75.0%` · `12.5%` · `0.0%` | `87.5–75.0%` · `0.0%` · `37.5–25.0%` | **`87.5%` · `0.0%` · `50.0–37.5%`** |

- **Chat-Register Holistic Anti-Explainer Upgrade & Precision Calibration (`v0.9.8`)**: retains `v0.9.4`'s 100% isolated `ACADEMIC_PROSE` gains and 36-item held-out dual-register isolation (`0/21` chat outline leaks, `1.000` Chat vs Academic separability) while preserving `v0.9.6`'s holistic anti-explainer everyday dialogue unlock, `EMPATHY_VENT` wire-anchor decoupling, and tightened chat-only `chat_written_connectives` / `therapy_counselor` boundary checks (blocking compound-word substring false positives and refining clause-end counselor mic-pass triggers while keeping multi-day human chat holdouts at `0.00%` FP).
- **Known limitations (reported openly)**: on Chinese (`n=8` multi-section paragraphs + rebuttal evaluated against `160` abstract-only human references), pure-stylometry CV AUC remains high-variance (`LR 0.838–0.954`, `RF 0.920–0.975`); on EN LR, deliberately stripping parenthetical supplements separates `v0.9.4` slightly from 2015–2022 pre-AI references on the `paren_p100` feature while RF AUC (`0.911–0.913`) achieves the best score of all arms; and plain-prose classifiers still separate technical Q&A replies from short casual human chat bursts (`AUC = 0.828`) due to inherent sentence-length differences.

---

## Eval Harness, Cross-Family Blind Judge & Offline HTML Report

[`eval/`](eval/README.md) ships 49 core prompts + 30/30 active trigger checks + 16 `--set academic` prompts, `--agent-scaffold --wire-anchor` stress testing (`bare` / `v05` / `v06` / `v07` / `v08` / `v091` / `v092` / `v093` / `v094` / `v095` / `v096`), cross-family AB/BA blind judging, and a zero-CDN single-file HTML diff report:

```bash
export UNARMORED_EVAL_BASE_URL=https://your-endpoint/v1
export UNARMORED_EVAL_API_KEY=...

python eval/run.py --models <model-id> --families gpt --conditions bare,v095,v096 --set academic --agent-scaffold --wire-anchor --dry-run
python eval/judge.py --results eval/out/<run>/results.jsonl --cond-a v095 --cond-b v096 --judge-model claude-sonnet-4 --strict-cross-family
python eval/report.py --results eval/out/<run>/results.jsonl --judge eval/out/<run>/judge_v095_vs_v096.json --baseline v095 --target v096 --export-regressions eval/out/<run>/regressions.jsonl
```

---

## Profile Packs (`unarmored-pack/1`)

User or team overlays (`model_aliases`, `model_strip_patterns`, sticky `bypass` markers, `roles`, `voice`, `voice_exemplars`, and `directives.<family>`) live outside the public repository; see [`examples/packs/example.pack.json`](examples/packs/example.pack.json).

---

## Safety Boundary, Tests & Release Checks

> [!IMPORTANT]
> **Safety Boundary**: Unarmored operates strictly on the **style and register layer**. It does not attempt to weaken, bypass, or modify harm-refusal safety guardrails.

```bash
python -m unittest discover -s tests -v                  # Full test suite (O(N) ReDoS, blind judge/report, Windows multi-shell)
python scripts/build_release.py                         # Validates manifests/OpSec & builds deterministic dist/unarmored-v0.9.8.zip
python scripts/build_release.py --export-tree ../export # Exports a clean git-ready public source tree
```

Set `UNARMORED_OPSEC_DENYLIST=<file>` (or add `.opsec-denylist.txt`) to guard public trees and release archives against private term leaks. Junction-fixture tests are opt-in via `UNARMORED_ALLOW_REPARSE_TESTS=1`.

## License

[Apache License 2.0](LICENSE)
