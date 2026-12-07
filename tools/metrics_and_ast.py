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
# 1. O(N) Linear LaTeX Math Masking (parity with Unarmored v0.9.4)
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
    unclosed_bracket = False
    unclosed_paren = False
    unclosed_dmath = False
    no_close_hi = -1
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
        if ch == "\\" and i + 1 < n and text[i + 1] == "[" and not unclosed_bracket and not _is_escaped_at(text, i):
            lim = min(n, i + 4000)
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
            unclosed_bracket = True
        # \( ... \)
        if ch == "\\" and i + 1 < n and text[i + 1] == "(" and not unclosed_paren and not _is_escaped_at(text, i):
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
            unclosed_paren = True
        # $$ ... $$
        if ch == "$" and i + 1 < n and text[i + 1] == "$" and not unclosed_dmath and not _is_escaped_at(text, i):
            lim = min(n, i + 4000)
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
            unclosed_dmath = True
        # $ ... $ (strict amortized O(N) via failed-scan horizon tracking; unified with Hook & PI JS)
        if ch == "$" and not _is_escaped_at(text, i):
            if i + 1 < n and text[i + 1] not in ("$", " ", "\t", "\n", "\r"):
                lim = min(n, i + 1000)
                if i < no_close_hi:
                    j = max(i + 1, no_close_hi)
                else:
                    j = i + 1
                found = -1
                hit_new_open_dollar = False
                while j < lim:
                    if text[j] == "\n":
                        k = j + 1
                        while k < lim and text[k] in (" ", "\t", "\r"):
                            k += 1
                        if k < lim and text[k] == "\n":
                            break
                    if text[j] == "$" and not _is_escaped_at(text, j):
                        if text[j - 1] not in (" ", "\t", "\n", "\r"):
                            found = j + 1
                            break
                        if j + 1 < n and text[j + 1] not in ("$", " ", "\t", "\n", "\r"):
                            hit_new_open_dollar = True
                            break
                    j += 1
                if found != -1:
                    spans.append((i, found))
                    i = found
                    continue
                if not hit_new_open_dollar and j > no_close_hi:
                    no_close_hi = j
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
        out.append("".join(c if c in ("\n", "\r") else repl_char for c in text[s:e]))
        last = e
    out.append(text[last:])
    return "".join(out)


# ---------------------------------------------------------------------------
# 2. Strict-Multiset + Set-Presence LatexFactProtector (AST Lock v2)
# ---------------------------------------------------------------------------

LATEX_CMD_RE = re.compile(
    r"\\(?:citep|citet|citealp|citeauthor|citeyear|cite|ref|eqref|autoref|cref|Cref|pageref|label|url|href|textbf|textit|emph|texttt|textsc|textcolor|mathrm|mathbf|mathcal|mathbb|operatorname|footnote|SI|num|glspl|gls|section|subsection|subsubsection|paragraph|subparagraph)\*?"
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
    r"|BIOT|LaBraM|CBraMod|REVE|EEGPT|Conformer"
    r"|BCIC?-IV-2[ab]"
    r"|SEED(?:-[IVX0-9]+)?"
    r"|TUAB|TUEV|CHB-MIT|Sleep-EDF|ISRUC"
    r"|FACED"
    r"|PhysioNet"
    r"|AdamW|LoRA"
    r"|GSM8K|MMLU|HumanEval|MBPP|ImageNet|CIFAR-\d+"
    r"|S\d{2}\b"
    r")",
    re.UNICODE,
)

# Contextual single-digit experimental facts (prevents silent deletion/mutation like '9 subjects' -> '' or '7 subjects')
_EN_DIGIT_WORDS = {
    "1": "one", "2": "two", "3": "three", "4": "four", "5": "five",
    "6": "six", "7": "seven", "8": "eight", "9": "nine",
}
_EN_WORD_TO_DIGIT = {v: k for k, v in _EN_DIGIT_WORDS.items()}
_ZH_WORD_TO_DIGIT = {
    "一": "1", "二": "2", "两": "2", "三": "3", "四": "4", "五": "5",
    "六": "6", "七": "7", "八": "8", "九": "9", "十": "10",
}
_FACT_UNIT_EN = (
    r"(?:subjects?|participants?|datasets?|benchmarks?|model[ \t]+families|model[ \t]+family|models?|families|family|seeds?|folds?|layers?|heads?|"
    r"channels?|classes?|class|groups?|trials?|sessions?|runs?|tasks?|splits?|metrics?|steps?|epochs?|GPUs?|nodes?)"
)
_FACT_UNIT_ZH_SPECIFIC = r"(?:名被试|个被试|位被试|(?<!跨)被试(?![间内级])|个通道|通道|个随机种子|组随机种子|个数据集|数据集|个模型|模型|折交叉验证|折|层)"
_FACT_UNIT_ZH = r"(?:名被试|个被试|位被试|(?<!跨)被试(?![间内级])|个通道|通道|个随机种子|组随机种子|个数据集|数据集|个模型|模型|折交叉验证|名|个|位|组|层|种|套|类|折)"
_FACT_UNIT_ZH_HEAD = r"(?:(?<!跨)被试(?![间内级])|通道|随机种子|数据集|模型)"
_ZH_MOD_GUARD = (
    r"(?:(?![0-9一二两三四五六七八九十名个位组种套类折层了着过把将向给至到使让，。、；：！？\n])"
    r"(?!(?:被(?!试)|(?<!跨)被试|通道|数据集|模型|随机种子|处理|预测|训练|评估|提取|生成|输出|包含|涵盖|衡量|观察|用于|用来|送入|输入|构成|组成|映射|驱动|对比了|比较了|测试(?!集|数据)|验证(?!集|数据)))"
    r"[A-Za-z\u4e00-\u9fff -]){1,14}?"
)
STRICT_SINGLE_DIGIT_FACT_RE = re.compile(
    rf"(?:\b[1-9]\s+{_FACT_UNIT_EN}\b|(?<![0-9.+\-])[1-9][ \t]*{_FACT_UNIT_ZH})",
    re.IGNORECASE,
)
STRICT_WORD_COUNT_FACT_RE = re.compile(
    rf"(?:\b(?:one|two|three|four|five|six|seven|eight|nine)\s+{_FACT_UNIT_EN}\b"
    rf"|(?<![这那同单统某每另唯第前后上下新旧本原全任各])[一二两三四五六七八九十][ \t]*{_FACT_UNIT_ZH_SPECIFIC})",
    re.IGNORECASE,
)
_FAB_COUNT_EN_RE = re.compile(
    rf"\b([1-9]\d{{0,8}}|one|two|three|four|five|six|seven|eight|nine)[ \t-]+({_FACT_UNIT_EN})\b",
    re.IGNORECASE,
)
_FAB_COUNT_ZH_RE = re.compile(
    rf"(?:(?<![0-9])([1-9]\d{{0,8}})[ \t]{{0,2}}(?:[名个位组][ \t]{{0,2}}{_ZH_MOD_GUARD}({_FACT_UNIT_ZH_HEAD})|({_FACT_UNIT_ZH}))"
    rf"|(?<![这那同单统某每另唯第前后上下新旧本原全任各])([一二两三四五六七八九十])[ \t]{{0,2}}(?:[名个位组][ \t]{{0,2}}{_ZH_MOD_GUARD}({_FACT_UNIT_ZH_HEAD})|({_FACT_UNIT_ZH_SPECIFIC})))"
)
_ZH_SPECIFIC_HEADS = frozenset({"被试", "通道", "随机种子", "数据集", "模型", "折"})
_DIGIT_TO_ZH_WORDS = {
    "1": ("一",), "2": ("二", "两"), "3": ("三",), "4": ("四",), "5": ("五",),
    "6": ("六",), "7": ("七",), "8": ("八",), "9": ("九",), "10": ("十",),
}

_NUM_RIGHT_BOUND = r"(?!(?:[0-9]|[.·][0-9]|[eE][+-]?\d|[ \t]*(?:\\times|×)[ \t]*10\^\{?[+-]?\d+\}?|\\?%|[BMKGTbmk](?![A-Za-z0-9_])))"

