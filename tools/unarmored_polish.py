#!/usr/bin/env python3
"""
Unarmored Polish CLI — Zero-Daemon Local Academic & Prose Auditor + Remote GPU Polisher
=======================================================================================
Stdlib-only local entrypoint (uses optional paramiko or system ssh for remote GPU runs).
Zero background daemons, zero hardcoded credentials/paths, zero file-deletion APIs.

Modes:
  1) Local $0 CPU Preflight Audit (<50 ms, zero GPU / zero network):
       unarmored_polish.py paper.tex --audit-only
       unarmored_polish.py draft.tex --audit-only --ref notes.txt
  2) Remote GPU Structural Polish (single-shot SSH JSONL batch; dry-run diff by default!):
       unarmored_polish.py paper.tex --section "Method"
       unarmored_polish.py paper.tex --lines 120:165 --apply
       unarmored_polish.py --clipboard --copy
       unarmored_polish.py --stdin --register academic_en --json
  3) Hash-Verified Atomic Rollback:
       unarmored_polish.py --rollback paper.tex

Machine-specific SSH connection settings are read strictly from environment variables
(UNARMORED_SSH_HOST, UNARMORED_SSH_PORT, UNARMORED_SSH_USER, UNARMORED_REMOTE_PYTHON,
UNARMORED_REMOTE_SCRIPT, UNARMORED_REMOTE_ADAPTER, UNARMORED_REMOTE_WSL_DISTRO)
or a gitignored `.local-config.json` (never committed to git, never stores passwords).
"""
from __future__ import annotations

import argparse
import difflib
import getpass
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

# Import pure-Python AST/Fingerprint core (no torch/transformers needed for local mode!)
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from metrics_and_ast import (  # noqa: E402
    LatexFactProtector,
    analyze_structural_fingerprints,
    verify_anti_fabrication,
)

BACKUP_RING_SLOTS = 32
SKIP_TEX_ENVS = (
    "figure", "figure*", "table", "table*", "tabular", "tabular*",
    "equation", "equation*", "align", "align*", "gather", "gather*",
    "multline", "multline*", "algorithm", "algorithm*", "algorithmic",
    "itemize", "enumerate", "description", "lstlisting", "verbatim",
    "minted", "tikzpicture", "thebibliography",
)


# ---------------------------------------------------------------------------
# 1. Config & Safe Hashing / Atomic Write / Bounded Ring Backup (Zero rm/unlink)
# ---------------------------------------------------------------------------

def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_local_config(config_path: str | None = None) -> dict[str, Any]:
    candidates: list[Path] = []
    if config_path:
        candidates.append(Path(config_path))
    candidates.append(SCRIPT_DIR / ".local-config.json")
    candidates.append(SCRIPT_DIR.parent / ".local-config.json")
    home = Path(os.path.expanduser("~"))
    candidates.append(home / ".unarmored" / "polish-config.json")

    cfg: dict[str, Any] = {}
    for p in candidates:
        try:
            if p.is_file():
                loaded = json.loads(p.read_text(encoding="utf-8-sig"))
                if isinstance(loaded, dict):
                    cfg.update(loaded)
                    break
        except Exception:
            continue

    env_map = {
        "ssh_host": "UNARMORED_SSH_HOST",
        "ssh_port": "UNARMORED_SSH_PORT",
        "ssh_user": "UNARMORED_SSH_USER",
        "wsl_distro": "UNARMORED_REMOTE_WSL_DISTRO",
        "remote_python": "UNARMORED_REMOTE_PYTHON",
        "remote_script": "UNARMORED_REMOTE_SCRIPT",
        "remote_model": "UNARMORED_REMOTE_MODEL",
        "remote_adapter": "UNARMORED_REMOTE_ADAPTER",
    }
    for k, env_k in env_map.items():
        val = os.environ.get(env_k)
        if val is not None and val.strip():
            cfg[k] = int(val) if k == "ssh_port" else val.strip()
    return cfg


def atomic_write_bytes(target: Path, data: bytes) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = target.parent / f".{target.name}.unarmored.tmp"
    with open(tmp_path, "wb") as fh:
        fh.write(data)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp_path, target)


def _backup_dir_for(target: Path) -> Path:
    return target.parent / ".unarmored-polish" / "backups"


def record_backup_snapshot(target: Path, orig_bytes: bytes, new_bytes: bytes) -> dict[str, Any]:
    bdir = _backup_dir_for(target)
    bdir.mkdir(parents=True, exist_ok=True)
    idx_path = bdir / "ring_index.json"
    state = {"next_slot": 0, "entries": []}
    if idx_path.is_file():
        try:
            loaded = json.loads(idx_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict) and isinstance(loaded.get("entries"), list):
                state = loaded
        except Exception:
            pass

    slot = int(state.get("next_slot", 0)) % BACKUP_RING_SLOTS
    blob_name = f"slot_{slot:02d}.bak"
    atomic_write_bytes(bdir / blob_name, orig_bytes)

    entry = {
        "slot": slot,
        "blob": blob_name,
        "target": str(target.resolve()),
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "pre_sha256": sha256_bytes(orig_bytes),
        "post_sha256": sha256_bytes(new_bytes),
        "pre_bytes": len(orig_bytes),
        "post_bytes": len(new_bytes),
    }
    entries = [e for e in state.get("entries", []) if e.get("slot") != slot]
    entries.append(entry)
    state["entries"] = entries
    state["next_slot"] = (slot + 1) % BACKUP_RING_SLOTS
    atomic_write_bytes(idx_path, json.dumps(state, indent=2, ensure_ascii=False).encode("utf-8"))
    return entry


