# Engineering AI Copilot: who decides when to calculate?

An engineer knows that a chiller removed 30 kW of heat for two hours. How much electricity did it use? The observations fix the heat removed at 60 thermal kWh. Several electrical energy values are still possible. The copilot asks for the coefficient of performance (COP) at that operating point. At a constant COP of 3, the calculation becomes 30 ÷ 3 = 10 kW of electrical input, sustained for two hours: **20 electrical kWh**. [Heat removal note](../notes/heat-removal.md) · [Electrical energy note](../notes/energy.md)

## Architecture

```mermaid
flowchart TD
    U["Engineering question"] --> A["CLI or FastAPI"]
    A --> R["Rules engine: intent patterns"]
    A --> L["Local Qwen: proposes one tool"]
    R --> S["SQLite full-text lookup"]
    S --> N["Cited engineering passage"]
    L --> V["Python checks intent, scope and units"]
    V --> N
    R --> C["Constant-load calculator"]
    V --> C
    C --> E["Energy estimate, arithmetic and sources"]
    C --> M["Request missing or corrected input"]
    V --> X["Unsupported question"]
    R --> X
```

In model mode Qwen2.5-1.5B runs through llama.cpp on the local CPU. Its constrained output names a route. Python reads quantities from the **original question**, determines whether the stated power is thermal or electrical, and checks duration and COP as needed. A bare equipment rating can require clarification even if a number and unit are present. The selected note is returned as a passage from a bundled file. The report endpoint packages the question and result in Markdown. Each request is self-contained. To supply a missing value, repeat the original inputs along with the new measurement. [Model routing](../model_router.py) · [Calculator and rules](../copilot.py) · [HTTP interface](../api.py)

## December reliability study

The interval interpreter now tracks the physical power basis, normalised kW and time, COP when applicable and the measurements provided. The two revised engines met the 90% supported-calculation target on the frozen fixture. Both gave correct numeric reports for 33 of the 36 supported calculations; three received clarification. The older rules declined every ordinary unsupported case, while the revised pair declined seven of eight. [Scoring and all five remaining misses](../evaluation_2026_12/RESULTS.md)

## Earlier routing evaluation

| Expected behavior on the 20-question routing set | Previous model workflow | Revised model workflow |
|---|---:|---:|
| Return the relevant cited explanation | 5/5 | 5/5 |
| Calculate and cite the value | 2/5 | 5/5 |
| Identify missing or ambiguous inputs | 4/5 | 5/5 |
| Decline unsupported requests | 5/5 | 5/5 |

Both versions used the same weights and questions. A 1.8 kW pump running for 50 minutes illustrates one of the improvements. The previous workflow returned the formula. The revision recognized a request about a specific load and returned **1.5 kWh**. The scorer checked the final action, required evidence, source paths and numeric result where applicable. These are project-authored cases covering two notes and one calculator. A new measurement type, unit convention or document collection would need its own evaluation. [Questions](../routing_cases.json) · [Before](../routing_before.json) · [After](../routing_after.json)

## Learning and interview guide

**Why keep a rule-based engine when there is a language model?** It provides a reproducible baseline and a way to serve requests without loading model weights. On an earlier 16-question held-out suite the rules engine passed 9 and the model-plus-checks workflow passed 12. Both solved two of the four calculations. The model helped particularly with phrasings that needed a note. Python's checks blocked all four unsupported requests in model mode. [Held-out responses](../holdout_results.json)

**How do you prevent a persuasive but incorrect calculation?** Check the quantity being asked for and the physical meaning of each input. A thermal kW and an electrical kW have the same dimensions, so dimension checking alone misses the error. A cooling-output estimate needs an operating COP before the calculator can turn heat removed into electrical input. Negative duration or a nonpositive COP needs correction. A request for cost also needs a tariff model beyond these notes.

**What does a citation prove?** The reader can retrieve the exact note and check the formula. A valid link by itself cannot establish that the assistant picked the right formula or applied it correctly. The tests therefore check the chosen action and the result as well as the citation. The end-to-end verifier downloads a report and fetches both cited sources through the running service. [End-to-end verifier](../verify_e2e.py)

**What would you test before expanding the document collection?** Add questions where two documents share equipment terms but apply under different operating conditions. Label both the correct source and any condition that should trigger a clarification. Track wrong numerical answers separately from unnecessary clarifications, since they have different costs to an engineer. The current two-note corpus gives no estimate of performance for that larger task.

**Practice exercise.** Run the chiller question at the top first without COP, then with COP 3. Predict the result if the duration changes to 30 minutes. The expected result is 5 kWh. Finally ask for the electricity bill and check that the assistant declines. Repeat the requests through the report endpoint and inspect the source notes. [Local deployment and verification](../README.md#routing-milestone-and-local-api)
