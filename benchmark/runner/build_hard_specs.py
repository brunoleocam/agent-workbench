#!/usr/bin/env python3
"""Build specs/hard-1.md .. hard-5.md from specs/hard-template.md.

Template lines are `@{a-b} text`: the text is kept in versions a to b. A text that starts with `.` or `,` continues the
previous line. `{V}` is the version and `{P}` the previous one. The template is never copied to an agent."""
import re
from pathlib import Path

SPECS = Path(__file__).resolve().parents[1] / "specs"
LINE = re.compile(r"^@\{(\d)-(\d)\} ?(.*)$")


def build(version: int) -> str:
    out: list[str] = []
    for raw in (SPECS / "hard-template.md").read_text(encoding="utf-8").splitlines():
        m = LINE.match(raw)
        if not m:
            raise SystemExit(f"bad template line: {raw!r}")
        lo, hi, text = int(m.group(1)), int(m.group(2)), m.group(3)
        if not lo <= version <= hi:
            continue
        text = text.replace("{V}", str(version)).replace("{P}", str(version - 1))
        if text and text[0] in ".," and out:
            out[-1] += text
        else:
            out.append(text)
    return "\n".join(out).rstrip() + "\n"


if __name__ == "__main__":
    for v in range(1, 6):
        (SPECS / f"hard-{v}.md").write_text(build(v), encoding="utf-8", newline="\n")
        print("wrote", f"hard-{v}.md")
