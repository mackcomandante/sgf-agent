# SGF Agent

An AI agent that helps a startup team prepare the hardest part of a DICT Startup Grant Fund (Track A) application: customer discovery, market and business model, product, and work plan and budget. It covers 30 of the 50 tasks in the full application plan: steps 2 to 5.

The agent drafts, asks and checks. Your team interviews real people, makes the decisions and approves them.

## Set up

You need [Claude Code](https://code.claude.com/docs/en/overview) and Python 3.9 or later. There is nothing else to install.

```
git clone https://github.com/mackcomandante/sgf-agent.git
cd sgf-agent
claude
```

Claude Code asks whether you trust the folder the first time. Then type:

```
/sgf
```

It sets up your venture and tells you what to do first. To go straight to one part, use `/sgf-discovery`, `/sgf-market`, `/sgf-product`, `/sgf-budget` or `/sgf-review`.

Another coding assistant can use this too if it reads `AGENTS.md`. Only Claude Code has been tested, and the approval prompts in `.claude/settings.json` work only there.

## What it produces

| Step | Files |
| --- | --- |
| 2. Customer discovery | Problem statement, value proposition canvas, jobs, assumptions, experiment design, interview guide, interview register, validation report, concept note |
| 3. Market and business model | Competitor table, market size, business model canvas |
| 4. Product | User flow, features, wireframes, clickable mock-up, build plan |
| 5. Work plan and budget | Six-month plan, milestones, resources, rates, budget, tranches, cost and Track A justification |

`pack` then builds two pages you can print to PDF: the stage proof, and the text and tables for DICT's proposal template 4.1.

## Commands

The agent runs these for you. They also work without any AI. On Windows, type `python` instead of `python3`.

| Command | What it does |
| --- | --- |
| `python3 sgf.py new "Name"` | Starts a venture |
| `python3 sgf.py status` | Shows every step |
| `python3 sgf.py next` | Shows what can be worked on now |
| `python3 sgf.py start 2.4` | Copies the blank file for a step |
| `python3 sgf.py note P01` | Copies a blank interview note |
| `python3 sgf.py check` | Checks one step, or everything |
| `python3 sgf.py evidence` | Counts interviews against your stop results |
| `python3 sgf.py tranches` | Builds the tranche table from the budget |
| `python3 sgf.py approve 2.5 --by "Name"` | Records a person's approval |
| `python3 sgf.py pack` | Builds the files for the proposal |

## What it refuses to do

- Invent interviews, quotes, prices or sources. Your team swears before a notary that the application is true.
- Approve on your behalf. Five steps wait for a named person: 2.5, 2.10, 2.12, 4.5 and 5.6. If those files change later, the approval lapses.
- Submit anything to DICT.

The checker can confirm that a quote matches your notes. It cannot confirm that an interview happened. That is why a person signs off on step 2.10.

## Keep your work private

Everything about your venture stays in `ventures/`, which Git ignores. **Do not remove that line from `.gitignore`.** The folder holds interview notes and contacts, which the Data Privacy Act (RA 10173) covers.

- To share work within your team, use a private shared folder. Set `SGF_HOME` to its path.
- What the agent reads is sent to your AI provider. Remove names and contact details from notes first. The agent is told not to open `private/`, and Claude Code's file tools are blocked from it, but treat that as a safeguard and not a guarantee.
- Keep government IDs and NBI clearances out of this folder.

## Not covered

Choosing the venture, CVs, the portfolio, the pitch deck, the application form, IDs, the affidavit and submission. Tracks B and C need different documents.

## Rules and updates

The grant rules are in `reference/dict-rules.md`, checked on 30 December 2026. DICT can change them for each window. To update the agent, edit that file, `steps.json` and the matching check in `sgf.py`, then run:

```
python3 -m unittest discover tests
```

This is not a DICT product, and finishing every step does not guarantee a grant.

## Licence

MIT. See [LICENSE](LICENSE). Copyright 2026 Exoasia Innovation Hub.
