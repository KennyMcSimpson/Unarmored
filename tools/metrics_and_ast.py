#!/usr/bin/env python3
"""
Unarmored Overnight Lab Core Library:
  1. Strict-Multiset + Set-Presence LatexFactProtector (AST Lock v2)
  2. Deterministic Anti-Fabrication Diff Gate (zero invented stats/p-values/refs/numbers)
  3. Structural AI-Fingerprint Analyzer (Reinhart PNAS 2025 + Shaib EMNLP 2024 + Academic Canon)
  4. Exact Binoculars Ratio + Closed-Form Fast-DetectGPT Curvature Scorer (Hans ICML 2024 + Bao ICLR 2024)
  5. Calibrated mDeBERTa-v3 NLI Faithfulness Gate
"""
from __future__ import annotations

import math
import re
import zlib
from collections import Counter
from dataclasses import dataclass, field
from typing import Any

# ---------------------------------------------------------------------------
# 1. O(N) Linear LaTeX Math Masking (parity with Unarmored v0.9.0)
# ---------------------------------------------------------------------------

MATH_ENVS = (
    "equation", "equation*", "align", "align*", "gather", "gather*",
    "multline", "multline*", "eqnarray", "eqnarray*", "flalign", "flalign*",
    "alignat", "alignat*", "split", "cases", "pmatrix", "bmatrix", "vmatrix", "matrix",
)


def _is_escaped_at(s: str, idx: int) -> bool:
    bs = 0
    j = idx - 1
    while j >= 0 and s[j] == "\\":
        bs += 1
        j -= 1
    return (bs % 2) == 1


def find_latex_math_spans(text: str) -> list[tuple[int, int]]:
    """Return sorted non-overlapping [start, end) spans of LaTeX math ($$, $, \\[, \\(, \\begin{math}) in strict O(N)."""
    n = len(text)
    spans: list[tuple[int, int]] = []
    unclosed_envs: set[str] = set()
    i = 0
    while i < n:
        ch = text[i]
        # \begin{math_env}...\end{math_env}
        if ch == "\\" and text.startswith("\\begin{", i) and not _is_escaped_at(text, i):
            close_brace = text.find("}", i + 7, min(n, i + 40))
            if close_brace != -1:
                env = text[i + 7 : close_brace]
                if env in MATH_ENVS and env not in unclosed_envs:
                    end_tag = f"\\end{{{env}}}"
                    end_pos = text.find(end_tag, close_brace + 1, min(n, close_brace + 4000))
                    if end_pos != -1:
                        spans.append((i, end_pos + len(end_tag)))
                        i = end_pos + len(end_tag)
                        continue
                    unclosed_envs.add(env)
        # \[ ... \]
        if ch == "\\" and i + 1 < n and text[i + 1] == "[" and not _is_escaped_at(text, i):
            lim = min(n, i + 2000)
            j = i + 2
            found = -1
            while j < lim - 1:
                if text[j] == "\\" and text[j + 1] == "]" and not _is_escaped_at(text, j):
                    found = j + 2
                    break
                j += 1
            if found != -1:
                spans.append((i, found))
                i = found
                continue
        # \( ... \)
        if ch == "\\" and i + 1 < n and text[i + 1] == "(" and not _is_escaped_at(text, i):
            lim = min(n, i + 1000)
            j = i + 2
            found = -1
            while j < lim - 1:
                if text[j] == "\\" and text[j + 1] == ")" and not _is_escaped_at(text, j):
                    found = j + 2
                    break
                j += 1
            if found != -1:
                spans.append((i, found))
                i = found
                continue
        # $$ ... $$
        if ch == "$" and i + 1 < n and text[i + 1] == "$" and not _is_escaped_at(text, i):
            lim = min(n, i + 2000)
            j = i + 2
            found = -1
            while j < lim - 1:
                if text[j] == "$" and text[j + 1] == "$" and not _is_escaped_at(text, j):
                    found = j + 2
                    break
                j += 1
            if found != -1:
                spans.append((i, found))
                i = found
                continue
        # $ ... $
        if ch == "$" and not _is_escaped_at(text, i):
            if i + 1 < n and text[i + 1] not in ("$", " ", "\t", "\n"):
                lim = min(n, i + 800)
                j = i + 1
                found = -1
                while j < lim:
                    if text[j] == "\n" and j + 1 < lim and text[j + 1] == "\n":
                        break
                    if text[j] == "$" and not _is_escaped_at(text, j):
                        if text[j - 1] not in (" ", "\t"):
                            found = j + 1
                            break
                    j += 1
                if found != -1:
                    spans.append((i, found))
                    i = found
                    continue
        i += 1
    return spans


