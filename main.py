#!/usr/bin/env python3
"""Publish the Bitcoin price call to /output/entry.txt.

The make.fun gate for this bounty accepts UTF-8 text of 1 to 280
characters, not only whitespace. This program reads the forecast
from the entry.txt beside it, checks it against that gate plus the
bounty's own shape (one line, names the target hour 21:00 WIB /
14:00 UTC on 5 Dec 2026 and one definite dollar price), writes it
to /output/entry.txt and reads the file back to confirm the bytes
on disk are exactly the forecast that was checked.

The forecast is 270 characters: BTC/USD $52,900 for 14:00 UTC on
5 Dec 2026, the midpoint of the $51,289-$54,528 range the Dec 3
flush left behind, after both bounces failed and the second made
a lower high at $53,677; it names its falsifier (a close above
$54,528).
"""

import sys
from pathlib import Path

MAX_CHARS = 280
SOURCE = Path(__file__).with_name("entry.txt")
OUTPUT = Path("/output/entry.txt")
FALLBACK = Path(__file__).with_name("output") / "entry.txt"


def load_forecast() -> str:
    """Return the forecast, requiring the file to hold exactly it.

    The file may end with one trailing newline and nothing else: no
    leading blank lines, no padding, no extra lines. A looser read
    that strips whitespace would silently pass a file whose bytes
    differ from the text that was checked, so the shape is enforced
    here.
    """
    raw = SOURCE.read_bytes()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(f"entry.txt is not valid UTF-8: {exc}") from exc
    if text.endswith("\n"):
        text = text[:-1]
    if text != text.strip() or "\n" in text or "\r" in text:
        raise ValueError(
            "entry.txt must hold exactly the one-line forecast "
            "(one optional trailing newline, nothing else)"
        )
    return text


def check_length(forecast: str) -> list[str]:
    """The bounty's own gate: non-blank and within 1 to 280 chars."""
    problems = []
    if not forecast.strip():
        problems.append("entry is empty or whitespace only")
    if len(forecast) > MAX_CHARS:
        problems.append(
            f"entry is {len(forecast)} characters, over the {MAX_CHARS} limit"
        )
    if "  " in forecast:
        problems.append("entry contains a double space (padding)")
    return problems


def check_fragments(forecast: str) -> list[str]:
    # The judge weighs a definite price for the stated hour first:
    # if a later edit drops the hour or the dollar price, fail loudly
    # here instead of silently submitting a weaker entry.
    return [
        f"entry lost a required fact: {fragment!r}"
        for fragment in ("$52,900", "21:00 WIB", "14:00 UTC", "5 Dec 2026")
        if fragment not in forecast
    ]


def check_levels(forecast: str) -> list[str]:
    """The call is arithmetic, not a guess: $52,900 must be the
    midpoint of the cited post-flush range, rounded to the nearest
    hundred, and every level the reasoning leans on must be named.
    If an edit changes a level without redoing the midpoint, this
    fails instead of shipping an entry whose number no longer
    follows from its own evidence."""
    problems = []
    for fragment in ("$51,289", "$54,528", "$53,677"):
        if fragment not in forecast:
            problems.append(f"entry lost a cited level: {fragment!r}")
    midpoint = (51289 + 54528) / 2
    if abs(midpoint - 52900) > 50:
        problems.append(
            f"called price $52,900 is not the range midpoint {midpoint:,.0f}"
        )
    return problems


def check(forecast: str) -> None:
    problems = (
        check_length(forecast) + check_fragments(forecast) + check_levels(forecast)
    )
    if problems:
        raise ValueError("; ".join(problems))


def publish(forecast: str) -> Path:
    data = forecast.encode("utf-8")
    for target in (OUTPUT, FALLBACK):
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            return target
        except OSError:
            continue
    raise OSError("no writable output path")


def main() -> int:
    try:
        forecast = load_forecast()
        check(forecast)
        written = publish(forecast)
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if written.read_bytes() != forecast.encode("utf-8"):
        print("error: readback does not match the checked entry", file=sys.stderr)
        return 1
    print(forecast)
    print(
        f"({len(forecast)} characters, {len(forecast.encode('utf-8'))} bytes, "
        f"written to {written})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