def rollback_file(target: Path, force: bool = False) -> tuple[bool, str]:
    bdir = _backup_dir_for(target)
    idx_path = bdir / "ring_index.json"
    if not idx_path.is_file():
        return False, f"No backup index found under {bdir}"
    try:
        state = json.loads(idx_path.read_text(encoding="utf-8"))
        if not isinstance(state, dict) or not isinstance(state.get("entries"), list):
            raise ValueError("Invalid backup index schema")
    except Exception as exc:
        return False, f"Corrupt backup index at {idx_path}: {exc}"

    resolved_norm = os.path.normcase(str(target.resolve()))
    all_entries = list(state.get("entries", []))
    match_indices = [
        i for i, e in enumerate(all_entries)
        if isinstance(e, dict) and os.path.normcase(str(e.get("target") or "")) == resolved_norm
    ]
    if not match_indices:
        return False, f"No backup snapshot recorded for {target.resolve()}"

    pop_idx = match_indices[-1]
    latest = all_entries[pop_idx]
    blob_name = str(latest.get("blob") or "")
    if not blob_name or "/" in blob_name or "\\" in blob_name or ".." in blob_name:
        return False, f"Invalid backup blob name in index: {blob_name!r}"
    blob_path = (bdir / blob_name).resolve()
    try:
        blob_path.relative_to(bdir.resolve())
    except ValueError:
        return False, f"Backup blob escapes backup directory: {blob_name!r}"
    if not blob_path.is_file():
        return False, f"Backup blob missing: {blob_path}"
    orig_bytes = blob_path.read_bytes()
    if sha256_bytes(orig_bytes) != latest.get("pre_sha256"):
        return False, "Backup blob SHA-256 verification failed; aborting rollback"

    if target.is_file() and not force:
        cur_sha = sha256_bytes(target.read_bytes())
        if cur_sha != latest.get("post_sha256"):
            return (
                False,
                f"Refusing to clobber manual edits: current SHA-256 ({cur_sha[:12]}) != post-apply SHA-256 ({str(latest.get('post_sha256', ''))[:12]}). Pass --force to override.",
            )

    atomic_write_bytes(target, orig_bytes)
    # Pop rolled-back snapshot from index so consecutive --rollback walks V2 -> V1 -> V0 cleanly
    del all_entries[pop_idx]
    state["entries"] = all_entries
    atomic_write_bytes(idx_path, json.dumps(state, indent=2, ensure_ascii=False).encode("utf-8"))
    return True, f"Restored {target.name} ({len(orig_bytes)} bytes, pre_sha256={str(latest.get('pre_sha256', ''))[:12]})"


# ---------------------------------------------------------------------------
# 2. Document Segmenters (.tex & .md) with Line-Range and Section Slicing
# ---------------------------------------------------------------------------

def detect_lang(text: str) -> str:
    zh = len(re.findall(r"[\u4e00-\u9fff]", text))
    return "zh" if zh >= max(10, int(0.12 * len(text))) else "en"


def _strip_tex_comment(line: str) -> tuple[str, bool]:
    """Strip unescaped % TeX comment from a single line (tolerating draft unescaped '61.2%' percentages); return (code_part, had_comment)."""
    i = 0
    n = len(line)
    while i < n:
        if line[i] == "%":
            bs = 0
            j = i - 1
            while j >= 0 and line[j] == "\\":
                bs += 1
                j -= 1
            if (bs % 2) == 0:
                # Tolerate unescaped draft percentage like '78.4% accuracy' or '64.8%，...' while catching '% comment' and 'text. % TODO:'
                if i > 0 and line[i - 1].isdigit() and (i + 1 >= n or line[i + 1] in " \t.,;:)]}，。；：、）\r\n"):
                    i += 1
                    continue
                return line[:i], True
        i += 1
    return line, False