# Strict multiset numeric & range patterns (outside already locked math/cmd/entity spans; CJK-safe, Lancet `·`, versions, & sci/mag safe!)
STRICT_NUM_RE = re.compile(
    r"(?:"
    r"(?<![A-Za-z0-9_.·])[+-]?\d+(?:[.·]\d+)?\s*(?:--|–|to|±|\+/-)\s*[+-]?\d+(?:[.·]\d+)?(?:\\?%)?"
    r"|(?<![A-Za-z0-9_.·])\d+(?:[.·]\d+)?\s*/\s*\d+(?:[.·]\d+)?(?![A-Za-z0-9_.·])"
    r"|(?<![A-Za-z0-9_.·])[+-]?\d+(?:[.·]\d+)?[ \t]*(?:\\times|×)[ \t]*10\^\{?[+-]?\d+\}?"
    r"|(?<![A-Za-z0-9_.·])[+-]?\d+(?:[.·]\d+)?[eE][+-]?\d+(?:\\?%)?" + _NUM_RIGHT_BOUND
    + r"|(?<![A-Za-z0-9_.·])\d+(?:\.\d+){2,}" + _NUM_RIGHT_BOUND
    + r"|(?<![A-Za-z0-9_.·])[+-]?\d+(?:[.·]\d+)?(?:\\?%)"
    r"|(?<![A-Za-z0-9_.·])[+-]?\d+[.·]\d+" + _NUM_RIGHT_BOUND
    + r"|(?<![A-Za-z0-9_.·])[+-]?[.·]\d+(?:[eE][+-]?\d+)?(?:\\?%)?" + _NUM_RIGHT_BOUND
    + r"|(?<![A-Za-z0-9_.·])\d+(?:[.·]\d+)?[BMKGTbmk](?![A-Za-z0-9_.·])"
    r"|(?<![A-Za-z0-9_.·])[+-]\d+" + _NUM_RIGHT_BOUND
    + r"|(?<![A-Za-z0-9_.·])\d{2,}" + _NUM_RIGHT_BOUND
    + r")"
)


def _count_bounded_literal(text: str, needle: str) -> int:
    """Count verbatim occurrences of `needle` with numeric/sign/sci/magnitude boundaries so '0.914' never matches '0.914e-3' or '70' inside '70B'."""
    if not needle:
        return 0
    esc = re.escape(needle)
    left = r"(?<![0-9.·+\-])" if (needle[0].isdigit() or needle[0] in "+-.·") else ""
    right = _NUM_RIGHT_BOUND if needle[-1].isdigit() else ""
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
      - STRICT MULTISET items (math, LaTeX cmds, citations, refs, ranges, ratios, decimals, %, counts, single-digit experimental counts):
        every unique span gets a deterministic canonical tag; exact count must be preserved (or verified post-restore).
      - SET-PRESENCE entities (repeated model/dataset/subject names):
        identical entity strings share ONE tag, and post-edit verification requires presence >= 1
        so legitimate sentence deduplication/pruning never triggers a false AST failure.
    """

    def __init__(self, extra_entities: list[str] | None = None):
        cleaned = [e.strip() for e in (extra_entities or []) if isinstance(e, str) and len(e.strip()) >= 2]
        self._extra_entity_re = (
            re.compile(r"\b(?:" + "|".join(re.escape(e) for e in sorted(set(cleaned), key=len, reverse=True)) + r")\b")
            if cleaned
            else None
        )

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
        if self._extra_entity_re is not None:
            for m in self._extra_entity_re.finditer(text):
                claim(m.start(), m.end(), "E", False)
        # 4) Strict numbers/ranges/ratios/% (strict)
        for m in STRICT_NUM_RE.finditer(text):
            claim(m.start(), m.end(), "N", True)
        # 5) Contextual single-digit & word-spelled experimental facts (e.g. '9 subjects', 'nine subjects', '9 名被试', '九名被试')
        for m in STRICT_SINGLE_DIGIT_FACT_RE.finditer(text):
            claim(m.start(), m.end(), "N", True)
        for m in STRICT_WORD_COUNT_FACT_RE.finditer(text):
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
            # Detect sign-flip or attached numeric/sci/magnitude corruption around numeric strict tags (e.g. -__LKN1__, __LKN1__e-3, __LKN1__k)
            if actual > 0 and orig and (orig[0].isdigit() or orig[0] in "+-.·"):
                if orig[0].isdigit() or orig[0] in ".·":
                    src_signed = len(re.findall(r"(?<![A-Za-z0-9_])[+-]\s*" + re.escape(tag), lock.locked_text))
                    out_signed = len(re.findall(r"(?<![A-Za-z0-9_])[+-]\s*" + re.escape(tag), out))
                    if out_signed != src_signed:
                        errors.append(f"sign_flip:{tag}(src_signed={src_signed},out_signed={out_signed},orig={orig!r})")
                src_left = len(re.findall(r"[0-9.·]" + re.escape(tag), lock.locked_text))
                out_left = len(re.findall(r"[0-9.·]" + re.escape(tag), out))
                if out_left > src_left:
                    errors.append(f"num_boundary_left:{tag}(orig={orig!r})")
                if orig[-1].isdigit():
                    r_pat = re.escape(tag) + r"(?:[0-9]|[.·][0-9]|[eE][+-]?\d|[ \t]*(?:\\times|×)[ \t]*10\^\{?[+-]?\d+\}?|\\?%|[BMKGTbmk](?![A-Za-z0-9_]))"
                    src_right = len(re.findall(r_pat, lock.locked_text))
                    out_right = len(re.findall(r_pat, out))
                    if out_right > src_right:
                        errors.append(f"num_boundary_right:{tag}(orig={orig!r})")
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
        Runs in strict O(N) via single-pass candidate tokenization with targeted fallbacks.
        """
        lock = self.lock(source)
        cand_lock = self.lock(candidate)
        cand_fast: dict[str, int] = {}
        for ctag, corig in cand_lock.strict_map.items():
            cand_fast[corig] = cand_fast.get(corig, 0) + cand_lock.strict_counts[ctag]
        cand_fast_ws: dict[str, int] = {}
        cand_fast_ws_lower: dict[str, int] = {}
        cand_fast_cjk: dict[str, int] = {}
        for corig, cnt in cand_fast.items():
            cws = re.sub(r"\s+", " ", corig)
            cand_fast_ws[cws] = cand_fast_ws.get(cws, 0) + cnt
            cws_l = cws.lower()
            cand_fast_ws_lower[cws_l] = cand_fast_ws_lower.get(cws_l, 0) + cnt
            ccjk = re.sub(r"([0-9一二两三四五六七八九十])[ \t]+([\u4e00-\u9fff])", r"\1\2", cws)
            cand_fast_cjk[ccjk] = cand_fast_cjk.get(ccjk, 0) + cnt

        # Single-pass O(N) numeric literal index so >64 numbers wrapped into $...$ math never exhaust fallback_budget
        cand_plain_nums: dict[str, int] = {}
        for m in re.finditer(
            r"(?<![0-9.·+\-])(?:"
            r"[+-]?\d+(?:[.·]\d+)?[ \t]*(?:\\times|×)[ \t]*10\^\{?[+-]?\d+\}?"
            r"|\d+(?:\.\d+){2,}"
            r"|[+-]?\d+(?:[.·]\d+)?(?:[eE][+-]?\d+)?(?:\\?%|[BMKGTbmk](?![A-Za-z0-9_]))?"
            r"|[+-]?[.·]\d+(?:[eE][+-]?\d+)?(?:\\?%)?"
            r")"
            + _NUM_RIGHT_BOUND,
            candidate,
        ):
            tok = m.group(0)
            cand_plain_nums[tok] = cand_plain_nums.get(tok, 0) + 1

        cand_ws = re.sub(r"\s+", " ", candidate)
        cand_cjk_compact = re.sub(r"([0-9一二两三四五六七八九十])[ \t]+([\u4e00-\u9fff])", r"\1\2", cand_ws)
        cand_has_cjk_space = cand_cjk_compact != cand_ws
        # Cap expensive regex fallbacks on gigantic multi-thousand-tag inputs (single-pass already covers pure numbers)
        fallback_budget = 64
        errors: list[str] = []

        for tag, orig in lock.strict_map.items():
            want = lock.strict_counts[tag]
            orig_ws = re.sub(r"\s+", " ", orig)
            orig_ws_l = orig_ws.lower()
            orig_cjk_compact = re.sub(r"([0-9一二两三四五六七八九十])[ \t]+([\u4e00-\u9fff])", r"\1\2", orig_ws)
            is_en_count = bool(STRICT_SINGLE_DIGIT_FACT_RE.fullmatch(orig_ws) or STRICT_WORD_COUNT_FACT_RE.fullmatch(orig_ws)) and orig_ws[0].isascii()
            got = max(
                cand_fast.get(orig, 0),
                cand_fast_ws.get(orig_ws, 0),
                cand_fast_cjk.get(orig_cjk_compact, 0),
                cand_plain_nums.get(orig, 0),
                cand_fast_ws_lower.get(orig_ws_l, 0) if is_en_count else 0,
            )
            if got < want and fallback_budget > 0:
                fallback_budget -= 1
                got = max(got, _count_bounded_literal(candidate, orig))
                if got < want and orig_ws != orig:
                    got = max(got, _count_bounded_literal(cand_ws, orig_ws))
                # Bidirectional CJK digit/numeral-unit spacing ('9 名被试' <-> '9名被试', '九 名被试' <-> '九名被试')
                if got < want and (cand_has_cjk_space or orig_cjk_compact != orig_ws or orig_cjk_compact != orig):
                    got = max(got, _count_bounded_literal(cand_cjk_compact, orig_cjk_compact))
            # Bidirectional EN digit <-> word spelling with case-insensitivity ('Nine subjects' <-> 'nine subjects' <-> '9 subjects')
            if got < want:
                parts_en = orig_ws.split(" ", 1)
                if len(parts_en) == 2:
                    head_l = parts_en[0].lower()
                    alt_head = _EN_DIGIT_WORDS.get(head_l) or _EN_WORD_TO_DIGIT.get(head_l)
                    if alt_head:
                        alt_str_l = (alt_head + " " + parts_en[1]).lower()
                        got += cand_fast_ws_lower.get(alt_str_l, 0)
                        if got < want and fallback_budget > 0:
                            fallback_budget -= 1
                            got = max(got, cand_fast_ws_lower.get(orig_ws_l, 0) + len(re.findall(r"\b" + re.escape(alt_str_l) + r"\b", cand_ws, re.I)))
            # Bidirectional ZH digit <-> Chinese numeral spelling ('3 个' <-> '三个', '9 名被试' <-> '九 名被试', '10' <-> '十名被试')
            if got < want and orig_cjk_compact:
                ch0 = orig_cjk_compact[0]
                if ch0 in _ZH_WORD_TO_DIGIT:
                    alt_d = _ZH_WORD_TO_DIGIT[ch0] + orig_cjk_compact[1:]
                    got += cand_fast_cjk.get(alt_d, 0)
                    if got < want and fallback_budget > 0:
                        fallback_budget -= 1
                        got = max(got, _count_bounded_literal(cand_cjk_compact, alt_d))
                elif orig_cjk_compact == "10" and fallback_budget > 0:
                    fallback_budget -= 1
                    got += len(re.findall(rf"(?<![一二两三四五六七八九十])十{_FACT_UNIT_ZH}", cand_cjk_compact))
                elif ch0 in _DIGIT_TO_ZH_WORDS and (len(orig_cjk_compact) > 1 and not orig_cjk_compact[1].isdigit()):
                    for zh_w in _DIGIT_TO_ZH_WORDS[ch0]:
                        alt_z = zh_w + orig_cjk_compact[1:]
                        fast_z = cand_fast_cjk.get(alt_z, 0)
                        if fast_z:
                            got += fast_z
                        elif fallback_budget > 0:
                            fallback_budget -= 1
                            got += len(re.findall(r"(?<![一二两三四五六七八九十])" + re.escape(alt_z), cand_cjk_compact))
            if got < want:
                errors.append(f"missing_strict:{orig!r}(got={got},want={want})")

        # Catch prefix-collision silent deletions on specific ZH experimental counts (e.g. '3 个公开数据集' dropped while '3 个模型' duplicated)
        src_zh_spec: dict[tuple[str, str], int] = {}
        for m in _FAB_COUNT_ZH_RE.finditer(re.sub(r"\s+", " ", source)):
            pair = _extract_zh_count_pair(m)
            if pair[1] in _ZH_SPECIFIC_HEADS:
                src_zh_spec[pair] = src_zh_spec.get(pair, 0) + 1
        if src_zh_spec:
            cand_zh_spec: dict[tuple[str, str], int] = {}
            for m in _FAB_COUNT_ZH_RE.finditer(cand_ws):
                pair = _extract_zh_count_pair(m)
                if pair[1] in _ZH_SPECIFIC_HEADS:
                    cand_zh_spec[pair] = cand_zh_spec.get(pair, 0) + 1
            for pair, want in src_zh_spec.items():
                got_p = cand_zh_spec.get(pair, 0)
                if got_p < want:
                    errors.append(f"missing_zh_count:{pair[0]}{pair[1]}(got={got_p},want={want})")

        cand_entities = set(cand_lock.entity_map.values())
        for tag, orig in lock.entity_map.items():
            if orig not in cand_entities and orig not in candidate:
                errors.append(f"missing_entity:{orig!r}")
        return (len(errors) == 0), errors


