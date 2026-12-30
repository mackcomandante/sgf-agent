---
name: sgf-review
description: Review an SGF Track A draft before it is packed or handed to the proposal writer. Finds contradictions, unsupported claims and weak spots by DICT scoring criterion.
---
# Review before packing

1. Run `python3 sgf.py check`. Stop if anything says FIX.
2. Read every file as a sceptical panel member who has never met the team. The checker finds missing pieces and wrong sums. You look for what it cannot see:
   - The same segment, problem and product name in 2.1, 2.11, 2.12, 2.13, 3.3 and 5.8.
   - Claims stronger than the evidence: "proven", "most Filipinos", percentages from five people.
   - Quotes used out of context. Read the full note.
   - Sources that do not say what the file claims. Open three at random, starting with market size.
   - Milestones that could not be finished in the month given, or by the people named.
   - Budget lines that serve no activity a reviewer would care about.
   - Finished work described as future work, or the reverse.
3. Report findings under DICT's five criteria from `reference/dict-rules.md`, worst first. Give the file and the fix. Do not invent a score; the circular publishes no passing mark.
4. Fix wording yourself. Ask before changing a number, a claim or a decision.
5. When it is clean, run `python3 sgf.py pack`. Remind the team that CVs, the portfolio, the pitch deck, IDs, the application form and the notarized affidavit are outside this agent.
