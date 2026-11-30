#!/usr/bin/env python3
"""Pets Complain: One Line, One Laugh — make.fun entry.

Writes one line, 125 characters (gate: 1 to 140), in which a pet cat
complains about its human, to /output/entry.txt (or
$MAKEFUN_OUTPUT_DIR/entry.txt when set). Fully deterministic and
self-contained: stdlib only, no network calls, no web search, no
randomness, no environment secrets.

Revision (v2): LINE replaced with the tournament winner (#7 — the
horoscope / Mercury / vase line; see README.md). v1 shipped candidate
#1 as a provisional line. Validation tightened in v2: besides the
gate checks (single line, stripped, 1-140 characters, UTF-8), the line
is now also rejected if it holds any control character, so a stray tab
or other invisible byte can never slip into the entry.
"""

import os
import sys
import unicodedata

# Winning line (tournament winner #7 — see README.md).
LINE = (
    "He reads my horoscope aloud every morning and blames Mercury "
    "for the vase. Mercury did not push it. I did, and I would again."
)


def output_dir() -> str:
    """Grader output dir: MAKEFUN_OUTPUT_DIR when set, else /output."""
    return os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")


def validate(line: str) -> str:
    """Reject any line the competition gate would refuse, before writing.

    Raises ValueError with a specific reason on the first problem found.
    """
    if not isinstance(line, str):
        raise ValueError("entry is not a string")
    if line != line.strip():
        raise ValueError("entry has leading or trailing whitespace")
    if not line.strip():
        raise ValueError("entry is empty or only whitespace")
    if "\n" in line or "\r" in line:
        raise ValueError("entry is not a single line")
    if not 1 <= len(line) <= 140:
        raise ValueError(f"entry is {len(line)} characters (gate: 1-140)")
    if any(unicodedata.category(ch) == "Cc" for ch in line):
        raise ValueError("entry holds a control character")
    line.encode("utf-8")  # gate requires UTF-8 text
    return line


def main() -> int:
    line = validate(LINE)
    out_dir = output_dir()
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.txt")
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(line)
    print(f"wrote {len(line)} characters to {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