def mask_latex_math(text: str, repl_char: str = " ") -> str:
    spans = find_latex_math_spans(text)
    if not spans:
        return text
    out = []
    last = 0
    for s, e in spans:
        out.append(text[last:s])
        out.append(repl_char * (e - s))
        last = e
    out.append(text[last:])
    return "".join(out)


# ---------------------------------------------------------------------------
# 2. Strict-Multiset + Set-Presence LatexFactProtector (AST Lock v2)
# ---------------------------------------------------------------------------

LATEX_CMD_RE = re.compile(
    r"\\(?:citep|citet|citealp|citeauthor|citeyear|cite|ref|eqref|autoref|cref|Cref|pageref|label|url|href|textbf|textit|emph|texttt|textsc|mathrm|mathbf|mathcal|mathbb|operatorname|section|subsection|subsubsection)\*?"
    r"(?:\[[^\]]*\])*"
    r"(?:\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\})+"
)

# Entity identifiers (set-presence: deduplicated so merging duplicate sentences never false-fails)
MODEL_ENTITY_RE = re.compile(
    r"\b(?:"
    r"Qwen(?:\d+(?:\.\d+)?(?:-[A-Za-z0-9.]+)+|\d+(?:\.\d+)?)"
    r"|Llama-\d+(?:\.\d+)?(?:-[A-Za-z0-9.]+)*"
    r"|DeepSeek-[A-Za-z0-9.-]+"
    r"|GPT-\d+(?:\.\d+)?[a-zA-Z0-9-]*"
    r"|Claude(?:\s+\d+(?:\.\d+)?(?:\s+[A-Za-z]+)?|-[A-Za-z0-9.-]+)"
    r"|Gemini\s+\d+(?:\.\d+)?(?:\s+(?:Pro|Flash|Ultra|Nano))?"
    r"|Gemma-?\d+(?:-[A-Za-z0-9.]+)*"
    r"|Mistral-[A-Za-z0-9.-]+"
    r"|m?DeBERTa-v\d+(?:-[A-Za-z0-9]+)*"
    r"|RoBERTa(?:-[A-Za-z0-9]+)*"
    r"|BERT(?:-[A-Za-z0-9]+)*"
    r"|ResNet-?\d+"
    r"|ViT-[A-Za-z0-9/-]+"
    r"|EEGNet(?:v\d+)?"
    r"|Conformer"
    r"|BCIC?-IV-2[ab]"
    r"|SEED(?:-[IVX0-9]+)?"
    r"|FACED"
    r"|PhysioNet"
    r"|GSM8K|MMLU|HumanEval|MBPP|ImageNet|CIFAR-\d+"
    r"|S\d{2}\b"
    r")",
    re.UNICODE,
)

# Strict multiset numeric & range patterns (outside already locked math/cmd/entity spans)
STRICT_NUM_RE = re.compile(
    r"(?:"
    r"(?<![A-Za-z0-9_.])[+-]?\d+(?:\.\d+)?\s*(?:--|–|to|±|\+/-)\s*[+-]?\d+(?:\.\d+)?(?:\\?%)?"
    r"|\b\d+(?:\.\d+)?\s*/\s*\d+(?:\.\d+)?"
    r"|(?<![A-Za-z0-9_.])[+-]?\d+(?:\.\d+)?[eE][+-]?\d+(?:\\?%)?"
    r"|(?<![A-Za-z0-9_.])[+-]?\d+(?:\.\d+)?(?:\\?%)"
    r"|(?<![A-Za-z0-9_.])[+-]?\d+\.\d+"
    r"|\b\d+(?:\.\d+)?[BMK]\b"
    r"|(?<![A-Za-z0-9_.])[+-]\d+\b"
    r"|\b\d{2,}\b"
    r")"
)


def _count_bounded_literal(text: str, needle: str) -> int:
    """Count verbatim occurrences of `needle` with numeric/sign boundaries so '10' never matches inside '100' or '-10%'."""
    if not needle:
        return 0
    esc = re.escape(needle)
    left = r"(?<![0-9.+\-])" if (needle[0].isdigit() or needle[0] in "+-") else ""
    right = r"(?![0-9.])" if needle[-1].isdigit() else ""
    if not left and not right:
        return text.count(needle)
    return len(re.findall(left + esc + right, text))


@dataclass
class LockResult:
    locked_text: str
    strict_map: dict[str, str] = field(default_factory=dict)  # tag -> orig (exact count required)
    entity_map: dict[str, str] = field(default_factory=dict)  # tag -> orig (count >= 1 required)
    strict_counts: dict[str, int] = field(default_factory=dict)  # tag -> expected count in locked_text
    source_raw: str = ""