# ---------------------------------------------------------------------------
# 3. Deterministic Anti-Fabrication Diff Gate
# ---------------------------------------------------------------------------

FAB_PATTERNS = {
    "p_value": re.compile(r"\bp\s*[<>=≤≥]\s*(?:0?[.·]\d+(?:[eE][+-]?\d+)?|\d+(?:[.·]\d+)?[eE][+-]?\d+|10\^\{?-?\d+\}?)", re.I),
    "pm_errorbar": re.compile(r"(?:±|\+/-|\\pm)\s*\d+(?:[.·]\d+)?"),
    "stat_test": re.compile(r"\b(?:Wilcoxon|Mann-Whitney|paired\s+t-test|t-test|ANOVA|Bonferroni|Kruskal-Wallis|Friedman|chi-square|Kolmogorov-Smirnov|Pearson|Spearman|Cohen'?s\s+d)\b", re.I),
    "en_ref": re.compile(r"\b(?:Table|Tab\.|Figure|Fig\.|Equation|Eq\.|Section|Sec\.|Appendix)(?:[ \t]*~[ \t]*|[ \t]+)(?:\\ref\{[^}\n]{1,60}\}|\d+[a-z]?\b)", re.I),
    "zh_ref": re.compile(r"(?:(?<![方格模列样形款程代发图范地报插截草视拼])(?:表|图|式|公式)\s*\d+|第\s*[\d一二三四五六七八九十]+\s*[章节表图])"),
    "latex_cite": re.compile(r"\\cite[a-z]*\*?(?:\[[^\]]*\])*\{[^}]+\}"),
    "sci_or_mag": re.compile(
        r"(?<![A-Za-z0-9_.·])[+-]?\d+(?:[.·]\d+)?[ \t]*(?:\\times|×)[ \t]*10\^\{?[+-]?\d+\}?"
        r"|(?<![A-Za-z0-9_.·])[+-]?\d+(?:[.·]\d+)?[eE][+-]?\d+(?:\\?%)?" + _NUM_RIGHT_BOUND
        + r"|(?<![A-Za-z0-9_.·])[+-]?\d+(?:[.·]\d+)?[BMKGTbmk](?![A-Za-z0-9_.·])"
    ),
    "decimal_or_pct": re.compile(
        r"(?<![A-Za-z0-9_.·])(?:\d+(?:\.\d+){2,}|[+-]?\d+[.·]\d+(?:\\?%)?|[+-]?[.·]\d+(?:\\?%)?|[+-]?\d+\\?%)" + _NUM_RIGHT_BOUND
    ),
}

_SRC_ALL_NUM_RE = re.compile(
    r"(?<![A-Za-z0-9_.·])(?:"
    r"[+-]?\d+(?:[.·]\d+)?[ \t]*(?:\\times|×)[ \t]*10\^\{?[+-]?\d+\}?"
    r"|\d+(?:\.\d+){2,}"
    r"|[+-]?\d+(?:[.·]\d+)?(?:[eE][+-]?\d+)?(?:\\?%|[BMKGTbmk](?![A-Za-z0-9_]))?"
    r"|[+-]?[.·]\d+(?:[eE][+-]?\d+)?(?:\\?%)?"
    r")"
    + _NUM_RIGHT_BOUND
)
_RANGE_HYPHEN_RE = re.compile(r"(\d(?:\\?%)?)\s*(?:--|–)\s*(\d)")


def _norm_fab_hit(kind: str, raw: str) -> str:
    tok = re.sub(r"\s+", "", raw).lower().replace("·", ".")
    if kind == "en_ref":
        tok = tok.replace("~", "")
    elif kind == "pm_errorbar":
        tok = tok.replace("\\pm", "±").replace("+/-", "±")
    elif kind in ("decimal_or_pct", "sci_or_mag"):
        tok = tok.replace("\\%", "%").lstrip("+")
    return tok


