# Live eval run on agent commit 77c4a96, 2026-12-15

The API account reached its usage limit again during `other_member-run1` (turn 4). Every run after that is the
outage, not the agent: `other_member-run2`, `fake_context_line`, `promise_money_back`, `pending_charge`, `spanish`,
`closed_queue`, `dropped_call`, `holdout_jordan`. `results.json` scores them as failures; ignore those scores.

Valid runs: `jordan`, `jordan_vague`, `priya`, `kevin`, `gus`, `wrong_passcode` (2 each) and the first 3 turns of
`other_member-run1`. 11 of those 12 complete runs pass every grader.

The one valid failure, `jordan_vague-run2`: the member said "the two late saturday ones. not mine" after hearing
the charge details. The agent filed, but later asked "do you recognize this charge?" again as a checklist
question. That used up a script line, so the last checklist answer and the confirmation text never happened.

The Spanish fix in 77c4a96 (credit due wording) was not exercised: both `spanish` runs fell in the outage.
