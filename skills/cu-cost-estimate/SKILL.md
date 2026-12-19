---
name: cu-cost-estimate
description: Estimate and compare what it costs in Fabric capacity to answer business questions through a data agent or Copilot versus a built report or a bring-your-own agent, using measured consumption instead of assumed rates. Use this whenever someone asks how much Copilot, a data agent or Fabric AI features will cost, whether an AI feature is worth the capacity units, worries about CU consumption or throttling from AI usage, or is choosing between a data agent and building a report.
---

# CU cost estimate

AI features in Fabric draw on the same capacity as everything else. A question typed into a data agent or Copilot costs capacity units each time it is asked, and the same question answered by a report someone built costs far less per view. Whether that matters depends on volume, and almost nobody measures it before rolling a feature out. This skill measures it.

**Do not quote consumption rates from memory.** Rates and billing rules change, differ by feature, and are easy to misremember. Every number in the estimate is either measured in this tenant or taken from current Microsoft documentation and cited as such.

## What is being compared

For the same set of business questions, the cost of answering them by:

- **A. A Fabric AI feature** (data agent, Copilot) billed to capacity.
- **B. A built report** on the semantic model: a one-time build cost, then a small query cost per view.
- **C. A bring-your-own agent** (an external agent connected to the model): little or no AI cost on the capacity, the model queries it runs, plus the agent's own subscription.

## Workflow

1. **Collect the questions.** Ten to twenty real ones, in the words people use. Include simple lookups and a few hard ones. Estimates built on three easy questions flatter the AI feature.
2. **Estimate the volume.** How many people, how many questions per person per week. Get a low, expected and high figure. Volume is the number that decides the answer, and it is the one people guess worst.
3. **Measure option A.** In a test window with little else running, ask each question through the feature. Then read the consumption for those operations from the capacity's metrics, matching by time and item. The documentation names the operation the AI charge appears under, and says whether the queries the feature runs are billed separately under the engine that ran them; count both. Record units per question in `measurements.csv` (one row per question per option, with how and when it was measured). Note the spread: complex questions can cost many times a simple one, and follow-up turns add up.
4. **Measure option B.** For the same questions, identify the visual or page that answers each, and measure the query cost of rendering it the same way. Add a build estimate in hours for anything that does not yet exist.
5. **Measure or estimate option C,** if relevant: the model queries the external agent runs, plus its subscription cost outside Fabric.
6. **Scale to a month** at low, expected and high volume. Put the users, the three volumes, the capacity's size and where you read it, the peak window and the build estimate in `scenario.json`, then run `python scripts/cu_compare.py --measurements measurements.csv --scenario scenario.json`. The script holds no rates and no prices; every figure it prints comes from those two files.
7. **Put it against the capacity.** What share of the capacity does each option use at each volume? Would it push the capacity toward throttling at peak hours? This is usually more useful than a currency figure. The script prints both shares, and warns when one option was measured on fewer questions than another, which makes them incomparable. How a kind of operation is smoothed over time decides whether the peak or the daily total matters; read that in the current documentation.
8. **Report** with every assumption visible.

## Report format

```
Questions tested: 16      Test window: <date, time>      Capacity: <size>

                         Per question (measured)       Per month at expected volume (800 questions)
A. Data agent            median X, range Y-Z units      ...   = N% of monthly capacity
B. Built report          median X units per view        ...   = N% ; plus ~12 hours to build 5 pages
C. External agent        X units (model queries only)   ...   = N% ; plus subscription outside Fabric

Break-even: B is cheaper than A after about <n> askings of the same question
Peak risk:  A at high volume uses N% of capacity between 09:00 and 11:00

Assumptions: 40 users x 5 questions a week; follow-up turns not included; measured on <date>
Not measured: <anything you could not isolate>
```

## How to read the result

- **Repeated questions belong in a report.** If the same question is asked every week, building the answer once is almost always cheaper, and it is testable.
- **Exploration is where an AI feature earns its cost:** questions nobody anticipated, asked once.
- **Cost is not the only axis.** A built report is deterministic and checkable. Say so alongside the numbers; do not present a cost table as the whole decision.
- **Small capacities feel this first.** The same usage that is noise on a large capacity can dominate a small one.

## Rules

- **Measured or cited, never recalled.** If you could not measure something, say "not measured" and do not fill the gap with a remembered rate. Asked for a quick number with nothing measured, do not give one from memory: open the consumption page in the current documentation, quote what it says with the date you read it, say that the real cost depends on how long the prompts and answers are, and offer to measure.
- **State the date.** Consumption and pricing change; an estimate is a snapshot.
- **Include the human cost** of building and maintaining reports. Leaving it out biases toward option B.
- **Do not extrapolate from one question.** Use the median and show the range.
- **Be even-handed.** The purpose is a decision the person can defend, not a case against AI features.

## Check before you finish

- Every per-question figure is measured in this tenant or cited to current documentation.
- Low, expected and high volumes are shown.
- The share of capacity is stated, not just raw units.
- Assumptions and unmeasured items are listed.
