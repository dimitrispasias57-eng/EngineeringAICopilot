"""Loopback HTTP interface for cited answers and downloadable reports."""

from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field

from copilot import NOTES, answer
from model_router import NOTE_FILES, model_answer

app = FastAPI(title="Engineering AI Copilot", version="0.1.0")


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=2000, pattern=r"\S")
    engine: Literal["rules", "model"] = "rules"


def respond(request):
    if request.engine == "rules":
        return answer(request.question)
    try:
        return model_answer(request.question)[1]
    except RuntimeError as exc:
        raise HTTPException(503, "Local model is unavailable.") from exc


@app.post("/ask")
def ask(request: Question):
    result = respond(request)
    action = (
        "clarify"
        if result.startswith("Please clarify")
        else "unsupported"
        if result == "No supporting note found."
        else "calculate"
        if result.startswith("# Electrical energy estimate")
        else "note"
    )
    return {"action": action, "engine": request.engine, "answer": result}


@app.post("/report", response_class=PlainTextResponse)
def report(request: Question):
    result = respond(request)
    quoted = "\n".join("> " + line for line in request.question.splitlines())
    return PlainTextResponse(
        f"# Engineering question\n\n{quoted}\n\n{result}\n",
        media_type="text/markdown",
        headers={"Content-Disposition": 'attachment; filename="engineering-report.md"'},
    )


@app.get("/notes/{filename}", response_class=PlainTextResponse)
def note(filename: str):
    if filename not in NOTE_FILES.values():
        raise HTTPException(404, "Unknown note.")
    return (NOTES / filename).read_text(encoding="utf-8")