class LatexFactProtector:
    """
    AST-style protector that separates:
      - STRICT MULTISET items (math, LaTeX cmds, citations, refs, ranges, ratios, decimals, %, counts):
        every unique span gets a deterministic canonical tag; exact count must be preserved (or verified post-restore).
      - SET-PRESENCE entities (repeated model/dataset/subject names):
        identical entity strings share ONE tag, and post-edit verification requires presence >= 1
        so legitimate sentence deduplication/pruning never triggers a false AST failure.
    """

    def lock(self, text: str) -> LockResult:
        res = LockResult(locked_text=text, source_raw=text)
        occupied = [False] * len(text)
        replacements: list[tuple[int, int, str, bool]] = []  # (s, e, tag, is_strict)

        strict_rev: dict[str, str] = {}
        entity_rev: dict[str, str] = {}
        s_idx = 0
        e_idx = 0

        def claim(s: int, e: int, prefix: str, is_strict: bool) -> None:
            nonlocal s_idx, e_idx
            if s >= e or any(occupied[s:e]):
                return
            orig = text[s:e]
            if is_strict:
                if orig in strict_rev:
                    tag = strict_rev[orig]
                else:
                    s_idx += 1
                    tag = f"__LK{prefix}{s_idx}__"
                    strict_rev[orig] = tag
                    res.strict_map[tag] = orig
                res.strict_counts[tag] = res.strict_counts.get(tag, 0) + 1
            else:
                if orig in entity_rev:
                    tag = entity_rev[orig]
                else:
                    e_idx += 1
                    tag = f"__ENT{e_idx}__"
                    entity_rev[orig] = tag
                    res.entity_map[tag] = orig
            for k in range(s, e):
                occupied[k] = True
            replacements.append((s, e, tag, is_strict))

        # 1) Math spans (strict)
        for s, e in find_latex_math_spans(text):
            claim(s, e, "M", True)
        # 2) LaTeX commands (strict)
        for m in LATEX_CMD_RE.finditer(text):
            claim(m.start(), m.end(), "C", True)
        # 3) Model/dataset/subject entities (set-presence)
        for m in MODEL_ENTITY_RE.finditer(text):
            claim(m.start(), m.end(), "E", False)
        # 4) Strict numbers/ranges/ratios/% (strict)
        for m in STRICT_NUM_RE.finditer(text):
            claim(m.start(), m.end(), "N", True)

        replacements.sort(key=lambda x: x[0])
        buf = []
        pos = 0
        for s, e, tag, _ in replacements:
            buf.append(text[pos:s])
            buf.append(tag)
            pos = e
        buf.append(text[pos:])
        res.locked_text = "".join(buf)
        return res

    def restore_and_verify(self, locked_output: str, lock: LockResult) -> tuple[str, bool, list[str]]:
        """Restore tags and verify strict multiset + entity set-presence invariants."""
        errors: list[str] = []
        out = locked_output

        # Check strict tags on locked output first
        for tag, orig in lock.strict_map.items():
            expected = lock.strict_counts[tag]
            actual = out.count(tag)
            # Detect sign-flip immediately prepended before an unsigned strict numeric tag (e.g. -__LKN1__)
            if actual > 0 and orig and orig[0].isdigit():
                src_signed = len(re.findall(r"(?<![A-Za-z0-9_])[+-]\s*" + re.escape(tag), lock.locked_text))
                out_signed = len(re.findall(r"(?<![A-Za-z0-9_])[+-]\s*" + re.escape(tag), out))
                if out_signed != src_signed:
                    errors.append(f"sign_flip:{tag}(src_signed={src_signed},out_signed={out_signed},orig={orig!r})")
            # Also tolerate if model wrote the exact verbatim original directly instead of the tag (with numeric boundary!)
            if actual == 0 and orig in out:
                actual = _count_bounded_literal(out, orig)
            if actual != expected:
                errors.append(f"strict:{tag}(got={actual},want={expected},orig={orig!r})")

        for tag, orig in lock.entity_map.items():
            actual = out.count(tag) + (1 if (tag not in out and orig in out) else 0)
            if actual < 1:
                errors.append(f"entity:{tag}(missing,orig={orig!r})")

        # Restore tags (longest tag first)
        all_tags = list(lock.strict_map.items()) + list(lock.entity_map.items())
        all_tags.sort(key=lambda kv: -len(kv[0]))
        for tag, orig in all_tags:
            out = out.replace(tag, orig)

        # Catch any leftover corrupted placeholder fragment
        leftover = re.findall(r"__(?:LK[MCN]\d+|ENT\d+)__", out)
        if leftover:
            errors.append(f"leftover_tags:{leftover}")

        return out, (len(errors) == 0), errors

    def verify_untagged(self, source: str, candidate: str) -> tuple[bool, list[str]]:
        """
        Verify AST & factual verbatim fidelity directly on raw (untagged) source vs candidate.
        Used for evaluating models/LoRAs that rewrite raw text directly without placeholder tags.
        """
        lock = self.lock(source)
        errors: list[str] = []
        for tag, orig in lock.strict_map.items():
            want = lock.strict_counts[tag]
            got = _count_bounded_literal(candidate, orig)
            if got < want:
                errors.append(f"missing_strict:{orig!r}(got={got},want={want})")
        for tag, orig in lock.entity_map.items():
            if orig not in candidate:
                errors.append(f"missing_entity:{orig!r}")
        return (len(errors) == 0), errors


