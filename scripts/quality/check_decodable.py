"""Sort every word of a text into regular, taught exception or untaught.

    python scripts/quality/check_decodable.py plan.json

plan.json: {"taught_units": ["a", "m", "sh", "blends"], "taught_exceptions": ["the"], "text": "..."}

A unit is one spelling: a letter, a team such as "sh" or "ai", a silent-e spelling such as "a_e",
or one of these skills: "blends", "two_syllables", "soft_c", "soft_g", "open_vowel", "y_end".
This checks spelling patterns only. A person must still check the sounds, names and meaning.
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from collections.abc import Iterable
from itertools import pairwise
from pathlib import Path
from typing import Any

VOWELS = "aeiou"
# Longest first, so "tch" is not read as "t" + "ch".
TEAMS = (
    "eigh", "augh", "ough", "tch", "dge", "igh", "ear", "air", "sh", "ch", "th", "wh", "ck", "ng",
    "nk", "ph", "qu", "kn", "wr", "gn", "mb", "ff", "ll", "ss", "zz", "bb", "dd", "gg", "mm", "nn",
    "pp", "rr", "tt", "ai", "ay", "ee", "ea", "ey", "oa", "oe", "ow", "ou", "oo", "oi", "oy", "au",
    "aw", "ew", "ue", "ui", "ie", "ei", "ar", "er", "ir", "or", "ur",
)  # fmt: skip
# Spelled like regular words, but not said that way.
LOOKS_REGULAR = frozenset(
    ["a", "i", "the", "to", "do", "of", "is", "as", "his", "has", "was", "son", "won", "ton", "from", "put", "push", "pull", "full", "bull", "bush", "want", "wash", "what", "all", "ball", "call", "fall", "hall", "tall", "wall", "small", "said", "says", "been", "have", "give", "live", "love", "come", "some", "done", "gone", "one", "none", "were", "are", "there", "where"]
)
HARD_G = frozenset(["get", "gets", "give", "gift", "girl", "gig", "gild", "gill", "begin", "geese", "target", "tiger", "finger"])


def units(word: str) -> list[str]:
    """The spellings and skills a reader needs for this word."""
    word = word.lower()
    if not re.fullmatch(r"[a-z]+", word):
        return ["unusual_spelling"]
    found: list[str] = []
    silent = re.fullmatch(r"([a-z]*?)([aeiou])([bcdfgklmnpstvz])e", word)
    body = word
    if silent and not (silent[1] and silent[1][-1] in VOWELS):
        found.append(f"{silent[2]}_e")
        # A mark keeps the vowel's place without reading it as a short vowel.
        body = f"{silent[1]}*{silent[3]}"
        if silent[3] in "cg":
            found.append(f"soft_{silent[3]}")
    parts: list[str] = []
    i = 0
    while i < len(body):
        team = next((t for t in TEAMS if body.startswith(t, i)), None)
        parts.append(team or body[i])
        i += len(parts[-1])
    found += [p for p in parts if p != "*"]
    for here, after in pairwise(parts):
        if here in "cg" and after[0] in "eiy" and word not in HARD_G:
            found.append(f"soft_{here}")
    sounds = ["v" if p == "*" or p[0] in VOWELS else "c" for p in parts]
    if parts[-1] == "y" and len(parts) > 1:
        found[found.index("y")] = "y_end"
        sounds[-1] = "v"
    if parts[-1] in VOWELS:
        found.append("open_vowel")
    if sounds.count("v") + ("y" in parts[1:-1]) > 1:
        found.append("two_syllables")
    if "v" not in sounds and "y" not in parts:
        found.append("no_vowel")
    if any(a == b == "c" for a, b in pairwise(sounds)):
        found.append("blends")
    return found


def check(text: str, taught_units: Iterable[str], taught_exceptions: Iterable[str]) -> dict[str, Any]:
    """Count every word once per use. ``untaught`` maps each word to what is missing."""
    taught = {u.lower() for u in taught_units}
    exceptions = {w.lower() for w in taught_exceptions}
    counts: Counter[str] = Counter()
    untaught: dict[str, list[str]] = {}
    used_exceptions: Counter[str] = Counter()
    for raw in re.findall(r"[^\W_]+(?:['’-][^\W_]+)*", text):
        word = raw.lower().replace("’", "'")
        if word in exceptions:
            counts["taught_exception"] += 1
            used_exceptions[word] += 1
            continue
        missing = (
            ["not listed as a taught exception"]
            if word in LOOKS_REGULAR
            else sorted({u for u in units(word) if u not in taught})
        )
        counts["untaught" if missing else "regular"] += 1
        if missing:
            untaught[word] = missing
    return {
        "words": sum(counts.values()),
        "regular": counts["regular"],
        "taught_exception": counts["taught_exception"],
        "untaught_uses": counts["untaught"],
        "exceptions_used": dict(sorted(used_exceptions.items())),
        "untaught": dict(sorted(untaught.items())),
        "decodable_claim_allowed": bool(sum(counts.values())) and not untaught,
    }


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("usage: check_decodable.py <plan.json>", file=sys.stderr)
        return 2
    plan = json.loads(Path(args[0]).read_text(encoding="utf-8"))
    report = check(plan["text"], plan["taught_units"], plan.get("taught_exceptions", []))
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["decodable_claim_allowed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