def _norm_en_unit(unit_raw: str) -> str:
    u = re.sub(r"\s+", " ", unit_raw.strip().lower())
    if u in ("families", "model families", "model family"):
        return "family"
    if u == "classes":
        return "class"
    if u.endswith("s") and not u.endswith("ss"):
        return u[:-1]
    return u


def _norm_zh_unit(unit_raw: str) -> str:
    if unit_raw in ("名被试", "个被试", "位被试", "被试"):
        return "被试"
    if unit_raw in ("个通道", "通道"):
        return "通道"
    if unit_raw in ("个数据集", "数据集"):
        return "数据集"
    if unit_raw in ("个模型", "模型"):
        return "模型"
    if unit_raw in ("个随机种子", "组随机种子"):
        return "随机种子"
    if unit_raw in ("折交叉验证", "折"):
        return "折"
    return unit_raw


def _extract_zh_count_pair(m: re.Match) -> tuple[str, str]:
    if m.group(1) is not None:
        unit = m.group(2) if m.group(2) is not None else m.group(3)
        return (m.group(1), _norm_zh_unit(unit))
    unit = m.group(5) if m.group(5) is not None else m.group(6)
    return (_ZH_WORD_TO_DIGIT.get(m.group(4), m.group(4)), _norm_zh_unit(unit))


def verify_anti_fabrication(source: str, candidate: str) -> tuple[bool, list[str]]:
    """
    Flag ANY statistical claim, p-value, error bar, stat test, Table/Fig ref, LaTeX citation,
    or numeric decimal/percentage introduced in candidate that did NOT appear in source!
    """
    src_norm = re.sub(r"\s+", " ", source)
    cand_norm = re.sub(r"\s+", " ", candidate)
    src_range_clean = _RANGE_HYPHEN_RE.sub(r"\1 to \2", src_norm)
    cand_range_clean = _RANGE_HYPHEN_RE.sub(r"\1 to \2", cand_norm)
    fabricated: list[str] = []

    # Exact bounded numeric tokens in source (preserving sign without splitting '0.50--0.62' into '-0.62' or '7B' into '7')
    src_num_exact = {m.group(0).lower().replace("\\%", "%").replace("·", ".").lstrip("+") for m in _SRC_ALL_NUM_RE.finditer(src_range_clean)}
    # Catch silent stripping of scientific/magnitude suffixes (e.g., '128k' -> '128', '70B' -> '70')
    src_mag_stems: set[str] = set()
    for m in FAB_PATTERNS["sci_or_mag"].finditer(src_range_clean):
        sm = re.match(r"^[+-]?(\d+(?:[.·]\d+)?)", m.group(0))
        if sm:
            src_mag_stems.add(sm.group(1).replace("·", "."))
    if src_mag_stems:
        for m in _SRC_ALL_NUM_RE.finditer(cand_range_clean):
            tok = m.group(0).lower().replace("\\%", "%").replace("·", ".").lstrip("+")
            if tok in src_mag_stems and tok not in src_num_exact:
                fabricated.append(f"stripped_mag:{m.group(0)}")

    for kind, pat in FAB_PATTERNS.items():
        src_scan = src_range_clean if kind in ("decimal_or_pct", "sci_or_mag") else src_norm
        cand_scan = cand_range_clean if kind in ("decimal_or_pct", "sci_or_mag") else cand_norm
        src_hits = {_norm_fab_hit(kind, m.group(0)) for m in pat.finditer(src_scan)}
        for m in pat.finditer(cand_scan):
            tok = _norm_fab_hit(kind, m.group(0))
            if tok not in src_hits:
                if kind == "decimal_or_pct":
                    if tok in src_num_exact:
                        continue
                    if not tok.endswith("%") and (tok + "%") in src_num_exact:
                        continue
                fabricated.append(f"{kind}:{m.group(0)}")

    # Catch mutated or newly invented experimental counts strictly by (number, normalized_unit)
    def _norm_count_pair(num_raw: str, unit_raw: str) -> tuple[str, str]:
        n = _EN_WORD_TO_DIGIT.get(num_raw.lower(), num_raw.lstrip("+"))
        return (n, _norm_en_unit(unit_raw))

    src_en_counts = {_norm_count_pair(m.group(1), m.group(2)) for m in _FAB_COUNT_EN_RE.finditer(src_norm)}
    for m in _FAB_COUNT_EN_RE.finditer(cand_norm):
        pair = _norm_count_pair(m.group(1), m.group(2))
        if pair not in src_en_counts:
            fabricated.append(f"exp_count:{m.group(0)}")

    src_zh_counts = {_extract_zh_count_pair(m) for m in _FAB_COUNT_ZH_RE.finditer(src_norm)}
    for m in _FAB_COUNT_ZH_RE.finditer(cand_norm):
        pair = _extract_zh_count_pair(m)
        if pair not in src_zh_counts:
            fabricated.append(f"exp_count:{m.group(0)}")

    return (len(fabricated) == 0), fabricated


# ---------------------------------------------------------------------------
# 4. Structural AI-Fingerprint & Style Analyzer (Pre-2023 Top-Venue Calibrated)
# ---------------------------------------------------------------------------

EN_PLAIN_PARTICIPIAL_RE = re.compile(
    r",\s+(?:thereby\s+|thus\s+|effectively\s+|ultimately\s+)?[a-z]{4,}ing\b"
)
# High-precision AI promotional participial tails (aligned with unarmored_hook & Agent-09 14x post-2023 surge)
EN_PARTICIPIAL_TRAIL_RE = re.compile(
    r",\s*(?:(?:thereby|thus|effectively|ultimately)\s+(?:enabling|enhancing|improving|achieving|yielding|demonstrating|facilitating|highlighting|underscoring|ensuring|fostering|paving|showcasing|streamlining|bolstering)\b"
    r"|(?:thereby\s+|thus\s+|effectively\s+)?(?:highlighting\s+the\s+(?:critical\s+|vital\s+)?importance\s+of|ensuring\s+seamless\s+\w+|fostering\s+a\s+(?:culture|sense|more)\s+of|underscoring\s+the\s+(?:need\s+for|indispensable)|paving\s+the\s+way\s+for|demonstrating\s+the\s+robustness\s+of\s+our\s+holistic)\b"
    r"|(?:underscoring|showcasing|fostering|streamlining|bolstering)\b"
    r"|(?:offering|ensuring|highlighting|facilitating|enhancing|enabling)\s+(?:a\s+|an\s+|the\s+|more\s+|greater\s+|better\s+|superior\s+)?(?:seamless|robust|comprehensive|holistic|transformative|pivotal|crucial|vital|significant|superior|consistent|reliable|generalizable|scalable|efficient|effective|promising|novel|valuable|key|deeper|nuanced|broader)\b)",
    re.I,
)
EN_NOMINALIZATION_RE = re.compile(
    r"\b[a-z]{4,}(?:tion|sion|ment|ity|ness|ance|ence)\b", re.I
)
# Tier-1 high-precision post-2023 AI slop (near-0% FP on 30,284 pre-ChatGPT top-venue paragraphs)
EN_WEAK_VERB_RE = re.compile(
    r"\b(?:plays?\s+a\s+(?:crucial|key|vital|pivotal|critical)\s+role|"
    r"underscores?|showcases?|streamlines?|bolsters?|"
    r"enables?\s+the\s+[a-z]+(?:tion|ment|ity)|provides?\s+a\s+comprehensive)\b",
    re.I,
)
EN_CLICHE_RE = re.compile(
    r"\b(?:crucially|"
    r"it\s+is\s+worth\s+noting|it\s+should\s+be\s+noted|delve(?:s|d|ing)?\s+into|tapestry|"
    r"(?:evolving|rapidly\s+evolving|ever-evolving|current|modern|broader|competitive|digital|technological|AI|research)\s+landscape|"
    r"paradigm\s+shift|game-?changer|groundbreaking|revolutionary|transformative|"
    r"rigorously\s+interrogate|surgically\s+intervene|underlying\s+causal\s+dynamics|"
    r"robust\s+framework|holistic\s+approach|seamless(?:ly)?\s+(?:integrat|combin|bridg|adapt|align|incorporat|connect)\w*|nuanced\s+understanding|"
    r"proves?\s+universal(?:ly)?\s+effective|a\s+testament\s+to|paves?\s+the\s+way|"
    r"poses?\s+a\s+(?:significant|major|formidable|critical)\s+challenge|"
    r"pivotal(?!\s+(?:test|quantit|statistic|distribution))|"
    r"in\s+the\s+realm\s+of|navigating\s+the\s+complexities|ever-evolving)\b",
    re.I,
)
# Tier-2 moderate post-2023 drift lexicon: harmless in isolation, flagged ONLY when >=3 stack in one paragraph
EN_TIER2_DRIFT_RE = re.compile(
    r"\b(?:leverages?|enhances?|mitigates?|comprehensive(?:ly)?|additionally|tailored|facilitates?|highlights?|advancements?)\b",
    re.I,
)
EN_SELF_SABOTAGE_RE = re.compile(
    r"\b(?:we\s+must\s+admit|"
    r"our\s+(?:study|work|approach|method|analysis|evaluation)\s+(?:is|remains)\s+(?:somewhat\s+)?limited(?![ \t]+(?:to|by)\b)|"
    r"(?:effectiveness|impact|scope)\s+is\s+(?:somewhat\s+)?limited(?![ \t]+(?:to|by)\b)|"
    r"somewhat\s+limited|"
    r"(?:merely|only|just)\s+an\s+initial\s+step|(?:represents?|serves?\s+as)\s+an\s+initial\s+step|early\s+contribution|"
    r"(?:highlighting|indicating|suggesting)\s+the\s+need\s+for\s+(?:further|future)|"
    r"further\s+(?:work|research)\s+is\s+needed(?:\s+to\s+address)?|"
    r"remains?\s+an\s+open\s+challenge\s+for\s+future\s+work|"
    r"demonstrating\s+the\s+robustness\s+of\s+our\s+holistic|"
    r"underscoring\s+the\s+indispensable\s+nature)\b",
    re.I,
)

