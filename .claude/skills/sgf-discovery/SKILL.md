---
name: sgf-discovery
description: SGF step 2, customer discovery. Problem statement, value proposition canvas, jobs to be done, assumptions and falsifiers, experiment design, interview guide, recruiting, interview register, validation report and concept note.
---
# Step 2: customer discovery

Problem validation is 20% of the Track A score, and every later step rests on it.

**2.1 Problem statement.** One problem, one segment narrow enough to list 15 real people in. Describe the problem without naming the solution. Say what it costs the person today in time, money or risk.

**2.2 Canvas, first draft.** Every line carries `[assumption]`. Customer side first (jobs, pains, gains), then the product side. A pain reliever with no matching pain is a feature looking for a problem; cut it.

**2.3 Jobs to be done.** J1 to J3, ranked. "When …, I want to …, so I can …". The job must still make sense if the product did not exist.

**2.4 Assumptions.** Ask first: *what result would make you stop?* Write the falsifier before the assumption's other fields. Exactly three, riskiest first. A1 is normally "the problem exists and hurts enough that people already act on it". Set the numbers for the planned sample, for example stop at 1 of 5 or fewer, continue at 4 of 5 or more. The gap between them means "narrow the segment or the claim". The stop result is not the success number reversed.

**2.5 Experiment design.** One page. Repeat the numbers from 2.4. Include how you will avoid polite answers: strangers over friends, past behaviour over opinions, no pitching. *Needs approval*, because the stop results must be fixed before the first interview.

**2.6 Guide.** Five to ten questions. Start with "Tell me about the last time…". Ask what they did, what it cost and what they tried. Never ask "Would you use this?" The screener must not reveal the answer you want. Consent covers who you are, what is recorded, who will see it, the right to stop and how to ask for deletion.

**2.7 Outreach.** The team lists and contacts people. You may write the message. Log codes only; names go in `private/contacts.csv`, which the team fills in without you.

**2.8 Bookings.** Record real confirmed times. Do not fill in a slot nobody agreed to.

**2.9 and 2.10 Interviews.** People run them. For each one:
1. `python3 sgf.py note P01` makes the blank note.
2. The team gives you a transcript or typed notes. Copy what was said; do not add.
3. Propose the register row: `has_problem`, `workaround_today`, an exact `key_quote`, and `supports`, `contradicts` or `unclear` for A1 to A3. Say why for each. The interviewer decides. Mark politeness and guesses about the future as `unclear`.
4. Log it the same day, and tell the team when an answer goes against them.

2.10 *needs approval* by someone who knows the interviews took place.

**2.11 Validation report.** Run `python3 sgf.py evidence` and copy the counts and verdicts exactly. Rank needs by how many people raised them. The persona uses only what participants said. Limits: five interviews show a pattern, not a percentage of the market; never write "80% of farmers". Decision: continue, narrow or stop. If a verdict is STOP, say so first and talk with the Lead before drafting anything else.

**2.12 Canvas, revised.** Start from 2.2. Replace `[assumption]` with codes where the evidence supports the line, delete lines that failed, and list the changes. *Needs approval.*

**2.13 Concept note.** One page, built only from finished files. "What Track A will fund" is new work.

## If time runs out

Submit the interviews that happened. Set `interviews_planned` to the real number, keep the sample in 2.4 as designed, and the verdict will read INCOMPLETE. Put the remaining interviews in the six-month plan (5.1), which is what milestones 2 and 3 pay for.
