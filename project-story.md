## Inspiration

Green hydrogen is supposed to decarbonise steel, shipping, fertiliser and heavy industry. But today almost all hydrogen is "grey" — made from natural gas, emitting roughly 10 kg of CO2 per kg of H2. The clean alternative, water electrolysis powered by renewables, is usually too expensive to compete.

Here is the part people miss: the electrolyser stack itself is only a small share of the levelised cost of hydrogen (LCOH). The dominant cost is electricity — in our simulation, about two-thirds of LCOH. And electricity is not one price or one carbon intensity: it is cheap and clean at solar noon, expensive and dirty at the evening peak. A plant that runs uniformly for 24 hours pays peak prices for dirty power. A plant that *thinks* — forecasting price and renewable output, then planning its hours — can produce the same hydrogen for meaningfully less money and less carbon.

That planning loop is exactly what an AI agent is good at, and it is what I built. Target users are operators of small-to-mid-size green-hydrogen plants (and, longer term, any flexible industrial load: electrolysers, desalination, cold storage, EV fleets) who currently schedule by habit or by price alone.

**Honesty note:** all data in this project is simulated. I do not have access to a real plant, and I do not claim real-plant results. The simulation exists to demonstrate and test the agent's decision logic transparently.

## What it does

The agent runs a daily closed loop:

1. **Sense** — ingest a 24-hour forecast of electricity prices and renewable share of supply (simulated day: cheap overnight, midday solar dip, expensive evening peak).
2. **Plan** — rank every hour by a combined score, `price + carbonPrice x gridEmissionFactor x (1 - renewableShare)`, then fill hours greedily from the best score until the daily hydrogen target is met, respecting the electrolyser's 20% minimum-load constraint.
3. **Account** — compute LCOH (electricity + annualised capex/opex), average price paid, own CO2 emissions, and CO2 avoided versus the grey-hydrogen baseline; compare against a naive "run uniformly for 24 h" baseline.
4. **Monitor** — simulated sensor checks (storage pressure, stack temperature, hydrogen leak detector) with graded alerts; shutdown recommendations require a human in the loop.
5. **Reflect** — compare predicted vs simulated actual output and adjust tomorrow's assumptions, closing the loop, with a traceable execution log of every step.

**New for ForgeHacks:** an interactive web demo (`demo.html`, zero dependencies) that puts the scheduler in the judge's hands. Sliders for daily H2 target (100-480 kg), carbon price (US$0-200/t) and renewable scenario (50-150% of a typical day) redraw the 24-hour schedule, price curve and renewable share live, and update LCOH versus the uniform baseline and CO2 avoided in real time.

Default simulated day (300 kg target, US$50/t carbon price): **LCOH US$2.83/kg vs US$3.25/kg uniform baseline (-12.9%)**, running 15 of 24 hours, **768 kg CO2 avoided per day** versus grey hydrogen. Dragging the carbon price from US$0 to US$200/t shifts load into renewable-rich hours and raises avoided CO2 from 554 kg to 878 kg/day at a small cost premium — the cost/carbon trade-off made visible.

## How we built it

- **Python MVP agent** (`mvp_agent.py`, standard library only): simulated price/renewable day generator, greedy carbon-aware planner, LCOH/carbon accounting, simulated safety monitoring with alert grading, end-of-day reflection, daily report + JSON execution log.
- **Interactive demo** (`demo.html`, built during ForgeHacks): the same scheduling/accounting logic reimplemented in vanilla JavaScript with an SVG chart — no frameworks, no external dependencies, works offline by double-clicking the file. The core logic was unit-checked in Node across slider extremes to verify output sanity and the minimum-load constraint.
- **AI assistance:** AI coding tools were used to help write and package code, as permitted by the rules. The project concept, parameters and honesty constraints are the author's; all figures are simulation outputs, labelled as such everywhere they appear.

**Disclosure — pre-existing vs built during ForgeHacks:** The concept, research and Python MVP (`mvp_agent.py`) existed before ForgeHacks (2026-12-12/13). Built during ForgeHacks (2026-12-25, within the Dec 20-27 event window): the entire interactive `demo.html` (slider controls, live SVG schedule/price/renewable chart, real-time LCOH and CO2 readouts), Node-based verification of its logic, this submission package, the demo video script, and the repository README. The demo is the main new build: it turns a batch CLI prototype into an explorable product surface.

## Challenges we ran into

- **Cheap is not clean.** Optimising on price alone picks overnight hours that can be coal-heavy. The combined price-plus-carbon score fixes this, but choosing the carbon price becomes a policy knob, not a technical one — which is why the demo exposes it as a slider instead of hiding it.
- **Minimum load.** Real electrolysers cannot trickle at 2% load. Enforcing the 20% floor (and occasionally slightly over-producing rather than running below it) changed the schedule shape and is easy to get wrong.
- **Honest simulation.** With no real plant data, the temptation is to present simulated savings as real. I labelled every number as simulation, published the parameters (1 MW, 50 kWh/kg, US$1.2M capex, 20-year life, 0.45 kgCO2/kWh grid factor, 10 kgCO2/kg grey baseline), and kept the baseline comparison in every output.
- **A sobering edge case:** at a 50% renewable scenario, avoided CO2 goes *negative* — grid-heavy "green" hydrogen can be dirtier than grey hydrogen. The demo shows this rather than hiding it; it is the strongest argument for carbon-aware scheduling.

## Accomplishments that we're proud of

- A complete agent loop — sense, plan, account, monitor, reflect — with a traceable execution log, not just a one-off optimiser.
- A zero-dependency interactive demo where judges can break the assumptions themselves and watch cost and carbon respond.
- Consistent results across two independent implementations (Python MVP and JavaScript demo) of the same logic: US$2.74 vs US$3.18/kg (-13.8%, randomised simulated day) and US$2.83 vs US$3.25/kg (-12.9%, deterministic demo day).
- Simulation honesty as a feature: parameters, baselines and limitations stated wherever a number appears.

## What we learned

- In green hydrogen, timing expensive electricity is worth more than marginal stack efficiency — the agent's value is in *when*, not *how hard*.
- A carbon price is a steering wheel: small values barely move the schedule; large values trade a few percent of cost for a large carbon gain.
- Flexible industrial loads are a climate tool only if they are scheduled carbon-aware; otherwise they can make emissions worse.

## What's next for Green Hydrogen Plant Operations Agent

- Replace the simulated day with real public data (day-ahead prices and renewable forecasts) and backtest the scheduler over a full year.
- Add a methanol extension module (dry biomass gasification + green-H2 top-up) so surplus renewable hours can be stored as liquid fuel.
- Multi-day planning with hydrogen storage levels, and a proper optimiser (the greedy planner is a transparent baseline, not the end state).
- Safety module: anomaly detection on pressure/temperature/flow with human-in-the-loop confirmation before any shutdown action.
