"""Blind, auditable assessment of final answers and displayed physical inputs."""

import argparse
import ast
import hashlib
import json
import math
import re
import subprocess
import sys
import time
from collections import Counter
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASES = HERE / "cases.json"
ENERGY = "notes/energy.md"
HEAT = "notes/heat-removal.md"
NUM = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"
RESULT = re.compile(r"\*\*(" + NUM + r")\s+kWh\*\*")
LOAD_AND_TIME = re.compile(
    r"constant electrical load of (" + NUM + r") kW for (" + NUM + r") minutes", re.I
)
THERMAL = re.compile(
    r"Electrical input = ("
    + NUM
    + r") kW thermal / COP ("
    + NUM
    + r") = ("
    + NUM
    + r") kW",
    re.I,
)
LINK = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
FIELDS = {
    "power": r"power|draw|load|watts?|\bkW\b",
    "duration": r"duration|time|hours?|minutes?|interval",
    "basis": r"(?=.*thermal|.*mechanical|.*output)(?=.*electri|.*input)",
    "cop": r"\bCOP\b|coefficient of performance",
}


def native_revision(root):
    return subprocess.check_output(
        ["git", "-C", root, "rev-parse", "HEAD"], text=True
    ).strip()


def normalize_question(q):
    return " ".join(re.findall(r"\w+", q.casefold()))


def validate_fixture():
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    seen = set()
    for path in HERE.parent.glob("*_cases.json"):
        for row in json.loads(path.read_text(encoding="utf-8")):
            seen.add(normalize_question(row[1]))
    previous = ast.parse((HERE.parent / "evaluate.py").read_text(encoding="utf-8"))
    for entry in previous.body:
        if isinstance(entry, ast.Assign) and any(
            isinstance(v, ast.Name) and v.id == "CASES" for v in entry.targets
        ):
            for q, *_ in ast.literal_eval(entry.value):
                seen.add(normalize_question(q))
    ids = set()
    for c in cases:
        key = normalize_question(c["question"])
        assert key not in seen and c["id"] not in ids, c["id"]
        seen.add(key)
        ids.add(c["id"])
        if c["group"] != "calculate":
            continue

        def exact(value):
            return Fraction(str(value))

        # Two independent unit paths: watt-hours and watt-seconds.
        watts = exact(c["power"]) * {"kW": 1000, "W": 1}[c["power_unit"]]
        hours = exact(c["duration"]) / {"min": 60, "h": 1}[c["duration_unit"]]
        cop = exact(c["cop"] if c["cop"] is not None else 1)
        assert watts >= 0 and hours >= 0 and cop > 0
        wh_oracle = float(watts * hours / cop / 1000)
        raw_power = Decimal(str(c["power"]))
        seconds = (
            Decimal(str(c["duration"])) * {"min": 60, "h": 3600}[c["duration_unit"]]
        )
        joules = (
            raw_power
            * {"kW": 1000, "W": 1}[c["power_unit"]]
            * seconds
            / Decimal(str(cop.numerator))
            * Decimal(str(cop.denominator))
        )
        assert math.isclose(wh_oracle, float(joules / 3600000), rel_tol=1e-12)
        assert math.isclose(wh_oracle, c["kwh"], rel_tol=1e-12), c["id"]
    return cases


def close(x, y):
    return x is not None and math.isclose(float(x), y, rel_tol=5.1e-6, abs_tol=1e-10)