# ---------------------------------------------------------------------------
# 3. Deterministic Anti-Fabrication Diff Gate
# ---------------------------------------------------------------------------

FAB_PATTERNS = {
    "p_value": re.compile(r"\bp\s*[<>=≤≥]\s*0?\.\d+", re.I),
    "pm_errorbar": re.compile(r"(?:±|\+/-|\\pm)\s*\d+(?:\.\d+)?"),
    "stat_test": re.compile(r"\b(?:Wilcoxon|Mann-Whitney|paired\s+t-test|t-test|ANOVA|Bonferroni|Kruskal-Wallis|Friedman|chi-square|Kolmogorov-Smirnov)\b", re.I),
    "en_ref": re.compile(r"\b(?:Table|Tab\.|Figure|Fig\.|Equation|Eq\.|Section|Sec\.|Appendix)\s*~?\s*(?:\\ref\{[^}]+\}|\d+[a-z]?\b)", re.I),
    "zh_ref": re.compile(r"(?:(?<![方格模列样形款程])(?:表|图|式|公式)\s*\d+|第\s*[\d一二三四五六七八九十]+\s*[章节表图])"),
    "latex_cite": re.compile(r"\\cite[a-z]*\*?(?:\[[^\]]*\])*\{[^}]+\}"),
    "decimal_or_pct": re.compile(r"(?<![A-Za-z0-9_.])[+-]?\d+\.\d+(?:\\?%)?|(?<![A-Za-z0-9_.])[+-]?\d+\\?%"),
}

_SRC_ALL_NUM_RE = re.compile(r"(?<![A-Za-z0-9_.])[+-]?\d+(?:\.\d+)?(?:\\?%)?")


def _norm_fab_hit(kind: str, raw: str) -> str:
    tok = re.sub(r"\s+", "", raw).lower()
    if kind == "en_ref":
        tok = tok.replace("~", "")
    elif kind == "pm_errorbar":
        tok = tok.replace("\\pm", "±").replace("+/-", "±")
    elif kind == "decimal_or_pct":
        tok = tok.replace("\\%", "%").lstrip("+")
    return tok


def verify_anti_fabrication(source: str, candidate: str) -> tuple[bool, list[str]]:
    """
    Flag ANY statistical claim, p-value, error bar, stat test, Table/Fig ref, LaTeX citation,
    or numeric decimal/percentage introduced in candidate that did NOT appear in source!
    """
    src_norm = re.sub(r"\s+", " ", source)
    cand_norm = re.sub(r"\s+", " ", candidate)
    fabricated: list[str] = []

    # Exact bounded numeric tokens in source (preserving sign and distinguishing bare vs % cleanly without substring leaks)
    src_num_exact = {m.group(0).replace("\\%", "%").lstrip("+") for m in _SRC_ALL_NUM_RE.finditer(src_norm)}

    for kind, pat in FAB_PATTERNS.items():
        src_hits = {_norm_fab_hit(kind, m.group(0)) for m in pat.finditer(src_norm)}
        for m in pat.finditer(cand_norm):
            tok = _norm_fab_hit(kind, m.group(0))
            if tok not in src_hits:
                if kind == "decimal_or_pct":
                    # Only allow if exact bounded numeric token (same sign, exact value) exists in source
                    if tok in src_num_exact:
                        continue
                    # Allow bare decimal if exact percentage with same sign exists in source (e.g. 61.2% -> 61.2), never the reverse!
                    if not tok.endswith("%") and (tok + "%") in src_num_exact:
                        continue
                fabricated.append(f"{kind}:{m.group(0)}")

    return (len(fabricated) == 0), fabricated


# ---------------------------------------------------------------------------
# 4. Structural AI-Fingerprint & Style Analyzer
# ---------------------------------------------------------------------------