def parse_document_segments(doc: str, ext: str) -> list[dict[str, Any]]:
    """
    Split document into ordered segments tracking 1-based [start_line, end_line]
    and current section title so --section and --lines slice cleanly while keeping
    all non-prose lines byte-for-byte untouched!
    """
    lines = doc.splitlines(keepends=True)
    segments: list[dict[str, Any]] = []
    cur_section = ""

    if ext == ".tex":
        # Check for real (non-comment) \begin{document}
        in_preamble = any(r"\begin{document}" in _strip_tex_comment(ln)[0] for ln in lines)
        skip_env_stack: list[str] = []
        buf: list[tuple[int, str, bool]] = []

        def flush_tex():
            if not buf:
                return
            s_ln, e_ln = buf[0][0], buf[-1][0]
            chunk = "".join(t for _, t, _ in buf)
            has_inline_comment = any(hc for _, _, hc in buf)
            buf.clear()
            st = chunk.strip()
            is_prose = (
                not has_inline_comment
                and len(st) >= 80
                and not st.startswith("%")
                and not re.match(
                    r"^\\(?:section|subsection|subsubsection|chapter|title|author|date|maketitle|label|input|include|bibliography|bibliographystyle|appendix|newpage|clearpage|vspace|hspace|noindent|centering|caption|end\{document\}|begin\{)",
                    st,
                )
                and not re.match(r"^\\(?:paragraph|subparagraph)\*?\{[^{}]*\}\s*$", st)
                and bool(re.search(r"[.!?。！？]", st))
            )
            reason = "inline_comment" if has_inline_comment else ("prose" if is_prose else "short_or_cmd")
            segments.append({
                "text": chunk, "editable": is_prose, "start_line": s_ln, "end_line": e_ln,
                "section": cur_section, "reason": reason,
            })

        for ln_no, line in enumerate(lines, 1):
            code_part, had_comment = _strip_tex_comment(line)
            sline = code_part.strip()
            raw_sline = line.strip()
            if in_preamble:
                segments.append({"text": line, "editable": False, "start_line": ln_no, "end_line": ln_no, "section": "", "reason": "preamble"})
                if r"\begin{document}" in code_part:
                    in_preamble = False
                continue

            if skip_env_stack:
                top_env = skip_env_stack[-1]
                segments.append({"text": line, "editable": False, "start_line": ln_no, "end_line": ln_no, "section": cur_section, "reason": f"env:{top_env}"})
                if top_env in ("verbatim", "lstlisting", "minted"):
                    if f"\\end{{{top_env}}}" in line:
                        skip_env_stack.pop()
                else:
                    for m_ev in re.finditer(r"\\(begin|end)\{([A-Za-z0-9*]+)\}", code_part):
                        kind, ev = m_ev.group(1), m_ev.group(2)
                        if kind == "begin" and ev in SKIP_TEX_ENVS:
                            skip_env_stack.append(ev)
                        elif kind == "end" and skip_env_stack and skip_env_stack[-1] == ev:
                            skip_env_stack.pop()
                continue

            m_sec = re.match(r"^\\(?:section|subsection|subsubsection|chapter)\*?(?:\[[^\]]*\])?\{([^{}]+)\}", sline)
            if m_sec:
                flush_tex()
                cur_section = m_sec.group(1).strip()
                segments.append({"text": line, "editable": False, "start_line": ln_no, "end_line": ln_no, "section": cur_section, "reason": "section_hdr"})
                continue

            if re.match(r"^\\begin\{abstract\}\s*$", sline):
                flush_tex()
                cur_section = "Abstract"
                segments.append({"text": line, "editable": False, "start_line": ln_no, "end_line": ln_no, "section": cur_section, "reason": "section_hdr"})
                continue
            if re.match(r"^\\end\{abstract\}\s*$", sline):
                flush_tex()
                segments.append({"text": line, "editable": False, "start_line": ln_no, "end_line": ln_no, "section": cur_section, "reason": "boundary"})
                cur_section = ""
                continue

            # Track any skipped \begin{env} on this line (handling nested or same-line \end{env})
            skip_begins = [m for m in re.finditer(r"\\(begin|end)\{([A-Za-z0-9*]+)\}", code_part) if m.group(2) in SKIP_TEX_ENVS]
            if skip_begins and skip_begins[0].group(1) == "begin":
                flush_tex()
                first_env = skip_begins[0].group(2)
                segments.append({"text": line, "editable": False, "start_line": ln_no, "end_line": ln_no, "section": cur_section, "reason": f"env:{first_env}"})
                for m_ev in skip_begins:
                    kind, ev = m_ev.group(1), m_ev.group(2)
                    if kind == "begin":
                        skip_env_stack.append(ev)
                    elif kind == "end" and skip_env_stack and skip_env_stack[-1] == ev:
                        skip_env_stack.pop()
                continue

            if (
                raw_sline == ""
                or raw_sline.startswith("%")
                or re.match(r"^\\(?:begin\{|end\{|label|caption|input|include|bibliography|appendix|newpage|clearpage)", sline)
            ):
                flush_tex()
                segments.append({"text": line, "editable": False, "start_line": ln_no, "end_line": ln_no, "section": cur_section, "reason": "boundary"})
            else:
                buf.append((ln_no, line, had_comment))
        flush_tex()
        return segments

    if ext in (".md", ".markdown"):
        in_yaml = False
        fence_char = ""
        fence_len = 0
        buf_md: list[tuple[int, str]] = []

        def flush_md():
            if not buf_md:
                return
            s_ln, e_ln = buf_md[0][0], buf_md[-1][0]
            chunk = "".join(t for _, t in buf_md)
            buf_md.clear()
            st = chunk.strip()
            is_prose = len(st) >= 60 and bool(re.search(r"[.!?。！？]", st))
            segments.append({
                "text": chunk, "editable": is_prose, "start_line": s_ln, "end_line": e_ln,
                "section": cur_section, "reason": "prose" if is_prose else "short",
            })

        for ln_no, line in enumerate(lines, 1):
            sline = line.strip()
            if ln_no == 1 and sline == "---":
                in_yaml = True
                segments.append({"text": line, "editable": False, "start_line": ln_no, "end_line": ln_no, "section": "", "reason": "yaml"})
                continue
            if in_yaml:
                segments.append({"text": line, "editable": False, "start_line": ln_no, "end_line": ln_no, "section": "", "reason": "yaml"})
                if sline == "---":
                    in_yaml = False
                continue
            m_fence = re.match(r"^(`{3,}|~{3,})", sline)
            if not fence_char and m_fence:
                flush_md()
                fence_char = m_fence.group(1)[0]
                fence_len = len(m_fence.group(1))
                segments.append({"text": line, "editable": False, "start_line": ln_no, "end_line": ln_no, "section": cur_section, "reason": "fence"})
                continue
            if fence_char:
                segments.append({"text": line, "editable": False, "start_line": ln_no, "end_line": ln_no, "section": cur_section, "reason": "fence"})
                if re.match(rf"^{re.escape(fence_char)}{{{fence_len},}}\s*$", sline):
                    fence_char = ""
                    fence_len = 0
                continue
            m_hdr = re.match(r"^#{1,6}\s+(.+)$", sline)
            if m_hdr:
                flush_md()
                cur_section = m_hdr.group(1).strip()
                segments.append({"text": line, "editable": False, "start_line": ln_no, "end_line": ln_no, "section": cur_section, "reason": "md_hdr"})
                continue
            if sline == "" or sline.startswith("|") or sline.startswith(">") or re.match(r"^(?:[-*+]|\d+\.)\s+", sline):
                flush_md()
                segments.append({"text": line, "editable": False, "start_line": ln_no, "end_line": ln_no, "section": cur_section, "reason": "md_struct"})
            else:
                buf_md.append((ln_no, line))
        flush_md()
        return segments

    # Plain text: blank-line separated paragraphs
    buf = []

    def flush_txt():
        if not buf:
            return
        s_ln, e_ln = buf[0][0], buf[-1][0]
        chunk = "".join(t for _, t in buf)
        buf.clear()
        is_prose = len(chunk.strip()) >= 30
        segments.append({"text": chunk, "editable": is_prose, "start_line": s_ln, "end_line": e_ln, "section": "", "reason": "prose" if is_prose else "short"})

    for ln_no, line in enumerate(lines, 1):
        if line.strip() == "":
            flush_txt()
            segments.append({"text": line, "editable": False, "start_line": ln_no, "end_line": ln_no, "section": "", "reason": "blank"})
        else:
            buf.append((ln_no, line))
    flush_txt()
    return segments


