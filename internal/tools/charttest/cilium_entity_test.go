package charttest

import (
	"encoding/json"
	"fmt"
	"path/filepath"
	"strings"
	"testing"
)

// #795: with networkPolicy.kubeAPIServer.ciliumEntity the API server is allowed by Cilium's entity instead of by its addresses.

// ciliumCases are the two charts with the setting, each with values that render every policy it has, and its policies for the API
// server by name, with the pods they select and what they let in.
var ciliumCases = []struct {
	name, dir, values string
	lists             []string
	policies          map[string]struct{ pods, ingress string }
}{
	{"clearance-argocd-agent", "../../../charts/clearance-argocd-agent", "grant-expiry-values.yaml", []string{"apiServerCIDRs"},
		map[string]struct{ pods, ingress string }{
			"clearance-argocd-agent-kube-apiserver": {"clearance-argocd-agent", "null"},
			"clearance-grant-expiry-kube-apiserver": {"clearance-grant-expiry", "null"},
		}},
	{"clearance-observe-k8s", "../../../charts/clearance-observe-k8s", "minimal-values.yaml", []string{"apiServerCIDRs", "controlPlaneCIDRs"},
		map[string]struct{ pods, ingress string }{
			"clearance-observe-k8s-kube-apiserver": {"clearance-observe-k8s",
				`[{"fromEntities":["kube-apiserver"],"toPorts":[{"ports":[{"port":"9443","protocol":"TCP"}]}]}]`},
		}},
}

const entityEgress = `[{"toEntities":["kube-apiserver"],"toPorts":[{"ports":[{"port":"443","protocol":"TCP"},{"port":"6443","protocol":"TCP"}]}]}]`

func asJSON(t *testing.T, v any) string {
	t.Helper()
	b, err := json.Marshal(v)
	if err != nil {
		t.Fatal(err)
	}
	return string(b)
}

// rulesWithoutPeers returns the rules of the NetworkPolicies whose from or to is missing, null or empty (each matches every address).
func rulesWithoutPeers(objs []obj) (bad []string, rules int) {
	for _, o := range objs {
		if o["kind"] != "NetworkPolicy" {
			continue
		}
		for direction, key := range map[string]string{"ingress": "from", "egress": "to"} {
			list, _ := get(o, "spec", direction).([]any)
			for _, r := range list {
				rules++
				rule, _ := r.(map[string]any)
				if peers, _ := rule[key].([]any); len(peers) == 0 {
					bad = append(bad, fmt.Sprintf("%v: %s %v", get(o, "metadata", "name"), direction, r))
				}
			}
		}
	}
	return bad, rules
}

