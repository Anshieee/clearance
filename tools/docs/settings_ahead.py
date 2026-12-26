"""Marks the settings that the release the site names does not have yet (used by hooks.py).

The site is built from main and tells a reader to install the latest release. docs/install/settings/*.md is made from the chart
on main, so between two releases it can list a setting that the released chart refuses. A build reads the chart's
values.schema.json at the release's tag: a setting that this schema refuses gets "Not in vX.Y.Z yet." in its row, and the page
says so at the top. The committed pages carry no mark; only a build knows the release.
"""
import json
import re
import subprocess

SCHEMA = "charts/clearance/values.schema.json"
PAGES = re.compile(r"install/settings/[^/]+\.md")
_ROW = re.compile(r"^\| (`[A-Za-z0-9_.]+`(?:<br>`[A-Za-z0-9_.]+`)*) \|(.*)\| (.*) \|$")
# Keys that can name or refuse a setting too. refused() does not read them, so it stops at one instead of leaving out a mark.
_UNREAD = ("$ref", "allOf", "anyOf", "oneOf", "if", "patternProperties")
_START = '<div class="clr-settings" markdown>'


def refused(schema, name):
    """Whether a values file with this setting fails the schema because the name is unknown."""
    node = schema
    for part in name.split("."):
        unread = [k for k in _UNREAD if k in node]
        if unread:
            raise ValueError(f"{SCHEMA} has {', '.join(unread)} above {part!r} of {name}: teach refused() to read it")
        known = node.get("properties", {})
        if part in known:
            node = known[part]
            continue
        rest = node.get("additionalProperties", True)
        if rest is False:
            return True
        if not isinstance(rest, dict):
            return False  # any name goes from here on
        node = rest
    return False


def release_schema(root, tag, published):
    """The schema at the tag. None when the tag is not there: a pull request's build names VERSION, which a release pull
    request raises before its tag exists. A build that is published names a release, so there the tag must be there."""
    try:
        got = subprocess.run(["git", "show", f"{tag}:{SCHEMA}"], cwd=root, capture_output=True, text=True)
        if got.returncode == 0:
            return json.loads(got.stdout)
        why = got.stderr.strip()
    except OSError as exc:  # no git on this computer
        why = str(exc)
    if published:
        raise ValueError(f"cannot read {SCHEMA} at the release {tag}: {why}")
    return None


def mark(text, schema, tag):
    """The page with its marks; the text as it is when the release has every setting on it."""
    count, out = 0, []
    for line in text.split("\n"):
        m = _ROW.match(line)
        names = re.findall(r"`([^`]+)`", m.group(1)) if m else []
        missing = [n for n in names if refused(schema, n)]
        if missing:
            count += len(missing)
            which = "" if missing == names else ", ".join(f"`{n}`" for n in missing) + ": "
            line = f"| {m.group(1)} |{m.group(2)}| **{which}{'n' if which else 'N'}ot in {tag} yet.** {m.group(3)} |"
        out.append(line)
    if not count:
        return text
    if out.count(_START) != 1:
        raise ValueError(f"no single line {_START!r} to put the note before")
    n = "One setting" if count == 1 else f"{count} settings"
    note = (f"**This list is ahead of the release.** {n} below {'is' if count == 1 else 'are'} not in {tag} yet and marked so. "
            f"The chart of {tag} refuses {'it' if count == 1 else 'them'}.")
    at = out.index(_START)
    return "\n".join(out[:at] + [note, ""] + out[at:])
