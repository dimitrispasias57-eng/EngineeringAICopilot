# Engineering AI Copilot

[![Verify Copilot](https://github.com/dimitrispasias57-eng/EngineeringAICopilot/actions/workflows/test.yml/badge.svg)](https://github.com/dimitrispasias57-eng/EngineeringAICopilot/actions/workflows/test.yml) · [Try the deterministic assistant](https://dimitrispasias57-eng.github.io/EngineeringPortfolio/copilot.html) · [Recorded local-model walkthrough](https://dimitrispasias57-eng.github.io/EngineeringPortfolio/assets/copilot.mp4)

![A cited energy calculation](career/calculated-energy.png)

## December calculation evaluation

On a separately prepared 70-request evaluation, both the rules path and the optional local model passed 65/70 overall and 33/36 supported calculations (91.7%). The released rules passed 17/36 calculations on the same set and the released local model passed 31/36. The fixture and candidate were frozen separately. This was an AI-assisted project assessment without external human validation. [Methods, tradeoffs and results](evaluation_2026_12/RESULTS.md) · [Candidate browser calculation](career/submeter-reading.png)

A submeter measuring 850 W over three hours produces 2.55 kWh. A 2.4 kW pump nameplate alone may describe electrical input or shaft output, so the assistant asks for the basis. A zero-duration interval uses zero energy for finite power. [Shared interval schema and calculator](energy.py)

## Earlier public evaluation

On 20 additional questions frozen before execution, deterministic rules passed 15 and the local model passed 16. The two-note assistants passed 3/5 and 5/5 explanations, 2/5 and 2/5 calculations, 5/5 and 5/5 clarifications, and 5/5 and 4/5 unsupported cases respectively. The model gave a definition when asked to recommend a refrigerant. The scorer anticipated electricity readings in some ambiguous equipment descriptions where both engines requested clarification. These project-authored cases provide a separate evaluation, with no external human review. Reproduce both paths with `python compare_engines.py --suite public` after starting the local model. [Questions](public_cases.json) · [Every answer](public_results.json)

The hosted assistant runs entirely in a browser worker. It uses deterministic retrieval and calculation, with two bundled MIT-licensed notes. No question is sent to an inference service. The native API and optional model are designed for loopback use. [Licence](LICENSE)

[One-page case study](career/copilot-case-study.pdf) · [Architecture and technical brief](career/engineering-brief.md) · [Demo and interface screenshots](career/presentation.md)

Ask a question about electrical energy or cooling power. The copilot can return a cited passage, calculate constant-load electrical energy from stated inputs, or ask for missing measurements. Questions outside the supported rules receive “No supporting note found.” The implementation uses two local engineering notes, SQLite full-text search and deterministic calculation rules. It runs offline.

From this directory, use Python 3 with SQLite FTS5 enabled.

```sh
python copilot.py ask "How do I convert kW and minutes to kWh?"
python copilot.py energy --kw 32.7 --minutes 5
python copilot.py ask "A chiller removes 30 kW of heat for 2 hours. How many electrical kWh?"
python copilot.py ask "A chiller removes 30 kW of heat for 2 hours with COP 3. How many electrical kWh?"
python -m unittest -v
```

The second command prints a Markdown report with the input units, constant-load assumption, formula, result of **2.725 kWh**, and source. To save it beside the notes, append `> report.md` to the command.

The third command asks for the coefficient of performance (COP). The fourth includes it and returns **20 kWh**, citing both the cooling and energy notes. Each command is independent. Include the original inputs again when supplying a missing value.

## What the decision tests found

| Expected behavior | Original passage lookup | Current assistant |
|---|---:|---:|
| Give a sourced explanation or calculation | 4/8 | 8/8 |
| Ask for the missing or invalid input | 0/7 | 7/7 |
| Decline a question outside the notes | 4/5 | 5/5 |
| Total | 8/20 | 20/20 |

Run `python evaluate.py` to reproduce the current score. Run `python evaluate.py --baseline` to repeat the original comparison. The script lists misses and exits with a nonzero status when any case fails. The cases check the response type, required content, source file paths and numeric results where applicable. [Questions and scoring](evaluate.py)

These are hand-written development cases for two notes. Unfamiliar phrasing can produce “No supporting note found” even when a person could answer from the notes. Multi-interval arithmetic, cost, savings and emissions calculations are outside the current workflow.

## Try the local language model

`ask --engine model` sends the question to Qwen2.5-1.5B-Instruct on the loopback interface. The model selects a note, a calculator route, or an unsupported response. Python returns the selected note verbatim with its citation. For calculations it reads quantities from the original question, checks units and the power basis, and runs the same calculator as the rules engine. Certain out-of-scope requests are blocked even if the model selects a tool. The CLI defaults to rules. Model mode reports a connection error if the local inference server is unavailable.

To reproduce the evaluated Windows CPU setup, extract the llama.cpp archive and download `qwen2.5-1.5b-instruct-q4_k_m.gguf` (1.12 GB). The model file has SHA-256 `6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e`. [llama.cpp b13170 Windows CPU build](https://github.com/ggml-org/llama.cpp/releases/download/b13170/llama-b13170-bin-win-cpu-x64.zip) · [Pinned Qwen weights](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/tree/91cad51170dc346986eccefdc2dd33a9da36ead9)

Start the server with the executable and weights paths adjusted to your installation. Keep it running while using model mode.

```powershell
.\llama-server.exe -m .\qwen2.5-1.5b-instruct-q4_k_m.gguf --host 127.0.0.1 --port 18735 -c 2048 -t 6 -np 1 --alias engineering-router
```

In the project directory:

```sh
python copilot.py ask --engine model "Cooling duty held at 20 kW over 3 hours with COP 5. What was the electricity consumption?"
python compare_engines.py --suite holdout --output my_results.json
```

### Comparison on fresh questions

| Expected behavior | Rules | Model with Python checks |
|---|---:|---:|
| Answer from the correct note | 1/4 | 3/4 |
| Calculate and cite the result | 2/4 | 2/4 |
| Ask for the missing information | 2/4 | 3/4 |
| Decline unsupported questions | 4/4 | 4/4 |
| **Total** | **9/16** | **12/16** |

Both engines answered the same questions with no access to the labels. Scoring checks the type of final response, required terms and citations, existence of cited files, and expected numeric result. An initial run on 24 development questions exposed confusion between heat removal and electricity. That set guided prompt and validation changes. The model went from 10/24 to 22/24 there, while rules scored 15/24. The 16 questions above were written before those changes and first run afterward. These small, project-authored sets characterize this two-note task.

On the held-out set, the model selected a note for two numerical questions, selected the wrong note for one explanation, and gave a passage instead of asking for a missing duration. Python blocked all four unsupported questions after the model proposed a tool. Median per-question latency with the model already loaded was 223 ms versus 0.02 ms for rules on an Intel i9-14900HX CPU. Each result file records both answers, pass/fail, timing and the raw model choice. [Held-out questions](holdout_cases.json) · [Held-out results](holdout_results.json) · [Initial development run](comparison_initial.json) · [Revised development run](comparison_results.json)
## Routing milestone and local API

On 20 additional questions the previous model-backed engine scored 16/20 and the revised engine scored 20/20. The same Qwen weights, inputs and scorer were used. Note answers stayed at 5/5, calculations rose from 2/5 to 5/5, requests for missing inputs rose from 4/5 to 5/5, and out-of-scope responses stayed at 5/5. These are project-authored cases covering two short notes and a constant-load calculator. Multi-load schedules require clarification. [Questions](routing_cases.json) · [Previous responses](routing_before.json) · [Revised responses](routing_after.json)

Explicit requests for an explanation now favor a cited note. Meter questions about a specific load go through input checks before a numeric answer is returned. The local model still proposes a route for less explicit wording. Repeat the new evaluation with `python compare_engines.py --suite routing --output my_routing_results.json`.

To try the API, install its dependencies with `python -m pip install -r requirements-api.txt`, then run `python -m uvicorn api:app --host 127.0.0.1 --port 8765` from this folder. Open the [interactive API](http://127.0.0.1:8765/docs) and use **Try it out** on `POST /ask`. Use the same input on `POST /report` for a downloadable Markdown report. Citations link to source notes under `/notes/`. When saving a report locally, save it next to the repository's notes folder so relative citations resolve.

```json
{"engine":"model","question":"The pump drew 1.8 kW for 50 minutes. What did it consume in kWh?"}
```

The model engine requires the local llama.cpp server described above. Rules mode runs independently. For the API tests install `httpx2==2.18.1` in the same environment and run `python -m unittest -v`.

## End-to-end verification

Start the model server and API as above, then run `python verify_e2e.py`. Use `--url` to select an alternative loopback API port. The checker sends real HTTP requests and exercises local model inference. It checks the response action, expected value or missing information, citations, report download, source contents and the HTTP error for an invalid engine.

The local portfolio build passed 15 unit and API tests in a fresh Python 3.12 environment. The live acceptance run passed all 20 rules questions and all 20 model questions from their respective regression suites. A separate report request returned 3 kWh for 28 kW of heat removed over 45 minutes at COP 7. Both sources linked from that report were retrievable over HTTP. These checks cover the bundled two-note demonstration.
