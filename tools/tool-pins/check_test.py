#!/usr/bin/env python3
import unittest

import check


def adv(ghsa, *vulns):
    return {"ghsa_id": ghsa, "severity": "medium", "vulnerabilities": [{"package": {"name": n}, "patched_versions": f} for n, f in vulns]}


DOCKERFILE = "ARG HELM_VERSION=v4.2.1\nARG KUSTOMIZE_VERSION=v5.8.1\n"
WORKFLOWS = {"a.yaml": "env:\n  HELM_VERSION: v3.21.3\n", "b.yaml": "      - uses: azure/setup-helm@abc # v5\n        with:\n          version: v3.21.3\n",
             "c.yaml": "      - uses: azure/setup-helm@abc # v5\n        with:\n          version: ${{ env.HELM_VERSION }}\n"}


class Pins(unittest.TestCase):
    def test_reads_every_place(self):
        self.assertEqual(check.pins(DOCKERFILE, WORKFLOWS), {("the Argo CD plugin image", "helm"): (4, 2, 1),
                         ("the Argo CD plugin image", "kustomize"): (5, 8, 1), ("CI", "helm"): (3, 21, 3)})

    def test_a_workflow_left_behind_is_named(self):
        got = check.pins(DOCKERFILE, {**WORKFLOWS, "a.yaml": "env:\n  HELM_VERSION: v3.22.2\n"})
        self.assertEqual(got["CI (a.yaml)", "helm"], (3, 22, 2))
        self.assertEqual(got["CI (b.yaml)", "helm"], (3, 21, 3))

    def test_a_missing_pin_is_an_error(self):
        for d, w in (("", WORKFLOWS), (DOCKERFILE, {}), (DOCKERFILE.replace("v4.2.1", "latest"), WORKFLOWS)):
            with self.assertRaises(check.CheckError):
                check.pins(d, w)


class Argo(unittest.TestCase):
    def test_newest_patches(self):
        tags = ["v3.7.0-rc1", "v3.4.19", "v3.6.7", "v3.5.9", "v3.5.13", "v3.6.6", "v3.3.20"]
        self.assertEqual(check.newest_patches(tags), [(3, 6, 7), (3, 5, 13), (3, 4, 19)])
        with self.assertRaises(check.CheckError):
            check.newest_patches(["v3.6.7"])

    def test_tool_versions(self):
        self.assertEqual(check.tool_versions("# x\nHELM_VERSION=4.3.3\nKUSTOMIZE_VERSION=5.8.3\n"), {"helm": (4, 3, 3), "kustomize": (5, 8, 3)})
        with self.assertRaises(check.CheckError):
            check.tool_versions("HELM_VERSION=4.3.3\n")


class Advisories(unittest.TestCase):
    # The texts are those of Helm's own advisories.
    def test_the_fixed_versions(self):
        for pin, fixed, want in (
            ((4, 3, 2), "4.3.3", True), ((4, 3, 3), "4.3.3", False), ((4, 2, 1), "4.3.3", True), ((4, 4, 0), "4.3.3", False),
            ((3, 20, 1), "3.20.2,4.1.4", True), ((3, 20, 2), "3.20.2,4.1.4", False), ((4, 1, 4), "3.20.2,4.1.4", False), ((4, 1, 3), "3.20.2,4.1.4", True),
            ((3, 17, 4), "3.18.4, 3.17.4", False), ((3, 18, 0), "3.18.4, 3.17.4", True), ((3, 16, 9), "3.18.4, 3.17.4", True),
            ((3, 10, 3), "v3.10.3", False), ((4, 0, 0), "2.16.11,3.3.2", False), ((3, 22, 2), "4.1.4", True), ((4, 0, 0), "", None), ((4, 0, 0), None, None),
        ):
            self.assertIs(check.lacks_fix(pin, fixed), want, (pin, fixed))

    def test_fixed_only_in_a_later_major(self):
        self.assertIs(check.lacks_fix((3, 21, 3), "4.1.4", ">=4.0.0,<=4.1.3"), False)
        self.assertIs(check.lacks_fix((3, 21, 3), "4.1.4", "<=4.1.3"), True)
        self.assertIs(check.lacks_fix((4, 1, 3), "4.1.4", ">=4.0.0,<=4.1.3"), True)

    def test_the_module_names_the_major(self):
        a = adv("GHSA-x", ("helm.sh/helm/v4", "4.3.3"))
        self.assertIs(check.advisory((3, 22, 1), "helm", a), False)
        self.assertIs(check.advisory((4, 3, 2), "helm", a), True)
        self.assertIs(check.advisory((4, 3, 2), "helm", adv("GHSA-y", ("helm.sh/helm/v4", ""))), None)
        self.assertIs(check.advisory((3, 14, 1), "helm", adv("GHSA-z", ("helm.sh/helm/v3 ", "3.14.2"))), True)


class Report(unittest.TestCase):
    pinned = check.pins(DOCKERFILE, WORKFLOWS)
    argo = {(3, 6, 7): {"helm": (4, 3, 3), "kustomize": (5, 8, 3)}, (3, 4, 19): {"helm": (3, 19, 4), "kustomize": (5, 8, 3)}}
    none = {(t, p): [] for (_, t), p in pinned.items()}

    def test_behind(self):
        own = {"helm": [adv("GHSA-both", ("helm.sh/helm/v4", "4.3.3"), ("helm.sh/helm/v3", "3.22.2")), adv("GHSA-old", ("helm", "3.6.1"))], "kustomize": []}
        reviewed = {**self.none, ("helm", (4, 2, 1)): [{"ghsa_id": "GHSA-both", "severity": "medium"}, {"ghsa_id": "GHSA-more", "severity": "high"}]}
        text = "\n".join(check.problems(self.pinned, self.argo, own, reviewed))
        self.assertIn("**CI: helm 3.21.3**", text)
        self.assertIn("**the Argo CD plugin image: helm 4.2.1**", text)
        self.assertIn("4.3.3 in 3.6.7", text)
        self.assertIn("5.8.3 in 3.6.7, 5.8.3 in 3.4.19", text)
        self.assertEqual(text.count("[GHSA-both]"), 2)  # once for each pin, though both lists have it
        self.assertEqual(text.count("[GHSA-more]"), 1)
        self.assertNotIn("GHSA-old", text)

    def test_nothing_behind(self):
        pinned = {("the Argo CD plugin image", "helm"): (4, 3, 3), ("the Argo CD plugin image", "kustomize"): (5, 8, 3), ("CI", "helm"): (3, 22, 2)}
        own = {"helm": [adv("GHSA-both", ("helm.sh/helm/v4", "4.3.3"), ("helm.sh/helm/v3", "3.22.2"))], "kustomize": []}
        self.assertEqual(check.problems(pinned, self.argo, own, {(t, p): [] for (_, t), p in pinned.items()}), [])


if __name__ == "__main__":
    unittest.main()
