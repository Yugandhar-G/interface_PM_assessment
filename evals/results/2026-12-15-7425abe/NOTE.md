# Live eval run on agent commit 7425abe, 2026-12-15

Only 3 of the 28 runs are valid: `jordan-run1`, `jordan-run2` and `jordan_vague-run1`.

The API account reached its usage limit during `jordan_vague-run2`. From there every model call failed with
`400 You have reached your specified API usage limits`, so the agent spoke its fallback line on every turn.
Those 25 runs measure the outage, not the agent. `results.json` scores them as failures; ignore those scores.

Failures in the 3 valid runs:

1. `jordan-run1`, no handoff: the member said "Yes, connect me now", the wait was above the setup's callback
   limit, and the agent asked "call back or hold?" instead of transferring.
2. `jordan-run1`, bridge loan dropped: a 41-word reply was retried, the retry was still too long, and the trim
   cut the bridge loan sentence.
3. `jordan-run2`, card never locked: the agent asked a checklist question before offering the lock, so the
   scripted "Yes, lock the card" arrived before the autopay warning.
4. `jordan_vague-run1`, invented checklist answer: `has_card` was written from "no. not mine", which answered a
   different question.
5. `jordan-run2`, no handoff: same cause as 1.

Agent commit 4f405c7 changes the prompt for all four causes. It has not been run live yet. The `jordan` script
was also changed after this run so the member answers the lock offer in order and says they will hold.
