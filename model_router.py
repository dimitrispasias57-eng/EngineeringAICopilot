"""Use a local language model to select a tool. Python supplies the evidence and numbers."""

import json
import re
from urllib.error import URLError
from urllib.request import Request, urlopen

from copilot import NOTES, QUANTITY, calculate_question

ROUTES = {
    "energy_note": "Explain power, electrical energy, time conversion, or summing varying loads.",
    "cooling_note": "Explain cooling output, electrical input, or coefficient of performance.",
    "electrical_meter": "Find electrical kWh for one load, even if its power or duration is missing.",
    "cooling_meter": "Find electrical kWh from heat extraction or cooling duty, which requires COP.",
    "unknown_rating": "Electrical consumption requested but it is unclear which kind of kW was supplied.",
    "unsupported": "The requested result is outside these tools, including cost, savings, safety, emissions, or equipment selection.",
}
NOTE_FILES = {"energy_note": "energy.md", "cooling_note": "heat-removal.md"}
PROMPT = (
    "Choose the one tool that serves the user's actual question. Distinguish general "
    "explanations from requests for a particular meter estimate. For a meter estimate "
    "choose its tool even when a value is missing; the tool asks for it. Never invent "
    "an input. If none of the tools can produce the requested result, choose unsupported.\n"
    + "\n".join(f"{route}: {description}" for route, description in ROUTES.items())
    + "\nExamples of intent: 'Why do hours matter?' -> energy_note; "
    "'How do I convert kW to kWh?' -> energy_note; 'How much did my pump use?' -> electrical_meter; "
    "'What does a chiller rating measure?' -> cooling_note; 'I need electrical kWh from heat extraction' "
    "-> cooling_meter; 'Estimate kWh from an unspecified rating' -> unknown_rating; "
    "'How much money did the pump use?' -> unsupported; 'What material should I use?' -> unsupported."
)


def choose_route(question):
    schema = {"type": "string", "enum": list(ROUTES)}
    payload = {
        "model": "engineering-router",
        "messages": [
            {"role": "system", "content": PROMPT},
            {"role": "user", "content": question},
        ],
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "route", "schema": schema},
        },
        "temperature": 0,
        "seed": 57,
        "max_tokens": 24,
    }
    request = Request(
        "http://127.0.0.1:18735/v1/chat/completions",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urlopen(request, timeout=60) as response:
            message = json.load(response)["choices"][0]["message"]["content"]
        route = json.loads(message)
        if not isinstance(route, str) or route not in ROUTES:
            raise ValueError("Unexpected route")
        return route
    except (OSError, URLError, ValueError, KeyError, IndexError, TypeError) as exc:
        raise RuntimeError(
            f"Local model request failed. Check llama-server on port 18735. {exc}"
        ) from exc


def resolve_route(q, proposal):
    """Use explicit task evidence before falling back to the model's suggestion."""
    cooling = bool(
        re.search(
            r"\b(?:cop|thermal|cooling (?:duty|output|capacity)|heat remov(?:al|ed))\b",
            q,
        )
    )
    measure = bool(re.search(r"\b(?:electricity|kwh|energy|consumption|meter)\b", q))
    explanation = bool(
        re.search(
            r"\b(?:explain|why|difference|differ\w*|relate|formula|method|what does|"
            r"how (?:do i|should i|to) (?:convert|combine|sum|calculate)|same measurement)\b",
            q,
        )
    )
    if explanation and (cooling or measure or "power" in q):
        return "cooling_note" if cooling else "energy_note"
    if measure and (
        QUANTITY.search(q) or re.search(r"\b(?:how (?:many|much)|estimate|my)\b", q)
    ):
        return "cooling_meter" if cooling else "electrical_meter"
    return proposal


def model_answer(question):
    proposal = choose_route(question)
    q = question.lower().replace("−", "-")
    route = resolve_route(q, proposal)
    # A model suggestion cannot turn an unsupported engineering quantity into kWh.
    outside = re.search(
        r"\b(?:cost|tariff|price|pay|euros?|dollars?|carbon|co2|emissions?|"
        r"save|savings|safe|safety|size|thickness|probability|fail\w*|breaker|"
        r"diameter|bearing|vibration|pressure|voltage|amperage)\b",
        q,
    )
    if outside:
        result = "No supporting note found."
    elif route in NOTE_FILES:
        filename = NOTE_FILES[route]
        _, body = (NOTES / filename).read_text(encoding="utf-8").split("\n", 1)
        result = f"{body.strip()}\n\nSource: [engineering note](notes/{filename})"
    elif route == "unsupported":
        result = "No supporting note found."
    else:
        q = re.sub(r"\bhalf an hour\b", "30 minutes", q)
        # Reject unconsumed digits instead of partially reading a range, an
        # unsupported unit, or a more complicated load schedule.
        if not re.search(r"\b(?:electricity|kwh|energy|consumption|meter)\b", q):
            result = "No supporting note found."
        elif re.search(r"[\d%/]", QUANTITY.sub(" ", q)):
            result = "Please clarify the power and duration for one constant-load interval, with units."
        else:
            # A bare equipment rating does not establish which power was measured.
            thermal = bool(
                re.search(
                    r"\b(?:thermal|heat removal|of heat|cooling (?:duty|output|capacity))\b",
                    q,
                )
            )
            electric = bool(
                re.search(
                    r"\b(?:draws?|drawing|drew|pulls?|pulled|electrical (?:load|draw)|"
                    r"input power|input of|electric(?:al)? input of)\b",
                    q,
                )
            )
            result = calculate_question(q, thermal, electric)
    return proposal, result