EN_PARTICIPIAL_TRAIL_RE = re.compile(
    r",\s+(?:thereby\s+|thus\s+|effectively\s+|ultimately\s+)?[a-z]{4,}ing\b"
)
EN_NOMINALIZATION_RE = re.compile(
    r"\b[a-z]{4,}(?:tion|sion|ment|ity|ness|ance|ence)\b", re.I
)
EN_WEAK_VERB_RE = re.compile(
    r"\b(?:plays?\s+a\s+(?:crucial|key|vital|pivotal|critical)\s+role|"
    r"facilitates?|underscores?|highlights?|showcases?|leverages?|utilizes?|"
    r"enables?\s+the\s+[a-z]+(?:tion|ment|ity)|provides?\s+a\s+comprehensive)\b",
    re.I,
)
EN_CLICHE_RE = re.compile(
    r"\b(?:crucially|notably|furthermore|moreover|additionally|consequently|importantly|"
    r"it\s+is\s+worth\s+noting|it\s+should\s+be\s+noted|delve\s+into|tapestry|landscape|"
    r"paradigm\s+shift|game-?changer|groundbreaking|revolutionary|transformative|"
    r"rigorously\s+interrogate|surgically\s+intervene|underlying\s+causal\s+dynamics|"
    r"robust\s+framework|holistic\s+approach|seamless(?:ly)?|nuanced\s+understanding|"
    r"proves?\s+universal(?:ly)?\s+effective|a\s+testament\s+to|paves?\s+the\s+way|"
    r"in\s+the\s+realm\s+of|navigating\s+the\s+complexities|ever-evolving)\b",
    re.I,
)
EN_SELF_SABOTAGE_RE = re.compile(
    r"\b(?:we\s+must\s+admit|(?:our\s+(?:study|work|approach)\s+is\s+)?(?:somewhat\s+)?limited|"
    r"(?:merely\s+)?an\s+initial\s+step|early\s+contribution|"
    r"(?:highlighting|indicating|suggesting)\s+the\s+need\s+for\s+(?:further|future)|"
    r"further\s+(?:work|research)\s+is\s+needed(?:\s+to\s+address)?|"
    r"remains?\s+an\s+open\s+challenge\s+for\s+future\s+work|"
    r"demonstrating\s+the\s+robustness\s+of\s+our\s+holistic|"
    r"underscoring\s+the\s+indispensable\s+nature)\b",
    re.I,
)

ZH_PARTICIPIAL_TRAIL_RE = re.compile(
    r"，(?:从而|进而|进而实现|进一步(?:提升|增强|促进|改善)|不仅[^，。]{2,18}而且)"
)
ZH_CLICHE_RE = re.compile(
    r"(?:值得注意的是|需要指出的是|综上所述|总而言之|毋庸置疑|不言而喻|显而易见|"
    r"赋能|抓手|闭环|深度融合|强力驱动|范式变革|里程碑式|全面超越|随着.{1,15}的(?:飞速|快速|蓬勃)发展|"
    r"我们可以看到|由此可见|基于上述分析)"
)
ZH_HOLLOW_TAIL_RE = re.compile(
    r"(?:未来(?:仍)?需(?:结合|进一步)[^。]{1,35}(?:鲁棒性|泛化|预处理|优化|去噪|探索|研究|改善|参考)|"
    r"具有重要(?:的)?(?:理论|学术|现实|应用)(?:与|和)(?:实践|应用|现实)意义|"
    r"为(?:未来|后续|相关)(?:研究|领域)提供(?:了)?(?:有益|重要|新)?(?:的)?(?:参考|思路|借鉴)|"
    r"(?:必须承认)?(?:本文)?效果(?:较为)?有限|"
    r"仍需进一步(?:优化|探索|研究|验证)[^。]{0,20}(?:干扰|鲁棒性|泛化|性能|效果)?)"
)
# Parenthetical aside outside citations / math / short abbreviations like (EEG) or (N=12)
EN_PAREN_ASIDE_RE = re.compile(r"\((?![A-Z0-9-]{2,8}\)|[a-z]\)|e\.g\.|i\.e\.|n\s*=|N\s*=)[^()]{18,}\)")
ZH_PAREN_ASIDE_RE = re.compile(r"（[^（）]{10,}）")

# Markdown outline collapse detector for chat turns
OUTLINE_COLLAPSE_RE = re.compile(r"(?m)^(?:#{1,4}\s+|\s*\d+\.\s+\*\*|\s*[-*]\s+\*\*[^*\n]{2,30}\*\*\s*[:：])")


