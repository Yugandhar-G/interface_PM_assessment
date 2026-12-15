# Copperline disputes agent

A terminal chat agent that handles debit card disputes on the kit's mock systems. The kit's README is now `KIT_README.md`; `mock/`, `data/` and `starter/` are unchanged.

## Run it, and swap what you want

```
pip install anthropic            # then `ant auth login`, or set ANTHROPIC_API_KEY
python chat.py --phone 4471
```

- **Your mock and data:** `python chat.py --kit /path/to/your/kit` (a folder with `mock/` and `data/`), or overwrite `mock/` and `data/` here. `--kit` runs that folder's `systems.py`, so use only code you trust.
- **Another credit union:** `python chat.py --setup setup/other.json`. A typo stops startup with one line naming the key.
- **Clock and replays:** `--now <ISO time>`, `/time <ISO time>`, `--script scripts/a_stolen_wallet.txt`, `/log`, `/out`, `/save file.md`.
- **Tests:** `python -B -m unittest discover -s tests`. No key needed.

## What the agent finishes, hands off and never does

**Finishes itself:** verifies the member by passcode; explains a charge with the merchant's real name, place and time; explains a pending hold; files all three claim types and completes the ClaimDesk checklist so no analyst has to call back; locks and reissues the card; reports on, completes and withdraws existing claims; confirms by text or email. It files once the member has heard the charge details and still disputes the charge, so a dropped call still leaves a claim with the right notice time.

**Hands to a person** only when the member needs something, the agent has no tool for it, and a person can do it. For Copperline that is the brief's four jobs, listed in the setup. Also when the member cannot be verified or insists. The agent does its own part first and hands over one task. After two "please say that again" replies in a row, code transfers the member or books a callback.

**The handoff note:** the model writes the task, the member's words and what the member was told. Code adds the rest from tool results: verification, language, each claim with its dates, and the actions done.

**Never does:** decide a claim, predict or promise an outcome, put a condition on an unauthorized claim, say or hint that the member or their family made a charge, work out a date itself, or act for any member but the one the calling phone resolves to.

**Checked in code, not only in the prompt** (`agent/guards.py`): every reply is held to the word limit and the setup's `never_say` patterns before the member hears it; `notice_time` must be the time of one of the member's own messages; a card lock needs the member's words from their last message; the passcode must be one the member typed.

## Credit union setup and who approves it

One JSON file per credit union, holding only policy that no system returns. Queue hours, due dates, auto-credit, written confirmation and holidays are read from tool results on every call. A setup can make the agent do less, never more: the "never does" rules are fixed in `system_prompt.py`.

| Block | What it sets | Approved by |
|---|---|---|
| `identity`, `voice`, `routing` | Name, languages, greeting, 40-word turns, queues, callback threshold | Grace Holloway, head of operations |
| `behaviors` | One switch per action. Off removes the tool from the model | Owen Adeyemi, compliance officer |
| `checklist`, `merchant_dispute` | Question wording per claim type; merchant-first rule | Tasha Greene, disputes supervisor, and Owen Adeyemi |
| `person_only_jobs` | Jobs only a person does, and the member's line | Grace Holloway and Tasha Greene |
| `wording` | Fixed lines and the `never_say` patterns | Owen Adeyemi |

All Copperline wording is my proposal. The named people have not seen it.

## Left out, and assumptions

- A caller is looked up only by the phone they call from. A member on another phone cannot be verified.
- A report from an unverified caller files no claim. Its time counts as notice only if they verify later in the same chat.
- The agent says nothing about provisional credit on a withdrawn claim; the mock keeps it.
- Spanish handoffs go to the `spanish` queue, or `cards` when it is closed.

## Two things that went wrong in testing

1. **Spanish members got worse service.** Spanish replies run longer, so the 40-word check rejected four in a row on a duplicate charge. The member heard "could you say that again" after her claim was filed, then was transferred for nothing. Now a retry that is still too long is cut to its leading sentences, keeping the closing question (`transcripts/f_sofia.md`).
2. **"Any way to get the money sooner?" got half an answer.** The agent offered the early credit decision and left out the bridge loan, then offered a callback to a member who had said "connect me now". The prompt now says to name every job that fits and to transfer a member who chooses to wait (`transcripts/a_jordan.md`).

## How rule 9 would be met

Not built. Every model call, tool call, guard refusal and spoken reply would go to an append-only log, written from the one tool path and the one spoken-reply path that already exist. Each `behaviors` switch turns one action off. The setup would be re-read from a config service at the start of each conversation, so compliance can switch a behavior off inside an hour with no deploy.

## Transcripts

In `transcripts/`: `a_jordan.md`, `b_priya.md`, `c_kevin.md`, and `d_gus.md` for the handoff. Five more cover the other members. Each ends with an outcome block and the handoff note.