def filter_editable_indices(
    segments: list[dict[str, Any]],
    section_query: str | None = None,
    lines_spec: str | None = None,
) -> list[int]:
    line_lo, line_hi = None, None
    if lines_spec:
        m = re.match(r"^(\d+)\s*[:,-]\s*(\d+)$", lines_spec.strip())
        if not m:
            raise ValueError(f"Invalid --lines spec (expected START:END): {lines_spec!r}")
        line_lo, line_hi = int(m.group(1)), int(m.group(2))

    sec_q = section_query.strip().lower() if section_query else None
    out = []
    for i, s in enumerate(segments):
        if not s["editable"]:
            continue
        if sec_q and sec_q not in (s.get("section") or "").lower():
            continue
        if line_lo is not None and (s["end_line"] < line_lo or s["start_line"] > line_hi):
            continue
        out.append(i)
    return out


# ---------------------------------------------------------------------------
# 3. Clipboard Helpers (Windows PowerShell shell=False, zero side effects)
# ---------------------------------------------------------------------------

def read_clipboard() -> str:
    if os.name == "nt":
        ps_cmd = (
            "[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false); "
            "$txt = Get-Clipboard -Raw; if ($null -ne $txt) { [Console]::Out.Write($txt) }"
        )
        r = subprocess.run(
            ["powershell.exe", "-NoProfile", "-Command", ps_cmd],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if r.returncode != 0:
            raise RuntimeError(f"Get-Clipboard failed: {r.stderr.strip()}")
        return r.stdout
    raise RuntimeError("--clipboard is currently implemented for Windows")


def write_clipboard(text: str) -> None:
    if os.name == "nt":
        ps_cmd = (
            "[Console]::InputEncoding = [System.Text.UTF8Encoding]::new($false); "
            "$txt = [Console]::In.ReadToEnd(); Set-Clipboard -Value $txt"
        )
        r = subprocess.run(
            ["powershell.exe", "-NoProfile", "-Command", ps_cmd],
            input=text, capture_output=True, text=True, encoding="utf-8",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if r.returncode != 0:
            raise RuntimeError(f"Set-Clipboard failed: {r.stderr.strip()}")
        return
    raise RuntimeError("--copy is currently implemented for Windows")


# ---------------------------------------------------------------------------
# 4. Local $0 CPU Preflight Audit (<50 ms)
# ---------------------------------------------------------------------------

def run_local_audit(items: list[dict[str, Any]], ref_text: str | None = None) -> list[dict[str, Any]]:
    prot = LatexFactProtector()
    results = []
    for it in items:
        txt = it["text"].strip()
        lang = it.get("lang") or detect_lang(txt)
        reg = it.get("register") or ("academic_zh" if lang == "zh" else "academic_en")
        is_acad = reg.startswith("academic") or reg.startswith("rebuttal")
        lk = prot.lock(txt)
        fp = analyze_structural_fingerprints(txt, lang=lang, is_academic=is_acad)
        fab_ok, fab_hits = (True, [])
        if ref_text is not None:
            fab_ok, fab_hits = verify_anti_fabrication(ref_text, txt)
        results.append({
            "id": it["id"],
            "lines": it.get("lines"),
            "section": it.get("section", ""),
            "lang": lang,
            "register": reg,
            "ast_locks": {"strict": len(lk.strict_map), "entities": len(lk.entity_map)},
            "anti_fabrication_ok": fab_ok,
            "fabricated_hits": fab_hits,
            "fingerprints": fp,
            "pass": (fp["punct_total"] == 0 and fp["slop_total"] == 0 and fp["fullwidth_evasion"] == 0 and not fp["digit_loop"] and fab_ok),
        })
    return results


# ---------------------------------------------------------------------------
# 5. Zero-Daemon Remote GPU SSH JSONL Streaming (Paramiko or OpenSSH)
# ---------------------------------------------------------------------------

_SAFE_HOST_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,252}$")
_SAFE_USER_RE = re.compile(r"^[A-Za-z0-9._][A-Za-z0-9._ -]{0,63}$")
_SAFE_DISTRO_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
_SAFE_PATH_RE = re.compile(r"^[A-Za-z0-9_./+][A-Za-z0-9_./:+-]{0,511}$")


def build_remote_ssh_plan(cfg: dict[str, Any], args: argparse.Namespace) -> dict[str, Any]:
    """Validate every remote field against flag/env/command injection and build SSH plan."""
    host = str(args.ssh_host or cfg.get("ssh_host") or "").strip()
    raw_port = args.ssh_port if getattr(args, "ssh_port", None) is not None else cfg.get("ssh_port")
    port = int(22 if raw_port is None else raw_port)
    user = str(args.ssh_user or cfg.get("ssh_user") or "").strip()
    remote_py = str(args.remote_python or cfg.get("remote_python") or "python3").strip()
    remote_script = str(args.remote_script or cfg.get("remote_script") or "").strip()
    wsl_distro = args.wsl_distro if getattr(args, "wsl_distro", None) is not None else cfg.get("wsl_distro")
    remote_model = args.remote_model or cfg.get("remote_model")
    remote_adapter = args.remote_adapter if args.remote_adapter is not None else cfg.get("remote_adapter")

    if not host or not user or not remote_script:
        raise RuntimeError(
            "Remote GPU backend is not configured. Provide --ssh-host/--ssh-user/--remote-script, "
            "set UNARMORED_SSH_* env vars, or create a gitignored `.local-config.json`."
        )
    if not (1 <= port <= 65535):
        raise RuntimeError(f"Invalid SSH port: {port}")
    if not _SAFE_HOST_RE.match(host) or host.startswith("-"):
        raise RuntimeError(f"Unsafe characters in ssh_host: {host!r}")
    if not _SAFE_USER_RE.match(user) or user.startswith("-"):
        raise RuntimeError(f"Unsafe characters in ssh_user: {user!r}")

    def _safe_path(val: str, name: str) -> str:
        s = str(val or "").strip()
        if not s or s.startswith("-") or "=" in s or not _SAFE_PATH_RE.match(s):
            raise RuntimeError(f"Unsafe characters in remote config field {name}: {val!r}")
        return s

    py_args = [
        "env",
        "--",
        "PYTHONNOUSERSITE=1",
        _safe_path(remote_py, "remote_python"),
        "-s",
        "-u",
        _safe_path(remote_script, "remote_script"),
        "--jsonl-batch",
        "--candidates",
        str(max(1, min(6, int(args.candidates)))),
    ]
    if remote_model:
        py_args += ["--model", _safe_path(remote_model, "remote_model")]
    if remote_adapter:
        py_args += ["--adapter", _safe_path(remote_adapter, "remote_adapter")]
    if args.no_binoculars:
        py_args.append("--no-binoculars")
    if args.no_nli:
        py_args.append("--no-nli")

    if wsl_distro:
        distro = str(wsl_distro).strip()
        if not _SAFE_DISTRO_RE.match(distro) or distro.startswith("-"):
            raise RuntimeError(f"Unsafe characters in wsl_distro: {wsl_distro!r}")
        remote_cmd = f"wsl -d {distro} -- " + " ".join(py_args)
    else:
        remote_cmd = " ".join(py_args)

    ssh_cmd = [
        "ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=15",
        "-p", str(port), "--", f"{user}@{host}", remote_cmd,
    ]
    return {
        "host": host, "port": port, "user": user,
        "remote_cmd": remote_cmd, "ssh_cmd": ssh_cmd,
    }


def _parse_jsonl_results(raw_stdout: str) -> list[dict[str, Any]]:
    """Parse JSONL result objects from remote stdout while ignoring stray non-JSON diagnostic lines."""
    parsed: list[dict[str, Any]] = []
    for line in (raw_stdout or "").splitlines():
        s = line.strip()
        if not s or not s.startswith("{"):
            continue
        try:
            obj = json.loads(s)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict) and "output" in obj:
            parsed.append(obj)
    return parsed