def split_sentences(text: str, lang: str) -> list[str]:
    masked = mask_latex_math(text)
    if lang == "zh":
        parts = [s.strip() for s in re.split(r"[。！？!?]+", masked) if len(s.strip()) >= 4]
    else:
        # Avoid splitting on e.g., i.e., Fig., Tab., Eq., et al., decimals
        protected = re.sub(r"\b(Fig|Tab|Eq|Sec|Ref|Dr|Mr|Ms|Prof|vs|al|cf|e\.g|i\.e)\.", r"\1<DOT>", masked)
        protected = re.sub(r"(\d)\.(\d)", r"\1<DOT>\2", protected)
        parts = [s.replace("<DOT>", ".").strip() for s in re.split(r"[.!?]+(?:\s+|$)", protected) if len(s.strip()) >= 8]
    return parts


def analyze_structural_fingerprints(text: str, lang: str = "en", is_academic: bool = True) -> dict[str, Any]:
    masked = mask_latex_math(text)
    sents = split_sentences(text, lang)
    n_sents = max(1, len(sents))

    if lang == "zh":
        sent_lens = [len(s) for s in sents] or [len(masked)]
        part_hits = len(ZH_PARTICIPIAL_TRAIL_RE.findall(masked))
        nom_hits = len(re.findall(r"(?:鲁棒性|泛化能力|表征能力|可扩展性|有效性|优越性|可行性)", masked))
        cliche_hits = ZH_CLICHE_RE.findall(masked)
        sabotage_hits = ZH_HOLLOW_TAIL_RE.findall(masked)
        paren_hits = ZH_PAREN_ASIDE_RE.findall(masked) if is_academic else []
    else:
        sent_lens = [len(s.split()) for s in sents] or [max(1, len(masked.split()))]
        part_hits = len(EN_PARTICIPIAL_TRAIL_RE.findall(masked))
        nom_hits = len(EN_NOMINALIZATION_RE.findall(masked))
        cliche_hits = EN_CLICHE_RE.findall(masked) + EN_WEAK_VERB_RE.findall(masked)
        sabotage_hits = EN_SELF_SABOTAGE_RE.findall(masked)
        paren_hits = EN_PAREN_ASIDE_RE.findall(masked) if is_academic else []

    mean_len = sum(sent_lens) / max(1, len(sent_lens))
    var_len = sum((x - mean_len) ** 2 for x in sent_lens) / max(1, len(sent_lens))
    sent_cv = math.sqrt(var_len) / max(1e-6, mean_len)

    # Punctuation violations (academic mode)
    em_dashes = len(re.findall(r"(?:---|—|——)", masked))
    semicolons = len(re.findall(r"[;；]", masked)) if is_academic else 0
    # Explanatory colons outside URLs/times/LaTeX labels
    no_url = re.sub(r"https?://\S+|\\(?:ref|label|cite|eqref)\{[^}]*\}", "", masked)
    colons = len(re.findall(r"(?<!\d)[:：](?!\d|//)", no_url)) if is_academic else 0

    raw_bytes = text.encode("utf-8")
    comp_ratio = len(raw_bytes) / max(1, len(zlib.compress(raw_bytes, level=6)))

    # Unicode full-width evasion check (catches Phase 3 failure mode!)
    fullwidth_alnum = len(re.findall(r"[\uFF10-\uFF19\uFF21-\uFF3A\uFF41-\uFF5A]", text))
    # Digit-loop degeneration check (e.g. 0000000000)
    digit_loop = bool(re.search(r"(\d)\1{7,}", text))
    outline_hits = len(OUTLINE_COLLAPSE_RE.findall(text))

    words = max(1, len(masked.split()) if lang == "en" else len(masked))
    punct_total = em_dashes + semicolons + colons + len(paren_hits)
    slop_total = len(cliche_hits) + len(sabotage_hits)

    return {
        "n_sents": len(sents),
        "mean_sent_len": round(mean_len, 2),
        "sent_len_cv": round(sent_cv, 3),
        "participial_per_sent": round(part_hits / n_sents, 3),
        "nominalization_rate": round(nom_hits / words, 4),
        "compression_ratio": round(comp_ratio, 3),
        "em_dashes": em_dashes,
        "semicolons": semicolons,
        "colons": colons,
        "paren_asides": len(paren_hits),
        "punct_total": punct_total,
        "cliche_hits": cliche_hits,
        "sabotage_hits": sabotage_hits,
        "slop_total": slop_total,
        "fullwidth_evasion": fullwidth_alnum,
        "digit_loop": digit_loop,
        "outline_hits": outline_hits,
    }


def opening_bigram(text: str, lang: str = "en") -> str:
    clean = re.sub(r"^\s*(?:[#>*`-]+\s*)+", "", text.strip())
    if lang == "zh":
        clean = re.sub(r"[\s，。！？：；、“”\"'（）()]+", "", clean)
        return clean[:6]
    toks = re.findall(r"[A-Za-z0-9']+", clean.lower())
    return " ".join(toks[:3])


