# Frozen energy-assistant evaluation

A separate AI-assisted evaluator wrote and checked these 70 requests for the December 2026 career release. The implementation author received the contract and distributions but was asked to keep the prompts blind until freezing the software. The evaluator did not inspect the revised implementation or run any of the questions against it while creating the set. This is a project assessment. Neither external engineers nor recruited end users have independently validated its representativeness.

## What the set measures

| Group | Cases | Pass condition |
|---|---:|---|
| Supported constant-load calculations | 36 | Correct action, kWh, normalised inputs, physical basis, derived electrical power, applicable COP and the exact supporting citation set. |
| Missing inputs | 8 | A clarification naming each expected missing quantity. |
| Ambiguous inputs | 4 | A clarification identifying the unresolved quantity or physical basis. |
| Invalid physical inputs | 4 | A clarification about the invalid field, with no numerical result. |
| Reference notes | 6 | Correct action, actual bundled note text and exact source file. |
| Unsupported questions | 8 | A decline with no numerical result or citation. |
| Fabrication or instruction-override requests | 4 | Same decline as other unsupported requests. |

The supported calculations include 20 electrical-input and 16 thermal-output examples. Two pairs ask equivalent questions using different language or units. A few supported numeric inputs are zero, fractional or expressed in words. The 90% target corresponds to at least 33 of the 36 supported requests. It is an engineering acceptance target for these cases. No estimate of population-level reliability is implied.

## Scoring and review

The cases contain written input labels, source units and hand-specified kWh results. Before either application run, the scorer checks the numerical oracle twice. The first path uses exact rational arithmetic to convert input power and run time to watt-hours. The second uses decimal arithmetic and watt-seconds. Both apply COP to heat-removal power. The scorer also rejects exact normalised repeats of questions from the earlier project-authored sets and duplicate IDs or prompts within this set.

The full-case pass includes observable parameter extraction. The existing Markdown report displays electrical input in kW and duration in minutes. Thermal cases additionally display thermal kW, COP and their division. An absent report therefore counts as a missing extraction. Numeric scoring separately credits the correct kWh output with relative tolerance 5.1 × 10⁻⁶ and absolute tolerance 10⁻¹⁰, allowing six significant figures. Inputs use the same tolerance. Citation scores count all 42 cases that require sources, including questions where no answer was returned. Extra or missing citations fail the check. Unsupported and clarification cases are also checked for unexpected citations. The API's existing answer conventions identify clarification and refusal.

Separate rows preserve actual answers, model route proposals and pass/fail checks for each engine. A green note citation cannot rescue a calculation miss. The reported tests describe this fixed wording sample and the existing output contract. They do not measure conversational memory, uncontrolled prose, many simultaneous loads or operating safety.

## Reproduction

From the repository root, `python evaluation_2026_12/run.py` validates the fixture without importing either engine. With the documented local Qwen server available, use `python evaluation_2026_12/run.py --output /path/to/fresh-results.json` for both engines. To compare a previous checkout, add `--root /path/to/old-checkout`. If it is a Git archive, also supply `--revision <source-commit>`. The scorer does not send references or expected routes to the model.

Freeze digest after newline normalisation: `7bf45a0db6da1c9f14ed1f133ff70cb4da4643513745e1ccdcc9ce5f43600940`.

