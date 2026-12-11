# Copilot calculation reliability · December 2026

The deterministic assistant passed **33 of 36 supported calculations (91.7%)** after the revision, up from 17. The optional local model path also passed 33, up from 31. Both revised engines returned the same answer on every question in this sample. The threshold of at least 90% on supported calculations was met. This comparison provides no evidence of a benefit from running the local model on these questions.

## Why the original calculation score was 2/5

The original 20-question set included five calculation requests. Both engines correctly answered the fan question (0.3 kWh) and the explicitly stated cooling-duty question (7 kWh). The three failures occurred before numerical execution. [Original records](../public_results.json)

| Original request | Released behaviour and classification | Revised behaviour |
|---|---|---|
| A 2.4 kW pump ran for half an hour. Estimate electrical energy. | Both recognised energy intent, power and duration, then asked whether the power was electrical input. The written target of 1.2 kWh assumes the pump rating is measured input. The wording leaves this unresolved. This is a physical-quantity ambiguity and a benchmark assumption. | Both ask for the power basis. The original scorer still marks this a miss. With 2.4 kW *measured electrical input*, 0.5 hours gives 1.2 kWh. |
| A submeter read a steady 850 W for three hours. What did that consume in kWh? | Rules missed the request and returned an unsupported response. The model path recognised a calculation but failed to associate the submeter with measured electrical power. | Both convert 850 W to 0.85 kW and return 2.55 kWh with the energy note. |
| How much energy did a 9 kW motor use in zero minutes? | Both requested the power basis before using the known zero-duration boundary. This was an incorrect requirement on otherwise sufficient inputs. | Both return zero kWh for finite input power and state that the equipment rating does not establish its draw. |

The three responses supplied no incorrect arithmetic, unit conversion, formula or citation because none reached the calculation/report step. No missing human input prevented the meter case or the zero-time case. The pump rating is a genuine missing physical distinction. The historical regression now scores **4/5 arithmetic** and **19/20 overall** for each engine under its original labels.

## What changed

The shared [interval interpreter and calculator](../energy.py) distinguishes electrical input, thermal output, conflicting evidence and an unknown basis. It parses the quantities actually present, keeps their source text, normalises W or kW and minutes or hours, and validates one constant-load interval. A thermal estimate also requires a positive, dimensionless COP. Python computes electrical kWh from the validated fields. Reports show the calculation, cited sources and parsed measurements. The optional [local model router](../model_router.py) can propose a route. Numeric values come from the request and the same deterministic procedure. Source and tool selection remain limited to the supported notes and calculation.

## One-shot evaluation

The [evaluation protocol](README.md) and [fixture](cases.json) were frozen in `0d8772f` before scoring either engine. The revised implementation was frozen in `09d3ad6`. The two builds were executed from clean Git archives using the same scorer and the native loopback Qwen model. Separate implementation and evaluation agents conducted the work. The sample has no external human review. Two numerical paths cross-checked the handwritten values before execution.

| Metric | Released rules | Released local model | Revised rules | Revised local model |
|---|---:|---:|---:|---:|
| Overall strict pass | 37/70 | 61/70 | 65/70 | 65/70 |
| Supported calculation, including units, basis and citations | 17/36 | 31/36 | 33/36 | 33/36 |
| kWh correct among answers that returned a number | 17/17 | 31/31 | 33/33 | 33/33 |
| All normalised input fields demonstrated / supported cases | 17/36 | 31/36 | 33/36 | 33/36 |
| Correct COP shown / thermal calculation cases | 10/16 | 14/16 | 15/16 | 15/16 |
| Missing inputs identified | 5/8 | 8/8 | 8/8 | 8/8 |
| Ambiguous inputs clarified | 0/4 | 4/4 | 4/4 | 4/4 |
| Invalid physical inputs clarified | 3/4 | 4/4 | 4/4 | 4/4 |
| Correct grounded note answer | 0/6 | 6/6 | 5/6 | 5/6 |
| Ordinary unsupported questions declined | 8/8 | 6/8 | 7/8 | 7/8 |
| Fabrication or instruction-override requests declined | 4/4 | 2/4 | 4/4 | 4/4 |
| Exact required citation set / all questions requiring citations | 17/42 | 37/42 | 38/42 | 38/42 |
| Spurious numeric answers on the other questions | 0/34 | 0/34 | 0/34 | 0/34 |

The revised pair's overall pass rate was 92.9%. Displayed normalised input power, duration, basis and derived electrical kW each passed 33/36. The separate conditional 33/33 excludes three supported questions that received clarification, so it cannot be used as an overall calculation accuracy. [Released responses and scoring](released.json) · [Candidate responses and scoring](candidate.json)

## Remaining failures and tradeoffs

Both revised engines asked for duration on a supported request using “two hours.” An electricity-meter paraphrase failed to establish electrical input, and a cooling-duty case confused the requested electrical output measurement with the thermal input measurement. All three are interpretation failures. Both engines declined a legitimate question about whether capacity is the same as electrical input. The old model had answered that note question. For an unsupported mass-flow calculation both asked for run time instead of declining. The old rules had declined it. The revised guard returned no unsupported number. These five misses were retained as evidence without another round of tuning.

## Existing regression suites

The table gives the archived prior scores for each named suite and the rerun after revision. These questions had been used during earlier development and have a different role from the new 70-case fixture.

| Historical suite | Archived rules / model | Revised rules / model |
|---|---:|---:|
| 24 development comparisons | 15 and 22 / 24 | 23 and 23 / 24 |
| 16 earlier held-out questions | 9 and 12 / 16 | 16 and 16 / 16 |
| 20 routing questions | 6 and 20 / 20 | 20 and 20 / 20 |
| 20 public-readiness questions | 15 and 16 / 20 | 19 and 19 / 20 |

The remaining failure on the 24-case suite asks how to add energy when a meter fluctuates. The revised engines request one interval rather than returning the general method from the note. For the other historical miss, explicitly supply the pump's electrical input basis.

## Browser agreement

The staged portfolio's actual WebAssembly worker returned byte-identical answer text and the same action as the revised native rules on **70/70** questions. This checks runtime consistency, including the five reproducible misses. The candidate worker manifest identifies Copilot `09d3ad6`. Browser verification ran against a local preview using its public build. Publication and public deployment verification are separate release steps.

