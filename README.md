# Copperline disputes agent

## What this is

A terminal chat agent that handles card disputes for Copperline Credit Union (fictional), using only the kit's mock systems. A member says a charge is wrong. The agent verifies them, files the claim, locks the card if asked, and texts the details. When only a person can help, it transfers or books a callback with a note (`HANDOFF.md`).

- **Finishes itself:** passcode check, explaining charges and holds, all three claim types with the full checklist, lock and reissue, claim updates, text or email confirmation. Turns are 40 words or fewer.
- **Hands to a person:** early credit decision, bridge loan, wallet device removal, merchant block, a member it cannot verify, or one who still asks for a person.
- **Never:** decides a claim, promises an outcome, puts conditions on an unauthorized claim, hints the member or family made a charge, or acts for anyone but the caller.

## Set up

Python 3.10 or newer (the SDK needs it).

```
python3 -m venv .venv && source .venv/bin/activate
pip install -U anthropic
```

Credentials. The code calls `anthropic.Anthropic()` with no arguments. First match wins:

1. **API key.** Create one at https://console.anthropic.com/settings/keys, then `export ANTHROPIC_API_KEY="sk-ant-..."` (add it to `~/.zshrc` to keep it). There is no .env support.
2. **`ANTHROPIC_AUTH_TOKEN`**, a bearer token. The SDK reads it; I have not tried one.
3. **`ant auth login`**, once. If a key is also set, the key wins.

The model is set in `agent/client.py`. The account needs credit.

## Run it

```
python chat.py --phone 4471
```

`--phone` is the last four digits of the calling number. It picks the member (4471 is one, 2290 another). Leave it out and the chat asks. Type as the member. Slash commands never reach the model:

- `/time 2026-08-29T22:40` moves the mock clock. `/log` prints every tool call. `/out` prints texts, emails and handoffs.
- `/save file.md` saves the transcript and handoff note. `/quit` ends the chat.
- `--now <ISO time>` sets the starting clock; `--script file` replays member lines.

**Tests, no key:** `python -B -m unittest discover -s tests`. **Evals:** `python evals/run.py --check` runs 15 cases offline with a stub. `python evals/run.py --live` uses your key (`--case kevin --runs 1` for one).

## Use your own kit or credit union

```
python chat.py --kit /path/to/kit --setup /path/to/other.json --phone 1234
```

- **Kit:** a folder with `mock/systems.py` (a `Systems` class), `mock/tools.json` and `data/*.json`. That code runs, so trust it. Or overwrite `mock/` and `data/` here.
- **Setup:** copy `setup/copperline.json` and edit. `tests/setups/larkspur.json` is a second credit union.
- **What must match:** checklist keys are the kit's `create_claim` answer fields, claim types its `type` values, queues its queue names. A kit tool with no behavior switch is not offered, and startup names it.
- **A bad setup** stops startup with one line naming the key: `error: setup x.json: routing.offer_callback_over_wait_minutes is missing`.

## The setup, and who approves each part

`setup/copperline.json` holds policy only. Set `behaviors.send_text` to `false` and that tool is gone, with no code change.

| Block | Sets | Approved by |
|---|---|---|
| `identity`, `voice`, `routing` | Name, languages, greeting, 40-word turns, queues, callback threshold | Grace Holloway, head of operations |
| `behaviors` | One switch per action | Owen Adeyemi, compliance officer |
| `checklist`, `merchant_dispute` | Question wording; merchant-first rule | Tasha Greene, disputes supervisor, and Owen Adeyemi |
| `person_only_jobs` | Jobs only a person does | Grace Holloway and Tasha Greene |
| `wording` | Fixed lines and `never_say` patterns | Owen Adeyemi |

All Copperline wording is my proposal. These people have not reviewed it. The handoff note's fields are fixed in code; I propose Tasha Greene as their approver.

## Assumptions and decisions

Where the brief was unclear, I chose this. Smaller ones are in `HANDOFF.md`.

1. **One agent, a plain tool loop on the Messages API, no framework.**
2. **Facts come from tool output;** policy is in the setup; the safety floor is in code.
3. **A person only if the member needs something, the agent has no tool for it, and a person can do it.**
4. **The systems are the memory.** No conversation log file.
5. **Dropped calls:** file once the member has heard the charge details and still says it is not theirs. Finish later with `update_claim`.
6. **8 tool rounds a turn at most, then a fallback line;** a second one in a row hands off.
7. **Only the caller's phone finds a member,** and only a passcode the member typed counts.
8. **English and Spanish,** as the brief scopes it (rule 8).

## If something goes wrong

A model failure prints `error: model call failed: <message>`, and the member hears "Sorry, could you tell me once more what you need?"

| Message starts | Fix |
|---|---|
| `no API key or login found`, `the API key or login was rejected` | Set a valid `ANTHROPIC_API_KEY` or run `ant auth login` |
| `API usage limit reached` | Raise the limit and add credit in Console, or use another workspace's key |
| `model ... was not found` | Change `MODEL` in `agent/client.py` |
| `cannot reach the Anthropic API` | Check the network and retry |
| `The anthropic package is missing` | `pip install -U anthropic` in the active environment |
| `error: setup` or `error: kit file` | Fix the named key or path |

## How rule 9 would be met

Not built. Every model call, tool call, refused reply and spoken reply would go to an append-only log. Each `behaviors` switch turns one action off. Identity, read and handoff tools have no switch, so the way to a person stays. The setup would be re-read when each conversation starts, so a switch takes effect within the hour.

## Testing, and two things that went wrong

15 scripted conversations, 2 runs each, graded by code; no model plays the member. Last full live run (14 cases, commit `ac46bd6`): 27 of 28 passed. Later changes (the unlock offer, the trim order, the `lock_first` case) pass the offline tests but have not been run live.

1. **A filed claim ended in "say that again".** In a Spanish run a 47-word reply was rejected, then the retry said "Recibirá crédito provisional", which the `never_say` promise rule rejected. The member got the fallback line after the work was done. Now a setup line says "Provisional credit is due by <date>" in each language, and the prompt forbids "will receive". Both Spanish runs then passed.
2. **A checklist answer the member never gave.** The member said "no. not mine" to another question. The agent wrote `has_card = No` on the claim. Now it records only what the member said, and a grader checks it.

Transcripts: `transcripts/` (Jordan, Priya, Kevin, Gus for the handoff). Sources: the brief and the kit.
