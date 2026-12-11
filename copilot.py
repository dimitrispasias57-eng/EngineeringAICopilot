"""Local engineering reference and calculation CLI."""

import argparse
import math
import re
import sqlite3
from pathlib import Path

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


def energy_report(power_kw, minutes):
    if not all(math.isfinite(x) and x >= 0 for x in (power_kw, minutes)):
        raise ValueError("Power and duration must be finite and nonnegative.")
    energy = power_kw * (minutes / 60)
    if not math.isfinite(energy):
        raise ValueError("Energy exceeds the supported numeric range.")
    return (
        "# Electrical energy estimate\n\n"
        f"Assuming a constant electrical load of {power_kw:g} kW for {minutes:g} minutes, "
        f"energy = {power_kw:g} × ({minutes:g} / 60) = **{energy:.6g} kWh**.\n\n"
        "Source: [Electrical energy at constant power](notes/energy.md)"
    )


NUMBER = r"[+-]?(?:\d+(?:\.\d+)?|\.\d+)"
QUANTITY = re.compile(
    rf"\bcop\s*(?:of|is|=|:)?\s*(?P<ratio>{NUMBER})|"
    rf"(?P<number>{NUMBER})\s*(?P<unit>kilowatts?|kw|watts?|w|minutes?|mins?|hours?|hrs?|h)\b"
)
ENERGY_REQUEST = re.compile(
    r"\b(?:how (?:many|much) (?:electrical )?(?:kwh|energy|electricity)|"
    r"(?:calculate|estimate|find) (?:the |my )?(?:electrical )?(?:energy|kwh|electricity))\b"
)
# A closed vocabulary prevents a supported term in an unrelated question from
# silently authorizing a calculation (e.g. cost, emissions or multiple loads).
CALC_WORDS = {
    "a",
    "an",
    "the",
    "my",
    "this",
    "it",
    "its",
    "of",
    "is",
    "was",
    "at",
    "in",
    "on",
    "over",
    "and",
    "with",
    "for",
    "during",
    "by",
    "from",
    "if",
    "uses",
    "used",
    "use",
    "consume",
    "consumed",
    "consumes",
    "consumption",
    "did",
    "does",
    "do",
    "will",
    "would",
    "run",
    "runs",
    "running",
    "ran",
    "how",
    "much",
    "many",
    "what",
    "find",
    "calculate",
    "estimate",
    "total",
    "input",
    "output",
    "constant",
    "steady",
    "average",
    "pump",
    "motor",
    "fan",
    "heater",
    "cooler",
    "chiller",
    "cooling",
    "machine",
    "load",
    "equipment",
    "system",
    "device",
    "draws",
    "draw",
    "drawing",
    "rated",
    "rating",
    "removes",
    "removing",
    "removed",
    "delivers",
    "supplied",
    "thermal",
    "heat",
    "removal",
    "electrical",
    "electric",
    "power",
    "electricity",
    "energy",
    "kwh",
    "cop",
}
REFERENCE_TOPICS = (
    (
        r"(?:convert|calculate|compute|formula|relationship)",
        r"(?:kwh|electrical energy)",
        "energy.md",
    ),
    (
        r"(?:coefficient of performance|\bcop\b)",
        r"(?:what|mean|define)",
        "heat-removal.md",
    ),
    (
        r"(?:heat removal|thermal power)",
        r"(?:differ|difference|compare)",
        "heat-removal.md",
    ),
)
REFERENCE_WORDS = CALC_WORDS | {
    "i",
    "we",
    "you",
    "to",
    "convert",
    "compute",
    "formula",
    "relationship",
    "between",
    "kw",
    "kilowatts",
    "minutes",
    "hours",
    "into",
    "changing",
    "varying",
    "variable",
    "loads",
    "time",
    "apply",
    "when",
    "across",
    "intervals",
    "coefficient",
    "performance",
    "mean",
    "means",
    "define",
    "definition",
    "differ",
    "differs",
    "difference",
    "compare",
    "versus",
    "cooling",
}


def answer(question):
    q = question.lower().replace("−", "-")
    q = re.sub(r"\bhalf an hour\b", "30 minutes", q)
    if re.fullmatch(
        r"\s*what is the (?:cop|coefficient of performance) of "
        r"(?:my|this|the) (?:cooler|chiller|heat pump)\s*\??\s*",
        q,
    ):
        return (
            "Please clarify the measured heat removal power and electrical input power "
            "at the same operating point, or supply the manufacturer's COP for that point."
        )
    # Methods and definitions have no equipment-specific numeric result.
    words = set(re.findall(r"[a-z0-9]+", q))
    if words <= REFERENCE_WORDS:
        for cue, target, filename in REFERENCE_TOPICS:
            if re.search(cue, q) and re.search(target, q):
                passage = lookup(question)
                if f"(notes/{filename})" in passage:
                    return passage
    if not ENERGY_REQUEST.search(q) or re.search(
        r"\b(?:thermal energy|thermal kwh|kwh (?:thermal|of heat)|heat energy)\b", q
    ):
        return "No supporting note found."

    remainder = QUANTITY.sub(" ", q)
    if (
        re.search(r"[^a-z\s.,?!]", remainder)
        or not set(re.findall(r"[a-z]+", remainder)) <= CALC_WORDS
    ):
        return "No supporting note found."
    # The equipment name alone says nothing about which power was measured.
    thermal = bool(
        re.search(
            r"\b(?:heat|thermal|removes|removing|removed)\b",
            re.sub(r"\bheat pump\b", "pump", q),
        )
    )
    electric = bool(
        re.search(
            r"\b(?:draws?|drawing|input power|electrical load|electric load|electrical input)\b|"
            r"\b(?:kw|kilowatts?|watts?|w)\s+(?:of )?(?:electricity|electrical|electric)\b",
            q,
        )
    )
    return calculate_question(q, thermal, electric)


def calculate_question(q, thermal, electric):
    inputs = {}
    for match in QUANTITY.finditer(q):
        unit = match["unit"] or "cop"
        value = float(match["number"] or match["ratio"])
        if unit == "cop":
            field = "COP"
        elif unit.startswith(("h", "min")):
            field = "duration"
            if unit.startswith("h"):
                value *= 60
        else:
            field = "power"
            if unit.startswith("w"):
                value /= 1000
        if field in inputs:
            return (
                f"Please clarify the {field} for one constant-load interval at a time."
            )
        if not math.isfinite(value) or value < 0 or (field == "COP" and value == 0):
            return f"Please clarify the {field}. Supply a finite " + (
                "positive COP." if field == "COP" else "nonnegative value."
            )
        inputs[field] = value

    missing = []
    if "power" not in inputs:
        missing.append(
            "the heat removal power in kW"
            if thermal
            else "the electrical input power in kW"
        )
    elif thermal == electric:
        missing.append("whether the stated power is thermal output or electrical input")
    if thermal and "COP" not in inputs:
        missing.append("the cooling coefficient of performance (COP)")
    if "duration" not in inputs:
        missing.append("the operating duration in hours or minutes")
    if missing:
        return "Please clarify " + " and ".join(missing) + "."
    power = inputs["power"]
    if thermal:
        power /= inputs["COP"]
    try:
        report = energy_report(power, inputs["duration"])
    except ValueError:
        return "Please clarify the input magnitudes. The estimate exceeds the numeric range."
    if thermal:
        report += (
            f"\n\nElectrical input = {inputs['power']:g} kW thermal / COP "
            f"{inputs['COP']:g} = {power:g} kW. [Heat removal](notes/heat-removal.md)"
        )
    return report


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
