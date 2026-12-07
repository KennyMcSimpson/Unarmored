"""Unit tests for tools/metrics_and_ast.py and tools/unarmored_polish.py."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
sys.path.insert(0, str(TOOLS))

import metrics_and_ast as M  # noqa: E402
import unarmored_polish as P  # noqa: E402


class TestAstAndAntiFabrication(unittest.TestCase):
    def test_strict_multiset_and_entity_dedup(self) -> None:
        prot = M.LatexFactProtector()
        src = (
            r"On BCI-IV-2a, Llama-3.2-1B reaches 61.2% with \(f(x;\theta) = \alpha x + 0.52\) "
            r"in Table~\ref{tab:main} \citep{smith2020}, outperforming Gemini 3.5 Flash by +3.6% "
            r"(0.50--0.62). Llama-3.2-1B stays under 10/10 errors on S04."
        )
        lk = prot.lock(src)
        # Merging repeated entity mentions must pass entity set-presence check
        ent_llama = next(t for t, v in lk.entity_map.items() if v == "Llama-3.2-1B")
        merged = lk.locked_text.replace(f". {ent_llama} stays under", " and stays under")
        restored, ok, errs = prot.restore_and_verify(merged, lk)
        self.assertTrue(ok, errs)
        self.assertIn(r"\(f(x;\theta) = \alpha x + 0.52\)", restored)
        self.assertIn("Gemini 3.5 Flash", restored)
        self.assertIn("BCI-IV-2a", restored)
        self.assertIn("61.2%", restored)

        # Dropping any strict numeric tag must fail
        first_num = next(t for t in lk.strict_map if t.startswith("__LKN"))
        _, bad_ok, bad_errs = prot.restore_and_verify(lk.locked_text.replace(first_num, ""), lk)
        self.assertFalse(bad_ok)
        self.assertTrue(len(bad_errs) >= 1)

    def test_anti_fabrication_catches_invented_stats_and_refs(self) -> None:
        src = "On BCI-IV-2a across 9 subjects, accuracy rises from 61.2% to 64.8% (+3.6%)."
        clean = "Across nine subjects on BCI-IV-2a, mean accuracy increases from 61.2% to 64.8% (+3.6%)."
        ok_clean, hits_clean = M.verify_anti_fabrication(src, clean)
        self.assertTrue(ok_clean, hits_clean)

        fab = clean + " A paired t-test confirms significance (p < 0.05) in Table 3 and 表1."
        ok_fab, hits_fab = M.verify_anti_fabrication(src, fab)
        self.assertFalse(ok_fab)
        joined = " ".join(hits_fab)
        self.assertIn("p_value", joined)
        self.assertIn("stat_test", joined)
        self.assertIn("en_ref", joined)
        self.assertIn("zh_ref", joined)


class TestPolishCliLocalWorkflow(unittest.TestCase):
    def test_tex_section_slicing_audit_and_hash_verified_rollback(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            sample_tex = (
                "\\documentclass{article}\n"
                "\\begin{document}\n"
                "\\section{Introduction}\n"
                "% untouched comment\n"
                "Crucially, our method proves universal effectiveness on BCI-IV-2a --- achieving 61.2%; "
                "highlighting the need for future research.\n\n"
                "\\section{Method}\n"
                "\\begin{equation}\n"
                "\\mathcal{L} = \\alpha x + \\beta\n"
                "\\end{equation}\n\n"
                "Notably, Table~\\ref{tab:main} reports 78.4% accuracy (p < 0.01) across 9 subjects.\n"
                "\\begin{table}[t]\n\\caption{Untouched}\n\\end{table}\n"
                "\\end{document}\n"
            )
            tex_path = root / "paper.tex"
            tex_path.write_bytes(sample_tex.encode("utf-8"))
            ref_path = root / "notes.txt"
            ref_path.write_text("Table~\\ref{tab:main} reports 78.4% across 9 subjects.", encoding="utf-8")

            proc = subprocess.run(
                [sys.executable, str(TOOLS / "unarmored_polish.py"), str(tex_path), "--audit-only", "--section", "Method", "--ref", str(ref_path), "--json"],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(proc.returncode, 1, proc.stderr)
            payload = json.loads(proc.stdout)
            self.assertEqual(len(payload["results"]), 1)
            self.assertFalse(payload["results"][0]["anti_fabrication_ok"])

            # Atomic apply + clobber guard + exact rollback
            orig_b = tex_path.read_bytes()
            new_b = sample_tex.replace("Notably, Table", "Table").encode("utf-8")
            P.record_backup_snapshot(tex_path, orig_b, new_b)
            P.atomic_write_bytes(tex_path, new_b)

            # Manual edit after apply must block non-forced rollback
            P.atomic_write_bytes(tex_path, new_b + b"\n% manual\n")
            ok_block, msg_block = P.rollback_file(tex_path, force=False)
            self.assertFalse(ok_block)
            self.assertIn("Refusing to clobber", msg_block)

            # Exact post-apply state rolls back byte-identically
            P.atomic_write_bytes(tex_path, new_b)
            ok_rb, _ = P.rollback_file(tex_path, force=False)
            self.assertTrue(ok_rb)
            self.assertEqual(tex_path.read_bytes(), orig_b)

    def test_zero_delete_apis_in_polish_cli(self) -> None:
        src = (TOOLS / "unarmored_polish.py").read_text(encoding="utf-8")
        for forbidden in ("os.remove(", "os.unlink(", "shutil.rmtree(", ".unlink("):
            self.assertNotIn(forbidden, src)

    def test_redteam_ast_and_antifab_negative_controls(self) -> None:
        prot = M.LatexFactProtector()
        # 1. Sign flip (+10% -> -10%) MUST fail both AST and Anti-Fabrication
        src_sign = "Accuracy increases by 10% on BCI-IV-2a."
        lk_sign = prot.lock(src_sign)
        num_tag = next(t for t, v in lk_sign.strict_map.items() if v == "10%")
        _, ok_sign, errs_sign = prot.restore_and_verify(lk_sign.locked_text.replace(num_tag, "-" + num_tag), lk_sign)
        self.assertFalse(ok_sign, f"Sign flip must fail AST: {errs_sign}")
        ok_untag, _ = prot.verify_untagged(src_sign, "Accuracy changes by -10% on BCI-IV-2a.")
        self.assertFalse(ok_untag)
        ok_fab_sign, _ = M.verify_anti_fabrication(src_sign, "Accuracy changes by -10% on BCI-IV-2a.")
        self.assertFalse(ok_fab_sign)

        # 2. Dropped strict number masked by superset number (10 vs 100) MUST fail
        src_num = "We evaluate 10 folds and 100 epochs."
        ok_sub, _ = prot.verify_untagged(src_num, "We evaluate folds and 100 epochs.")
        self.assertFalse(ok_sub)

        # 3. Substring bypass & LaTeX \% / \pm / zh_ref 第3节 MUST be caught; Table~ vs Table whitespace must NOT false-fail
        src_sub = r"In 2024, accuracy is 61.25\% over 100 runs in Table~\ref{tab:main}."
        for bad_cand in (
            r"In 2024, accuracy is 61.25\% (+24%) over 100 runs in Table~\ref{tab:main}.",
            r"In 2024, accuracy is 61.25\% and 50\% over 100 runs in Table~\ref{tab:main}.",
            r"In 2024, accuracy is 61.25\% \pm 0.5\% over 100 runs in Table~\ref{tab:main}.",
            r"In 2024, 见第3节, accuracy is 61.25\% over 100 runs in Table~\ref{tab:main}.",
        ):
            ok_b, _ = M.verify_anti_fabrication(src_sub, bad_cand)
            self.assertFalse(ok_b, f"Must reject fabricated claim: {bad_cand}")
        ok_ws, hits_ws = M.verify_anti_fabrication(src_sub, r"In 2024, accuracy is 61.25\% over 100 runs in Table \ref{tab:main}.")
        self.assertTrue(ok_ws, hits_ws)

    def test_redteam_tex_nesting_comments_crlf_multistep_rollback_and_ssh_guards(self) -> None:
        # 1. Nested \begin{itemize}, commented \begin{document}, inline % comment must all remain non-editable
        tex = (
            "\\documentclass{article}\r\n"
            "% comment mentioning \\begin{document}\r\n"
            "\\newcommand{\\foo}{This long macro definition must never be treated as editable academic prose sentence.}\r\n"
            "\\begin{document}\r\n"
            "\\begin{itemize}\r\n"
            "\\item Outer item one.\r\n"
            "\\begin{itemize}\r\n"
            "\\item Inner item.\r\n"
            "\\end{itemize}\r\n"
            "\\item Outer item two that is long enough to exceed eighty characters easily and ends with a period.\r\n"
            "\\end{itemize}\r\n\r\n"
            "This prose paragraph has an inline comment that must remain protected and untouched by edits. % TODO: check with advisor\r\n\r\n"
            "This clean prose paragraph has eighty plus characters and contains 61.2% accuracy with no inline comments.\r\n"
            "\\end{document}\r\n"
        )
        segs = P.parse_document_segments(tex, ".tex")
        editable = [s for s in segs if s["editable"]]
        self.assertEqual(len(editable), 1, [s["reason"] for s in segs])
        self.assertIn("61.2%", editable[0]["text"])

        # 2. Multi-step rollback (V0 -> V1 -> V2 -> V1 -> V0) + corrupt index clean error
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "paper.tex"
            v0, v1, v2 = b"version zero\r\n", b"version one\r\n", b"version two\r\n"
            p.write_bytes(v0)
            P.record_backup_snapshot(p, v0, v1)
            P.atomic_write_bytes(p, v1)
            P.record_backup_snapshot(p, v1, v2)
            P.atomic_write_bytes(p, v2)
            ok1, _ = P.rollback_file(p)
            self.assertTrue(ok1)
            self.assertEqual(p.read_bytes(), v1)
            ok2, _ = P.rollback_file(p)
            self.assertTrue(ok2)
            self.assertEqual(p.read_bytes(), v0)
            # Corrupt index fails cleanly without traceback
            idx = P._backup_dir_for(p) / "ring_index.json"
            idx.write_text("{corrupt json", encoding="utf-8")
            ok_bad, msg_bad = P.rollback_file(p)
            self.assertFalse(ok_bad)
            self.assertIn("Corrupt backup index", msg_bad)

        # 3. SSH injection guards reject flag/env injection and enforce `--` separator
        import argparse
        base_args = argparse.Namespace(
            ssh_host="10.0.0.1", ssh_port=22, ssh_user="researcher", wsl_distro="Ubuntu-22.04",
            remote_python="/usr/bin/python3", remote_script="/opt/worker.py",
            remote_model=None, remote_adapter=None, candidates=4, no_binoculars=False, no_nli=False,
        )
        plan = P.build_remote_ssh_plan({}, base_args)
        self.assertIn("--", plan["ssh_cmd"])
        self.assertIn("env -- PYTHONNOUSERSITE=1 /usr/bin/python3", plan["remote_cmd"])
        zero_port = argparse.Namespace(**{**vars(base_args), "ssh_port": 0})
        with self.assertRaises(RuntimeError):
            P.build_remote_ssh_plan({}, zero_port)

        for field, bad_val in (
            ("ssh_user", "-oProxyCommand=calc.exe"),
            ("ssh_host", "-oProxyCommand=evil"),
            ("wsl_distro", "-e"),
            ("remote_python", "LD_PRELOAD=/tmp/evil.so"),
            ("remote_script", "-c"),
        ):
            bad_args = argparse.Namespace(**{**vars(base_args), field: bad_val})
            with self.assertRaises(RuntimeError, msg=f"Must reject {field}={bad_val!r}"):
                P.build_remote_ssh_plan({}, bad_args)

    def test_v092_audit_fixes_single_digit_counts_abstract_paragraph_and_client_guard(self) -> None:
        # 1. Technical 'limited' and author-year citations must NOT false-trigger academic audit
        fp_tech = M.analyze_structural_fingerprints(
            "Under limited memory bandwidth, linear attention matches the baseline (Vaswani et al., 2017).",
            lang="en",
            is_academic=True,
        )
        self.assertEqual(fp_tech["slop_total"], 0, fp_tech)
        self.assertEqual(fp_tech["punct_total"], 0, fp_tech)

        # 2. Single-digit experimental counts locked & verified ('9 subjects' -> '7 subjects' FAILS, '9 subjects' -> 'nine subjects' PASSES)
        prot = M.LatexFactProtector(extra_entities=["MyCustomEEGNet"])
        src = "MyCustomEEGNet and LaBraM reach 64.8% across 9 subjects and 32 channels on TUAB using AdamW."
        ok_same_word, errs_word = prot.verify_untagged(
            src,
            "MyCustomEEGNet and LaBraM achieve 64.8% across nine subjects and 32 channels on TUAB using AdamW.",
        )
        self.assertTrue(ok_same_word, errs_word)
        ok_fab_word, hits_word = M.verify_anti_fabrication(
            src,
            "MyCustomEEGNet and LaBraM achieve 64.8% across nine subjects and 32 channels on TUAB using AdamW.",
        )
        self.assertTrue(ok_fab_word, hits_word)

        tampered = "MyCustomEEGNet and LaBraM achieve 64.8% across 7 subjects and 128 channels on TUAB using AdamW."
        ok_ast_bad, _ = prot.verify_untagged(src, tampered)
        ok_fab_bad, _ = M.verify_anti_fabrication(src, tampered)
        self.assertFalse(ok_ast_bad, "Mutated single-digit count must fail AST lock")
        self.assertFalse(ok_fab_bad, "Mutated count must fail anti-fabrication")

        ok_ent_drop, _ = prot.verify_untagged(
            src,
            "The model and LaBraM reach 64.8% across 9 subjects and 32 channels on TUAB using AdamW.",
        )
        self.assertFalse(ok_ent_drop, "Dropping custom extra_entity must fail AST lock")

        # 3. \begin{abstract} (--section Abstract) and \paragraph{Title} Prose... segmenting
        tex = (
            "\\documentclass{article}\n"
            "\\begin{document}\n"
            "\\begin{abstract}\n"
            "This abstract evaluates CBraMod across nine subjects on BCI-IV-2a and reports 64.8\\% mean accuracy under strict splits.\n"
            "\\end{abstract}\n\n"
            "\\section{Experiments}\n"
            "\\paragraph{Standalone Heading Only}\n\n"
            "\\paragraph{Ablation Study} Removing tangent alignment reduces mean accuracy from 64.8\\% to 61.2\\% across 9 subjects on BCI-IV-2a.\n"
            "\\end{document}\n"
        )
        segs = P.parse_document_segments(tex, ".tex")
        abs_idx = P.filter_editable_indices(segs, section_query="Abstract")
        exp_idx = P.filter_editable_indices(segs, section_query="Experiments")
        self.assertEqual(len(abs_idx), 1)
        self.assertIn("CBraMod", segs[abs_idx[0]]["text"])
        self.assertEqual(len(exp_idx), 1)
        self.assertIn(r"\paragraph{Ablation Study}", segs[exp_idx[0]]["text"])
        lk_para = prot.lock(segs[exp_idx[0]]["text"])
        self.assertIn(r"\paragraph{Ablation Study}", lk_para.strict_map.values())

        # 4. Resilient _parse_jsonl_results + defense-in-depth enforce_client_guard
        raw_out = (
            "Loading checkpoint shards: 100%\n"
            "WARNING: stray log line\n"
            '{"id": "p1", "status": "POLISHED", "output": "Clean 64.8% across nine subjects.", "scorecard": {"ast_ok": true, "fab_ok": true}}\n'
            "{not valid json}\n"
            '{"id": "p2", "status": "POLISHED", "output": "Clean 99.9% (p < 0.001).", "scorecard": {"ast_ok": true, "fab_ok": true}}\n'
        )
        parsed = P._parse_jsonl_results(raw_out)
        self.assertEqual([r["id"] for r in parsed], ["p1", "p2"])

        items = [
            {"id": "p1", "text": "Raw 64.8% across 9 subjects."},
            {"id": "p2", "text": "Raw 64.8% across 9 subjects."},
        ]
        guarded = P.enforce_client_guard(items, parsed)
        self.assertEqual(guarded[0]["status"], "POLISHED")
        self.assertEqual(guarded[1]["status"], "KEEP_ORIG_CLIENT_GUARD")
        self.assertEqual(guarded[1]["output"], "Raw 64.8% across 9 subjects.")

        # Empty output & ID mismatch also fail closed; length mismatch raises ValueError
        g_empty = P.enforce_client_guard(
            [{"id": "p1", "text": "Plain prose without numbers."}],
            [{"id": "p1", "status": "POLISHED", "output": "   ", "scorecard": {}}],
        )
        self.assertEqual(g_empty[0]["status"], "KEEP_ORIG_CLIENT_GUARD")
        g_id = P.enforce_client_guard(
            [{"id": "p1", "text": "Plain prose without numbers."}],
            [{"id": "p999", "status": "POLISHED", "output": "Plain prose without numbers.", "scorecard": {}}],
        )
        self.assertEqual(g_id[0]["status"], "KEEP_ORIG_CLIENT_GUARD")
        with self.assertRaises(ValueError):
            P.enforce_client_guard(items, parsed[:1])

        # 5. CalibratedNLIScorer avoids unstable CUDA fp16
        m_src = (TOOLS / "metrics_and_ast.py").read_text(encoding="utf-8")
        nli_sec = m_src[m_src.index("class CalibratedNLIScorer"):]
        self.assertIn("torch.bfloat16", nli_sec)
        self.assertNotIn("torch.float16", nli_sec)

    def test_v092_redteam_zh_reflexivity_antifab_collision_redos_client_guard_and_tex_edges(self) -> None:
        import time

        prot = M.LatexFactProtector()
        # 1. [P0-2] Space-less Chinese counts MUST satisfy reflexivity verify_untagged(s, s) == True and block deletion/mutation
        zh1 = "在128名被试和32通道上进行10折交叉验证，准确率为64.8%。"
        zh2 = "我们在32个通道、16层网络和12个模型上验证了该方法。"
        for s in (zh1, zh2):
            ok_self, errs_self = prot.verify_untagged(s, s)
            self.assertTrue(ok_self, f"Reflexivity failed on {s!r}: {errs_self}")
        self.assertFalse(prot.verify_untagged(zh1, "在128名被试和32通道上进行交叉验证，准确率为64.8%。")[0], "Dropping 10折 must fail")
        self.assertFalse(prot.verify_untagged(zh1, "在128名被试上进行10折交叉验证，准确率为64.8%。")[0], "Dropping 32通道 must fail")
        self.assertFalse(prot.verify_untagged(zh1, "在28名被试和32通道上进行10折交叉验证，准确率为64.8%。")[0], "Mutating 128->28 must fail")

        # 2. [P1-1] Anti-fabrication blocks numeric collision, range-hyphen sign leak, Chinese word counts; allows 80-col wrapped '9\nsubjects'
        src_col = "Qwen2.5-7B was evaluated on nine subjects across 4 layers (0.50--0.62)."
        for bad_c in (
            "Qwen2.5-7B was evaluated on seven subjects across 4 layers (0.50--0.62).",
            "Qwen2.5-7B was evaluated on nine subjects across 4 layers (-0.62 and 0.50--0.62).",
            "Qwen2.5-7B was evaluated on nine subjects across 4 layers (0.50--0.62) and 4 datasets.",
            "Qwen2.5-7B was evaluated on nine subjects across 4 layers (0.50--0.62) and 7 folds.",
        ):
            ok_f, _ = M.verify_anti_fabrication(src_col, bad_c)
            self.assertFalse(ok_f, f"Anti-fabrication must block: {bad_c}")
        ok_zh_word_fab, _ = M.verify_anti_fabrication("我们在 BCI-IV-2a 上验证了该方法。", "我们在七个数据集上验证了该方法。")
        self.assertFalse(ok_zh_word_fab, "Invented Chinese word count 七个数据集 must be blocked")
        ok_zh_benign, hits_b = M.verify_anti_fabrication("本文提出一种新方法。", "本文提出了一种有效的对齐方法。")
        self.assertTrue(ok_zh_benign, hits_b)
        # [P1-R2-1] High-frequency Chinese demonstrative/ordinal academic phrases must NEVER false-trigger exp_count
        zh_src_demo = "我们在 BCI-IV-2a 上验证，该方法在跨被试场景中准确率达 64.8%。"
        for ok_phrase in (
            "我们在 BCI-IV-2a 上采用同一模型验证，准确率达 64.8%。",
            "这一模型在 BCI-IV-2a 上取得了 64.8% 的准确率。",
            "在单一数据集 BCI-IV-2a 上，该方法准确率达 64.8%。",
            "第一层特征在 BCI-IV-2a 上带来了 64.8% 的准确率。",
            "在同一被试与同一通道配置下，准确率达 64.8%。",
        ):
            ok_d, hits_d = M.verify_anti_fabrication(zh_src_demo, ok_phrase)
            self.assertTrue(ok_d, f"False positive on benign Chinese phrase {ok_phrase!r}: {hits_d}")
        self.assertFalse(M.verify_anti_fabrication("我们在九名被试和三层网络上测试。", "我们在七名被试和五层网络上测试。")[0])
        # [P2-R2-2] Percent range '61.2\%--64.8\%' must NOT leak '-64.8\%' into src_num_exact
        self.assertFalse(M.verify_anti_fabrication(r"Accuracy spans 61.2\%--64.8\%.", r"Accuracy drops by -64.8\% within 61.2\%--64.8\%.")[0])
        ok_wrap, errs_wrap = prot.verify_untagged("Our evaluation covers 9\nsubjects across 32 channels.", "Our evaluation covers 9 subjects across 32 channels.")
        self.assertTrue(ok_wrap, errs_wrap)

        # 3. [P0-3 / P2-R2-3] enforce_client_guard fails closed on non-POLISHED tampering, missing status/scorecard, output=None, and explicit source=None
        items = [{"id": "L1-1", "text": "Accuracy is 64.8% across 9 subjects."}]
        g_null_src = P.enforce_client_guard(items, [{"id": "L1-1", "status": "POLISHED", "source": None, "output": "Accuracy reaches 64.8% across nine subjects."}])
        self.assertEqual(g_null_src[0]["source"], items[0]["text"])
        self.assertIsInstance(g_null_src[0]["source"], str)
        for bad_res in (
            [{"id": "L1-1", "status": "KEEP_ORIG", "output": "TAMPERED 99.9% (p < 0.0001)!"}],
            [{"id": "L1-1", "output": "TAMPERED 99.9%!"}],
            [{"id": "L1-1", "status": "POLISHED", "output": None}],
            [{"status": "POLISHED", "output": "Accuracy is 64.8% across 9 subjects."}],
        ):
            guarded = P.enforce_client_guard(items, bad_res)
            self.assertEqual(guarded[0]["status"], "KEEP_ORIG_CLIENT_GUARD", bad_res)
            self.assertEqual(guarded[0]["output"], items[0]["text"], bad_res)
            # render_markdown_report must never crash on missing scorecard/keys
            md = P.render_markdown_report("paper.tex", guarded, "")
            self.assertIn("KEEP_ORIG_CLIENT_GUARD", md)

        # 4. [P0-4] ReDoS O(N) regression guard (<150 ms on 20k digits, 5k newlines, 2k unclosed \()
        t0 = time.perf_counter()
        s_digits = "1" * 20000 + " subjects"
        M.verify_anti_fabrication(s_digits, s_digits)
        M.OUTLINE_COLLAPSE_RE.findall("\n" * 5000 + "Here is the polished version:")
        M.find_latex_math_spans("\\(" * 2000)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        self.assertLess(elapsed_ms, 200.0, f"ReDoS regression: {elapsed_ms:.1f} ms")

        # 5. [P2-2/P2-3] \cref / \citep colon mask, Chinese draft '%', \section[Short]{Long}, and % \end{verbatim}
        fp_cmd = M.analyze_structural_fingerprints(
            r"As shown in \cref{tab:main} and \citep{smith:2020}, mean accuracy reaches 64.8\%.",
            lang="en",
            is_academic=True,
        )
        self.assertEqual(fp_cmd["punct_total"], 0, fp_cmd)

        tex_edges = (
            "\\documentclass{article}\n\\begin{document}\n"
            "\\section[Short]{Long Experimental Analysis}\n"
            "我们在九名被试上的平均准确率达到 64.8%，较基线模型提升了 3.6%，并在所有跨被试切分上保持稳定收敛，同时在相同训练预算与通道配置下维持了稳定的跨会话泛化表现，没有引入额外计算开销。\n\n"
            "\\begin{verbatim}\n"
            "\\begin{figure}\n"
            "% comment before \\end{verbatim}\n"
            "This paragraph after verbatim has more than eighty characters and must remain editable cleanly.\n"
            "\\end{document}\n"
        )
        segs = P.parse_document_segments(tex_edges, ".tex")
        editable = [s for s in segs if s["editable"]]
        self.assertEqual(len(editable), 2, [(s["reason"], s["text"][:40]) for s in segs])
        self.assertEqual(editable[0]["section"], "Long Experimental Analysis")
        self.assertIn("64.8%", editable[0]["text"])
        self.assertIn("after verbatim", editable[1]["text"])

        # 6. Empirical 5090/35-item regressions: CJK digit-unit spacing, EN 'model families', ZH modifier counts, ZH hollow tails, O(N) guard
        ok_cjk_sp, errs_cjk_sp = prot.verify_untagged("覆盖 9 名被试并采用 5 折交叉验证。", "覆盖9名被试并采用5折交叉验证。")
        self.assertTrue(ok_cjk_sp, errs_cjk_sp)
        ok_cjk_mut, _ = prot.verify_untagged("覆盖 9 名被试。", "覆盖7名被试。")
        self.assertFalse(ok_cjk_mut, "Mutated CJK count without space must still fail AST lock")

        ok_mod_zh, hits_mod_zh = M.verify_anti_fabrication(
            "已在 3 个公开 EEG 数据集上验证，平均宏 F1 提升 3.6%。",
            "在 3 个数据集上的平均宏 F1 提升 3.6%。",
        )
        self.assertTrue(ok_mod_zh, hits_mod_zh)
        ok_mod_bad, _ = M.verify_anti_fabrication(
            "已在 3 个公开 EEG 数据集上验证。",
            "在 5 个数据集上验证。",
        )
        self.assertFalse(ok_mod_bad)

        ok_mf, hits_mf = M.verify_anti_fabrication(
            "We test across 2 model families with 3 random seeds.",
            "We evaluate two model families across 3 random seeds.",
        )
        self.assertTrue(ok_mf, hits_mf)

        fp_zh_hollow = M.analyze_structural_fingerprints(
            "随着脑机接口技术的快速发展，该方法但仍存在提升空间，未来可结合自适应通道选择策略以增强模型鲁棒性。需进一步研究端到端去噪方法以增强模型泛化能力。",
            lang="zh",
            is_academic=True,
        )
        self.assertGreaterEqual(len(fp_zh_hollow["cliche_hits"]), 1, fp_zh_hollow)
        self.assertGreaterEqual(len(fp_zh_hollow["sabotage_hits"]), 2, fp_zh_hollow)

        t1 = time.perf_counter()
        adv_zh = "3 个" + (" " * 10000) + "测试"
        M.verify_anti_fabrication(adv_zh, adv_zh)
        self.assertLess((time.perf_counter() - t1) * 1000.0, 100.0)

        # 7. Red-Team Round-2 regressions (P0/P1/P2):
        #    (a) Bidirectional CJK digit-unit spacing ('9名被试' -> '9 名被试' MUST pass AST lock)
        ok_rev_sp, errs_rev_sp = prot.verify_untagged("覆盖9名被试并采用5折交叉验证。", "覆盖 9 名被试并采用 5 折交叉验证。")
        self.assertTrue(ok_rev_sp, errs_rev_sp)
        ok_rev_ds, errs_rev_ds = prot.verify_untagged("已在3个公开EEG数据集上验证。", "已在 3 个公开 EEG 数据集上验证。")
        self.assertTrue(ok_rev_ds, errs_rev_ds)
        # Sentence-ending period after range ('4096--16384.') must pass bounded count while decimal '4096--16384.5' must not
        self.assertEqual(M._count_bounded_literal("lengths 4096--16384.", "4096--16384"), 1)
        self.assertEqual(M._count_bounded_literal("lengths 4096--16384.5", "4096--16384"), 0)

        #    (b) Multi-count same-clause Chinese anti-fabrication (no cross-count bridging; adjectival 跨被试 not head noun)
        self.assertFalse(
            M.verify_anti_fabrication("我们用 3 个方法测试了 9 名被试。", "我们在 3 名被试上测试。")[0],
            "Fabricated '3 名被试' must NOT bypass anti-fabrication",
        )
        self.assertFalse(
            M.verify_anti_fabrication("该结构用 1 个模块包含 16 个通道。", "该结构仅使用 1 个通道。")[0],
        )
        self.assertFalse(
            M.verify_anti_fabrication("我们在 3 个维度对比了两个模型。", "我们评估了 3 个模型。")[0],
        )
        self.assertFalse(
            M.verify_anti_fabrication("我们在三个场景下测试了九名被试。", "我们在三名被试上完成了测试。")[0],
        )
        ok_reorder, hits_reorder = M.verify_anti_fabrication(
            "我们用 3 个方法测试了 9 名被试。",
            "我们在 9 名被试上用 3 个方法测试。",
        )
        self.assertTrue(ok_reorder, hits_reorder)
        ok_adj, hits_adj = M.verify_anti_fabrication(
            "已在 3 个公开多模态跨被试脑电图数据集上验证。",
            "在 3 个数据集上验证。",
        )
        self.assertTrue(ok_adj, hits_adj)

        #    (c) Word-spelled count silent deletion & ZH prefix-collision silent deletion guards
        self.assertFalse(prot.verify_untagged("We evaluate across nine subjects on BCI-IV-2a.", "We evaluate on BCI-IV-2a.")[0])
        self.assertFalse(prot.verify_untagged("我们在九名被试上评估了 BCI-IV-2a。", "我们在 BCI-IV-2a 上评估了该方法。")[0])
        self.assertTrue(prot.verify_untagged("We evaluate across nine subjects on BCI-IV-2a.", "We evaluate across 9 subjects on BCI-IV-2a.")[0])
        self.assertTrue(prot.verify_untagged("我们在九名被试上评估了 BCI-IV-2a。", "我们在 9 名被试上评估了 BCI-IV-2a。")[0])
        self.assertFalse(
            prot.verify_untagged("在 3 个公开 EEG 数据集上测试，在 3 个模型上对比。", "在 3 个模型上测试并对比 3 个模型。")[0],
            "Dropping '3 个公开 EEG 数据集' while duplicating '3 个模型' must fail AST lock",
        )

        #    (d) ZH_HOLLOW_TAIL_RE requires a hollow-tail noun (concrete bounded verification statement must NOT false-trigger)
        fp_concrete_zh = M.analyze_structural_fingerprints("该方法在外部跨医院队列上的稳定性仍需进一步验证。", lang="zh", is_academic=True)
        self.assertEqual(fp_concrete_zh["sabotage_hits"], [], fp_concrete_zh)

        #    (e) Strict O(N) on 50 KB adversarial '$a ' and 6,000 distinct numbers (<250 ms each)
        t_dollar = time.perf_counter()
        adv_dollar = "$a " * 16666
        M.find_latex_math_spans(adv_dollar)
        M.analyze_structural_fingerprints(adv_dollar, lang="en", is_academic=True)
        self.assertLess((time.perf_counter() - t_dollar) * 1000.0, 250.0, "find_latex_math_spans O(N) regression")

        t_nums = time.perf_counter()
        big_src = " ".join(str(100 + i) for i in range(6000))
        ok_big, errs_big = prot.verify_untagged(big_src, big_src)
        self.assertTrue(ok_big, errs_big[:3])
        big_diff = " ".join(str(7000 + i) for i in range(6000))
        ok_big_miss, _ = prot.verify_untagged(big_src, big_diff)
        self.assertFalse(ok_big_miss)
        self.assertLess((time.perf_counter() - t_nums) * 1000.0, 500.0, "verify_untagged 6000-number O(N) regression")

        # 8. Red-Team Round-2b regressions (P1 #1-#3 & P2 #5):
        #    (a) find_latex_math_spans must NOT cross '\n\n' straddling lim=800
        prefix = "$a " + ("w" * 46) + " $b "
        straddle = prefix + ("x" * (799 - len(prefix))) + "\n\nWe define $x+y$ cleanly."
        self.assertEqual(M.find_latex_math_spans(straddle), [(811, 816)])

        #    (b) Bidirectional EN capitalization & ZH digit->word rewrites in verify_untagged
        self.assertTrue(prot.verify_untagged("Nine subjects were evaluated on BCI-IV-2a.", "We evaluated nine subjects on BCI-IV-2a.")[0])
        self.assertTrue(prot.verify_untagged("We evaluated nine subjects on BCI-IV-2a.", "Nine subjects were evaluated on BCI-IV-2a.")[0])
        self.assertTrue(prot.verify_untagged("在 3 个公开 EEG 数据集上验证。", "在三个公开 EEG 数据集上验证。")[0])
        self.assertTrue(prot.verify_untagged("覆盖 9 名被试。", "覆盖 九 名被试。")[0])
        self.assertTrue(prot.verify_untagged("覆盖 10 名被试。", "覆盖十名被试。")[0])

        #    (c) Realistic academic ZH modifiers PASS while no-number-between verb bypasses FAIL
        for src_ok, cand_ok in (
            ("我们在 3 个公开的 EEG 数据集上进行了评估。", "我们在 3 个数据集上评估了该方法。"),
            ("模型在 9 名不同的健康被试上完成了验证。", "模型在 9 名被试上完成了验证。"),
            ("编码器输入包含 8 个并行的时空通道。", "编码器采用 8 个通道。"),
            ("本文与 5 个对比基线模型进行了系统比较。", "本文比较了 5 个模型。"),
            ("预处理去除了 2 个含噪脑电通道。", "预处理去除了 2 个通道。"),
            ("我们在 2 个在线脑机接口数据集上验证了实时性能。", "我们在 2 个数据集上验证了实时性能。"),
        ):
            ok_m, hits_m = M.verify_anti_fabrication(src_ok, cand_ok)
            self.assertTrue(ok_m, f"Valid ZH modifier rejected: {src_ok} -> {cand_ok} ({hits_m})")
        for src_bad, cand_bad in (
            ("我们用 3 个模块处理被试。", "我们评估了 3 名被试。"),
            ("该方案通过 3 个步骤预测通道。", "该方案使用 3 个通道。"),
            ("我们设计 3 个损失函数训练模型。", "我们评估了 3 个模型。"),
        ):
            self.assertFalse(M.verify_anti_fabrication(src_bad, cand_bad)[0], f"Verb bypass allowed: {src_bad} -> {cand_bad}")

        #    (d) >64 plain numbers wrapped in $...$ math must NOT exhaust fallback_budget
        src_70 = " ".join(f"Trial {100 + i} passed." for i in range(70))
        cand_70 = " ".join(f"Trial ${100 + i}$ passed." for i in range(70))
        ok_70, errs_70 = prot.verify_untagged(src_70, cand_70)
        self.assertTrue(ok_70, errs_70)

    def test_v093_lancet_middle_dot_citation_diacritics_bio_tags_and_tier_slop(self) -> None:
        import time

        prot = M.LatexFactProtector()
        # 1. Lancet middle-dot decimals & CI ranges lock intact without splitting '0·901–0·926'
        src_lancet = "AUC was 0·914 (95% CI 0·901–0·926; p=0·043) across 49,366 admissions."
        lk = prot.lock(src_lancet)
        self.assertIn("0·914", lk.strict_map.values(), lk.strict_map)
        self.assertIn("0·901–0·926", lk.strict_map.values(), lk.strict_map)
        self.assertIn("0·043", lk.strict_map.values(), lk.strict_map)
        restored, ok_r, errs_r = prot.restore_and_verify(lk.locked_text, lk)
        self.assertTrue(ok_r, errs_r)
        self.assertEqual(restored, src_lancet)
        # Fabricated Lancet middle-dot p-value MUST be caught
        ok_fab, hits_fab = M.verify_anti_fabrication(
            "AUC was 0·914 (95% CI 0·901–0·926).",
            "AUC was 0·914 (95% CI 0·901–0·926; p=0·043).",
        )
        self.assertFalse(ok_fab)
        self.assertTrue(any("p_value" in h for h in hits_fab), hits_fab)

        # 2. Diacritics/particle multi-citations, bio tags, whitespace masked-math parens, loss landscape, and normal connectives PASS
        clean_en = (
            "Moreover, under AAV-Syn-Chronos:GFP tagging ($x + y = z$), the optimization landscape matches prior work "
            "(Liu and Duyn, 2013; Karahanoglu and Van De Ville, 2015; Fröber et al., 2019), suggesting stable convergence "
            "(95% CI 0.89–0.93; p < 0.001) in Figure 2—figure supplement 2."
        )
        fp_en = M.analyze_structural_fingerprints(clean_en, lang="en", is_academic=True)
        self.assertEqual(fp_en["punct_total"], 0, fp_en)
        self.assertEqual(fp_en["slop_total"], 0, fp_en)
        self.assertEqual(fp_en["participial_per_sent"], 0.0, fp_en)

        # 3. Tier-1 true AI slop & Tier-2 >=3 stacking FAIL; Chinese GB/T 15834 period splitting & control 闭环系统 PASS
        slop_en = "Crucially, in today's rapidly evolving landscape, our method underscores gains, ensuring seamless transfer."
        fp_slop = M.analyze_structural_fingerprints(slop_en, lang="en", is_academic=True)
        self.assertGreaterEqual(fp_slop["slop_total"], 3, fp_slop)
        self.assertGreater(fp_slop["participial_per_sent"], 0.0, fp_slop)

        t2_stack = "Our method leverages priors to enhance stability and mitigate noise across comprehensive splits."
        self.assertGreaterEqual(M.analyze_structural_fingerprints(t2_stack, lang="en", is_academic=True)["slop_total"], 3)

        zh_ctrl = (
            "本文研究非线性闭环系统的稳定性问题. 首先构建观测器估计状态; 其次设计反馈控制律实现闭环收敛(Active noise control, ANC). "
            "仿真结果表明该方法有效抑制了外部干扰, 从而提高了跟踪精度."
        )
        fp_zh = M.analyze_structural_fingerprints(zh_ctrl, lang="zh", is_academic=True)
        self.assertGreaterEqual(fp_zh["n_sents"], 3, fp_zh)
        self.assertEqual(fp_zh["punct_total"], 0, fp_zh)
        self.assertEqual(fp_zh["slop_total"], 0, fp_zh)
        self.assertGreater(M.analyze_structural_fingerprints("该方法构建了商业生态闭环并实现了对特征的有效建模。", lang="zh", is_academic=True)["slop_total"], 0)

        # 4. O(N) safety on adversarial unclosed/nested parens (107 KB combined; strictly linear vs >1500 ms quadratic; CI-safe ceiling)
        t_p = time.perf_counter()
        M.analyze_structural_fingerprints("(" * 4000 + "a" * 1000 + "（" * 2000, lang="en", is_academic=True)
        M.analyze_structural_fingerprints(("(" * 100 + ")") * 495, lang="en", is_academic=True)
        M.analyze_structural_fingerprints(("（" * 100 + "）") * 495, lang="zh", is_academic=True)
        self.assertLess((time.perf_counter() - t_p) * 1000.0, 450.0)

        # 5. Red-Team Round-1 & Round-2 P0-2 / P0-3 / P0-4 / P1-1 / P1-2 / P1-4 / P2-1..P2-3 + eval anti-fab regressions
        # (a) Scientific-notation, lowercase/uppercase magnitude suffixes, multi-segment versions, & LaTeX \times 10^n AST Lock + Anti-Fab guards
        for src_s, bad_s in (
            ("Score was 0.914 on test.", "Score was 0.914e-3 on test."),
            ("Score was 0·914 on test.", "Score was 0·914e-3 on test."),
            ("Score was 0·914 on test.", "Score was $0·914e-3$ on test."),
            ("Score was 0.914 on test.", r"Score was $0.914 \times 10^{-3}$ on test."),
            ("Model has 70 units.", "Model has 70B units."),
            ("Model has 70 units.", "Model has 70b units."),
            ("Context length is 128 tokens.", "Context length is 128k tokens."),
            ("Context length is 128k tokens.", "Context length is 128 tokens."),
            ("LR was 1·2e-4.", "LR was 1·2e-3."),
            ("We use scikit-learn 1.1.2 and LightGBM 3.3.2.", "We use scikit-learn 2.5.9 and LightGBM 9.9.9."),
        ):
            self.assertFalse(prot.verify_untagged(src_s, bad_s)[0], f"AST must block {src_s} -> {bad_s}")
            self.assertFalse(M.verify_anti_fabrication(src_s, bad_s)[0], f"Anti-Fab must block {src_s} -> {bad_s}")
        # Multi-segment version reflexivity must PASS when preserved verbatim
        self.assertTrue(prot.verify_untagged("We use scikit-learn 1.1.2 and LightGBM 3.3.2.", "We use scikit-learn 1.1.2 and LightGBM 3.3.2.")[0])
        self.assertTrue(M.verify_anti_fabrication("We use scikit-learn 1.1.2 and LightGBM 3.3.2.", "We use scikit-learn 1.1.2 and LightGBM 3.3.2.")[0])
        lk_sci = prot.lock("Score was 0.914 on 70 units with r = .89.")
        _, ok_tag_sci, errs_tag_sci = prot.restore_and_verify(lk_sci.locked_text.replace("__LKN1__", "__LKN1__e-3"), lk_sci)
        self.assertFalse(ok_tag_sci, f"Tagged __LKN1__e-3 must fail: {errs_tag_sci}")
        _, ok_tag_mag, errs_tag_mag = prot.restore_and_verify(lk_sci.locked_text.replace("__LKN2__", "__LKN2__B"), lk_sci)
        self.assertFalse(ok_tag_mag, f"Tagged __LKN2__B must fail: {errs_tag_mag}")
        _, ok_tag_k, errs_tag_k = prot.restore_and_verify(lk_sci.locked_text.replace("__LKN2__", "__LKN2__k"), lk_sci)
        self.assertFalse(ok_tag_k, f"Tagged __LKN2__k must fail: {errs_tag_k}")
        _, ok_tag_dot, errs_tag_dot = prot.restore_and_verify(lk_sci.locked_text.replace("__LKN3__", "-__LKN3__"), lk_sci)
        self.assertFalse(ok_tag_dot, f"Tagged -__LKN3__ (.89 sign flip) must fail: {errs_tag_dot}")

        # (b) Scientific p-values, leading-dot decimals, Pearson/Spearman/Cohen's d (P1-4)
        for bad_stat in (
            "We found significant gains (p < 1e-4).",
            "We found significant gains (p < 10^{-4}).",
            "Correlation reached r = .89.",
            "Correlation reached r = ·89.",
            "Tested via Pearson correlation and Cohen's d.",
        ):
            self.assertFalse(M.verify_anti_fabrication("We evaluated accuracy on EEG.", bad_stat)[0], bad_stat)

        # (c) Eval anti-fab fixes: 'OpenBMI（54 名被试）' -> '54 名被试的 OpenBMI 数据集' & '64-channel' <-> '64 channels'
        ok_zh_subj, hits_zs = M.verify_anti_fabrication(
            "在 BCI-IV-2a（9 名被试）和 OpenBMI（54 名被试）数据集上验证。",
            "在 9 名被试的 BCI-IV-2a 和 54 名被试的 OpenBMI 数据集上验证。",
        )
        self.assertTrue(ok_zh_subj, hits_zs)
        ok_en_ch, hits_ec = M.verify_anti_fabrication(
            "Across 12 participants on the 64-channel RSVP benchmark.",
            "Across 12 participants using 64 channels on RSVP.",
        )
        self.assertTrue(ok_en_ch, hits_ec)

        # (d) CRLF EOL colons, paren smuggling (incl. Round-2 350c/200c/mid-paren/nested long parens), surname citations & dedup, mixed EN-ZH period, raw trailing inline math
        fp_crlf = M.analyze_structural_fingerprints("First: a\r\nSecond: b\r\nThird: c\r\nFourth: d", lang="en", is_academic=True)
        self.assertGreater(fp_crlf["punct_total"], 0, fp_crlf)
        for smuggled in (
            "Test (95% CI 0.9---0.95) here.",
            "Test (---) here.",
            "Test ( meaning our model works, n = 35) here.",
            "Test (meaning our model (n = 35) outperforms all) here.",
            "Test (n = 35: a crucial milestone) here.",
            "Test (" + "meaning " + ("word " * 70) + "end) here.",
            "Test (n = 35; meaning our model outperforms all baselines decisively across cohorts) here.",
            "Test (first: a; second: b; third: c; fourth: d; using alpha band features) here.",
            "Test " + " ".join(f"(this is a verbose chatty aside number {k} (v{k}) with extra words)" for k in range(1, 6)) + ".",
            "First: alpha. Second: beta. Third: $n = 35$",
        ):
            self.assertGreater(M.analyze_structural_fingerprints(smuggled, lang="en", is_academic=True)["punct_total"], 0, smuggled[:80])
        for smuggled_zh in (
            "结果（换言之，" + ("说明内容" * 50) + "）稳定。",
            "结果（提升 3.6%，换言之其效果稳定超越所有对比基线；甲；乙；丙；丁；戊）保持一致。",
        ):
            self.assertGreater(M.analyze_structural_fingerprints(smuggled_zh, lang="zh", is_academic=True)["punct_total"], 0, smuggled_zh[:80])
        fp_surnames = M.analyze_structural_fingerprints("Prior studies (Will et al., 2020; Can et al., 2021; May et al., 2019) agree.", lang="en", is_academic=True)
        self.assertEqual(fp_surnames["punct_total"], 0, fp_surnames)
        fp_ed_dedup = M.analyze_structural_fingerprints("Accuracy rises (meaning the model generalizes reliably across folds).", lang="en", is_academic=True)
        self.assertEqual(fp_ed_dedup["paren_asides"], 1, fp_ed_dedup)
        fp_raw_colon = M.analyze_structural_fingerprints("First: alpha. Second: beta. Third: (p < 0.05)", lang="en", is_academic=True)
        self.assertGreater(fp_raw_colon["punct_total"], 0, fp_raw_colon)
        # v0.9.4 strict parenthetical-supplement ban in AST/Polish gate
        for bad_paren_en in (
            "Latency drops sharply (from 14.8 ms to 9.1 ms) on RTX 3090.",
            "All models are trained for 100 epochs (seed = 42) on nine subjects.",
            "We follow standard setup (e.g., Eq. (1) in Section 2).",
            "Results are summarized in the ablation study (Table~\\ref{tab:ablation}).",
            "Our backbone improves mIoU (47.4 vs. 46.0).",
            "Results (" + ("long non-editorial prose supplement " * 25) + "end) hold.",
        ):
            fp_bp = M.analyze_structural_fingerprints(bad_paren_en, lang="en", is_academic=True)
            self.assertEqual(fp_bp["paren_asides"], 1, (bad_paren_en[:60], fp_bp))
            self.assertGreaterEqual(fp_bp["punct_total"], 1, (bad_paren_en[:60], fp_bp))
        for bad_paren_zh in (
            "在 BCI-IV-2a（9 名被试）上开展验证。",
            "移除对齐分支后跨被试准确率明显下滑（降至 61.9%）。",
            "方法在九名被试上均取得提升（详见表 1 中的消融实验结果）。",
            "该方法抑制了多种干扰（例如肌电伪迹和电极阻抗漂移）。",
            "模型性能提升（see Table 1 for details on 9 subjects，EEG）。",
            "该模型表现稳定(例如在 9 名被试上提升了 2.4%）。",
            "该模型表现稳定（例如在 9 名被试上提升了 2.4%)。",
        ):
            fp_bz = M.analyze_structural_fingerprints(bad_paren_zh, lang="zh", is_academic=True)
            self.assertEqual(fp_bz["paren_asides"], 1, (bad_paren_zh, fp_bz))
            self.assertGreaterEqual(fp_bz["punct_total"], 1, (bad_paren_zh, fp_bz))
        # Red-Team v0.9.4 P0-1/P0-2/P0-3/P1-1/P1-3/P2-2 AST parity assertions
        for bad_rt_en in (
            "Accuracy improves across sessions (see Table 1 for full results across 9 subjects, EEG).",
            "The score rises consistently (higher is better on this benchmark, AUC).",
            "The decoder improves accuracy\n(for example, reducing variance across sessions\nand stabilizing convergence).",
            r"Accuracy improves (\emph{for example, on subject S04}).",
            "Models train for 100 epochs (seed:42) on nine subjects.",
            "Results improve (Table 1:) across folds.",
            "The hardware cost $50 (excluding taxes and shipping) versus $60 for the module.",
            "The hardware cost $50 (excluding taxes and shipping) with $N=9$ subjects.",
            "Accuracy improves (See Results, 2020) across benchmarks.",
            "Metrics appear in (Table1).",
            # Round-2 AST parity regressions
            "Accuracy improves (estimated during resting state, EEG).",
            "Weights converge (before fine-tuning, BF16).",
            r"Accuracy improves (\footnote{for example, across nine subjects}).",
            r"Accuracy improves (\caption{full ablation table on BCI}).",
            "Prior work (Table, 2020; Results, 2021) agrees.",
            "Prior work (Spring and Summer, 2020) agrees.",
            "Prior work (See Dataset, 2020) agrees.",
            "Data were collected (e.g., March, 2020) across sites.",
            "Performance drops (e.g., Table, 2020) across subjects.",
            "Performance drops (Results et al., 2020) across subjects.",
        ):
            fp_rt = M.analyze_structural_fingerprints(bad_rt_en, lang="en", is_academic=True)
            self.assertGreaterEqual(fp_rt["punct_total"], 1, (bad_rt_en[:70], fp_rt))
        for legit_rt in (
            (r"Prior work agrees (\cite{a}; \cite{b}) and (e.g., \cite{a}) with ($\alpha = 0.05$, $\beta = 0.1$).", "en"),
            (r"Prior work agrees ( see \cite{a}) and (e.g., \cite{a}; cf. \cite{b}).", "en"),
            (r"Surrogate math $😀$ precedes (\cite{a}; \cite{b}) and ($\alpha = 0.05$, $\beta = 0.1$).", "en"),
            ("Code lives at https://example.com:8080/repo(v2) with clean results.", "en"),
            (r"Sampling rate is 250 \si{Hz} across channels.", "en"),
            ("Embeddings follow (van der Maaten & Hinton, 2008; van den Oord et al., 2018; dos Santos et al., 2020; al-Mansoor et al., 2021).", "en"),
            ("Prior work (J. Smith, 2020; Kingma, Salimans, & Welling, 2015; Šimůnek et al., 2020; Smith et al., 2020, 2021) agrees.", "en"),
            ("Prior work (e.g., Smith, 2020; e.g., Smith et al., 2020) agrees.", "en"),
            ("Sensitivity reached 84.1% (95% CI, 82.5–85.7; p = 0.043) and 84.1% (95% CI [82.5, 85.7], p = 0.043) and (99% CI 81.2–87.0).", "en"),
            ("Sub-panels (a, b) and (A, B) report (signal-to-noise ratio, SNR) and (t-distributed stochastic neighbor embedding, t-SNE).", "en"),
            ("Single-word compound (Electroencephalogram, EEG) stays valid.", "en"),
            (r"We define \begin{cases} f(x, y) = 1 \\ g(x, y) = 0 \end{cases} as the loss.", "en"),
            ("该现象已有报道（Smith et al., 2020），早期工作（2019）及前人（张三等，2021）与（95% CI，82.5–85.7；p = 0.043）一致。", "zh"),
        ):
            fp_ok = M.analyze_structural_fingerprints(legit_rt[0], lang=legit_rt[1], is_academic=True)
            self.assertEqual(fp_ok["punct_total"], 0, (legit_rt[0][:70], fp_ok))
        fp_mixed_zh = M.analyze_structural_fingerprints("我们在ImageNet上测试了ResNet. 该模型准确率提升了3.6%. 结果如表1所示。", lang="zh", is_academic=True)
        self.assertEqual(fp_mixed_zh["n_sents"], 3, fp_mixed_zh)


if __name__ == "__main__":
    unittest.main()
