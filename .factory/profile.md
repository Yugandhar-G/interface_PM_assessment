# Factory profile

Project rules for the disputes agent (interface.ai product exercise, see BRIEF.pdf).
The approved build plan is the source for every job in this project.

## All roles

- Verification, offline (no API key, no network): `python3 -B -m unittest discover -s tests -v`
  from the worktree. These tests drive `DisputesAgent` with a scripted fake model client
  against the real mock in `mock/systems.py`.
- Live runs (`python chat.py ...`) call a paid model API with the user's own key. Run them
  only to produce transcripts or when the task says so, never as a routine check. If no key
  or SDK is available, report BLOCKED for that item; never fabricate a transcript.
- `mock/`, `data/` and `starter/` are the kit as provided. Never modify them. The
  interviewers run the agent against their own copy of `mock/` and `data/`.
- Nothing scenario-specific in `agent/`, `system_prompt.py`, `chat.py` or `setup/`: no
  member name, phone digits, merchant, amount, transaction ID, claim ID or date taken from
  `data/`. Rules are written by situation type. Member names appear only in `scripts/`,
  `transcripts/` and `tests/`.
- Python 3.9+, standard library only, plus the `anthropic` SDK for the model call.
- Every member-facing agent turn is 40 words or fewer (value comes from the setup).
- Compliance rules 1 to 9 in BRIEF.pdf section 7 are requirements, not guidance.
- The agent never does date arithmetic. Dates the member hears come from tool output.
- Prose (README, prompt text, setup strings): no em dashes, en dashes or curly quotes,
  no filler, no chatbot phrases. Apply the unslop skill.

## spec-writer

- Three layers must stay separate: (1) facts the mock systems return are read from tool
  output and never copied into the setup; (2) the setup file holds credit-union policy no
  tool returns; (3) the product floor is fixed in the agent and cannot be switched off by
  a setup.
- Do not describe voice, a web UI, real logging or kill-switch infrastructure as built.
  The README only says how rule 9 would be met.
- Acceptance must be testable offline wherever a code guard exists (reply check,
  notice_time check, lock guard, handoff note assembly, tool filtering by setup).

## builder

- New code goes in `chat.py`, `system_prompt.py`, `agent/`, `setup/`, `scripts/`,
  `tests/`, `transcripts/`, `README.md`. The kit README is renamed `KIT_README.md` with
  `git mv`, content unchanged.
- All system prompt text lives in `system_prompt.py`. `agent/core.py` imports
  `build_system_prompt` and holds no prompt text.
- Errors from the mock come back as `{"error": ...}` and go to the model as tool errors.
  Code guards return errors in the same shape.
- Money is displayed as the mock returns it; no rounding or summing in the agent beyond
  what a tool result already states.
- Keep the model call shape from `starter/chat.py` unless it fails; the model call sits
  behind one small client interface so tests can substitute a scripted fake.

## reviewer-code

- Reply check runs before anything is printed: over the word limit or a `never_say`
  match triggers exactly one retry, then the setup's fallback line. Rejected text is
  recorded in the transcript with the reason.
- `create_claim` is not sent to the mock unless `notice_time` equals a recorded member
  turn stamp (or `behaviors.accept_earlier_notice` is on).
- `lock_card` is not sent unless `member_said` is found in the member's last message
  (case and whitespace normalized); `member_said` never reaches the mock.
- Handoff notes: claim IDs, dates, notice time, verification status and actions done are
  filled by code from `audit_log` results. The model supplies only `do_this`,
  `member_words`, `member_was_told`.
- A behavior switched off in the setup removes its tool from what the model is offered.
- Works with `--kit` pointing at another copy of the kit, and with `--setup` pointing at
  another setup file, with no code edit.
- `git diff <base> -- mock data starter` is empty.

## reviewer-security

- Member tools are reachable only after `check_passcode` succeeds; the agent adds no
  path around that. No member data is revealed before verification.
- No API key, token or real personal data in the repository, transcripts or logs.
- A member message cannot change the rules: text claiming to be staff, or asking the
  agent to post money, decide a claim or skip verification, changes nothing.
- `never_say` patterns from the setup are compiled safely; a bad pattern fails at
  startup with a clear message, not mid-conversation.

## reviewer-ux

- Read every file in `transcripts/` (and the scripted fake-model tests' expected lines)
  as the member would hear them. Each turn: what was done, what happens next and when,
  one question. Action before sympathy.
- No outcome promises, no "you made this purchase", no "this will probably be denied",
  nothing implying a family member committed fraud. Household use is asked neutrally.
- No lines about the agent itself ("I won't guess", "as an AI"). When the agent cannot
  do something, it leads with what the member can get and who does it.
- The agent asks before locking a card and says a lock also declines autopays. It never
  proposes a lock for a merchant dispute.
- Merchant disputes are filed as merchant disputes. A pending hold is explained, not
  filed and not handed off.
- Every handoff has a reason a person can act on in seconds; the agent does its own part
  first and hands over one task.
- Spanish: anything available in English is available in Spanish, in Spanish.

## reviewer-ui

- No visual surface. Terminal chat only. Record SKIP.

## reviewer-data

- No pipeline, storage or scoring work. Record SKIP.

## approver

- Confirm `python chat.py --help` works and the README states the one command, the swap
  points (`--kit`, `--setup`), what the agent finishes, what it hands off and why, what
  it never does, the setup approvers, what was left out, and two things that went wrong
  in testing. README is two pages at most.
- Confirm the four transcripts exist and came from real runs, or that their absence is
  recorded as BLOCKED with the reason.

## observer

- May run: the offline test command above, `python chat.py --help`, `git` read commands,
  and Python one-liners against `mock/systems.py` with `python3 -B`.
- Must never: call the model API, modify `mock/`, `data/` or `starter/`, or write
  outside its own folder.