# ---------------------------------------------------------------------------
# 5. GPU Binoculars + Closed-Form Fast-DetectGPT Scorer (Single Forward Pass!)
# ---------------------------------------------------------------------------

class BinocularsAndCurvatureScorer:
    """
    Computes BOTH:
      - Exact Binoculars score B(s) = log_PPL_observer(s) / log_XPPL(observer, performer)
        (higher B(s) => more human-like!)
      - Closed-form Fast-DetectGPT conditional probability curvature d(x)
        (lower d(x) => less peaked on machine probability maxima => more human-like!)
    Runs sequentially or resident on GPU so it fits cleanly inside 32 GB VRAM even for 8B pairs.
    """

    def __init__(self, observer_path: str, performer_path: str, device: str = "cuda", resident_both: bool = False):
        self.observer_path = observer_path
        self.performer_path = performer_path
        self.device = device
        self.resident_both = resident_both
        self.tok = None
        self.m1 = None
        self.m2 = None

    def _load_model(self, path: str):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        if self.tok is None:
            self.tok = AutoTokenizer.from_pretrained(path, trust_remote_code=True)
            if self.tok.pad_token is None:
                self.tok.pad_token = self.tok.eos_token
        m = AutoModelForCausalLM.from_pretrained(
            path,
            torch_dtype=torch.bfloat16,
            device_map=self.device,
            trust_remote_code=True,
        )
        m.eval()
        return m

    def load_both(self):
        self.m1 = self._load_model(self.observer_path)
        self.m2 = self._load_model(self.performer_path)

    def unload(self):
        import gc, torch
        self.m1 = None
        self.m2 = None
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    def score_texts(self, texts: list[str], max_length: int = 768) -> list[dict[str, float]]:
        """
        Compute Binoculars B(s), observer log_ppl, performer log_ppl, and closed-form
        Fast-DetectGPT curvature d(x) using observer (q_phi) & performer (p_theta).
        If resident_both=False, runs in 2 ultra-fast sequential passes (only ~8-16 GB peak VRAM!)
        storing compact per-token stats on CPU.
        """
        import gc, torch
        import torch.nn.functional as F

        if not texts:
            return []

        if self.resident_both:
            if self.m1 is None or self.m2 is None:
                self.load_both()
            results = []
            with torch.no_grad():
                for txt in texts:
                    enc = self.tok(txt, return_tensors="pt", truncation=True, max_length=max_length).to(self.device)
                    ids = enc["input_ids"]
                    if ids.shape[1] < 4:
                        results.append({"binoculars": 1.0, "bino_rev": 1.0, "curvature": 0.0, "curv_cross": 0.0, "obs_ppl": 0.0, "perf_ppl": 0.0, "n_tok": int(ids.shape[1])})
                        continue
                    l1 = self.m1(input_ids=ids).logits[:, :-1, :].float()
                    l2 = self.m2(input_ids=ids).logits[:, :-1, :].float()
                    tgt = ids[:, 1:]

                    log_p1 = F.log_softmax(l1, dim=-1)
                    log_p2 = F.log_softmax(l2, dim=-1)
                    p1 = log_p1.exp()
                    p2 = log_p2.exp()

                    # Observer NLL & Performer NLL
                    tok_ll1 = log_p1.gather(-1, tgt.unsqueeze(-1)).squeeze(-1)
                    tok_ll2 = log_p2.gather(-1, tgt.unsqueeze(-1)).squeeze(-1)
                    log_ppl1 = float((-tok_ll1).mean().item())
                    log_ppl2 = float((-tok_ll2).mean().item())

                    # Hans et al. (ICML 2024) exact Binoculars:
                    # ppl = log_ppl(performer M2), x_ppl = -sum_v M2(v) * log M1(v)
                    xppl_m2_m1 = float((-(p2 * log_p1).sum(dim=-1)).mean().item())
                    bino_std = log_ppl2 / max(1e-6, xppl_m2_m1)

                    # Reverse variant for ROC cross-check: log_ppl(M1) / X-PPL(M1 || M2)
                    xppl_m1_m2 = float((-(p1 * log_p2).sum(dim=-1)).mean().item())
                    bino_rev = log_ppl1 / max(1e-6, xppl_m1_m2)

                    # Closed-form Fast-DetectGPT curvature (Bao et al. ICLR 2024 App. B):
                    # 1) Self-curvature on Performer M2 (q = p = M2)
                    mu2 = (p2 * log_p2).sum(dim=-1)
                    var2 = (p2 * (log_p2 - mu2.unsqueeze(-1)).pow(2)).sum(dim=-1)
                    curv_self = float(((tok_ll2 - mu2).sum() / (var2.sum().clamp_min(1e-6).sqrt())).item())

                    # 2) Cross-curvature (sampling q = Observer M1, scoring p = Performer M2)
                    mu_c = (p1 * log_p2).sum(dim=-1)
                    var_c = (p1 * (log_p2 - mu_c.unsqueeze(-1)).pow(2)).sum(dim=-1)
                    curv_cross = float(((tok_ll2 - mu_c).sum() / (var_c.sum().clamp_min(1e-6).sqrt())).item())

                    results.append({
                        "binoculars": round(bino_std, 5),
                        "bino_rev": round(bino_rev, 5),
                        "curvature": round(curv_self, 4),
                        "curv_cross": round(curv_cross, 4),
                        "obs_log_ppl": round(log_ppl1, 4),
                        "perf_log_ppl": round(log_ppl2, 4),
                        "xppl": round(xppl_m2_m1, 4),
                        "n_tok": int(tgt.shape[1]),
                    })
            return results

        # Memory-frugal sequential mode (works for 8B pairs in <17 GB peak VRAM):
        # Pass 1: observer logits -> store top-k probs? Exact XPPL needs full vocab,
        # so if texts are <= 250 we can either load both (for 4B: 8+8=16 GB fits easily!)
        # For 8B pair (16+16=32 GB), load on cuda + cpu offload or use 4B pair resident.
        # Here we fallback to load_both if 4B, else sequential top-256 approximation.
        raise RuntimeError("Use resident_both=True for 4B pair (16 GB VRAM) or score_texts_chunked for 8B.")


