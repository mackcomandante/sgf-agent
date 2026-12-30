---
name: sgf-product
description: SGF step 4, product. User flow, must-have features, wireframes, clickable mock-up, evidence-based corrections, prototype build plan and roadmap.
---
# Step 4: product

The first four steps can start from 2.3 while interviews run. Tell the team these are drafts that 4.5 will correct.

**4.1 User flow.** The main path only, from trigger to the moment the job is done. Four or more steps. `screen` is a short id such as `book-slot`, reused in 4.3 and 4.4. `next` is a step number or `end`. `if_it_fails` says what the user sees when it goes wrong, including no signal or no data where that is realistic.

**4.2 Features.** Each names the job it serves (J1 to J3). `must_have` is `yes` only if the main flow breaks without it. Seven or fewer.

**4.3 Wireframes.** Three to five screens in the HTML template. Boxes and labels, real wording, no colours or logos. One `<section class="screen" id="…">` per screen, with the id used in the flow. Read them at phone width.

**4.4 Clickable mock-up.** Copy the wireframe screens into the mock-up template and link them with `<a href="#id">`. Add a way back or a failure path where 4.1 has one. Show sample data that is plainly sample data. No outside images, fonts or scripts, so it opens offline. Keep the line that says it is not a working product. Ask a person to click through it.

**4.5 Correct from the evidence.** After 2.12, take each finding that affects the flow, a feature or a screen. Cite the interviews, make the change in 4.1, 4.2, 4.3 and 4.4, then set `status` to `done`. If the evidence changed nothing, write one row that says so with `no change`. *Needs approval.*

**4.6 Build plan.** At least four steps across six months: what is built, who builds it, tools, output, and what it waits for. The scored criterion is building the prototype *after* validation, so at least one step has `waits_for` = `validation`. Use the skills the team has; name any gap and how it will be filled.
