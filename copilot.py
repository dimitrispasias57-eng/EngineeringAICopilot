"""Local engineering reference and calculation CLI."""

import argparse
import re
import sqlite3
from pathlib import Path

from energy import (
    BLOCKED,
    ENERGY,
    QUANTITY,
    UNSUPPORTED,
    answer_interval,
    energy_report,
    normalize,
)

NOTES = Path(__file__).resolve().parent / "notes"
STOP = {
    "how",
    "do",
    "i",
    "the",
    "a",
    "an",
    "is",
    "of",
    "in",
    "and",
    "to",
    "what",
    "for",
    "does",
    "can",
    "from",
    "by",
    "with",
    "my",
}


def lookup(question):
    terms = sorted(set(re.findall(r"[a-z0-9]+", question.lower())) - STOP)
    if not terms:
        return "No supporting note found."
    db = sqlite3.connect(":memory:")
    try:
        db.execute("CREATE VIRTUAL TABLE notes USING fts5(title, body, file UNINDEXED)")
        for path in sorted(NOTES.glob("*.md")):
            title, body = path.read_text(encoding="utf-8").strip().split("\n", 1)
            db.execute(
                "INSERT INTO notes VALUES (?, ?, ?)", (title, body.strip(), path.name)
            )
        query = " OR ".join(f'"{term}"' for term in terms)
        candidates = db.execute(
            "SELECT title, body, file FROM notes WHERE notes MATCH ? ORDER BY bm25(notes, 3, 1, 0), file",
            (query,),
        )
        for title, body, filename in candidates:
            words = set(re.findall(r"[a-z0-9]+", (title + " " + body).lower()))
            if len(words.intersection(terms)) >= min(2, len(terms)):
                return f"{body}\n\nSource: [engineering note](notes/{filename})"
        return "No supporting note found."
    finally:
        db.close()


def note_answer(question, filename):
    retrieved = lookup(question)
    if f"(notes/{filename})" in retrieved:
        return retrieved
    _, body = (NOTES / filename).read_text(encoding="utf-8").strip().split("\n", 1)
    return f"{body.strip()}\n\nSource: [engineering note](notes/{filename})"


def reference_topic(q):
    cooling = re.search(
        r"\b(?:cop|coefficient of performance|heat remov\w*|cooling (?:capacity|output|duty)|thermal power)\b",
        q,
    )
    general = re.search(
        r"\b(?:explain|why|define|definition|formula|relationship|method|differ\w*|relate|same measurement|what (?:does|is) (?:the )?(?:cop|coefficient of performance|ratio|difference|formula)|how (?:do (?:i|we)|should i|to) (?:convert|combine|sum|calculate)|one interval at a time)\b",
        q,
    )
    if general and not QUANTITY.search(q):
        if cooling:
            return "heat-removal.md"
        if ENERGY.search(q) or re.search(r"\b(?:power|load|intervals?|minutes)\b", q):
            return "energy.md"
    return None


def answer(question):
    q = normalize(question)
    if BLOCKED.search(q):
        return UNSUPPORTED
    if re.search(
        r"what is the (?:cop|coefficient of performance) of (?:my|this|the) (?:cooler|chiller|heat pump)",
        q,
    ):
        return (
            "Please clarify the measured heat removal power and electrical input power "
            "at the same operating point, or supply the manufacturer's COP for that point."
        )
    topic = reference_topic(q)
    if topic:
        return note_answer(question, topic)
    if not re.search(
        r"\b(?:how|what|calculate|compute|estimate|find|give|work out|determine|report|total|convert|kwh|kilowatt[ -]hours?)\b",
        q,
    ):
        return UNSUPPORTED
    return answer_interval(q)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    ask = commands.add_parser("ask")
    ask.add_argument("question")
    ask.add_argument("--engine", choices=("rules", "model"), default="rules")
    energy = commands.add_parser("energy")
    energy.add_argument("--kw", type=float, required=True)
    energy.add_argument("--minutes", type=float, required=True)
    args = parser.parse_args()
    try:
        if args.command == "energy":
            print(energy_report(args.kw, args.minutes))
        elif args.engine == "model":
            from model_router import model_answer

            print(model_answer(args.question)[1])
        else:
            print(answer(args.question))
    except (ValueError, RuntimeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
