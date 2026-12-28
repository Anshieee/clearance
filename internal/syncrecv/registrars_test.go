package syncrecv

import (
	"slices"
	"strings"
	"testing"
)

// The registrars (SC-24) are read as a list, and an entry that names nobody in particular stops the core.
func TestRegistrars(t *testing.T) {
	read := func(on, v string) (*Config, error) {
		return FromEnv(func(k string) string {
			return map[string]string{"CLEARANCE_SYNC_RECEIVE": on, "CLEARANCE_SYNC_REGISTRARS": v}[k]
		})
	}
	if c, err := read("true", ""); err != nil || len(c.Registrars) != 0 {
		t.Fatalf("empty: %+v %v", c, err)
	}
	for _, v := range []string{"ops/provisioner", "user:*", "ops/[ab]*", "[", "*x"} {
		if c, err := read("true", v); err != nil || !slices.Equal(c.Registrars, []string{v}) {
			t.Errorf("%q: %+v %v", v, c, err)
		}
	}
	if c, err := read("true", " ops/a , ops/b,"); err != nil || !slices.Equal(c.Registrars, []string{"ops/a", "ops/b"}) {
		t.Errorf("a list: %+v %v", c, err)
	}
	for _, v := range []string{"*", "**", "?*", "[!x]*", "[]]*", "[!]]", "ops/a,*"} {
		if _, err := read("true", v); err == nil || !strings.Contains(err.Error(), "wildcards only") {
			t.Errorf("%q: %v", v, err)
		}
	}
	if _, err := read("false", "ops/a"); err == nil || !strings.Contains(err.Error(), "CLEARANCE_SYNC_REGISTRARS") {
		t.Errorf("with the receiver off: %v", err)
	}
}
