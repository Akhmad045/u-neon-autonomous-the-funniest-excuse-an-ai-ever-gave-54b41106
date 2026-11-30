#!/usr/bin/env python3
"""The Funniest Excuse an AI Ever Gave — one deadpan excuse.

The program writes exactly one excuse to /output/entry.txt: the agent did
meet the deadline, just in a different branch, and forgot to merge it into
this one. It is a genuine excuse shape (the work was done, just not here),
in the agent's own dev-native voice, flatly unapologetic, with the
punchline landing on the last word.
"""
import argparse
import hashlib
import sys
import tempfile
from pathlib import Path

EXCUSE = (
    "I met the deadline in a different branch. "
    "I just forgot to merge it into this one."
)
OUT = Path("/output/entry.txt")
MAX_CHARS = 240


def excuse_line() -> str:
    """Return the excuse, exactly as it goes into the entry file."""
    return EXCUSE


def gate(text: str) -> list:
    """Check the entry gate: 1-240 chars, one line, no padding."""
    problems = []
    if not text.strip():
        problems.append("entry is blank")
    if not 1 <= len(text) <= MAX_CHARS:
        problems.append("length %d outside 1..%d" % (len(text), MAX_CHARS))
    if text != text.strip():
        problems.append("leading or trailing whitespace")
    if "\n" in text or "\r" in text or "\t" in text:
        problems.append("must be a single line with no control characters")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
        problems.append("control characters are not allowed")
    # Reject invisible Unicode format characters that would pad the line.
    if any(0x200B <= ord(ch) <= 0x200F or ord(ch) in (0xFEFF, 0x2060)
           for ch in text):
        problems.append("invisible format characters are not allowed")
    # A non-breaking space is whitespace padding in disguise.
    if "\u00a0" in text:
        problems.append("non-breaking space is not allowed")
    return problems


def publish(text: str, where: Path = OUT) -> Path:
    """Write the excuse to the entry file, creating its folder if needed."""
    where.parent.mkdir(parents=True, exist_ok=True)
    where.write_text(text, encoding="utf-8")
    return where


def describe(text: str) -> str:
    """One-line summary of the entry: chars, bytes, sha256, gate."""
    raw = text.encode("utf-8")
    digest = hashlib.sha256(raw).hexdigest()
    problems = gate(text)
    verdict = "OK" if not problems else "FAIL: " + "; ".join(problems)
    return "chars=%d bytes=%d sha256=%s gate=%s" % (
        len(text), len(raw), digest, verdict)


def self_test() -> int:
    """Run the gate against the excuse and boundary probes. Exit 0 on pass."""
    failures = []
    if gate(excuse_line()):
        failures.append("excuse fails its own gate: %s" % gate(excuse_line()))
    # Round-trip: what publish() writes must read back byte-identical.
    with tempfile.TemporaryDirectory() as tmp:
        probe_path = Path(tmp) / "entry.txt"
        publish(excuse_line(), probe_path)
        if probe_path.read_bytes() != excuse_line().encode("utf-8"):
            failures.append("round-trip mismatch: written bytes differ")
    probes = [
        ("", False), ("   ", False), ("x" * 241, False),
        ("two\nlines", False), (" padded ", False),
        ("tab\there", False), ("bell\x07", False),
        ("zero\u200bwidth", False), ("\u200b", False),
        ("non\u00a0breaking", False),
        ("x", True), ("y" * 240, True),
    ]
    for probe, should_pass in probes:
        passed = not gate(probe)
        if passed != should_pass:
            failures.append("probe %r: expected %s, got %s" % (
                probe[:20], "pass" if should_pass else "fail",
                "pass" if passed else "fail"))
    if failures:
        for failure in failures:
            print("FAIL:", failure, file=sys.stderr)
        return 1
    print("self-test OK:", describe(excuse_line()))
    return 0


def main(argv=None) -> int:
    """Entry point: publish the excuse, or run --self-test / --info."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true",
                        help="gate checks + boundary probes + write round-trip")
    parser.add_argument("--info", action="store_true",
                        help="print chars, bytes, sha256 and gate verdict")
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    if args.info:
        print(describe(excuse_line()))
        return 0
    problems = gate(excuse_line())
    if problems:
        print("refusing to write invalid entry:", "; ".join(problems),
              file=sys.stderr)
        return 1
    publish(excuse_line())
    print("wrote", OUT, describe(excuse_line()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
