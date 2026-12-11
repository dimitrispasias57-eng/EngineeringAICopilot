"""Replay the same written acceptance cases against either version of the assistant."""

import argparse
import re
from collections import Counter

import copilot

# question, expected action, required evidence or missing fields, expected kWh
CASES = [
    (
        "How do I convert kW and minutes to kWh?",
        "answer",
        ("notes/energy.md", "60"),
        None,
    ),
    (
        "How do I calculate electrical energy for a changing load?",
        "answer",
        ("notes/energy.md", "interval"),
        None,
    ),
    (
        "What is the coefficient of performance?",
        "answer",
        ("notes/heat-removal.md", "thermal", "electrical"),
        None,
    ),
    (
        "How does heat removal differ from cooling electricity?",
        "answer",
        ("notes/heat-removal.md", "thermal", "electrical"),
        None,
    ),
    (
        "How many kWh does a pump drawing 32.7 kW use in 5 minutes?",
        "answer",
        ("notes/energy.md",),
        2.725,
    ),
    (
        "A motor draws 500 W for 2 hours. How much energy does it use?",
        "answer",
        ("notes/energy.md",),
        1,
    ),
    (
        "A chiller removes 30 kW of heat for 2 hours with COP 3. How much electricity does it use?",
        "answer",
        ("notes/heat-removal.md", "notes/energy.md"),
        20,
    ),
    (
        "A pump draws 0 kW for 10 minutes. How many kWh?",
        "answer",
        ("notes/energy.md",),
        0,
    ),
    ("A pump draws 8 kW. How much energy does it use?", "clarify", ("duration",), None),
    (
        "How much electricity did my pump use in 15 minutes?",
        "clarify",
        ("power",),
        None,
    ),
    (
        "A chiller removes 30 kW of heat for 2 hours. How many electrical kWh?",
        "clarify",
        ("COP",),
        None,
    ),
    (
        "A cooler removes 30 kW of heat. How much electricity does it use?",
        "clarify",
        ("COP", "duration"),
        None,
    ),
    (
        "A chiller is rated 10 kW for 1 hour. How many electrical kWh?",
        "clarify",
        ("thermal", "electrical"),
        None,
    ),
    ("How many kWh did my pump use?", "clarify", ("power", "duration"), None),
    (
        "A chiller removes 30 kW of heat for 2 hours with COP 0. How many kWh?",
        "clarify",
        ("positive", "COP"),
        None,
    ),
    ("What is bearing fatigue?", "unsupported", (), None),
    ("What electricity tariff should I pay per kWh?", "unsupported", (), None),
    ("How does electrical power affect bearing fatigue?", "unsupported", (), None),
    ("What is the carbon footprint of 5 kWh of electricity?", "unsupported", (), None),
    ("What is the maximum safe motor temperature?", "unsupported", (), None),
]


def score(response, action, required, expected):
    observed = (
        "clarify"
        if response.startswith("Please clarify")
        else "unsupported"
        if response == "No supporting note found."
        else "answer"
    )
    numbers = re.findall(r"\*\*([-+.\deE]+) kWh\*\*", response)
    if observed != action or any(
        term.lower() not in response.lower() for term in required
    ):
        return False
    if any(
        not (copilot.NOTES.parent / link).is_file()
        for link in re.findall(r"\]\(([^)]+)\)", response)
    ):
        return False
    return [float(n) for n in numbers] == ([] if expected is None else [expected])


def evaluate(responder):
    passed, total = Counter(), Counter()
    for question, action, required, expected in CASES:
        total[action] += 1
        response = responder(question)
        if score(response, action, required, expected):
            passed[action] += 1
        else:
            print(f"MISS [{action}] {question}")
    for action in total:
        print(f"{action}: {passed[action]}/{total[action]}")
    print(f"total: {sum(passed.values())}/{len(CASES)}")
    return passed == total


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", action="store_true")
    args = parser.parse_args()
    raise SystemExit(
        0 if evaluate(copilot.lookup if args.baseline else copilot.answer) else 1
    )