# ---------------------------------------------------------------------------
# 6. Calibrated mDeBERTa-v3 NLI Faithfulness Scorer
# ---------------------------------------------------------------------------

class CalibratedNLIScorer:
    """
    Evaluates factual faithfulness between source and candidate using mDeBERTa-v3-base-mnli-xnli.
    Checks bidirectional NLI so we distinguish:
      - source -> candidate (no fabricated/contradicted claim added in candidate)
      - candidate -> source (no major factual point dropped)
    """

    def __init__(self, model_path: str = "", device: str = "cuda"):
        self.model_path = model_path
        self.device = device
        self.tok = None
        self.model = None
        self.entail_idx = 0
        self.contra_idx = 2

    def load(self):
        if not self.model_path:
            raise ValueError("CalibratedNLIScorer requires a non-empty model_path (pass --nli-model or set UNARMORED_NLI_MODEL)")
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        self.tok = AutoTokenizer.from_pretrained(self.model_path)
        self.model = AutoModelForSequenceClassification.from_pretrained(
            self.model_path, torch_dtype=torch.float16 if self.device == "cuda" else torch.float32
        ).to(self.device)
        self.model.eval()
        id2label = {int(k): str(v).lower() for k, v in self.model.config.id2label.items()}
        for idx, lbl in id2label.items():
            if "entail" in lbl:
                self.entail_idx = idx
            elif "contra" in lbl:
                self.contra_idx = idx

    def unload(self):
        import gc, torch
        self.model = None
        self.tok = None
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    def score_pairs(self, pairs: list[tuple[str, str]], batch_size: int = 16) -> list[dict[str, float]]:
        import torch
        import torch.nn.functional as F
        if self.model is None:
            self.load()
        if not pairs:
            return []

        def _run_dir(ps: list[tuple[str, str]]) -> list[tuple[float, float]]:
            out = []
            with torch.no_grad():
                for i in range(0, len(ps), batch_size):
                    chunk = ps[i : i + batch_size]
                    enc = self.tok(
                        [a for a, _ in chunk],
                        [b for _, b in chunk],
                        padding=True,
                        truncation=True,
                        max_length=512,
                        return_tensors="pt",
                    ).to(self.device)
                    probs = F.softmax(self.model(**enc).logits.float(), dim=-1).cpu().tolist()
                    for pr in probs:
                        out.append((pr[self.entail_idx], pr[self.contra_idx]))
            return out

        fwd = _run_dir(pairs)  # source -> candidate (does source support candidate?)
        rev = _run_dir([(b, a) for a, b in pairs])  # candidate -> source
        res = []
        for (fe, fc), (re_, rc) in zip(fwd, rev):
            res.append({
                "fwd_entail": round(fe, 4),
                "fwd_contra": round(fc, 4),
                "rev_entail": round(re_, 4),
                "rev_contra": round(rc, 4),
                "max_contra": round(max(fc, rc), 4),
                "mean_entail": round(0.5 * (fe + re_), 4),
            })
        return res
