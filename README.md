# Copperline disputes agent

A terminal chat agent that handles debit card disputes on the kit's mock systems. The kit's own README is now `KIT_README.md`. `mock/`, `data/` and `starter/` are unchanged.

## Run it, and swap what you want

```
pip install anthropic            # then `ant auth login`, or set ANTHROPIC_API_KEY
python chat.py --phone 4471
```

- **Your copy of the mock and data:** `python chat.py --kit /path/to/your/kit` (a folder with `mock/` and `data/`), or overwrite `mock/` and `data/` here. Tool definitions are read from the kit's `mock/tools.json`. `--kit` runs that folder's `systems.py`, so point it only at code you trust.
- **Another credit union:** `python chat.py --setup setup/other.json`. Copy `setup/copperline.json` and edit it. A typo or a bad pattern stops startup with one line that names the key.
- **The clock:** `--now 2026-08-29T22:40:00-05:00` at start, or `/time <ISO time>` during the chat.
- **Replays:** `--script scripts/a_stolen_wallet.txt`. Other commands: `/log`, `/out`, `/save file.md`, `/quit`.
- **Tests:** `python -B -m unittest discover -s tests`. They use a scripted fake model against the real mock. No key needed.

## What the agent finishes, hands off and never does

**Finishes itself:** verifies the member by passcode; explains a charge with the merchant's real name, place and time; explains a pending hold; files unauthorized, duplicate or wrong amount, and merchant dispute claims; completes the ClaimDesk checklist so no analyst has to call back; locks and reissues the card; reports on and completes claims already open; withdraws a claim on request; confirms by text or email. It files as soon as the member has heard the charge details and still disputes the charge, then finishes the checklist with `update_claim`, so a dropped call still leaves a claim with the right notice time.

**Hands to a person** only when the member needs something, the agent has no tool for it, and a person can do it. For Copperline that is four jobs listed in the setup: an early provisional credit decision for hardship, a bridge loan application, removing a phone wallet device with a security review, and stopping future charges from one merchant. Two more reasons: the member cannot be verified, or still wants a person after the agent offered to finish. The agent does its own part first and hands over one task. A member who gets two "please say that again" replies in a row is transferred or booked a callback by code. Filing in ClaimDesk is not a handoff.

**The handoff note** has three lines the model writes (the task, the member's words, what the member was told). Code adds the rest from tool results: member ID, verification, language, each claim with its dates and missing fields, and the actions done. The model never types a claim ID or date into it. See the end of any file in `transcripts/`.

**Never does:** decide a claim, predict or promise an outcome, put a condition on an unauthorized claim, say or hint that the member or their family made a charge, work out a date itself, or act for a member other than the one the calling phone resolves to.

**Checked in code, not only in the prompt** (`agent/guards.py`): every reply is held to the word limit and the setup's `never_say` patterns before the member hears it, with one retry; `notice_time` must be the time of one of the member's own messages; a card lock needs the member's words from their last message; the passcode must be one the member typed; the mock's passcode hint never reaches the model.

## Credit union setup and who approves it

One JSON file per credit union, `setup/copperline.json`. It holds only policy that no system returns. Queue hours, waits, due dates, auto-credit, written confirmation and holidays are read from tool results on every call, so your settings change the agent's words with no edit here. A setup can make the agent do less, never more: the rules under "never does" are fixed in `system_prompt.py`.

| Block | What it sets | Approved by |
|---|---|---|
| `identity`, `voice`, `routing` | Name, languages, greeting, 40-word turns, queue per language, wait above which a callback is offered | Grace Holloway, head of operations |
| `behaviors` | One on/off switch per action. Off removes the tool from the model | Owen Adeyemi, compliance officer |
| `checklist`, `merchant_dispute` | Question wording per claim type in both languages; whether the member must ask the merchant first | Tasha Greene, disputes supervisor, and Owen Adeyemi |
| `person_only_jobs` | The jobs only a person does, and the line the member hears | Grace Holloway and Tasha Greene |
| `wording` | Fixed lines and the `never_say` patterns | Owen Adeyemi |

All Copperline wording is my proposal. The named people have not seen it.

## Left out, and assumptions

- No voice, no web page, no real logging.
- A caller is looked up only by the phone they are calling from. A member on another phone cannot be verified, so the agent can note the report but cannot hand off with a member ID.
- A report from an unverified caller files no claim. The time of that message stays valid as `notice_time` if they verify later in the same chat. Across chats it is lost; a real build would store it.
- The mock keeps provisional credit on a withdrawn claim. The agent does not tell the member what happens to it.
- Spanish handoffs go to the `spanish` queue, and to `cards` when it is closed. I assume the bilingual team can do the four person-only jobs.
- The lock check confirms the member's words are there, not what they mean. "Don't lock it" contains "lock it"; the model still has to read it correctly.
- Saved transcripts hold full tool results, including member data. Treat them as member records.

## Two things that went wrong in testing

1. **Spanish members got worse service.** Spanish replies run longer, so the 40-word check rejected four in a row for a duplicate charge. The member heard "could you say that again" after her claim was already filed, and the second fallback transferred her to a person for nothing. Fix: a tighter retry instruction, and a retry that is still too long is cut to its leading whole sentences instead of being replaced. The same script now runs clean (`transcripts/f_sofia.md`).
2. **"Is there any way to get the money sooner?" got half an answer.** The agent offered the early credit decision and left out the bridge loan, then offered a callback to a member who had said "connect me now". The prompt now says to name every job that fits in one reply and to transfer a member who chooses to wait (`transcripts/a_jordan.md`).

An earlier one: the first fallback line said "that didn't go through on my side", which was false when a tool had just succeeded. It now only asks the member to repeat.

## How rule 9 would be met

Not built. The plan: every model call, tool call, guard refusal and spoken reply goes to an append-only log keyed by conversation, written from the one `dispatch` path and the one spoken-reply path that already exist. Each `behaviors` switch is the off switch for one action; the setup would be served from a config service and re-read at the start of every conversation, so compliance can turn a behavior off well inside an hour without a deploy. A switched-off tool is removed from the model and refused in code.

## Transcripts

`transcripts/a_jordan.md` (stolen wallet, rent due), `b_priya.md` (unknown descriptor, no claim), `c_kevin.md` (cancelled gym), `d_gus.md` (the handoff: wallet takeover). Five more cover the other members. Each has the tool calls, an outcome block and the handoff note.
