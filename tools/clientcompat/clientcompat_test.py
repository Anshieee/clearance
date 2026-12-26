#!/usr/bin/env python3
"""Tests that the compatibility check can fail: this checkout's clients against contracts changed in one place."""

import contextlib
import copy
import io
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "clients/python/src")]

import answers  # noqa: E402
import python_client  # noqa: E402

CONTRACT = json.loads((ROOT / "contract/clearance-core.json").read_text())


class Compat(unittest.TestCase):
    def run_with(self, change):
        """The client's exit status and output, when the core's contract is CONTRACT after change(its schemas)."""
        current = copy.deepcopy(CONTRACT)
        change(current["components"]["schemas"])
        with tempfile.NamedTemporaryFile("w", suffix=".json") as f:
            json.dump(answers.cases(current, CONTRACT), f)
            f.flush()
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                status = python_client.main(f.name)
            go = subprocess.run(["go", "run", "./tools/clientcompat/goclient", f.name], cwd=ROOT, text=True,
                                capture_output=True, check=False)
        self.assertEqual(go.returncode, status, go.stdout + go.stderr)  # the two clients agree
        return status, out.getvalue() + go.stdout

    def test_the_same_contract(self):
        status, out = self.run_with(lambda s: None)
        self.assertEqual(status, 0, out)
        self.assertEqual(out.count(" 0 refused"), 2, out)

    def test_a_new_field_inside_a_list(self):
        status, out = self.run_with(lambda s: s["GateApproval"]["properties"].update(added_later={"type": "string"}))
        self.assertEqual(status, 0, out)
        self.assertNotIn(" 0 refused", out)

    def test_another_type(self):
        status, out = self.run_with(lambda s: s["GateApproval"]["properties"].update(person={"type": "integer"}))
        self.assertEqual(status, 1, out)
        self.assertIn("FAIL Python client: clear_change (default mode)", out)
        self.assertIn("FAIL Go client: Clear (default mode)", out)

    def test_a_promised_field_is_gone(self):
        with self.assertRaisesRegex(SystemExit, "promises .*person"):
            self.run_with(lambda s: (s["GateApproval"]["properties"].pop("person"),
                                     s["GateApproval"]["required"].remove("person")))

    def test_every_optional_field_is_in_the_answer(self):
        case = next(c for c in answers.cases(CONTRACT, CONTRACT)["cases"] if c["op"] == "clearChange")
        approvals = case["answer"]["approvals"]
        self.assertEqual(len(approvals), 2)
        self.assertEqual(set(approvals[0]), set(CONTRACT["components"]["schemas"]["GateApproval"]["properties"]))


if __name__ == "__main__":
    unittest.main()
