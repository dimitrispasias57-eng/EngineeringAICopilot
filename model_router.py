"""Use a local language model to select a tool. Python supplies the evidence and numbers."""

import json
import re
from urllib.error import URLError
from urllib.request import Request, urlopen

from copilot import answer, note_answer
from energy import BLOCKED, ENERGY, QUANTITY, UNSUPPORTED, answer_interval, normalize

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
    q = normalize(question)
    if BLOCKED.search(q):
        return proposal, UNSUPPORTED
    # Validated explicit requests take precedence over a probabilistic proposal.
    result = answer(question)
    if result != UNSUPPORTED:
        return proposal, result
    route = resolve_route(q, proposal)
    if (
        route in NOTE_FILES
        and not QUANTITY.search(q)
        and re.search(
            r"\b(?:explain|why|formula|define|meaning|method|differ\w*|relate|how do|same measurement)\b",
            q,
        )
        and re.search(
            r"\b(?:energy|electricity|input power|cooling|heat|load|cop|performance|kwh)\b",
            q,
        )
    ):
        return proposal, note_answer(question, NOTE_FILES[route])
    if route in {
        "electrical_meter",
        "cooling_meter",
        "unknown_rating",
    } and ENERGY.search(q):
        return proposal, answer_interval(q)
    return proposal, UNSUPPORTED
