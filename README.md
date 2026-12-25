# Green Hydrogen Plant Operations Agent

**Carbon-aware electrolyser scheduling — because in green hydrogen, *when* you use electricity matters more than the stack itself.**

An AI agent that plans a 1 MW green-hydrogen electrolyser hour-by-hour against electricity price *and* carbon intensity, then accounts for cost and emissions, monitors simulated safety sensors, and reflects on the day — with a traceable execution log.

> ⚠️ **Simulation disclaimer:** every number in this repository comes from simulated price/renewable data, not from a real plant. Parameters are illustrative (see below). Nothing here is a cost quote for a real facility, and no claim is made about any existing facility's hydrogen.

## The idea

The electrolyser stack is only a small share of the levelised cost of hydrogen (LCOH); electricity dominates (about two-thirds in our simulation). Electricity is cheap and clean at solar noon, expensive and dirty at the evening peak. A plant that runs uniformly for 24 hours overpays for dirty power. An agent that forecasts price and renewable output, then schedules its hours carbon-aware, produces the same hydrogen for less money and less CO₂.

Default simulated day (300 kg target, US$50/t carbon price): **LCOH US$2.83/kg vs US$3.25/kg uniform baseline (−12.9%)**, running 15 of 24 hours, **768 kg CO₂ avoided/day** vs grey hydrogen.

## Try it

### Interactive demo (built during ForgeHacks, Dec 2026)

Open **`demo.html`** in any browser — no server, no dependencies, works offline.

Drag the sliders:

- **Daily H₂ target** (100–480 kg) — lower target = more freedom to pick cheap, clean hours
- **Carbon price** (US$0–200/t) — at US$0 the agent only chases price; raise it and load shifts into renewable-rich hours
- **Renewable scenario** (50–150%) — try 50% and watch avoided CO₂ go negative: grid-heavy "green" hydrogen can be dirtier than grey. That is the point of carbon-aware scheduling.

### Python MVP agent

```bash
python3 mvp_agent.py                 # default: 300 kg/day target
python3 mvp_agent.py --target-kg 200 --seed 7
```

Outputs a daily report (`daily_report.md`) and a step-by-step execution log (`execution_log.json`) in the same folder. Python 3 standard library only — nothing to install.

## How it works

Daily closed loop:

1. **Sense** — 24-hour simulated forecast of electricity price and renewable share (cheap overnight, midday solar dip, expensive evening peak).
2. **Plan** — score each hour as `price + carbonPrice × 0.45 kgCO₂/kWh × (1 − renewableShare)`; fill greedily from the lowest score until the target is met, respecting the **20% minimum-load** constraint.
3. **Account** — LCOH (electricity + annualised capex/opex), average price paid, own CO₂, CO₂ avoided vs grey hydrogen (10 kgCO₂/kg, SMR baseline), always compared with a uniform-24h baseline.
4. **Monitor** — simulated storage pressure / stack temperature / H₂ leak sensors with graded alerts; shutdown recommendations require a human in the loop.
5. **Reflect** — predicted vs simulated actual output; adjust tomorrow's kWh/kg assumption; log everything.

### Illustrative parameters

| Parameter | Value |
|---|---|
| Electrolyser rating | 1 MW |
| Specific consumption | 50 kWh/kg H₂ |
| Minimum load | 20% |
| Capex / life / opex | US$1.2M / 20 years / 3% per year |
| Grid emission factor | 0.45 kgCO₂/kWh (non-renewable share) |
| Grey H₂ baseline | 10 kgCO₂/kg H₂ |

## Files

| File | What it is |
|---|---|
| `demo.html` | Interactive carbon-aware scheduler (vanilla JS + SVG, zero dependencies) |
| `mvp_agent.py` | Python MVP agent (sense → plan → account → monitor → reflect) |
| `submission.md` | ForgeHacks Devpost submission text, including disclosure |
| `video-script.md` | ≤3-minute demo video script |

## Disclosure (ForgeHacks December 2026)

- **Pre-existing (2026-12-12/13, before the event):** project concept/research and `mvp_agent.py`.
- **Built during ForgeHacks (2026-12-25, within the Dec 20–27 window):** `demo.html` interactive demo, Node-based verification of its core logic, submission package, video script, this README.
- AI coding tools assisted with code and packaging, as permitted by the rules.

## Roadmap

- Real public day-ahead price + renewable forecast data, backtested over a full year
- Methanol extension module (biomass gasification + green-H₂ top-up) for surplus renewable hours
- Multi-day planning with storage levels; replace greedy planner with a proper optimiser
- Safety anomaly detection with human-in-the-loop confirmation
