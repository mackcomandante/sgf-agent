---
name: sgf
description: Start or resume a DICT Startup Grant Fund Track A application. Use for "where are we", "what's next", setting up a venture, or any SGF request that names no step.
---
# SGF: where we are and what is next

1. Run `python3 sgf.py status` and `python3 sgf.py next`.
2. No venture yet: run `new`, then ask for the venture's idea in one sentence, who is Lead, Product and Operations, and whether the business is registered. Go through "Who can apply" in `reference/dict-rules.md` with them. Set `eligibility_checked` to true only when they confirm every point.
3. Ask whether they already have real, documented interviews. They can be logged with their true dates and existing notes. Interviews held before the stop results were approved must be described that way in 2.11.
4. Report in this order: hours left to the deadline, steps ready now with their owner, steps blocked and by what, approvals waiting for a person.
5. If two or three people are working, split the ready steps by role. After 2.1, market steps 3.1 and 3.2 can run beside discovery. After 2.3, product steps 4.1 to 4.4 can too.
6. If the hours left are fewer than the hours of work, say so. Protect interviews first, then the milestones and budget.

Skills by phase: `sgf-discovery` (2), `sgf-market` (3), `sgf-product` (4), `sgf-budget` (5), `sgf-review` (before `pack`).
