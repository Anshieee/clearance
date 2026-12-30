#!/usr/bin/env python3
"""Tests of adopt.py: no cluster needed. Each check of adopt.sh that something did NOT happen must be able to fail."""
import json
import os
import pathlib
import tempfile
import unittest

import adopt


def app(name, params, annotations=None, shape="source"):
    src = {"repoURL": "u", "path": "p", "plugin": {"name": "clearance", "parameters": [{"name": k, "string": v} for k, v in params]}}
    return {"kind": "Application", "metadata": {"namespace": "argocd", "name": name, "annotations": annotations or {}},
            "spec": {"source": src} if shape == "source" else {"sources": [src]}}


FORM = [("adopt", "true"), ("sources", "[]")]
SWITCHED = [("sources", "[]"), ("app", "a"), ("env", "prod"), ("cluster", "c"), ("switched", "source")]


class Log(unittest.TestCase):
    def log(self, *entries):
        f = tempfile.NamedTemporaryFile("w", delete=False)
        self.addCleanup(os.unlink, f.name)
        for t, kind, obj in entries:
            f.write(f"{t:.3f} {adopt.describe({'type': kind, 'object': obj})}\n")
        f.close()
        return f.name

    def test_an_object_that_came_and_went_is_seen(self):
        cm = {"kind": "ConfigMap", "metadata": {"namespace": "adopt-a", "name": "a-config"}}
        p = self.log((1, "ADDED", cm), (2, "DELETED", cm))
        self.assertEqual(len(adopt.seen(p, "adopt-a")), 2)
        self.assertEqual(adopt.seen(p, "adopt-b"), [])

    def test_what_kubernetes_adds_is_not_an_object(self):
        p = self.log((1, "ADDED", {"kind": "ConfigMap", "metadata": {"namespace": "adopt-a", "name": "kube-root-ca.crt"}}))
        self.assertEqual(adopt.seen(p, "adopt-a"), [])

    def test_the_log_of_a_new_watch_is_read(self):
        with open(self.log((1, "ADDED", app("a", FORM))), "a") as f:
            f.write("2.000 START\n3.000 ADDED argo")  # a new start, and a line that is still being written
        self.assertEqual(adopt.params(f.name, "a"), ["adopt,sources"])

    def test_the_rewrite(self):
        p = self.log((1, "ADDED", app("a", FORM)), (2, "MODIFIED", app("a", FORM)), (3, "MODIFIED", app("a", SWITCHED)))
        self.assertEqual(adopt.rewritten(p, "a"), 3)
        self.assertIsNone(adopt.rewritten(p, "b"))
        self.assertEqual(adopt.params(p, "a"), ["adopt,sources", "sources,app,env,cluster,switched"])


class Answers(unittest.TestCase):
    def test_documents_on_one_line_and_on_several(self):
        text = '{"a": 1}\n{\n  "a": 2\n}\n'
        self.assertEqual([d["a"] for d in adopt.documents(text.splitlines(True))], [1, 2])

    def test_held_since(self):
        state = {"clusters": [{"changed_at": "1970-01-01T00:01:00+00:00", "pairs": [{"app": "a", "env": "prod"}]}]}
        self.assertEqual(adopt.held_since(state, "a", "prod"), 60)
        self.assertIsNone(adopt.held_since(state, "a", "test"))
        self.assertIsNone(adopt.held_since({"clusters": []}, "a", "prod"))

    def test_same_source(self):
        mark = {"example.test/switched": "source"}
        a = adopt.normal_source("a", app("a", SWITCHED, mark))
        other = [(k, "b" if k == "app" else v) for k, v in SWITCHED]
        self.assertEqual(a, adopt.normal_source("b", app("b", other, mark)))
        self.assertNotEqual(a, adopt.normal_source("b", app("b", other)))  # half of the mark
        self.assertNotEqual(a, adopt.normal_source("b", app("b", [("adopt", "true")] + other, mark)))
        self.assertNotEqual(a, adopt.normal_source("b", app("b", other, mark, shape="sources")))

    def test_same_source_reads_the_sources(self):
        def of(text):
            return adopt.normal_source("a", app("a", [("sources", text)]))
        one, two = '{"repoURL": "u", "path": "p"}', '{"repoURL": "u", "path": "q"}'
        self.assertEqual(of(f"[{one}]"), of('[{"path":"p","repoURL":"u"}]'))
        self.assertNotEqual(of(f"[{one}]"), of(f"[{two}]"))
        self.assertNotEqual(of(f"[{one},{two}]"), of(f"[{two},{one}]"))  # the order of the sources counts

    def test_digests(self):
        change = {"objects": [{"kind": "ConfigMap", "name": "x", "digest": "sha256:1"}]}

        def live(d):
            return {"items": [{"metadata": {"name": "x", "annotations": {"example.test/rendered": d}}}]}
        self.assertEqual(adopt.digests(change, live("sha256:1")), [])
        self.assertEqual(len(adopt.digests(change, live("sha256:2"))), 1)
        self.assertEqual(len(adopt.digests(change, {"items": []})), 1)
        self.assertEqual(len(adopt.digests({"objects": []}, live("sha256:1"))), 1)

    def test_the_commands_fail_as_adopt_sh_expects(self):
        with tempfile.TemporaryDirectory() as d:
            log = pathlib.Path(d, "log")
            log.write_text("1.000 ADDED adopt-a/a-config\n")
            self.assertEqual(adopt.main(["seen", str(log), "adopt-a"]), 1)
            self.assertEqual(adopt.main(["seen", str(log), "adopt-b"]), 0)
            self.assertEqual(adopt.main(["rewritten", str(log), "a"]), 1)
            one, two = pathlib.Path(d, "1"), pathlib.Path(d, "2")
            one.write_text(json.dumps(app("a", SWITCHED)))
            two.write_text(json.dumps(app("b", FORM)))
            self.assertEqual(adopt.main(["same-source", f"a:{one}", f"a:{one}"]), 0)
            self.assertEqual(adopt.main(["same-source", f"a:{one}", f"b:{two}"]), 1)


if __name__ == "__main__":
    unittest.main()
