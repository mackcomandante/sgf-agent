---
name: sgf-budget
description: SGF step 5, work plan and budget. Six-month validation plan, four milestones, resources, quotes, line-item budget up to 500,000 pesos, tranche table, cost justification, Track A justification.
---
# Step 5: work plan and budget

Work strictly in this order: activities, resources, rates, budget, tranches, justification. Never start from "we need ₱500,000" and fill it.

**5.1 Six-month validation plan** (15% of the score). "Already done" lists finished interviews; the grant does not pay for them. "What the grant will test" comes from the limits in 2.11. Give the method, sample, month-by-month schedule, a number to continue and a number to stop, and who turns feedback into product changes how often.

**5.2 Milestones.** Four, each with at least two activities (`M1.1`, `M1.2` …). Use month numbers 1 to 6. Every required item in "What each milestone must show" in `reference/dict-rules.md` must appear. `proof` is something DICT can open or see: a signed file, a report, a recording, a live demo. Allow time in milestone 1 for registration and the bank account.

**5.3 Resources.** For each activity, the people, tools and materials. `qty` and `unit` must be countable: 20 days, 6 months, 15 participants. `category` is DICT's number, 1 to 6.

**5.4 Rates.** One rate per resource, from a quote, a published price or a named pay basis. Save it as a PDF in `quotes/` and name that file as the source. You may find published prices; you may not make up a quote. Convert foreign prices to pesos and record the exchange rate and date in `basis`.

**5.5 Budget.** `line_id` is B1, B2 … Quantity × unit cost must equal m1 + m2 + m3 + m4. Quantities match 5.3 and unit costs do not exceed 5.4. The total stays at or below ₱500,000, in whole pesos that divide by four. Each tranche is 25%, so if a milestone needs more than has been released, move the cost later or name who covers it. Personnel lines show the days and the day rate.

**5.6 Tranches.** Run `python3 sgf.py tranches`. Do not type this table. *Needs approval.*

**5.7 Cost justification.** Three to five sentences per category. Name every line (B1, B2 …), say why the milestone cannot be reached without it, and how the cost was worked out. If a category has no cost, say it does not apply.

**5.8 Track A justification.** One page in DICT's three parts: proposed activities, target outputs, aligned objectives. Every activity and output already appears in 5.2.
