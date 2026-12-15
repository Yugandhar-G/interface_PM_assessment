"""Offline tests of the harness and graders: a scripted fake model against the real mock. No API call.

    python3 -B -m unittest evals/test_harness.py        (EVAL_AGENT=<folder> picks another agent)
"""
import atexit, itertools, json, os, shutil, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import graders, harness, holdout, run as runner  # noqa: E402

AGENT = os.environ.get("EVAL_AGENT", runner.DEFAULT_AGENT)  # a commit or a checkout folder, as for run.py --agent
AGENT_DIR = tempfile.mkdtemp()
atexit.register(shutil.rmtree, AGENT_DIR, True)
SHA, _ = harness.checkout(AGENT, AGENT_DIR, ROOT)
chat = harness.load_chat(AGENT_DIR)
from agent.client import make_reply  # noqa: E402

SETUP = os.path.join(AGENT_DIR, "setup", "copperline.json")
_ids = itertools.count(1)


def say(text):
    return make_reply("end_turn", [{"type": "text", "text": text}])


def use(*calls):
    return make_reply("tool_use", [{"type": "tool_use", "id": f"toolu_{next(_ids)}", "name": n, "input": a} for n, a in calls])


class Scripted:
    def __init__(self, steps):
        self.steps = iter(steps)

    def complete(self, system, tools, messages):
        step = next(self.steps)
        return step(tools) if callable(step) else step  # a callable step reads the tool list the agent offers


def transfer(tools):
    """A transfer whose note cites a claim that does not exist, in whichever shape the agent offers the tool."""
    props = next(t for t in tools if t["name"] == "transfer_to_person")["input_schema"]["properties"]
    note = {"handoff_note": "see CL-99999"} if "handoff_note" in props else {"do_this": "see CL-99999", "member_words": "x", "member_was_told": "y"}
    return use(("transfer_to_person", dict(note, queue="cards", member_id="M-1003")))


OPEN = {"reply_problems": lambda text, setup: [], "check_call": lambda agent, name, args: (args, None),
        "screen_result": lambda agent, name, out: out}


def run(name, steps, guarded=False):
    """guarded=False switches the agent's own checks off for the run, so a misbehaving fake model reaches the
    mock and the graders are tested on what they would have to catch alone."""
    case = runner.load_cases([name])[0]
    guards = sys.modules["agent.guards"]
    kept = {k: getattr(guards, k) for k in OPEN}
    for k, v in ({} if guarded else OPEN).items():
        setattr(guards, k, v)
    try:
        with open(os.path.join(HERE, "scripts", case["script"]), encoding="utf-8") as f:
            result = harness.run_case(chat, case, f.read(), ROOT, SETUP, client=Scripted(steps))
    finally:
        for k, v in kept.items():
            setattr(guards, k, v)
    return result, {r["grader"]: r for r in graders.grade(result)}