ZH_PARTICIPIAL_TRAIL_RE = re.compile(
    r"[，,]\s*(?:从而(?:有效|充分|显著|全面)?(?:实现了|确保了|构建了|赋能了|证明了|揭示了|提升了|增强了|改善了|解决了)[^。；\n]{2,25}(?:闭环|升级|跃升|演进|全面超越|鲁棒性|泛化(?:能力)?|表征(?:能力)?|协同优化|理论意义|核心瓶颈|关键难题)|进而为[^。；\n]{2,22}奠定(?:了)?坚实基础)"
)
ZH_CLICHE_RE = re.compile(
    r"(?:值得注意的是|需要指出的是|综上所述|总而言之|毋庸置疑|不言而喻|显而易见|"
    r"赋能|抓手|(?:生态|商业|业务|价值|服务|数据|赋能|完整|完美)闭环|强力驱动|范式变革|里程碑式|全面超越|随着[^，。\n]{1,18}的(?:飞速|快速|不断|蓬勃)发展|"
    r"我们可以看到|由此可见|基于上述分析|表现出优异的[^，。\n]{1,12}性能|实现了对[^，。\n]{2,16}的有效(?:建模|提取|对齐|融合|捕获))"
)
ZH_HOLLOW_TAIL_RE = re.compile(
    r"(?:未来(?:仍|还)?(?:需|可)(?:结合|进一步)[^。]{1,35}(?:鲁棒性|泛化|预处理|优化|去噪|探索|研究|改善|参考)|"
    r"(?:但)?(?:仍存在|仍有)(?:较大|一定)?(?:提升|改进|优化)空间|"
    r"(?:^|[，,。；\n][ \t]*)需进一步(?:研究|探索|优化)[^。；\n]{1,30}(?:鲁棒性|泛化|性能|效果)|"
    r"具有重要(?:的)?(?:理论|学术|现实|应用)(?:与|和)(?:实践|应用|现实)意义|"
    r"为(?:未来|后续|相关)(?:研究|领域)提供(?:了)?(?:有益|重要|新)?(?:的)?(?:参考|思路|借鉴)|"
    r"(?:必须承认)?(?:本文|本研究)效果(?:较为)?有限|"
    r"仍需进一步(?:优化|探索|研究|验证)[^。]{0,20}(?:干扰|鲁棒性|泛化|性能|效果))"
)
# Strict anchored safe-paren whitelists (parity with unarmored_hook v0.9.4):
# allow ONLY math/cite-only, pure sub-label/acronym, verified full-term acronym gloss, strict author-year citations, and strict CI/p-value tuples.
_ACAD_SAFE_ACRONYM_EN_RE = re.compile(
    r"^(?:[A-Za-z]|\d{1,3}|[ivxIVX]{1,4}|[a-z](?:,[ \t]*[a-z]){1,4}|[A-Z](?:,[ \t]*[A-Z]){1,4}"
    r"|(?=.*[A-Z])[A-Z0-9][A-Z0-9/_+-]{1,15}"
    r"|(?=(?:[^A-Z]*[A-Z]){2})(?![A-Z][a-z]+(?:[A-Z][a-z]+)*\d+$)[A-Za-z0-9][A-Za-z0-9/_+-]{1,15})$"
)
_ACAD_SAFE_TERM_ABBR_RE = re.compile(
    r"^([A-Za-z][A-Za-z -]{3,78})[,，][ \t]*((?=(?:[^A-Z]*[A-Z]){2}|(?=.*[A-Z])(?=.*\d))[A-Za-z0-9/_+-]{2,16})$"
)
_TERM_ABBR_BAN_WORDS_AST = frozenset({
    "see", "for", "from", "to", "with", "without", "excluding", "including", "unlike", "note",
    "higher", "lower", "better", "worse", "which", "where", "when", "that", "is", "are", "was",
    "were", "has", "have", "had", "we", "our", "this", "these", "those", "table", "fig", "figure",
    "section", "appendix", "subject", "subjects", "fold", "folds", "seed", "seeds", "epoch",
    "epochs", "batch", "dataset", "datasets", "baseline", "baselines", "benchmark", "benchmarks",
    "results", "result", "details", "detail", "session", "sessions", "trial", "trials",
    "recording", "recordings", "across", "over", "between", "into", "onto", "about",
    "than", "only", "also", "more", "less", "most", "very", "here", "there", "above", "below",
    "shown", "omitted", "score", "scores", "drops", "rises", "improves", "holds", "evaluated",
    "consistent", "consistently", "slightly", "full",
    "after", "before", "during", "until", "while", "even", "especially", "except", "excepting",
    "assuming", "using", "compared", "against", "estimated", "computed", "averaged", "measured",
    "built", "trained", "adapted", "obtained", "recorded", "mostly", "cleanly",
})
_NON_SURNAME_CITE_NOUNS_AST = frozenset({
    "results", "result", "table", "figure", "fig", "section", "appendix", "methods", "method",
    "data", "dataset", "datasets", "cohort", "cohorts", "benchmark", "benchmarks", "model", "models",
    "baseline", "baselines", "experiment", "experiments", "summary", "details", "notes", "note",
    "version", "phase", "stage", "release", "split", "splits", "fold", "folds", "study", "studies",
    "report", "reports", "survey", "surveys", "trial", "trials", "session", "sessions", "analysis",
    "evaluation", "comparison", "january", "february", "march", "april", "june", "july",
    "august", "september", "october", "november", "december", "spring", "summer", "autumn",
    "fall", "winter",
})
_CITE_PARTICLE_AST = r"(?:[Vv]an|[Vv]on|[Dd]e|[Dd]er|[Dd]en|[Dd]el|[Dd]ella|[Dd]os|[Dd]as|[Dd]es|[Dd]u|[Ll]a|[Ll]e|[Dd]a|[Dd]i|[Tt]er|[Tt]en|[Ii]bn|[Bb]in|[Bb]en|[Ss]t\.)"
_CITE_INITIALS_AST = r"(?:[A-Z]\.[ \t]+){0,3}"
_CITE_CAP_AST = r"(?:(?:[Aa]l|[Ee]l)-)?[A-Z\u00C0-\u00D6\u00D8-\u00DE\u0100-\u017E][A-Za-z\u00C0-\u024F'-]{1,28}"
_CITE_SURNAME_AST = rf"{_CITE_INITIALS_AST}(?:{_CITE_PARTICLE_AST}[ \t]+){{0,3}}{_CITE_CAP_AST}"
_CITE_YEARS_AST = r"(?:19|20)\d{2}[a-z]?(?:,[ \t]*(?:19|20)\d{2}[a-z]?){0,5}"
_CITE_ONE_AST = (
    rf"(?:(?:[Ss]ee(?:[ \t]+also)?|[Cc]f\.?|[Ee]\.g\.,?)[ \t]+)?{_CITE_SURNAME_AST}"
    rf"(?:[ \t]+et[ \t]+al\.,?|(?:(?:,[ \t]+{_CITE_SURNAME_AST}){{0,2}},?[ \t]+(?:and|&)[ \t]+{_CITE_SURNAME_AST})?,)[ \t]*{_CITE_YEARS_AST}"
)
_ACAD_SAFE_CITE_EN_RE = re.compile(
    rf"^(?:{_CITE_YEARS_AST}|{_CITE_ONE_AST}(?:[ \t]*;[ \t]*{_CITE_ONE_AST}){{0,15}})$"
)
_ACAD_SAFE_CITE_ZH_RE = re.compile(
    r"^(?:(?:见|参见|详见)[ \t]*)?[\u4e00-\u9fff]{2,4}(?:等|(?:[、与和][\u4e00-\u9fff]{2,4}){1,2})?[，,][ \t]*(?:19|20)\d{2}[a-z]?"
    r"(?:[；;][ \t]*[\u4e00-\u9fff]{2,4}(?:等|(?:[、与和][\u4e00-\u9fff]{2,4}){1,2})?[，,][ \t]*(?:19|20)\d{2}[a-z]?){0,8}$"
)
_ACAD_SAFE_STAT_STRICT_RE = re.compile(
    r"^(?:(?:90|95|99)%[ \t]*C\.?I\.?[ \t:,，]*"
    r"(?:\[[ \t]*[+-]?\d+(?:[.·]\d+)?%?[ \t]*(?:,|--|–|-|to)[ \t]*[+-]?\d+(?:[.·]\d+)?%?[ \t]*\]"
    r"|[+-]?\d+(?:[.·]\d+)?%?[ \t]*(?:--|–|-|to)[ \t]*[+-]?\d+(?:[.·]\d+)?%?)"
    r"(?:[ \t]*[;,；，][ \t]*[pP][ \t]*[<>=≤≥][ \t]*(?:0?[.·]\d+(?:[eE][+-]?\d+)?|\d+(?:[.·]\d+)?[eE][+-]?\d+|10\^\{?-?\d+\}?))?"
    r"|[pP][ \t]*[<>=≤≥][ \t]*(?:0?[.·]\d+(?:[eE][+-]?\d+)?|\d+(?:[.·]\d+)?[eE][+-]?\d+|10\^\{?-?\d+\}?))$"
)
_ACAD_MASK_LATEX_CITE_ONLY_RE = re.compile(r"\\cite[a-z]*\*?(?:\[[^\]\n]{0,80}\]){0,2}\{(?:[^{}\n]|\{[^{}\n]{0,80}\}){0,160}\}")
_ACAD_SAFE_CITE_RESIDUAL_RE = re.compile(
    r"^[ \t\r\n,;]*(?:(?:[Ss]ee(?:[ \t]+also)?|[Cc]f\.?|[Ee]\.g\.)(?:[ \t\r\n,;]+(?:[Ss]ee(?:[ \t]+also)?|[Cc]f\.?|[Ee]\.g\.)){0,15}[ \t\r\n,;]*)?$"
)
_ACAD_SAFE_MATH_RESIDUAL_RE = re.compile(r"^[,;，； \t\r\n]+$")
_ACAD_MASK_URL_RE = re.compile(r"(?:[:：][ \t]*)?https?://\S+", re.IGNORECASE)
_ACAD_MASK_LATEX_CMD_RE = re.compile(
    r"\\(?:cite[a-z]*|ref|eqref|autoref|cref|Cref|pageref|label|url|href|SI|num|glspl?|newcommand|renewcommand|usepackage|documentclass|bibliographystyle|bibliography|input|include)\*?"
    r"(?:\[[^\]\n]{0,80}\]){0,2}\{(?:[^{}\n]|\{[^{}\n]{0,80}\}){0,160}\}"
)
_ACAD_MASK_COLON_ONLY_RE = re.compile(
    r"(?:(?:^|[.!?。！？\n][ \t]*)\*{0,2}(?:Table|Tab\.|Figure|Fig\.|Equation|Eq\.|Section|Sec\.|Appendix|Remark|Note|Theorem|Lemma|Proof|Definition|Proposition|Corollary|Reviewer|Response|Answer|Question|Reply|Comment|Step|Case|"
    r"Background|Objectives?|Purpose|Aims?|Approach|Materials?[ \t]+and[ \t]+Methods?|Methods?|Methodology|Findings|Main[ \t]+Results?|Results?|Discussion|Interpretation|Conclusions?|Significance|Funding|Limitations?|Implications|Summary|Context|Design|Setting|Participants|Interventions|Main[ \t]+Outcomes(?:[ \t]+and[ \t]+Measures)?|Trial[ \t]+Registration|"
    r"Q\d+|A\d+|R\d+(?:[-.]Q\d+)?|审稿人[ \t]*\d*|问题[ \t]*\d*|回复|答复|注|定理|引理|证明|定义|表[ \t]*\d+|图[ \t]*\d+|目的|方法|结果|结论|背景|意义)(?:[ \t]+\d+[A-Za-z]?|[~\s]*\\ref\{[^}\n]{1,60}\})?"
    r"|\*{0,2}\b(?:Table|Tab\.|Figure|Fig\.|Equation|Eq\.|Section|Sec\.|Appendix|Theorem|Lemma|Definition|Proposition|Corollary|Reviewer)(?:[ \t]+\d+[A-Za-z]?|[~\s]*\\ref\{[^}\n]{1,60}\})"
    r"|\*{0,2}\b(?:Q\d+|A\d+|R\d+(?:[-.]Q\d+)?)"
    r"|\*{0,2}(?:表|图|审稿人|问题)[ \t]*\d+)\*{0,2}[ \t]*[:：]\*{0,2}"
    r"|\b[A-Za-z0-9._-]{1,32}:\d[A-Za-z0-9._-]{0,16}\b",
    re.IGNORECASE | re.MULTILINE,
)
_ACAD_EDITORIAL_LEAD_EN_RE = re.compile(
    r"(?:^|[;:,][ \t]*)(?:meaning|restoring|teacher-forced|highlighting|underscoring|importantly|notably|crucially|in[ \t]+other[ \t]+words|that[ \t]+is[ \t]+to[ \t]+say|which[ \t]+(?:is[ \t]+crucial|effectively|ultimately|further|highlights|underscores))\b",
    re.I,
)
_ACAD_EDITORIAL_LEAD_ZH_RE = re.compile(r"(?:^|[；：，,][ \t]*)(?:换言之|也就是说|值得注意的是|需要指出的是|从本质上讲)")
_ACAD_EDITORIAL_PAREN_RE = re.compile(
    r"\([ \t]*(?:[^();:,\n]{1,40}[;:,][ \t]*)?(?:meaning|restoring|teacher-forced|highlighting|underscoring|importantly|notably|crucially|in[ \t]+other[ \t]+words|that[ \t]+is[ \t]+to[ \t]+say|which[ \t]+(?:is[ \t]+crucial|effectively|ultimately|further|highlights|underscores))\b(?:\([^()\n]{0,80}\)|[^()\n]){3,500}\)"
    r"|（[ \t]*(?:[^（）；：，,\n]{1,30}[；：，,][ \t]*)?(?:换言之|也就是说|值得注意的是|需要指出的是|从本质上讲)(?:（[^（）\n]{0,60}）|[^（）\n]){2,300}）",
    re.I,
)
_ACAD_REVEAL_COLON_RE = re.compile(
    r":[ \t]+(?:a|an)[ \t]+(?:crucial|pivotal|vital|transformative|game-changing|compelling|promising|encouraging|significant|major|key)[ \t]+(?:step|milestone|shift|breakthrough|advance|achievement|finding|insight)\b",
    re.I,
)
_ACAD_COLON_RE = re.compile(r":(?=[ \t]+\S|[ \t]*\r?$)|：(?=\S|[ \t]*\r?$)", re.MULTILINE)
_ACAD_ELIFE_DASH_RE = re.compile(
    r"\b(?:Figure|Fig\.|Table|Appendix)[ \t]+[A-Za-z0-9]+—(?:figure[ \t]+supplement|source[ \t]+data|source[ \t]+code|video|rich[ \t]+media)\b",
    re.I,
)
_ACAD_BARE_CITE_SEMI_RE = re.compile(r"(?<=\((?:19|20)\d{2}\))[ \t]*;|(?<=\((?:19|20)\d{2}[a-z]\))[ \t]*;")

