package release

import (
	"os"
	"path/filepath"
	"slices"
	"testing"

	"go.yaml.in/yaml/v3"
)

// The events the repository's Actions policy allows (CONTRIBUTING.md, "Events that may start a workflow"). GitHub refuses
// a run for any other event with startup_failure, and no pull request shows it.
var allowedEvents = []string{"pull_request", "pull_request_target", "push", "schedule", "workflow_call", "workflow_dispatch"}

func TestWorkflowsUseOnlyEventsTheActionsPolicyAllows(t *testing.T) {
	var files []string
	for _, glob := range []string{"*.yaml", "*.yml"} {
		m, err := filepath.Glob(filepath.Join(root, ".github/workflows", glob))
		if err != nil {
			t.Fatal(err)
		}
		files = append(files, m...)
	}
	if len(files) == 0 {
		t.Fatal("no workflow files found")
	}
	for _, f := range files {
		b, err := os.ReadFile(f)
		if err != nil {
			t.Fatal(err)
		}
		events, err := workflowEvents(b)
		if err != nil {
			t.Errorf("%s: %v", filepath.Base(f), err)
			continue
		}
		if len(events) == 0 {
			t.Errorf("%s: no events found under `on`", filepath.Base(f))
		}
		for _, e := range events {
			if !slices.Contains(allowedEvents, e) {
				t.Errorf("%s: the Actions policy does not allow the event %s", filepath.Base(f), e)
			}
		}
	}
}

func TestWorkflowEventsReadsEachFormOfOn(t *testing.T) {
	for _, in := range []string{"on: push\n", "on: [push]\n", "on:\n  push:\n    branches: [main]\n"} {
		if got, err := workflowEvents([]byte(in)); err != nil || !slices.Equal(got, []string{"push"}) {
			t.Errorf("%q: %v %v", in, got, err)
		}
	}
}

// workflowEvents returns the names under a workflow's `on`: one name, a list or a map.
func workflowEvents(b []byte) ([]string, error) {
	var w struct {
		On yaml.Node `yaml:"on"`
	}
	if err := yaml.Unmarshal(b, &w); err != nil {
		return nil, err
	}
	var out []string
	switch w.On.Kind {
	case yaml.ScalarNode:
		out = append(out, w.On.Value)
	case yaml.SequenceNode:
		for _, n := range w.On.Content {
			out = append(out, n.Value)
		}
	case yaml.MappingNode:
		for i := 0; i < len(w.On.Content); i += 2 {
			out = append(out, w.On.Content[i].Value)
		}
	}
	return out, nil
}
