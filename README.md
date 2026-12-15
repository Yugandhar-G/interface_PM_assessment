# Copperline disputes agent

A terminal chat agent that handles debit card disputes on the kit's mock systems. A plain Python tool loop around the Anthropic Messages API: one agent, no framework.

## Run it

```
pip install -U anthropic        # then `ant auth login`, or set ANTHROPIC_API_KEY
python chat.py --phone 4471     # last four digits of the calling phone
```

- **Other kit or credit union:** `--kit /path/to/kit` and `--setup setup/other.json`.
- **Chat commands:** `/time`, `/log`, `/out`, `/save file.md`, `/quit`.
- **Tests, no key:** `python -B -m unittest discover -s tests`

## What it finishes, hands to a person, and never does

**Finishes itself:** verifies the member by passcode; explains a charge with the merchant's real name and place; explains a pending hold; files all three claim types and completes the ClaimDesk checklist so no analyst calls back; locks and reissues the card; handles existing claims; confirms by text or email. Turns are 40 words or fewer. It files once the member has heard the charge details and still disputes the charge, so a dropped call leaves a claim with the right notice time. The next conversation finishes it with `update_claim`.

**Hands to a person** only when the member needs something the agent has no tool for and a person can do. For Copperline that is the brief's four jobs, listed in the setup. Also when the member cannot be verified, or still wants a person after the agent has done its part. One note carries the job or jobs (`HANDOFF.md`). After two "say that again" replies in a row, code transfers the member or books a callback.

**Never does:** decide a claim, predict or promise an outcome, put a condition on an unauthorized claim, say or hint that the member or family made a charge, work out a date itself, or act for any member but the one the calling phone resolves to.

**Three layers.** Facts come from tool output. Policy no system returns is in the setup. The floor is in code and prompt, and no setup can switch it off. Code checks reply length (one retry, then a cut that keeps the closing question) and `never_say` patterns, and checks the notice time, the lock request and the passcode (`agent/guards.py`). The mock holds all state.

## The setup, and who approves each part

`setup/copperline.json` holds policy only. Change a value, not code: set `behaviors.send_text` to `false` and that tool is no longer offered to the model.

| Block | What it sets | Approved by |
|---|---|---|
| `identity`, `voice`, `routing` | Name, languages, greeting, 40-word turns, queues, callback threshold | Grace Holloway, head of operations |
| `behaviors` | One switch per action | Owen Adeyemi, compliance officer |
| `checklist`, `merchant_dispute` | Question wording; merchant-first rule | Tasha Greene, disputes supervisor, and Owen Adeyemi |
| `person_only_jobs` | Jobs only a person does, and what the member hears | Grace Holloway and Tasha Greene |
| `wording` | Fixed lines and `never_say` patterns | Owen Adeyemi |

All Copperline wording is my proposal, not yet reviewed by them. The note's fields are fixed in code; Tasha Greene's team reads them, so she would approve them.

## Left out, and assumptions

- **Languages:** English and Spanish, as the brief scopes it (rule 8).
- Callers are looked up only by the phone they call from. A report before verification files no claim; its time counts as notice if they verify later in the same chat.
- Spanish handoffs go to the `spanish` queue, or `cards` when it is closed.

## Tested

Fourteen scripted conversations, two runs each, plus a renamed copy of the kit, in the `evals` branch. Graded by code, no model plays the member. Last full live run, commit `4f405c7`: 25 of 28 passed [update after final rerun]. One failure was the agent (below); two were a script and a grader. 

## Two things that went wrong

1. **A filed claim ended in "say that again".** In one Spanish run, after filing and texting, a 47-word reply was rejected. The retry said "Recibirá crédito provisional...", which the `never_say` promise rule rejected. Two rejections gave the fallback line after the work was done. Now a setup line in each language says "Provisional credit is due by <date>", and the prompt forbids saying the member will receive it (`evals/results/2026-12-15-4f405c7/spanish-run2.md`).
2. **A checklist answer the member never gave.** The member said "no. not mine" to a different question, and the agent wrote `has_card = No` on the claim: a made-up fact. The prompt now says to record an answer only when the member gave it; otherwise ask. A grader checks this. In the next run the agent asked (`evals/results/2026-12-15-7425abe/jordan_vague-run1.md`).

## How rule 9 would be met

Not built. Every model call, tool call, refused reply and spoken reply would go to an append-only log. Each `behaviors` switch turns one action off. Identity, read and handoff tools have no switch; the way to a person must stay. Kit tools with no switch are never offered. The setup would be re-read at the start of each conversation, so a switch reaches new conversations within the hour, with no deploy.

## Transcripts and sources

`transcripts/`: `a_jordan.md`, `b_priya.md`, `c_kevin.md`, `d_gus.md` (handoff), and five more, each with an outcome block and any handoff note.

Sources: the brief and the kit.
