"""Tests for c1work. No network, no fixtures on disk: everything here is pure.

Run with ``python -m unittest discover -s tests -v``.
"""

import io
import json
import os
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from c1work import InvalidArgument, digest, normalize, run_task, verify  # noqa: E402
from c1work import cli  # noqa: E402


class NormalizeTests(unittest.TestCase):
    def test_collapses_space_and_case_is_preserved(self):
        self.assertEqual(normalize("  p   account ", field="account"), "p account")

    def test_empty_falls_back_to_default(self):
        self.assertEqual(normalize("   ", field="account", default="p account"), "p account")

    def test_empty_without_default_raises_and_names_the_field(self):
        with self.assertRaises(InvalidArgument) as ctx:
            normalize("", field="task_id")
        self.assertIn("task_id", str(ctx.exception))

    def test_strips_shell_metacharacters(self):
        self.assertEqual(normalize("p$(id) account", field="account"), "p id account")

    def test_rejects_overlong_value(self):
        with self.assertRaises(InvalidArgument):
            normalize("a" * 129, field="account")

    def test_keeps_addresses_and_dots(self):
        self.assertEqual(
            normalize("  A.B@example.com ", field="account"), "A.B@example.com"
        )


class DigestTests(unittest.TestCase):
    def test_is_deterministic_and_normalised(self):
        a = run_task(account="p account")
        b = run_task(account="  P   account  ")  # case-insensitive field, spacing folded
        self.assertEqual(a.digest_sha256, b.digest_sha256)
        self.assertEqual(len(a.digest_sha256), 64)

    def test_different_inputs_differ(self):
        self.assertNotEqual(
            digest("c1work", "a"), digest("c1work", "b")
        )
        self.assertNotEqual(
            digest("task1", "account"), digest("task2", "account")
        )

    def test_boundary_shift_does_not_collide(self):
        # Without length prefixes "ab":"c" and "a":"bc" would hash identically.
        self.assertNotEqual(digest("ab", "c"), digest("a", "bc"))

    def test_domain_separation(self):
        self.assertEqual(
            digest("c1work", "p account"),
            "4b640c1da6ae0e6ced288161bf24293dd9a4dacf583a6fe215a019618cff4031",
        )


class VerifyTests(unittest.TestCase):
    def test_accepts_match_in_any_case(self):
        d = digest("c1work", "p account")
        self.assertTrue(verify("c1work", "p account", d.upper()))
        self.assertTrue(verify("c1work", " p account ", d))

    def test_rejects_wrong_and_empty(self):
        self.assertFalse(verify("c1work", "p account", "0" * 64))
        self.assertFalse(verify("c1work", "p account", ""))


class CliTests(unittest.TestCase):
    def _run(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def test_json_output_shape(self):
        code, out, _ = self._run("--json")
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertEqual(
            set(payload), {"task_id", "account", "status", "digest_sha256"}
        )
        self.assertEqual(payload["status"], "completed")

    def test_expect_success_is_zero(self):
        known = run_task().digest_sha256
        code, _, err = self._run("--expect", known)
        self.assertEqual(code, 0)
        self.assertIn("ok", err)

    def test_expect_mismatch_is_one(self):
        code, _, err = self._run("--expect", "0" * 64)
        self.assertEqual(code, cli.EXIT_MISMATCH)
        self.assertIn("mismatch", err)

    def test_bad_task_is_two(self):
        code, _, err = self._run("--account", "x" * 200)
        self.assertEqual(code, cli.EXIT_INPUT)
        self.assertIn("account", err)

    def test_many_prints_one_line_per_account(self):
        code, out, _ = self._run("--many", "--account", "a", "--account", "b")
        self.assertEqual(code, 0)
        self.assertEqual(len(out.strip().splitlines()), 2)

    def test_without_many_last_account_wins(self):
        code, out, _ = self._run("--account", "a", "--account", "b")
        self.assertEqual(code, 0)
        self.assertIn("(b)", out)
        self.assertEqual(len(out.strip().splitlines()), 1)


if __name__ == "__main__":
    unittest.main()
