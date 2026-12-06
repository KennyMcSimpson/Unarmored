---
name: unarmored-polish
description: >-
  Run zero-daemon academic LaTeX/Markdown/prose preflight audits ($0 local CPU) or
  GPU-verified structural polishing with strict AST fact-locking, deterministic
  anti-fabrication checks, NLI faithfulness gates, Binoculars naturalness telemetry,
  and SHA-256 hash-verified rollback. Activate when the user asks to audit or polish
  a .tex paper, .md draft, rebuttal, or clipboard paragraph without risking LaTeX or
  numeric corruption.
metadata:
  version: 0.9.0
---

# Unarmored Polish — Zero-Daemon Academic & Prose Structural Polisher

Resolve `<pluginRoot>` dynamically as the parent directory two levels above this `SKILL.md` file (`../../`). All CLI entrypoints live under `<pluginRoot>/tools/unarmored_polish.py`.

## Design Guarantees

1. **Zero Background Daemon & Zero Side Effects**:
   - Dry-run by default: prints a unified diff and per-paragraph verification scorecard without modifying source files unless `--apply` is explicitly passed.
   - Fail-closed auto-keep: if a GPU candidate drops any locked LaTeX command, equation, citation, number, range, ratio, or entity—or invents any statistic, `p`-value, error bar, or Table/Fig reference absent from the source—the original paragraph is preserved verbatim.
   - Hash-verified rollback: `--apply` records original bytes and pre/post SHA-256 hashes in a bounded 32-slot backup ring (zero file-deletion APIs). `--rollback <file>` verifies the current file matches `post_sha256` before restoring and refuses to overwrite manual edits unless `--force` is passed.
   - Honest diagnostic framing: Binoculars and closed-form Fast-DetectGPT curvature scores are reported strictly as prose-naturalness telemetry, never as a detector-evasion guarantee.

## Commands

### 1. Local `$0` CPU Preflight Audit (<50 ms, zero GPU, zero network)
```bash
python "<pluginRoot>/tools/unarmored_polish.py" paper/method.tex --audit-only
python "<pluginRoot>/tools/unarmored_polish.py" paper/method.tex --section "Method" --audit-only --ref notes.txt
python "<pluginRoot>/tools/unarmored_polish.py" draft.md --audit-only --json
```

### 2. Remote GPU Structural Polish (Dry-Run Diff + Scorecard by Default)
Reads machine-specific SSH settings strictly from a gitignored `.local-config.json` (or `UNARMORED_SSH_*` env vars). Passwords are never written to disk (uses SSH keys, `UNARMORED_SSH_PW` env var, or interactive `getpass` via `--prompt-pw`).
```bash
# Dry-run on one LaTeX section (preamble, comments, figures, tables, equations stay byte-identical)
python "<pluginRoot>/tools/unarmored_polish.py" paper/main.tex --section "Introduction"

# Line-range slice + atomic apply with SHA-256 backup
python "<pluginRoot>/tools/unarmored_polish.py" paper/main.tex --lines 120:165 --apply

# Clipboard workflow (reads clipboard, prints diff & scorecard; writes back only with --copy)
python "<pluginRoot>/tools/unarmored_polish.py" --clipboard --copy

# Instant hash-verified rollback
python "<pluginRoot>/tools/unarmored_polish.py" --rollback paper/main.tex
```

## Local Config Schema (`.local-config.json`, gitignored, no passwords)
```json
{
  "ssh_host": "<your-gpu-host>",
  "ssh_port": 22,
  "ssh_user": "<your-user>",
  "wsl_distro": "Ubuntu-22.04",
  "remote_python": "<path-to-remote-python>",
  "remote_script": "<path-to-unarmored_polish_v2.py>",
  "remote_model": "<path-to-local-base-model>",
  "remote_adapter": "<optional-path-to-lora-adapter>"
}
```