_ALLOWED_KEEP_STATUSES = frozenset({
    "KEEP_ORIG",
    "KEEP_ORIG_AST_FAIL",
    "KEEP_ORIG_FAB_FAIL",
    "KEEP_ORIG_CLIENT_GUARD",
    "KEEP_ORIG_EMPTY",
    "KEEP_ORIG_NO_CAND",
})


def enforce_client_guard(items: list[dict[str, Any]], results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Client-side fail-closed AST + anti-fabrication + status/schema gate before --apply or output emission."""
    if len(items) != len(results):
        raise ValueError(f"Client guard item/result length mismatch: {len(items)} vs {len(results)}")
    prot = LatexFactProtector()
    checked: list[dict[str, Any]] = []
    for item_meta, res in zip(items, results):
        out = dict(res) if isinstance(res, dict) else {}
        src = str(item_meta.get("text") or "").strip()
        want_id = item_meta.get("id")
        got_id = out.get("id")
        sc = dict(out.get("scorecard") or {}) if isinstance(out.get("scorecard"), dict) else {}
        out["scorecard"] = sc
        if not isinstance(out.get("source"), str):
            out["source"] = src

        if want_id is not None and (got_id is None or str(got_id) != str(want_id)):
            sc["ast_ok"] = False
            sc["fab_ok"] = False
            sc["client_guard_errors"] = [f"id_mismatch:got={got_id!r},want={want_id!r}"]
            out["id"] = want_id
            out["status"] = "KEEP_ORIG_CLIENT_GUARD"
            out["output"] = src
            checked.append(out)
            continue
        out.setdefault("id", want_id if want_id is not None else "")

        status = out.get("status")
        if status != "POLISHED":
            # Fail-closed: ANY non-POLISHED result MUST preserve original source text verbatim!
            raw_out = out.get("output")
            if status not in _ALLOWED_KEEP_STATUSES or (isinstance(raw_out, str) and raw_out.strip() != src) or not isinstance(raw_out, str):
                sc["ast_ok"] = False
                sc["fab_ok"] = False
                sc["client_guard_errors"] = [f"non_polished_fail_closed:status={status!r}"]
                out["status"] = "KEEP_ORIG_CLIENT_GUARD"
            out["output"] = src
            checked.append(out)
            continue

        raw_cand = out.get("output")
        cand = raw_cand.strip() if isinstance(raw_cand, str) else ""
        if not cand:
            ast_ok, ast_errs = False, ["empty_or_non_string_candidate"]
            fab_ok, fab_hits = False, ["empty_or_non_string_candidate"]
        else:
            ast_ok, ast_errs = prot.verify_untagged(src, cand)
            fab_ok, fab_hits = verify_anti_fabrication(src, cand)
        if not ast_ok or not fab_ok:
            sc["ast_ok"] = ast_ok
            sc["fab_ok"] = fab_ok
            sc["client_guard_errors"] = ast_errs + fab_hits
            out["status"] = "KEEP_ORIG_CLIENT_GUARD"
            out["output"] = src
        checked.append(out)
    return checked


def run_remote_gpu_polish(items: list[dict[str, Any]], cfg: dict[str, Any], args: argparse.Namespace) -> list[dict[str, Any]]:
    plan = build_remote_ssh_plan(cfg, args)
    host, port, user = plan["host"], plan["port"], plan["user"]
    remote_cmd, ssh_cmd = plan["remote_cmd"], plan["ssh_cmd"]
    payload_jsonl = "\n".join(json.dumps(it, ensure_ascii=False) for it in items) + "\n"

    # Prefer passwordless OpenSSH key auth if UNARMORED_SSH_PW is not set and --prompt-pw not set
    pw = os.environ.get("UNARMORED_SSH_PW")
    if args.prompt_pw and not pw:
        pw = getpass.getpass(f"SSH password for {user}@{host}:{port}: ")

    if not pw:
        # Try native OpenSSH BatchMode=yes first (zero extra dependency!)
        r = subprocess.run(
            ssh_cmd, input=payload_jsonl, capture_output=True, text=True, encoding="utf-8",
            timeout=600, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if r.returncode == 0 and r.stdout.strip():
            parsed = _parse_jsonl_results(r.stdout)
            if len(parsed) == len(items):
                return enforce_client_guard(items, parsed)
            raise RuntimeError(f"Remote polisher emitted {len(parsed)} valid JSONL result(s) for {len(items)} item(s)")
        # If key auth failed and stdin is interactive tty, prompt securely via getpass + paramiko
        if sys.stdin.isatty():
            pw = getpass.getpass(f"SSH password for {user}@{host}:{port}: ")
        else:
            raise RuntimeError(f"OpenSSH BatchMode failed (rc={r.returncode}): {r.stderr.strip()}")

    # Authenticated single-shot paramiko execution (password kept strictly in RAM; verify host keys by default!)
    import paramiko
    ssh = paramiko.SSHClient()
    ssh.load_system_host_keys()
    trust_new = bool(getattr(args, "trust_new_host", False) or os.environ.get("UNARMORED_SSH_TRUST_NEW_HOST") == "1")
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy() if trust_new else paramiko.RejectPolicy())
    ssh.connect(host, port=port, username=user, password=pw, timeout=20)
    try:
        ssh.get_transport().set_keepalive(30)
        stdin, stdout, stderr = ssh.exec_command(remote_cmd, timeout=900)
        stdin.write(payload_jsonl.encode("utf-8"))
        stdin.channel.shutdown_write()
        out_txt = stdout.read().decode("utf-8", errors="replace")
        err_txt = stderr.read().decode("utf-8", errors="replace")
        rc = stdout.channel.recv_exit_status()
        if rc != 0:
            raise RuntimeError(f"Remote polisher failed (rc={rc}):\n{err_txt[-1200:]}")
        parsed = _parse_jsonl_results(out_txt)
        if len(parsed) != len(items):
            raise RuntimeError(f"Remote polisher emitted {len(parsed)} valid JSONL result(s) for {len(items)} item(s)")
        return enforce_client_guard(items, parsed)
    finally:
        ssh.close()


# ---------------------------------------------------------------------------
# 6. CLI Entrypoint & Clean Reporting
# ---------------------------------------------------------------------------

def render_markdown_report(label: str, results: list[dict[str, Any]], diff_text: str) -> str:
    lines = [
        f"# Unarmored Polish Report: `{label}`",
        "",
        "| ID | Status | AST | Anti-Fab | Punct | Slop | Bino (before->after) | Curv (before->after) | NLI Entail |",
        "|---|---|---|---|---:|---:|---:|---:|---:|",
    ]
    for r in results:
        sc = r.get("scorecard") if isinstance(r.get("scorecard"), dict) else {}
        bino_b = sc.get("bino_before")
        bino_a = sc.get("bino_after")
        curv_b = sc.get("curv_before")
        curv_a = sc.get("curv_after")
        bino_str = f"{bino_b:.3f}->{bino_a:.3f}" if (bino_b is not None and bino_a is not None) else "-"
        curv_str = f"{curv_b:.2f}->{curv_a:.2f}" if (curv_b is not None and curv_a is not None) else "-"
        lines.append(
            f"| `{r.get('id', '')}` | `{r.get('status', 'UNKNOWN')}` | {'PASS' if sc.get('ast_ok') else 'FAIL'} | "
            f"{'PASS' if sc.get('fab_ok') else 'FAIL'} | {sc.get('punct_before')}->{sc.get('punct_after')} | "
            f"{sc.get('slop_before')}->{sc.get('slop_after')} | "
            f"{bino_str} | "
            f"{curv_str} | "
            f"{sc.get('nli_fwd_entail', '-')} |"
        )
    lines.append("")
    lines.append("> Note: Binoculars and Fast-DetectGPT curvature are diagnostic prose naturalness telemetry, not a detector-evasion guarantee.")
    lines.append("")
    if diff_text.strip():
        lines.append("## Unified Diff\n```diff\n" + diff_text.rstrip() + "\n```\n")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description="Unarmored Polish CLI — Local CPU Audit & Zero-Daemon Remote GPU Structural Polisher")
    ap.add_argument("file", nargs="?", help="Optional .tex, .md, or .txt file to audit/polish")
    ap.add_argument("--audit-only", action="store_true", help="Run $0 local CPU preflight audit (<50ms, zero GPU/SSH)")
    ap.add_argument("--ref", help="Optional reference file for deterministic Anti-Fabrication diff in --audit-only mode")
    ap.add_argument("--rollback", metavar="TARGET_FILE", help="Atomically restore TARGET_FILE from its hash-verified backup snapshot")
    ap.add_argument("--force", action="store_true", help="Allow --rollback even if TARGET_FILE was edited after --apply")
    ap.add_argument("--section", help="Polish/audit only paragraphs under matching .tex \\section or .md heading")
    ap.add_argument("--lines", help="Polish/audit only paragraphs overlapping START:END (1-based line numbers)")
    ap.add_argument("--register", default="auto", choices=["auto", "academic_en", "academic_zh", "rebuttal_en", "rebuttal_zh", "chat_en", "chat_zh"])
    ap.add_argument("--clipboard", action="store_true", help="Read input text from Windows clipboard")
    ap.add_argument("--copy", action="store_true", help="Write polished text back to clipboard (only with --clipboard)")
    ap.add_argument("--stdin", action="store_true", help="Read input text from stdin")
    ap.add_argument("--text", help="Inline text string to audit or polish")
    ap.add_argument("--apply", action="store_true", help="Atomically write polished output to FILE (creates hash-verified backup first)")
    ap.add_argument("--report", help="Write side-by-side Markdown report to path")
    ap.add_argument("--json", action="store_true", help="Emit JSON output")
    ap.add_argument("--config", help="Optional path to .local-config.json")
    ap.add_argument("--candidates", type=int, default=4)
    ap.add_argument("--no-binoculars", action="store_true")
    ap.add_argument("--no-nli", action="store_true")
    ap.add_argument("--ssh-host")
    ap.add_argument("--ssh-port", type=int)
    ap.add_argument("--ssh-user")
    ap.add_argument("--wsl-distro")
    ap.add_argument("--remote-python")
    ap.add_argument("--remote-script")
    ap.add_argument("--remote-model")
    ap.add_argument("--remote-adapter")
    ap.add_argument("--prompt-pw", action="store_true", help="Prompt interactively for SSH password via getpass")
    ap.add_argument("--trust-new-host", action="store_true", help="Opt-in: accept unknown SSH host keys for first-time ad-hoc lab GPUs (default rejects unknown host keys)")
    args = ap.parse_args()

    if args.rollback:
        ok, msg = rollback_file(Path(args.rollback), force=args.force)
        print(msg, file=sys.stdout if ok else sys.stderr)
        return 0 if ok else 2

    # Gather input items
    file_path: Path | None = Path(args.file) if args.file else None
    raw_doc = ""
    segments: list[dict[str, Any]] = []
    edit_indices: list[int] = []
    items: list[dict[str, Any]] = []
    label = "input"

    raw_bytes = b""
    pre_sha = ""
    had_bom = False
    if file_path is not None:
        if not file_path.is_file():
            print(f"ERROR: file not found: {file_path}", file=sys.stderr)
            return 2
        raw_bytes = file_path.read_bytes()
        pre_sha = sha256_bytes(raw_bytes)
        had_bom = raw_bytes.startswith(b"\xef\xbb\xbf")
        raw_doc = raw_bytes.decode("utf-8-sig")
        label = file_path.name
        segments = parse_document_segments(raw_doc, file_path.suffix.lower())
        edit_indices = filter_editable_indices(segments, args.section, args.lines)
        for idx in edit_indices:
            s = segments[idx]
            items.append({
                "id": f"L{s['start_line']}-{s['end_line']}",
                "lines": f"{s['start_line']}-{s['end_line']}",
                "section": s["section"],
                "text": s["text"],
                "register": None if args.register == "auto" else args.register,
            })
    else:
        if args.text is not None:
            raw_doc = args.text
            label = "inline"
        elif args.clipboard:
            raw_doc = read_clipboard()
            label = "clipboard"
        elif args.stdin:
            raw_doc = sys.stdin.read()
            label = "stdin"
        else:
            ap.print_help()
            return 2
        items = [{"id": label, "text": raw_doc, "register": None if args.register == "auto" else args.register}]

    if not items:
        msg = {"file": label, "paragraphs": 0, "message": "No editable prose paragraphs matched filter."}
        print(json.dumps(msg, indent=2) if args.json else msg["message"])
        return 0

    # Local $0 CPU Audit Mode
    if args.audit_only:
        ref_txt = Path(args.ref).read_text(encoding="utf-8-sig") if args.ref else None
        audit_res = run_local_audit(items, ref_text=ref_txt)
        all_pass = all(r["pass"] for r in audit_res)
        if args.json:
            print(json.dumps({"mode": "audit_only", "label": label, "all_pass": all_pass, "results": audit_res}, indent=2, ensure_ascii=False))
        else:
            print(f"=== Unarmored Local Audit ($0 CPU): {label} ({len(audit_res)} paragraph(s)) ===")
            for r in audit_res:
                fp = r["fingerprints"]
                status = "PASS" if r["pass"] else "WARN"
                print(
                    f"  [{status}] {r['id']} ({r['lang']}/{r['register']}) "
                    f"locks={r['ast_locks']['strict']}s+{r['ast_locks']['entities']}e "
                    f"punct={fp['punct_total']} slop={fp['slop_total']} "
                    f"part={fp['participial_per_sent']} cv={fp['sent_len_cv']} fab_ok={r['anti_fabrication_ok']}"
                )
                if fp["cliche_hits"]:
                    print(f"         cliches: {fp['cliche_hits'][:5]}")
                if fp["sabotage_hits"]:
                    print(f"         hollow/sabotage: {fp['sabotage_hits'][:3]}")
                if r["fabricated_hits"]:
                    print(f"         FABRICATED: {r['fabricated_hits'][:5]}")
        return 0 if all_pass else 1

    # Remote GPU Polish Mode
    cfg = load_local_config(args.config)
    results = run_remote_gpu_polish(items, cfg, args)

    if file_path is not None:
        if len(results) != len(edit_indices):
            print(f"ERROR: Remote polisher returned {len(results)} result(s) for {len(edit_indices)} editable paragraph(s); aborting.", file=sys.stderr)
            return 2
        rebuilt = list(segments)
        for item_meta, idx, res in zip(items, edit_indices, results):
            if res.get("id") and res.get("id") != item_meta["id"]:
                print(f"ERROR: Result ID mismatch ({res.get('id')!r} != {item_meta['id']!r}); aborting.", file=sys.stderr)
                return 2
            orig = segments[idx]["text"]
            lead = orig[: len(orig) - len(orig.lstrip())]
            trail = orig[len(orig.rstrip()) :]
            rebuilt[idx] = {**segments[idx], "text": lead + res["output"] + trail}
        new_doc = "".join(s["text"] for s in rebuilt)
        # Preserve original CRLF vs LF line endings uniformly across edited and unedited paragraphs
        if "\r\n" in raw_doc:
            new_doc = new_doc.replace("\r\n", "\n").replace("\n", "\r\n")
        diff_txt = "".join(
            difflib.unified_diff(
                raw_doc.splitlines(keepends=True),
                new_doc.splitlines(keepends=True),
                fromfile=f"a/{file_path.name}",
                tofile=f"b/{file_path.name}",
                n=2,
            )
        )
        applied_info = None
        skipped_noop = False
        if args.apply:
            orig_bytes = file_path.read_bytes()
            if sha256_bytes(orig_bytes) != pre_sha:
                print(
                    f"ERROR: Refusing to apply because {file_path.name} changed on disk while remote polish was running "
                    f"(expected {pre_sha[:12]}, found {sha256_bytes(orig_bytes)[:12]}).",
                    file=sys.stderr,
                )
                return 2
            new_bytes = (b"\xef\xbb\xbf" if had_bom else b"") + new_doc.encode("utf-8")
            if new_bytes == orig_bytes:
                skipped_noop = True
            else:
                applied_info = record_backup_snapshot(file_path, orig_bytes, new_bytes)
                atomic_write_bytes(file_path, new_bytes)
        if args.report:
            atomic_write_bytes(Path(args.report), render_markdown_report(label, results, diff_txt).encode("utf-8"))
        if args.json:
            print(json.dumps({"file": str(file_path), "applied": bool(applied_info), "backup": applied_info, "results": results, "diff": diff_txt}, indent=2, ensure_ascii=False))
        else:
            print(render_markdown_report(label, results, diff_txt))
            if args.apply and applied_info:
                print(f"[APPLIED] {file_path} (backup slot {applied_info['slot']}, pre_sha256={applied_info['pre_sha256'][:12]}). Rollback: --rollback \"{file_path}\"")
            elif args.apply and skipped_noop:
                print(f"[NO-OP] {file_path} unchanged (all paragraphs kept verbatim; no backup slot consumed).")
            else:
                print("[DRY-RUN] Source file untouched. Re-run with --apply to write atomically with SHA-256 backup.")
        return 0

    # Single-text / clipboard / stdin output
    res = results[0]
    diff_txt = "".join(
        difflib.unified_diff(
            (res["source"] + "\n").splitlines(keepends=True),
            (res["output"] + "\n").splitlines(keepends=True),
            fromfile="a/input",
            tofile="b/polished",
            n=2,
        )
    )
    did_copy = False
    if args.clipboard and args.copy and res["status"] == "POLISHED":
        write_clipboard(res["output"])
        did_copy = True
    if args.report:
        atomic_write_bytes(Path(args.report), render_markdown_report(label, results, diff_txt).encode("utf-8"))
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(render_markdown_report(label, results, diff_txt))
        print("\n--- POLISHED OUTPUT ---\n" + res["output"])
        if did_copy:
            print("\n[COPIED TO CLIPBOARD]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
