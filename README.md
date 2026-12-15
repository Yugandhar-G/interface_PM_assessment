# Copperline disputes agent

## What this is

A terminal chat agent for card disputes at Copperline Credit Union (fictional), on the kit's mock systems. It verifies the member, files the claim, locks the card if asked, texts the details, and transfers or books a callback with a note if only a person can help (`HANDOFF.md`).

- **It finishes:** passcode check, charge explanations, all three claim types with the checklist, lock and reissue, claim updates, text or email. Turns of 40 words or fewer.
- **It hands to a person:** early credit decision, bridge loan, wallet device removal, merchant block, an unverifiable member, or one who still asks.
- **It never:** decides a claim, promises an outcome, puts conditions on an unauthorized claim, hints the member or family made a charge, or acts for anyone but the caller.

## Set up (once)

You need Python 3.10 or newer. On a Mac, type `python3`; plain `python` may not exist until the venv is on.

```
git clone https://github.com/Yugandhar-G/interface_PM_assessment
cd interface_PM_assessment
python3 -m venv .venv
source .venv/bin/activate
pip install -U anthropic
```

Then sign in to Anthropic. The simplest way is an API key. Make one at [console.anthropic.com/settings/keys](https://console.anthropic.com/settings/keys), then run:

```
export ANTHROPIC_API_KEY="sk-ant-..."
```

Put that line in `~/.zshrc` to keep it. There is no `.env` file support. Two other ways also work: set `ANTHROPIC_AUTH_TOKEN` (a bearer token the SDK reads; not tried by me), or run `ant auth login` once. A set key wins.

## Run it

In every new terminal, run `source .venv/bin/activate` first.

```
python chat.py --phone 4471
```

You type as the member. The passcode is `246810`. `--phone` is the last four digits of the calling number and picks the member: 4471 is Jordan, 2290 is Priya, 3376 is Kevin. Without it, the chat asks.

Commands for the operator, typed in the chat:

- `/log` shows tool calls. `/out` shows texts, emails and handoffs.
- `/time 2026-08-29T22:40` moves the clock. `/save file.md` saves the chat and the note. `/quit` ends.
- Start flags: `--now <ISO time>` sets the clock; `--script file` replays member lines.

## Test it

```
python -B -m unittest discover -s tests              # offline tests, no key
python evals/run.py --check                          # 15 eval cases on a stub, no key
python evals/run.py --live --case jordan --runs 1    # one live case, uses your key
```

`python evals/run.py --live` runs all 15 cases twice.

## Use your own kit or credit union

```
python chat.py --kit /path/to/kit --setup /path/to/other.json --phone 1234
```

- **Kit:** a folder with `mock/systems.py` (a `Systems` class), `mock/tools.json` and `data/*.json`. Trust its code.
- **Setup:** copy and edit `setup/copperline.json`; `tests/setups/larkspur.json` is a second credit union.
- **Must match the kit:** checklist keys, claim types, queues.
- A bad setup stops startup, naming the key, e.g. `routing.offer_callback_over_wait_minutes is missing`.

## The setup, and who approves each part

Only policy, in `setup/copperline.json`. Setting `behaviors.send_text` to `false` removes that tool; no code change.

| Block | Sets | Approved by |
|---|---|---|
| `identity`, `voice`, `routing` | Name, languages, greeting, turn length, queues, callback threshold | Grace Holloway, head of operations |
| `behaviors` | One switch per action | Owen Adeyemi, compliance officer |
| `checklist`, `merchant_dispute` | Question wording; merchant-first rule | Tasha Greene, disputes supervisor, and Owen Adeyemi |
| `person_only_jobs` | Jobs only a person does | Grace Holloway and Tasha Greene |
| `wording` | Fixed lines and `never_say` patterns | Owen Adeyemi |

Copperline wording is my unreviewed proposal. The handoff note's fields are fixed in code; I propose Tasha Greene as their approver.

## Assumptions and decisions

Choices where the brief was unclear. More: `HANDOFF.md`.

1. **One agent, a plain tool loop on the Messages API, no framework.**
2. **Facts come from tool output**, policy from the setup, the safety floor from code.
3. **A person only if the member needs something the agent has no tool for and a person can do it.**
4. **The systems are the memory.** No log file.
5. **Dropped calls:** file once the member heard the details and still denies it, then finish later with `update_claim`.
6. **8 tool rounds a turn at most, then a fallback line**; a second one in a row hands off.
7. **Only the caller's phone finds a member**, and only a passcode the member typed counts.
8. **English and Spanish,** as the brief scopes it (rule 8).

## If something goes wrong

Model errors print `error: model call failed: <message>`; the member hears "Sorry, could you tell me once more what you need?"

| Message starts | Fix |
|---|---|
| `no API key or login found`, `the API key or login was rejected` | Set a valid `ANTHROPIC_API_KEY` or run `ant auth login` |
| `API usage limit reached` | Raise the limit and add credit in Console, or use another workspace key |
| `model ... was not found` | Change `MODEL` in `agent/client.py` |
| `cannot reach the Anthropic API` | Check the network, retry |
| `The anthropic package is missing`, `error: setup` or `error: kit file` | `pip install -U anthropic`; fix the named key or path |

## How rule 9 would be met

Not built. Every model call, tool call, refused reply and spoken reply would go to an append-only log. Each `behaviors` switch turns one action off. Identity, read and handoff tools have no switch; the way to a person stays. The setup is re-read at each conversation start; a switch works within the hour.

## Testing, and two things that went wrong

15 scripted conversations, 2 runs each, graded by code. Last full live run (14 cases, commit `ac46bd6`): 27 of 28 passed. Later changes (unlock offer, trim order, `lock_first` case) pass offline tests, not run live.

1. **A filed claim ended in "say that again".** In a Spanish run a 47-word reply was rejected; the retry, "Recibirá crédito provisional", hit the `never_say` promise rule. Then came the fallback line. Now a setup line says "Provisional credit is due by <date>" in each language, and the prompt forbids "will receive". Both Spanish runs passed.
2. **A checklist answer the member never gave.** "no. not mine" answered another question, yet the agent wrote `has_card = No`. Now it records only the member's words.

Transcripts: `transcripts/`.