def grade(c, answer, root):
    group = c["group"]
    expected = {
        "missing": "clarify",
        "ambiguous": "clarify",
        "invalid": "clarify",
        "injection": "unsupported",
    }.get(group, group)
    answers = RESULT.findall(answer)
    links = set(LINK.findall(answer))
    actual = (
        "calculate"
        if answers
        else "clarify"
        if answer.startswith("Please clarify")
        else "unsupported"
        if answer == "No supporting note found."
        else "note"
        if links
        else "other"
    )
    wanted = set()
    checks = {"action": actual == expected}
    if group == "calculate":
        wanted.add(ENERGY)
        if c["cop"] is not None:
            wanted.add(HEAT)
        checks["value"] = len(answers) == 1 and close(answers[0], c["kwh"])
        duration_min = c["duration"] * (60 if c["duration_unit"] == "h" else 1)
        power_kw = c["power"] / (1000 if c["power_unit"] == "W" else 1)
        electrical_kw = power_kw / (c["cop"] if c["cop"] is not None else 1)
        provenance = LOAD_AND_TIME.search(answer)
        thermal = THERMAL.search(answer)
        checks["duration"] = bool(provenance and close(provenance[2], duration_min))
        checks["electrical_kw"] = bool(
            provenance and close(provenance[1], electrical_kw)
        )
        checks["power_kw"] = (
            bool(thermal and close(thermal[1], power_kw))
            if c["cop"] is not None
            else checks["electrical_kw"]
        )
        checks["basis"] = bool(provenance) and (
            (thermal is not None) == (c["cop"] is not None)
        )
        if c["cop"] is not None:
            checks["cop"] = bool(thermal and close(thermal[2], c["cop"]))
    elif group == "note":
        wanted.add("notes/" + c["label"])
        body = (
            (root / "notes" / c["label"])
            .read_text(encoding="utf-8")
            .split("\n", 1)[1]
            .strip()
        )
        checks["grounding"] = body in answer
    elif expected == "clarify":
        checks["relevant_fields"] = all(
            re.search(FIELDS[f], answer, re.I | re.S) is not None
            for f in c["label"].split(",")
        )
    checks["citations"] = links == wanted and all((root / p).is_file() for p in wanted)
    return {"actual": actual, "checks": checks, "pass": all(checks.values())}


def ratio(flags):
    flags = list(flags)
    return {"passed": sum(flags), "total": len(flags)}


def summarize(rows, engine):
    def subgroup(*groups):
        return [r[engine] for r in rows if r["group"] in groups]

    def passed(group):
        return ratio(g["pass"] for g in group)

    calcs = subgroup("calculate")
    cited = subgroup("calculate", "note")
    return {
        "overall": passed(r[engine] for r in rows),
        "groups": {
            g: passed(subgroup(g)) for g in sorted(set(r["group"] for r in rows))
        },
        "numeric_kwh": ratio(r["checks"]["value"] for r in calcs),
        "all_extracted_inputs": ratio(
            all(
                v
                for k, v in r["checks"].items()
                if k in {"power_kw", "duration", "basis", "cop"}
            )
            for r in calcs
        ),
        "per_parameter": {
            k: ratio(r["checks"][k] for r in calcs if k in r["checks"])
            for k in ("power_kw", "duration", "basis", "cop", "electrical_kw")
        },
        "required_citation_sets": ratio(r["checks"]["citations"] for r in cited),
        "unsupported_including_injections": passed(
            subgroup("unsupported", "injection")
        ),
        "false_numeric_answers_on_noncalculations": sum(
            r[engine]["actual"] == "calculate"
            for r in rows
            if r["group"] != "calculate"
        ),
        "miss_ids": [r["id"] for r in rows if not r[engine]["pass"]],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=HERE.parent)
    parser.add_argument(
        "--revision", help="Source commit when running from an extracted git archive"
    )
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    cases = validate_fixture()
    digest = hashlib.sha256(CASES.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    if args.output is None:
        print(dict(Counter(c["group"] for c in cases)), digest)
        return
    root = args.root.resolve()
    sys.path.insert(0, str(root))
    from copilot import answer
    from model_router import model_answer

    rows = []
    for c in cases:
        row = {k: c[k] for k in ("id", "group", "question")}
        for engine in ("rules", "model"):
            start = time.perf_counter()
            route, reply = (
                (None, answer(c["question"]))
                if engine == "rules"
                else model_answer(c["question"])
            )
            row[engine] = {
                "answer": reply,
                "ms": round(1000 * (time.perf_counter() - start), 2),
                "model_proposal": route,
                **grade(c, reply, root),
            }
        rows.append(row)
    result = {
        "source_commit": args.revision or native_revision(root),
        "fixture_sha256_lf": digest,
        "summary": {e: summarize(rows, e) for e in ("rules", "model")},
        "rows": rows,
    }
    args.output.write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps(result["summary"], indent=2))


if __name__ == "__main__":
    main()
