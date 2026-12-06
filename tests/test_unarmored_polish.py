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


if __name__ == "__main__":
    unittest.main()
