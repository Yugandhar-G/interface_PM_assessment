# Copperline disputes agent

A terminal chat agent that handles debit card disputes on the kit's mock systems. The kit's own README is now `KIT_README.md`. `mock/`, `data/` and `starter/` are unchanged.

## Run it, and swap what you want

```
pip install anthropic            # then `ant auth login`, or set ANTHROPIC_API_KEY
python chat.py --phone 4471
```

- **Your mock and data:** `python chat.py --kit /path/to/your/kit` (a folder with `mock/` and `data/`), or overwrite `mock/` and `data/` here. Tool definitions come from the kit's `mock/tools.json`. `--kit` runs that folder's `systems.py`, so point it only at code you trust.
- **Another credit union:** `python chat.py --setup setup/other.json`. Copy `setup/copperline.json` and edit it. A typo or a bad pattern stops startup with one line naming the key.
- **The clock:** `--now <ISO time>` at start, or `/time <ISO time>` in the chat.
- **Replays:** `--script scripts/a_stolen_wallet.txt`. Also `/log`, `/out`, `/save file.md`, `/quit`.
- **Tests:** `python -B -m unittest discover -s tests`. A scripted fake model against the real mock; no key needed.

## What the agent finishes, hands off and never does

**Finishes itself:** verifies the member by passcode; explains a charge with the merchant's real name, place and time; explains a pending hold; files all three claim types and completes the ClaimDesk checklist so no analyst has to call back; locks and reissues the card; reports on, completes and withdraws existing claims; confirms by text or email. It files once the member has heard the charge details and still disputes the charge, then finishes the checklist, so a dropped call still leaves a claim with the right notice time.

**Hands to a person** only when the member needs something, the agent has no tool for it, and a person can do it. For Copperline that is four jobs in the setup: an early provisional credit decision for hardship, a bridge loan application, removing a phone wallet device with a security review, and stopping future charges from one merchant. Two more reasons: the member cannot be verified, or still wants a person after the agent offered to finish. The agent does its own part first and hands over one task. After two "please say that again" replies in a row, code transfers the member or books a callback.

**The handoff note** has three lines the model writes: the task, the member's words, what the member was told. Code adds the rest from tool results: member, verification, language, each claim with its dates and missing fields, and the actions done. See the end of any file in `transcripts/`.

**Never does:** decide a claim, predict or promise an outcome, put a condition on an unauthorized claim, say or hint that the member or their family made a charge, work out a date itself, or act for a member other than the one the calling phone resolves to.

**Checked in code, not only in the prompt** (`agent/guards.py`): every reply is held to the word limit and the setup's `never_say` patterns before the member hears it; `notice_time` must be the time of one of the member's own messages; a card lock needs the member's words from their last message; the passcode must be one the member typed.

## Credit union setup and who approves it

One JSON file per credit union. It holds only policy that no system returns. Queue hours, waits, due dates, auto-credit, written confirmation and holidays are read from tool results on every call, so your settings change what the agent says with no edit here. A setup can make the agent do less, never more: the "never does" rules are fixed in `system_prompt.py`.

| Block | What it sets | Approved by |
|---|---|---|
| `identity`, `voice`, `routing` | Name, languages, greeting, 40-word turns, queue per language, wait above which a callback is offered | Grace Holloway, head of operations |
| `behaviors` | One switch per action. Off removes the tool from the model | Owen Adeyemi, compliance officer |
| `checklist`, `merchant_dispute` | Question wording per claim type, both languages; whether the member must ask the merchant first | Tasha Greene, disputes supervisor, and Owen Adeyemi |
| `person_only_jobs` | The jobs only a person does, and the line the member hears | Grace Holloway and Tasha Greene |
| `wording` | Fixed lines and the `never_say` patterns | Owen Adeyemi |

All Copperline wording is my proposal. The named people have not seen it.

## Left out, and assumptions

- No voice, no web page, no real logging.
- A caller is looked up only by the phone they call from. A member on another phone cannot be verified.
- A report from an unverified caller files no claim. Its time stays valid as `notice_time` if they verify later in the same chat; across chats it is lost.
- The mock keeps provisional credit on a withdrawn claim. The agent says nothing about it.
- Spanish handoffs go to the `spanish` queue, and to `cards` when it is closed. I assume the bilingual team can do the four jobs.
- The lock check confirms the member's words are present, not what they mean.
- Saved transcripts hold member data.

## Two things that went wrong in testing

1. **Spanish members got worse service.** Spanish replies run longer, so the 40-word check rejected four in a row on a duplicate charge. The member heard "could you say that again" after her claim was filed, and the second fallback transferred her for nothing. Now the retry is told the limit, and a retry that is still too long is cut to its leading sentences, keeping the closing question (`transcripts/f_sofia.md`).
2. **"Any way to get the money sooner?" got half an answer.** The agent offered the early credit decision and left out the bridge loan, then offered a callback to a member who had said "connect me now". The prompt now says to name every job that fits and to transfer a member who chooses to wait (`transcripts/a_jordan.md`).

## How rule 9 would be met

Not built. Every model call, tool call, guard refusal and spoken reply would go to an append-only log keyed by conversation, written from the one tool path and the one spoken-reply path that already exist. Each `behaviors` switch turns one action off. The setup would be served from a config service and re-read at the start of each conversation, so compliance can switch a behavior off well inside an hour with no deploy.

## Transcripts

`transcripts/a_jordan.md` (stolen wallet, rent due), `b_priya.md` (unknown descriptor, no claim), `c_kevin.md` (cancelled gym), `d_gus.md` (the handoff: wallet takeover). Five more cover the other members. Each has the tool calls, an outcome block and the handoff note.