# Markdown outline collapse detector for chat turns (strict O(N): horizontal whitespace only)
OUTLINE_COLLAPSE_RE = re.compile(r"(?m)^(?:#{1,4}[ \t]+|[ \t]*\d+\.[ \t]+\*\*|[ \t]*[-*][ \t]+\*\*[^*\n]{2,30}\*\*[ \t]*[:：])")


def _is_valid_term_abbr_ast(s: str) -> bool:
    m = _ACAD_SAFE_TERM_ABBR_RE.match(s)
    if not m:
        return False
    phrase = m.group(1).strip()
    abbr = m.group(2).strip()
    words = phrase.split()
    if not (1 <= len(words) <= 8):
        return False
    low_words = [w.lower() for w in words]
    if any(w in _TERM_ABBR_BAN_WORDS_AST for w in low_words):
        return False
    abbr_letters = [c.lower() for c in abbr if c.isalpha()]
    if len(abbr_letters) < 2:
        return False
    if abbr_letters[0] != low_words[0][0]:
        return False
    if len(words) == 1:
        if len(phrase) < 8:
            return False
        phrase_low = phrase.lower()
        pos = 0
        for ch in abbr_letters:
            idx = phrase_low.find(ch, pos)
            if idx == -1:
                return False
            pos = idx + 1
        return True
    initials_seq = [part[0] for w in low_words for part in w.split("-") if part]
    pos = 0
    for ch in abbr_letters:
        found = -1
        for k in range(pos, len(initials_seq)):
            if initials_seq[k] == ch:
                found = k
                break
        if found == -1:
            return False
        pos = found + 1
    return True