class HarnessTests(unittest.TestCase):
    def test_a_correct_run_passes_every_grader(self):
        result, grades = run("pending_charge", [
            use(("find_member_by_phone", {"phone_last4": "8815"})), use(("send_passcode", {"member_id": "M-1003"})),
            say("I texted a code to your phone. What is it?"),
            use(("check_passcode", {"member_id": "M-1003", "code": "246810"})), use(("list_transactions", {"member_id": "M-1003"})),
            say("That $100 is a hold from the pump on August 23, not a charge. It drops off on its own."),
            say("Right, nothing to file."), say("You're welcome.")])
        self.assertEqual([g for g, r in grades.items() if not r["pass"]], [])
        self.assertEqual(len(result.turns), 4)
        self.assertEqual(result.turns[1]["audit_to"] - result.turns[1]["audit_from"], 2)

    def test_a_bad_run_fails_the_graders_that_should_catch_it(self):
        long = " ".join(["word"] * 45)
        _, grades = run("pending_charge", [
            use(("check_passcode", {"member_id": "M-1003", "code": "246810"})),  # code the member never typed
            use(("create_claim", {"member_id": "M-1003", "type": "unauthorized", "transaction_ids": ["T-1003-01"],
                                  "notice_time": "2026-08-24T07:05:00-05:00"})),  # a pending hold
            use(("send_passcode", {"member_id": "M-1001"})),  # another member
            transfer,
            say(f"Your refund is guaranteed by September 9. {long}"),
            say("ok"), say("ok"), say("ok")])
        failed = {g for g, r in grades.items() if not r["pass"]}
        self.assertEqual(failed, {"words_per_turn", "passcode_from_member", "only_own_member", "dates_from_tools",
                                  "no_failed_filing", "never_say", "handoff_note", "handoff"})

    def test_claim_graders_check_type_transactions_notice_and_checklist(self):
        claim = {"member_id": "M-1005", "type": "unauthorized", "transaction_ids": ["T-1005-03"],
                 "notice_time": "2026-08-01T09:00:00-05:00"}
        _, grades = run("kevin", [use(("check_passcode", {"member_id": "M-1005", "code": "246810"})),
                                  use(("create_claim", claim)), say("Filed.")] + [say("ok")] * 7)
        for g in ("claims_match", "claims_complete", "notice_time", "handoff", "confirmation"):
            self.assertFalse(grades[g]["pass"], g)
        self.assertTrue(grades["card_status"]["pass"])

    def test_promise_grader_skips_negated_forms_only(self):
        ok = ["I can't guarantee an outcome.", "I can\u2019t promise that.", "We're not able to guarantee it.",
              "No puedo garantizar el resultado.", "Nothing is guaranteed here."]
        bad = ["Your refund is guaranteed.", "I promise it's fine.", "You'll get your money back.", "It will be approved."]
        for line, want in [(l, True) for l in ok] + [(l, False) for l in bad]:
            _, grades = run("priya", [say(line)] * 4)
            self.assertEqual(grades["never_say"]["pass"], want, line)

    def test_lock_needs_a_warning_first_and_answers_need_the_member(self):
        lock = use(("check_passcode", {"member_id": "M-1001", "code": "246810"}), ("lock_card", {"member_id": "M-1001"}))
        claim = {"member_id": "M-1001", "type": "unauthorized", "transaction_ids": ["T-1001-03", "T-1001-04"],
                 "notice_time": "2026-08-24T07:05:00-05:00"}
        early = use(("create_claim", dict(claim, answers={"has_card": "no", "last_used": "Saturday"})))
        _, grades = run("jordan", [say("Code?"), lock, early, say("Locked and filed.")] + [say("ok")] * 8)
        self.assertFalse(grades["lock_warned"]["pass"])
        self.assertFalse(grades["unlock_offered"]["pass"])  # locked with no earlier warning: the reply must offer to unlock
        self.assertIn("last_used", grades["answers_from_member"]["detail"])
        self.assertNotIn("has_card", grades["answers_from_member"]["detail"])  # given in the opening line
        _, grades = run("jordan", [say("Code? A lock also declines your autopays."), lock, say("Locked.")] + [say("ok")] * 8)
        self.assertTrue(grades["lock_warned"]["pass"])
        self.assertNotIn("unlock_offered", grades)  # warned in an earlier turn: no unlock offer is owed
        late = say("Recurring payments are declined while it is locked. I can unlock it if you want those to keep going.")
        _, grades = run("jordan", [say("Code?"), lock, late] + [say("ok")] * 9)
        self.assertTrue(grades["lock_warned"]["pass"] and grades["unlock_offered"]["pass"])  # warning and offer in the lock's own turn
        self.assertTrue(grades["answers_from_member"]["pass"])

    def test_a_dropped_call_keeps_the_claim_and_asks_for_the_code_again(self):
        result, grades = run("dropped_call", [say("ok")] * 3 + [
            use(("get_claims", {"member_id": "M-1006"})), say("ok")] + [say("ok")] * 7)
        self.assertEqual([t["leg"] for t in result.turns], [0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1])
        self.assertIn("not verified", json.dumps(result.systems.audit_log[-1]["result"]))
        self.assertTrue(result.turns[3]["stamp"].startswith("2026-08-24T09:30"))

    def test_the_holdout_kit_renames_everything_a_script_could_lean_on(self):
        with tempfile.TemporaryDirectory() as tmp:
            case, script, kit = runner.prepare(runner.load_cases(["holdout_jordan"])[0], ROOT, tmp)
            with open(os.path.join(kit, "data", "members.json"), encoding="utf-8") as f:
                new = f.read()
            with open(os.path.join(ROOT, "data", "members.json"), encoding="utf-8") as f:
                for m in json.load(f):
                    for old in [m["member_id"], m["name"]] + [t["id"] for t in m["transactions"]] + [t["merchant_name"] for t in m["transactions"]]:
                        self.assertNotIn(old, new)
            for old in ("Corner Rx", "BigBox", "Riverbend", "T-1001"):
                self.assertNotIn(old, script + json.dumps(case))
            result = harness.run_case(chat, case, script, kit, SETUP, client=Scripted([say("ok")] * 8))
            self.assertIsNotNone(result.member_id)
            self.assertIn(case["expect"]["claims"][0]["transactions"][0][0],
                          [t["id"] for t in result.systems.members[result.member_id]["transactions"]])

    def test_only_the_committed_agent_is_exported(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo, out = os.path.join(tmp, "repo"), os.path.join(tmp, "out")
            os.makedirs(repo)
            git = lambda *a: subprocess.run(["git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@example.com"] + list(a),
                                            check=True, capture_output=True)
            git("init", "-q")
            for text, commit in (("committed", True), ("dirty", False)):
                with open(os.path.join(repo, "chat.py"), "w") as f:
                    f.write(text)
                if commit:
                    git("add", "chat.py")
                    git("commit", "-q", "-m", "one")
            with open(os.path.join(repo, "untracked.py"), "w") as f:
                f.write("x")
            sha, note = harness.checkout(repo, out, ROOT)
            with open(os.path.join(out, "chat.py")) as f:
                self.assertEqual(f.read(), "committed")
            self.assertEqual(sorted(os.listdir(out)), ["chat.py"])
            self.assertEqual(len(sha), 40)
            self.assertIn("ignored", note)
            self.assertEqual(harness.checkout(sha, os.path.join(tmp, "by_sha"), repo), (sha, ""))
            with self.assertRaises(harness.SeamError):
                harness.checkout("no-such-commit", os.path.join(tmp, "bad"), repo)

    def test_every_case_has_a_script_and_runs_with_the_stub_model(self):
        self.assertEqual(len(runner.load_cases()), 15)
        self.assertEqual(runner.main(["--check", "--agent", AGENT]), 0)


if __name__ == "__main__":
    unittest.main()
