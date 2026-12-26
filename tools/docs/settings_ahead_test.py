#!/usr/bin/env python3
"""Tests of settings_ahead.py. Standard library only, and git for the last class."""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import settings_ahead as a  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = {"additionalProperties": False, "properties": {
    "oidc": {"additionalProperties": False, "properties": {"issuer": {"type": "string"}}},
    "labels": {"type": "object"},
    "apps": {"additionalProperties": {"additionalProperties": False, "properties": {"owner": {}}}}}}
PAGE = """# Every setting

<div class="clr-settings" markdown>

| Setting | Type | Default | Level | What it does |
|---|---|---|---|---|
| `oidc.issuer` | text | `""` | 2 | The address. |
| `oidc.new` | text | `""`, a \\| b | 2 | New. |
| `oidc.issuer`<br>`other.new` | text | `""` | 2 | Both. |

</div>
"""


class Refused(unittest.TestCase):
    def test_names(self):
        for name, want in {"oidc.issuer": False, "oidc.new": True, "new": True, "labels.any.thing": False,
                           "apps.shop.owner": False, "apps.shop.new": True}.items():
            self.assertEqual(a.refused(SCHEMA, name), want, name)

    def test_a_schema_it_cannot_read_fails(self):
        for key in ("$ref", "allOf", "anyOf", "oneOf", "if", "patternProperties"):
            with self.assertRaises(ValueError, msg=key):
                a.refused({"properties": {"oidc": {key: {}, "additionalProperties": False}}}, "oidc.issuer")
        self.assertFalse(a.refused({"properties": {"max": {"anyOf": []}}}, "max"))  # the type of the setting itself

    def test_the_chart_of_this_tree_has_every_setting_listed(self):
        schema = json.loads((ROOT / a.SCHEMA).read_text())
        for page in (ROOT / "docs/install/settings").glob("*.md"):
            self.assertEqual(a.mark(page.read_text(), schema, "v0.0.1"), page.read_text(), page.name)


class Mark(unittest.TestCase):
    def test_marks_only_what_is_missing(self):
        out = a.mark(PAGE, SCHEMA, "v1.2.3")
        self.assertIn("| `oidc.issuer` | text | `\"\"` | 2 | The address. |", out)
        self.assertIn("| `oidc.new` | text | `\"\"`, a \\| b | 2 | **Not in v1.2.3 yet.** New. |", out)
        self.assertIn("| 2 | **`other.new`: not in v1.2.3 yet.** Both. |", out)
        self.assertIn("2 settings below are not in v1.2.3 yet", out)
        self.assertLess(out.index("ahead of the release"), out.index("<div"))

    def test_nothing_missing_changes_nothing(self):
        page = "\n".join(x for x in PAGE.split("\n") if ".new" not in x)
        self.assertEqual(a.mark(page, SCHEMA, "v1.2.3"), page)

    def test_a_page_without_the_place_for_the_note_fails(self):
        with self.assertRaises(ValueError):
            a.mark(PAGE.replace("<div", "<p"), SCHEMA, "v1.2.3")

    def test_every_row_of_the_committed_pages_is_read(self):
        pages = sorted((ROOT / "docs/install/settings").glob("*.md"))
        self.assertTrue(pages)
        for page in pages:
            self.assertTrue(a.PAGES.fullmatch(page.relative_to(ROOT / "docs").as_posix()))
            text = page.read_text()
            rows = [x for x in text.split("\n") if x.startswith("| `")]
            out = a.mark(text, {"additionalProperties": False}, "v0.0.1")  # a chart with no setting at all
            self.assertEqual(len(re.findall(r"\*\*Not in v0\.0\.1 yet\.\*\*", out)), len(rows), page.name)


class ReleaseSchema(unittest.TestCase):
    def test_from_the_tag(self):
        with tempfile.TemporaryDirectory() as d:
            def git(*args):
                subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false",
                                "-c", "tag.gpgsign=false", *args], cwd=d, check=True, capture_output=True)
            git("init", "-q")
            f = Path(d) / a.SCHEMA
            f.parent.mkdir(parents=True)
            f.write_text('{"properties": {"old": {}}}')
            git("add", "-A"), git("commit", "-qm", "one"), git("tag", "v1.0.0")
            f.write_text('{"properties": {"new": {}}}')
            self.assertEqual(a.release_schema(d, "v1.0.0", True), {"properties": {"old": {}}})
            self.assertIsNone(a.release_schema(d, "v2.0.0", False))
            with self.assertRaises(ValueError):
                a.release_schema(d, "v2.0.0", True)

    def test_without_git(self):
        with mock.patch.object(a.subprocess, "run", side_effect=FileNotFoundError("git")):
            self.assertIsNone(a.release_schema(".", "v1.0.0", False))
            with self.assertRaises(ValueError):
                a.release_schema(".", "v1.0.0", True)


if __name__ == "__main__":
    unittest.main()