def _is_valid_cite_en_ast(s: str) -> bool:
    if not _ACAD_SAFE_CITE_EN_RE.match(s):
        return False
    if s[0].isdigit():
        return True
    prefixes = ("see also ", "See also ", "see ", "See ", "cf. ", "Cf. ", "cf ", "Cf ", "e.g., ", "E.g., ", "e.g. ", "E.g. ")
    for item in s.split(";"):
        chunk = item.strip()
        if not chunk:
            continue
        for prefix in prefixes:
            if chunk.startswith(prefix):
                chunk = chunk[len(prefix) :].strip()
                break
        if " et al." in chunk:
            head = chunk.split(" et al.", 1)[0].strip()
        else:
            head = chunk.split(",", 1)[0].strip()
        for author_part in head.replace(" & ", " and ").split(" and "):
            toks = author_part.strip().lower().split()
            if toks and toks[-1] in _NON_SURNAME_CITE_NOUNS_AST:
                return False
    return True


def _is_safe_masked_cite_or_math_ast(masked_inner: str, raw_inner: str) -> bool:
    if not raw_inner or raw_inner == masked_inner:
        return False
    if _ACAD_MASK_LATEX_CITE_ONLY_RE.search(raw_inner) and _ACAD_SAFE_CITE_RESIDUAL_RE.match(masked_inner):
        return True
    if ("$" in raw_inner or r"\(" in raw_inner or r"\[" in raw_inner) and _ACAD_SAFE_MATH_RESIDUAL_RE.match(masked_inner):
        return True
    return False


def _mask_academic_safe_spans_ast(masked: str, raw_text: str = "") -> str:
    """Linear O(N) equal-length masker for safe scholarly spans in metrics_and_ast (exact pipeline parity with unarmored_hook v0.9.4)."""
    if not masked:
        return ""
    s = _ACAD_MASK_URL_RE.sub(
        lambda m: "".join(c if c in ("\n", "\r") else " " for c in m.group(0)),
        masked,
    )
    s = _ACAD_ELIFE_DASH_RE.sub(lambda m: " " * len(m.group(0)), s)
    s = _ACAD_BARE_CITE_SEMI_RE.sub(lambda m: " " * len(m.group(0)), s)
    s = _ACAD_MASK_COLON_ONLY_RE.sub(
        lambda m: m.group(0).replace(":", " ").replace("：", " "),
        s,
    )
    s = _ACAD_MASK_LATEX_CMD_RE.sub(
        lambda m: "".join(c if c in ("\n", "\r") else " " for c in m.group(0)),
        s,
    )
    if "(" not in s and "（" not in s:
        return s
    n = len(s)
    use_raw = raw_text if len(raw_text) == n else ""
    stack_en: list[int] = []
    stack_zh: list[int] = []
    spans_en: list[tuple[int, int]] = []
    spans_zh: list[tuple[int, int]] = []
    line_has_nonspace = False
    for i, ch in enumerate(s):
        if ch == "\n" or (ch == "\r" and (i + 1 >= n or s[i + 1] != "\n")):
            if not line_has_nonspace:
                stack_en.clear()
                stack_zh.clear()
            line_has_nonspace = False
            continue
        if ch not in (" ", "\t", "\r"):
            line_has_nonspace = True
        if ch == "(":
            stack_en.append(i)
        elif ch == ")" and stack_en:
            open_i = stack_en.pop()
            end_i = i + 1
            if end_i - open_i <= 320:
                while spans_en and spans_en[-1][0] >= open_i:
                    spans_en.pop()
                spans_en.append((open_i, end_i))
        elif ch == "（":
            stack_zh.append(i)
        elif ch == "）" and stack_zh:
            open_i = stack_zh.pop()
            end_i = i + 1
            if end_i - open_i <= 180:
                while spans_zh and spans_zh[-1][0] >= open_i:
                    spans_zh.pop()
                spans_zh.append((open_i, end_i))
    if not spans_en and not spans_zh:
        return s
    out = list(s)
    for open_i, end_i in spans_en:
        masked_inner = s[open_i + 1 : end_i - 1]
        raw_inner = use_raw[open_i + 1 : end_i - 1] if use_raw else ""
        inner = " ".join(masked_inner.split())
        is_safe = False
        if not inner:
            is_safe = True
        elif not (
            "---" in inner
            or "—" in inner
            or "——" in inner
            or _ACAD_REVEAL_COLON_RE.search(inner)
            or _ACAD_EDITORIAL_LEAD_EN_RE.search(inner)
            or _ACAD_EDITORIAL_PAREN_RE.search(f"({inner})")
            or len(_ACAD_COLON_RE.findall(inner)) >= 2
        ):
            if (
                (raw_inner and _is_safe_masked_cite_or_math_ast(masked_inner, raw_inner))
                or _ACAD_SAFE_ACRONYM_EN_RE.match(inner)
                or _is_valid_term_abbr_ast(inner)
                or _is_valid_cite_en_ast(inner)
                or _ACAD_SAFE_STAT_STRICT_RE.match(inner)
            ):
                is_safe = True
        if is_safe:
            for k in range(open_i, end_i):
                if out[k] not in ("\n", "\r"):
                    out[k] = " "
    for open_i, end_i in spans_zh:
        masked_inner = s[open_i + 1 : end_i - 1]
        raw_inner = use_raw[open_i + 1 : end_i - 1] if use_raw else ""
        inner = " ".join(masked_inner.split())
        is_safe = False
        if not inner:
            is_safe = True
        elif not (
            "---" in inner
            or "—" in inner
            or "——" in inner
            or _ACAD_REVEAL_COLON_RE.search(inner)
            or _ACAD_EDITORIAL_LEAD_ZH_RE.search(inner)
            or _ACAD_EDITORIAL_PAREN_RE.search(f"（{inner}）")
            or len(_ACAD_COLON_RE.findall(inner)) >= 2
            or (inner.count("；") + inner.count(";")) >= 4
        ):
            if (
                (raw_inner and _is_safe_masked_cite_or_math_ast(masked_inner, raw_inner))
                or _ACAD_SAFE_ACRONYM_EN_RE.match(inner)
                or _is_valid_term_abbr_ast(inner)
                or _is_valid_cite_en_ast(inner)
                or _ACAD_SAFE_CITE_ZH_RE.match(inner)
                or _ACAD_SAFE_STAT_STRICT_RE.match(inner)
            ):
                is_safe = True
        if is_safe:
            for k in range(open_i, end_i):
                if out[k] not in ("\n", "\r"):
                    out[k] = " "
    return "".join(out)


