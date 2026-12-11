"""Verify the running HTTP API, its local model, source links, and report download."""

import argparse
import json
import re
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urljoin
from urllib.request import Request, urlopen

from evaluate import CASES, score


def verify(base):
    base = base.rstrip("/") + "/"
    model_cases = json.loads(Path(__file__).with_name("routing_cases.json").read_text())

    def post(path, payload):
        return urlopen(
            Request(
                urljoin(base, path),
                json.dumps(payload).encode(),
                {"Content-Type": "application/json"},
            ),
            timeout=80,
        )

    for engine, cases in (
        ("rules", [(k, q, r, n) for q, k, r, n in CASES]),
        ("model", model_cases),
    ):
        for kind, question, required, expected in cases:
            action = (
                "calculate"
                if expected is not None
                else "note"
                if kind == "answer"
                else kind
            )
            with post("ask", {"question": question, "engine": engine}) as response:
                body = json.load(response)
            assert body["engine"] == engine and body["action"] == action, (
                engine,
                question,
                body,
            )
            assert score(
                body["answer"],
                "answer" if action in ("note", "calculate") else action,
                required,
                expected,
            ), (question, body)
        print(f"{engine}: {len(cases)} HTTP answers passed")

    with post(
        "report",
        {
            "engine": "model",
            "question": "Cooling duty was 28 kW for 45 minutes with COP 7. What electrical energy was used?",
        },
    ) as response:
        assert response.headers.get_content_type() == "text/markdown"
        assert "attachment" in response.headers["Content-Disposition"]
        report = response.read().decode()
    assert "**3 kWh**" in report
    citations = re.findall(r"\]\((notes/[^)]+)\)", report)
    assert set(citations) == {"notes/energy.md", "notes/heat-removal.md"}
    for path in citations:
        with urlopen(urljoin(base, path), timeout=10) as response:
            assert response.read().decode() == Path(__file__).with_name(
                "notes"
            ).joinpath(Path(path).name).read_text(encoding="utf-8")
    try:
        post("ask", {"engine": "unknown", "question": "example"}).close()
    except HTTPError as exc:
        assert exc.code == 422
    else:
        raise AssertionError("Invalid engine accepted")
    print(
        "Report download, calculated value, both HTTP citations and invalid input passed"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8765")
    verify(parser.parse_args().url)
