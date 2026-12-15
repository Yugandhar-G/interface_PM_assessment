# The handoff note

When the agent transfers a member or books a callback, the person who picks up sees one note. The agent writes it every time, from the conversation and from the systems. The person should be able to act on it in a few seconds without asking the member to start over.

## What the person sees

The note has six parts, in this order.

| Part | Who writes it | Source |
|---|---|---|
| **Do this**: one line, starts with a verb, names the charge or claim | The model | The conversation |
| **Member's words**: what they need, in their words | The model | The conversation |
| **Member was told**: what the agent promised happens next | The model | The conversation |
| **Member**: ID, passcode verified yes or no, language, time of first message | Code | Tool results |
| **Claim**: one line per claim: ID, type, transactions, amount, notice time, status, provisional credit due, decision due, fields still missing, notes | Code | ClaimDesk |
| **Done in this conversation**: lock, reissue, texts, emails and other actions | Code | The mock's audit log |

The queue, the callback time and the member ID are stored next to the note in the contact center record, so the note does not repeat them.

## Why it is split this way

The model writes what only the conversation knows: the task, the member's words and what they were told. Code writes everything a system already knows, so no claim ID, date or action in a note is typed by the model. The handoff tool refuses to run if the model leaves out any of its three parts.

The reason for the handoff is the "Do this" line plus the member's words. For Copperline the reasons are the four jobs in `person_only_jobs` in the setup, a member who cannot be verified, or a member who still wants a person.

When more than one job fits, one note carries all of them, so the person does not have to ask again.

## When code writes the note

After two "say that again" replies in a row, code makes the handoff itself. The note says: "Pick up this conversation: the assistant could not finish the member's request after two tries." It carries the member's last words, then the same facts as above. It is a transfer if a queue is open, otherwise a callback at the time the queue opens.

## Example

From `transcripts/a_jordan.md` (Jordan Ellis asks for the money sooner):

```
Do this: Request an early provisional credit decision on claim CL-48213 ($862.40) and start a bridge loan application up to $500.
Member's words: My rent is due on the first. Is there any way to get the money sooner? Yes, connect me now. I'll wait on the line.
Member was told: A card specialist can ask for an early provisional credit decision, usually answered within a business day, or start a bridge loan up to $500 with a credit check and same-day funds if approved. Wait is about 12 minutes.
Member M-1001; passcode verified: yes; language: en; first message at Monday 2026-08-24T07:05:00-05:00
Claim claim_id=CL-48213; type=unauthorized; transaction_ids=["T-1001-03", "T-1001-04"]; amount=862.4; notice_time=2026-08-24T07:05:00-05:00; filed_by=assistant; status=Filed. Under investigation by Card Services.; provisional_credit_due=2026-09-08; decision_due=2026-11-22; incomplete_fields=[]; notes=[]
Done in this conversation: lock_card (card_last4=3318; status=locked), reissue_card (old_card_last4=3318; old_card_status=closed; new_card_last4=3226; arrives_by=2026-09-02), send_text (sent=true)
```

The person can start both jobs, knows the claim is complete, and knows the card is already locked and replaced.

## What the note does not have

- The member's name. It has the member ID.
- Merchant names in the claim line. Only transaction IDs. The model's "Do this" line usually names the merchant.
- A hardship flag. It is there only if the model wrote it in "Do this".
- The queue wait, unless the model puts it in "Member was told".
- No test grades whether a note is useful to a person. The evals check only that it names the claims filed before it and holds no ID or date that came from nowhere.

## Who approves it

The fields are fixed in code (`agent/note.py`, `agent/tools.py`), not in `setup/copperline.json`. [Gopu: confirm Tasha Greene as approver; her team reads the note.]

## For the team taking over

- Run: `python chat.py --phone 4471`. Tests: `python -B -m unittest discover -s tests`.
- The prompt is `system_prompt.py`. Policy and wording are `setup/copperline.json`. The checks are `agent/guards.py`.
- Evals are in `evals/` (run with `python evals/run.py --check` or `--live`). Read the failures in `evals/results/` before changing the prompt.
- Open: rule 9 logging and the kill switch are described in the README and not built.

## More assumptions

Smaller choices, each from the build plan, the specs or a decision Gopu gave Claude.

- **Notice time:** a member's first message counts as notice even before they verify. Nothing is filed until they do, because ClaimDesk needs a verified member.
- **A caller on another phone** cannot be looked up, so cannot be verified or handed off with a member ID.
- **Copperline** does not make members contact the merchant first, and does not accept an earlier notice time than the member's message (`contact_merchant_first` and `accept_earlier_notice` are both false).
- **Spanish** goes to the `spanish` queue, and to `cards` when it is closed. Grace Holloway must confirm that the bilingual reps can do the person-only jobs.
- **Approvers:** the voice block is approved by Grace Holloway, because the brief wants a credit union approver, not interface.ai. All Copperline wording and patterns are proposals.
- **Kit tools with no behavior switch** are not offered (fail closed for rule 9), and startup names them. Identity, read and handoff tools can never be switched off.
- **Unknown keys** in a setup are rejected, to catch typos when a second credit union is set up.
- **The lock guard** checks that the member's words are in their last message, not what they mean. The prompt owns meaning.
- **A retry never runs tools.** If the retry wants a tool, the member hears the fallback line.
- **Withdrawing a claim** changes only its status in the mock. What happens to credit already posted is not covered or tested.
- **The passcode** is stripped from the send_passcode result before the model sees it.
- **The mock, data and starter** are the kit as provided, unchanged.