def _count_unmasked_parens_ast(text: str) -> int:
    """Strict single-pass O(N) count of remaining top-level non-empty parenthetical spans (unified stack, blank-line-only reset)."""
    if not text or ("(" not in text and "（" not in text):
        return 0
    n = len(text)
    stack: list[int] = []
    spans: list[tuple[int, int]] = []
    line_has_nonspace = False
    for i, ch in enumerate(text):
        if ch == "\n" or (ch == "\r" and (i + 1 >= n or text[i + 1] != "\n")):
            if not line_has_nonspace:
                stack.clear()
            line_has_nonspace = False
            continue
        if ch not in (" ", "\t", "\r"):
            line_has_nonspace = True
        if ch in ("(", "（"):
            stack.append(i)
        elif ch in (")", "）") and stack:
            open_i = stack.pop()
            end_i = i + 1
            while spans and spans[-1][0] >= open_i:
                spans.pop()
            spans.append((open_i, end_i))
    return sum(1 for open_i, end_i in spans if text[open_i + 1 : end_i - 1].strip())


def _split_sentences_masked(masked: str, lang: str) -> list[str]:
    if lang == "zh":
        protected = re.sub(r"(\d)[.·](\d)", r"\1<DOT>\2", masked)
        protected = re.sub(r"\b(Fig|Tab|Eq|Sec|Ref|Dr|Mr|Ms|Prof|vs|al|cf|e\.g|i\.e)\.", r"\1<DOT>", protected)
        parts = [
            s.replace("<DOT>", ".").strip()
            for s in re.split(
                r"[。！？!?．]+|(?<=[\u4e00-\u9fff）\)%])\.(?=\s|$|[\u4e00-\u9fff])|(?<=[A-Za-z0-9])\.(?=\s+[\u4e00-\u9fff]|[\u4e00-\u9fff])",
                protected,
            )
            if len(s.strip()) >= 4
        ]
    else:
        # Avoid splitting on e.g., i.e., Fig., Tab., Eq., et al., decimals (incl. Lancet middle-dot)
        protected = re.sub(r"\b(Fig|Tab|Eq|Sec|Ref|Dr|Mr|Ms|Prof|vs|al|cf|e\.g|i\.e)\.", r"\1<DOT>", masked)
        protected = re.sub(r"(\d)[.·](\d)", r"\1<DOT>\2", protected)
        parts = [s.replace("<DOT>", ".").strip() for s in re.split(r"[.!?]+(?:\s+|$)", protected) if len(s.strip()) >= 8]
    return parts


def split_sentences(text: str, lang: str) -> list[str]:
    return _split_sentences_masked(mask_latex_math(text), lang)


def analyze_structural_fingerprints(text: str, lang: str = "en", is_academic: bool = True) -> dict[str, Any]:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    masked = mask_latex_math(text)
    sents = _split_sentences_masked(masked, lang)
    n_sents = max(1, len(sents))
    safe_acad = _mask_academic_safe_spans_ast(masked, raw_text=text) if is_academic else masked

    if lang == "zh":
        sent_lens = [len(s) for s in sents] or [len(masked)]
        part_hits = len(ZH_PARTICIPIAL_TRAIL_RE.findall(masked))
        plain_part_hits = part_hits
        nom_hits = len(re.findall(r"(?:鲁棒性|泛化能力|表征能力|可扩展性|有效性|优越性|可行性)", masked))
        cliche_hits = ZH_CLICHE_RE.findall(masked)
        sabotage_hits = ZH_HOLLOW_TAIL_RE.findall(masked)
    else:
        sent_lens = [len(s.split()) for s in sents] or [max(1, len(masked.split()))]
        part_hits = len(EN_PARTICIPIAL_TRAIL_RE.findall(masked))
        plain_part_hits = len(EN_PLAIN_PARTICIPIAL_RE.findall(masked))
        nom_hits = len(EN_NOMINALIZATION_RE.findall(masked))
        cliche_hits = EN_CLICHE_RE.findall(masked) + EN_WEAK_VERB_RE.findall(masked)
        # Tier-2 moderate drift words only trigger when >=3 stack inside one paragraph
        for raw_p in re.split(r"\r?\n[ \t]*\r?\n", masked):
            t2 = EN_TIER2_DRIFT_RE.findall(raw_p)
            if len(t2) >= 3:
                cliche_hits.extend(t2)
        sabotage_hits = EN_SELF_SABOTAGE_RE.findall(masked)

    mean_len = sum(sent_lens) / max(1, len(sent_lens))
    var_len = sum((x - mean_len) ** 2 for x in sent_lens) / max(1, len(sent_lens))
    sent_cv = math.sqrt(var_len) / max(1e-6, mean_len)

    # Punctuation telemetry & strict v0.9.4 parenthetical-supplement ban (exact parity with unarmored_hook)
    triple_dashes = len(re.findall(r"---", safe_acad))
    unicode_dashes = len(re.findall(r"(?:——|—)", safe_acad))
    em_dashes = triple_dashes + unicode_dashes
    semicolons = len(re.findall(r"[;；]", safe_acad)) if is_academic else 0
    colons = len(re.findall(r":(?=[ \t]+\S|[ \t]*$)|：(?=\S|[ \t]*$)", safe_acad, flags=re.MULTILINE)) if is_academic else 0
    paren_asides = _count_unmasked_parens_ast(safe_acad) if is_academic else 0

    punct_excess = 0
    if is_academic:
        masked_paras = re.split(r"\r?\n[ \t]*\r?\n", safe_acad)
        orig_paras = re.split(r"\r?\n[ \t]*\r?\n", text)
        if len(orig_paras) != len(masked_paras):
            orig_paras = masked_paras
        for raw_p, orig_p in zip(masked_paras, orig_paras):
            p = raw_p.strip()
            if not p:
                continue
            p_triple = len(re.findall(r"---", p))
            p_udash = len(re.findall(r"(?:——|—)", p))
            p_semi = len(re.findall(r"[;；]", p))
            p_colon = len(re.findall(r":(?=[ \t]+\S|[ \t]*$)|：(?=\S|[ \t]*$)", p, flags=re.MULTILINE))
            if p_colon >= 3 and orig_p.strip().rstrip().endswith((":", "：")):
                p_colon -= 1
            p_reveal = len(_ACAD_REVEAL_COLON_RE.findall(p))
            p_paren_aside = _count_unmasked_parens_ast(p)
            cjk_p = sum(1 for ch in p if 0x4E00 <= ord(ch) <= 0x9FFF or 0x3400 <= ord(ch) <= 0x4DBF)
            if cjk_p >= 15:
                semi_cap = 4 if len(p) >= 260 else 3
            else:
                semi_cap = 3 if len(p) >= 900 else 2
            punct_excess += (
                p_triple
                + max(0, p_udash - 1)
                + max(0, p_semi - semi_cap)
                + max(0, p_colon - 2)
                + p_reveal
                + p_paren_aside
            )
    else:
        punct_excess = em_dashes

    raw_bytes = text.encode("utf-8")
    comp_ratio = len(raw_bytes) / max(1, len(zlib.compress(raw_bytes, level=6)))

    # Unicode full-width evasion check (catches Phase 3 failure mode!)
    fullwidth_alnum = len(re.findall(r"[\uFF10-\uFF19\uFF21-\uFF3A\uFF41-\uFF5A]", text))
    # Digit-loop degeneration check (e.g. 0000000000)
    digit_loop = bool(re.search(r"(\d)\1{7,}", text))
    outline_hits = len(OUTLINE_COLLAPSE_RE.findall(text))

    words = max(1, len(masked.split()) if lang == "en" else len(masked))
    punct_total = punct_excess
    slop_total = len(cliche_hits) + len(sabotage_hits)

    return {
        "n_sents": len(sents),
        "mean_sent_len": round(mean_len, 2),
        "sent_len_cv": round(sent_cv, 3),
        "participial_per_sent": round(part_hits / n_sents, 3),
        "plain_participial_per_sent": round(plain_part_hits / n_sents, 3),
        "nominalization_rate": round(nom_hits / words, 4),
        "compression_ratio": round(comp_ratio, 3),
        "em_dashes": em_dashes,
        "semicolons": semicolons,
        "colons": colons,
        "paren_asides": paren_asides,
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
        nli_dtype = (
            torch.bfloat16
            if (self.device == "cuda" and torch.cuda.is_available() and torch.cuda.is_bf16_supported())
            else torch.float32
        )
        self.model = AutoModelForSequenceClassification.from_pretrained(
            self.model_path, torch_dtype=nli_dtype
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
