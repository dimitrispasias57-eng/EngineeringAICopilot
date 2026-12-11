# Demonstrating Engineering AI Copilot

## A 75-second screen recording

Start the local inference server and API, open the interactive API at `http://127.0.0.1:8765/docs`, and expand **POST /ask → Try it out**. Choose `model` for the engine. Have **POST /report** ready in a second tab. [Setup instructions](../README.md#try-the-local-language-model)

| Time | Show | Say |
|---|---|---|
| 0–12 s | Enter “A cooler removes 30 kW of heat for 2 hours. How many electrical kWh?” | “We know the cooler carried away 60 kilowatt-hours of heat. Can we tell what the electricity meter recorded?” |
| 12–25 s | Execute and point to `clarify`. | “The assistant asks for the coefficient of performance. Two chillers could remove the same heat and draw different amounts of electricity.” |
| 25–42 s | Repeat the full question with “with COP 3” before the final question. Execute. | “Now it has enough information. At COP three, the chiller draws ten kilowatts. Over two hours that makes twenty kilowatt-hours.” |
| 42–57 s | Submit the same full request to **POST /report**. Open the downloaded Markdown and show the two source paths. | “The local model helps choose a tool. Python reads the numbers, checks their units and does the arithmetic. The report gives you the assumptions and both sources.” |
| 57–75 s | Show the four-row comparison in the engineering brief. | “On twenty project-authored routing questions the earlier model workflow passed sixteen. The revision passed twenty. The important change here is that a specific measurement gets a calculation or a request for missing data.” |

### Two responses from the running interface

The first request supplied thermal power and duration. The second supplied the same inputs and a COP of 3. Both captures are from the local FastAPI interactive documentation.

![Response from the running API asking for the cooling COP](missing-efficiency.png)

![Response from the running API calculating 20 electrical kWh and citing two notes](calculated-energy.png)

## LinkedIn announcement draft

A chiller removes 30 kW of heat for two hours. What does the electricity meter record?

That question became a test for Engineering AI Copilot, a local assistant I built for energy calculations. Multiplying the two numbers gives the heat removed. To estimate electricity, the assistant needs one more piece of information: how much heat the chiller removes per unit of electrical input. At a constant coefficient of performance of three, the electricity estimate is 20 kWh.

I used a small language model to interpret the question and Python to check the inputs and calculate the answer. One early failure surprised me. Sometimes the assistant found the right engineering note and quoted the right formula, but never answered the user's numerical question. I started scoring that as a miss.

With the same model weights, a routing change moved the result from 16 to 20 correct responses on 20 project-authored cases. The scope is deliberately small: two notes, a constant-load calculator and a report whose arithmetic and sources you can inspect.
