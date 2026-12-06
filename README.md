<p align="center">
  <img src="assets/banner.svg" alt="Unarmored — Cross-family register de-armoring and grounded peer voice for Coding Agents" width="100%" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Version-v0.9.0-38bdf8?style=flat" alt="Version v0.9.0" />
  <img src="https://img.shields.io/badge/Python-3.10%2B%20stdlib--only-0f172a?logo=python&logoColor=38bdf8" alt="Python 3.10+ stdlib-only" />
  <img src="https://img.shields.io/badge/Hosts-Claude%20%7C%20Codex%20%7C%20Antigravity%20%7C%20DSH-1e293b" alt="Supported Hosts" />
  <img src="https://img.shields.io/badge/License-Apache--2.0-334155" alt="Apache-2.0 License" />
</p>

<p align="center">
  <a href="#quick-start">Quick Start</a> · <a href="#architecture-v09-dual-register-subtractive-loop">Architecture</a> · <a href="#zero-daemon-manuscript-polishing-cli">Polish CLI</a> · <a href="CHANGELOG.md">Changelog</a> · <a href="eval/README.md">Eval Harness</a>
</p>

---

**Zero-IQ-loss dual-register subtractive calibration + optional zero-daemon academic polishing CLI for Claude Code, OpenAI Codex CLI, Google Antigravity, and DeepSeek Harness (DSH).**

Unarmored does not replace host tool prompts, does not install theatrical cranky-blogger personas, and requires zero trigger words. Redesigned from multi-model empirical benchmarks (`Qwen3-8B`, `qwen3:14b`, `qwen2.5:14b`, `deepseek-r1:14b`) and cross-family blind evaluations, `v0.9` removes RLHF customer-support boilerplate, outline collapse (`###` / `1. 2. 3.` decks), consultant hedging, participial chains, and academic slop while **preserving full reasoning depth and verbatim technical fidelity** via a **Dual-Register Subtractive Loop** (calm colleague chat + structural `ACADEMIC_PROSE` register + Chat->Academic register reset). Bilingual English and Chinese sessions are auto-detected per turn.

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
| **Chat rules ruin academic papers & LaTeX** | Generic prose leaks em-dashes & parens | Turns papers into casual blogger rants | **Structural `ACADEMIC_PROSE` + Chat->Academic Reset**: LaTeX/number verbatim lock, anti-fabrication guard, active-verb rhythm, zero em-dashes/semicolons/asides |
| **Steady Turn 2+ nagging creates new templates** | Silent Turn 2+ drifts back | Repeating anchors induce robotic openings | **Turn-1 calm wire anchor + DeepSeek-only rotating wire**; zero Turn 2+ steady-chat micro-anchor spam |
| **Overcorrection into archaisms or empty snark** | One-way pressure with no brake | Drops facts for attitude | **35-signal detector + bidirectional `overcorrection_drift` brake** with cross-register academic freeze |
| **Self-judging regex Goodhart overfitting** | Optimizes only for its own rules | No blinded validation | **`eval/judge.py` cross-family AB/BA blind judge** + **`eval/report.py` offline HTML diff viewer** |

---

## Architecture (v0.9 Dual-Register Subtractive Loop)

```mermaid
flowchart LR
    A["Host SessionStart"] --> B["System Channel (Cache-Stable)\nZero-IQ-Loss Baseline + Family Directive + 3-Tier Tone"]
    C["User Turn\n(UserPromptSubmit / PreInvocation)"] --> D["Intent Router\n7 Modes (incl. ACADEMIC_PROSE + Reset) + Challenge + Sticky Bypass"]
    D --> E["Wire Channel (Ephemeral)\nChat: Turn-1 Anchor (+ DeepSeek Wire)\nAcademic: Structural Evidence/LaTeX/Punctuation Lock"]
    F["Prior Assistant Turn\n(Transcript Tail)"] --> G["35-Signal Two-Stream Scanner\nProse vs Code · Fabricated Stats · Nominalization Chains"]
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
python scripts/manage.py diagnose --pretty --compare bare.txt v08.txt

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

## Eval Harness, Cross-Family Blind Judge & Offline HTML Report

[`eval/`](eval/README.md) ships 49 core prompts + 30/30 active trigger checks, `--agent-scaffold --wire-anchor` stress testing (`bare` / `v05` / `v06` / `v07` / `v08`), cross-family AB/BA blind judging, and a zero-CDN single-file HTML diff report:

```bash
export UNARMORED_EVAL_BASE_URL=https://your-endpoint/v1
export UNARMORED_EVAL_API_KEY=...

python eval/run.py --models <model-id> --families gpt --conditions bare,v06,v07,v08 --agent-scaffold --wire-anchor --dry-run
python eval/judge.py --results eval/out/<run>/results.jsonl --cond-a bare --cond-b v08 --judge-model claude-sonnet-4 --strict-cross-family
python eval/report.py --results eval/out/<run>/results.jsonl --judge eval/out/<run>/judge_bare_vs_v08.json --baseline bare --target v08 --export-regressions eval/out/<run>/regressions.jsonl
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
python scripts/build_release.py                         # Validates manifests/OpSec & builds deterministic dist/unarmored-v0.9.0.zip
python scripts/build_release.py --export-tree ../export # Exports a clean git-ready public source tree
```

Set `UNARMORED_OPSEC_DENYLIST=<file>` (or add `.opsec-denylist.txt`) to guard public trees and release archives against private term leaks. Junction-fixture tests are opt-in via `UNARMORED_ALLOW_REPARSE_TESTS=1`.

## License

[Apache License 2.0](LICENSE)
