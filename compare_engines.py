"""Run both engines on the fixed new cases and preserve every answer."""

import argparse
import json
from collections import Counter
from pathlib import Path
from time import perf_counter

from copilot import answer
from evaluate import score
from model_router import model_answer


def compare(output, suite):
    cases = json.loads(
        Path(__file__).with_name(suite + "_cases.json").read_text(encoding="utf-8")
    )
    counts = Counter()
    rows = []
    for kind, question, required, expected in cases:
        action = "answer" if kind in {"note", "calculate"} else kind
        row = {"kind": kind, "question": question}
        for engine in ("rules", "model"):
            start = perf_counter()
            route, response = (
                model_answer(question)
                if engine == "model"
                else (None, answer(question))
            )
            passed = score(response, action, required, expected)
            row[engine] = {
                "answer": response,
                "pass": passed,
                "ms": round((perf_counter() - start) * 1000, 2),
            }
            if route:
                row[engine]["route"] = route
            counts[kind, engine] += passed
        rows.append(row)
    output.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    for kind, total in Counter(case[0] for case in cases).items():
        print(
            f"{kind}: rules {counts[kind, 'rules']}/{total}, model {counts[kind, 'model']}/{total}"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", choices=["comparison", "holdout", "routing", "public"], default="holdout")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    output = args.output or Path("runs") / (args.suite + "_results.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    compare(output, args.suite)