func TestTheCiliumEntityReachesTheAPIServer(t *testing.T) {
	for _, c := range ciliumCases {
		render := func(t *testing.T, args ...string) (string, error) {
			t.Helper()
			a := append([]string{"template", "t", c.dir, "--namespace", "clearance-system", "-f", filepath.Join(c.dir, "ci", c.values)}, args...)
			if c.name == "clearance-observe-k8s" {
				a = append(a, "--set", "webhook.port=9443") // not the default, so that the rule is seen to follow it
			}
			return runHelm(helmBin(t), a...)
		}
		on := []string{"--set", "networkPolicy.kubeAPIServer.ciliumEntity=true"}
		var empty []string
		for _, l := range c.lists {
			empty = append(empty, "--set-json", "networkPolicy."+l+"=[]")
		}
		entityPolicies := func(t *testing.T, objs []obj) {
			t.Helper()
			n := 0
			for _, o := range objs {
				if o["kind"] == "CiliumNetworkPolicy" {
					n++
				}
			}
			if n != len(c.policies) {
				t.Errorf("%d CiliumNetworkPolicies, want %d", n, len(c.policies))
			}
			for name, want := range c.policies {
				p := find(objs, "CiliumNetworkPolicy", name)
				if p == nil {
					t.Errorf("no CiliumNetworkPolicy %s", name)
					continue
				}
				if got := asJSON(t, get(p, "spec", "egress")); got != entityEgress {
					t.Errorf("%s: egress %s", name, got)
				}
				if got := asJSON(t, get(p, "spec", "ingress")); got != want.ingress {
					t.Errorf("%s: ingress %s, want %s", name, got, want.ingress)
				}
				labels := asJSON(t, get(p, "spec", "endpointSelector"))
				if labels != fmt.Sprintf(`{"matchLabels":{"app.kubernetes.io/instance":"t","app.kubernetes.io/name":%q}}`, want.pods) {
					t.Errorf("%s selects %s", name, labels)
				}
				d := find(objs, "Deployment", want.pods) // the pods are there, with those labels
				for k, v := range map[string]string{"app.kubernetes.io/instance": "t", "app.kubernetes.io/name": want.pods} {
					if got := get(d, "spec", "template", "metadata", "labels", k); got != v {
						t.Errorf("%s: the pods of Deployment %s have %s=%v", name, want.pods, k, got)
					}
				}
			}
		}

		t.Run(c.name+"/the lists empty", func(t *testing.T) {
			out, err := render(t, append(on, empty...)...)
			if err != nil {
				t.Fatal(out)
			}
			objs := decodeAll(t, out)
			entityPolicies(t, objs)
			bad, rules := rulesWithoutPeers(objs)
			if rules == 0 || len(bad) != 0 {
				t.Errorf("%d rules; without peers: %v", rules, bad)
			}
			if c.name == "clearance-observe-k8s" {
				if got := asJSON(t, get(find(objs, "NetworkPolicy", c.name), "spec", "ingress")); got != "[]" {
					t.Errorf("ingress %s, want none", got)
				}
				// The scrape rule alone.
				out, err := render(t, append(append(on, empty...), "--set", "metricsListen=:9102", "--set-json", `networkPolicy.metricsFrom=[{"podSelector":{}}]`)...)
				if err != nil {
					t.Fatal(out)
				}
				in, _ := get(find(decodeAll(t, out), "NetworkPolicy", c.name), "spec", "ingress").([]any)
				if len(in) != 1 || get(in[0], "ports", 0, "port") != 9102 {
					t.Errorf("with metricsFrom: ingress %v", in)
				}
			}
		})

		t.Run(c.name+"/the lists set", func(t *testing.T) {
			before, err := render(t)
			if err != nil {
				t.Fatal(before)
			}
			out, err := render(t, on...)
			if err != nil {
				t.Fatal(out)
			}
			entityPolicies(t, decodeAll(t, out))
			if a, b := strings.Join(policyDocs(before), "\n---\n"), strings.Join(policyDocs(out), "\n---\n"); a == "" || a != b {
				t.Errorf("the NetworkPolicies change with the setting:\n%s\nwithout it:\n%s", b, a)
			}
		})

		t.Run(c.name+"/off", func(t *testing.T) {
			out, err := render(t)
			if err != nil || strings.Contains(out, "cilium.io/") {
				t.Errorf("the default renders a Cilium policy (%v)", err)
			}
			for _, l := range c.lists {
				for _, off := range []string{"networkPolicy.kubeAPIServer.ciliumEntity=false", "networkPolicy.kubeAPIServer=null"} {
					out, err := render(t, "--set-json", off, "--set-json", "networkPolicy."+l+"=[]")
					if err == nil || !strings.Contains(out, "networkPolicy."+l+" is empty") {
						t.Errorf("%s with %s empty: want a refusal that names the list: %v\n%s", off, l, err, out)
					}
				}
			}
			out, err = render(t, append(on, "--set", "networkPolicy.enabled=false")...)
			if err != nil || strings.Contains(out, "kind: NetworkPolicy") || strings.Contains(out, "cilium.io/") {
				t.Errorf("with networkPolicy.enabled off a policy is rendered (%v)", err)
			}
		})

		t.Run(c.name+"/the core's lists are still needed", func(t *testing.T) {
			for _, l := range []string{"clearanceCIDRs", "clearancePorts"} {
				if out, err := render(t, append(on, "--set-json", "networkPolicy."+l+"=[]")...); err == nil || !strings.Contains(out, "networkPolicy."+l) {
					t.Errorf("%s empty: %v\n%s", l, err, out)
				}
			}
		})
	}
}
