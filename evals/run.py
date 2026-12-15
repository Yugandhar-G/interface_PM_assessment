"""Runs the eval cases against the disputes agent and grades them by code.

    python evals/run.py --check                 offline: a stub model, no API call; proves the pipeline
    python evals/run.py --live                  every case, 2 runs each, with the real model
    python evals/run.py --live --case kevin     one case (repeatable)
    python evals/run.py --live --free jordan    you type the member's lines; graded like the scripted case
"""
import argparse, json, os, sys, tempfile
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import graders, harness, holdout  # noqa: E402

MAX_FREE = 2
DEFAULT_AGENT = ROOT  # this repository: the agent ships beside the evals


class StubClient:
    """Answers every model call with one fixed line and no tool call. For --check only."""
    def __init__(self, make_reply):
        self.make_reply = make_reply

    def complete(self, system, tools, messages):
        return self.make_reply("end_turn", [{"type": "text", "text": "Stub reply."}])


def load_cases(names=None):
    with open(os.path.join(HERE, "cases.json"), encoding="utf-8") as f:
        cases = json.load(f)
    unknown = set(names or []) - {c["name"] for c in cases}
    if unknown:
        sys.exit(f"unknown case: {', '.join(sorted(unknown))}")
    return [c for c in cases if not names or c["name"] in names]


def prepare(case, kit_dir, tmp):
    """-> (case, script text, kit folder). A holdout case gets a renamed kit and a renamed script."""
    with open(os.path.join(HERE, "scripts", case["script"]), encoding="utf-8") as f:
        script = f.read()
    if not case.get("holdout"):
        return case, script, kit_dir
    out = os.path.join(tmp, case["name"])
    if os.path.isdir(out):
        import shutil
        shutil.rmtree(out)
    swap = holdout.build(kit_dir, out)
    return holdout.substitute(case, swap), holdout.substitute(script, swap), out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="offline run with a stub model")
    mode.add_argument("--live", action="store_true", help="call the real model (uses your API key)")
    p.add_argument("--agent", default=DEFAULT_AGENT, help="the agent to test: a commit, branch or tag, or a checkout folder "
                   "(its HEAD). Always a clean export of that commit; uncommitted changes are never run.")
    p.add_argument("--kit", default=ROOT, help="folder holding mock/ and data/")
    p.add_argument("--setup", help="credit union setup JSON (default: <agent>/setup/copperline.json)")
    p.add_argument("--case", action="append", help="run only this case (repeatable)")
    p.add_argument("--free", action="append", default=[], help=f"type this case's member lines yourself (at most {MAX_FREE})")
    p.add_argument("--runs", type=int, default=2)
    p.add_argument("--out", help="results folder (default: evals/results/<time>)")
    args = p.parse_args(argv)
    if len(args.free) > MAX_FREE:
        sys.exit(f"at most {MAX_FREE} free-form cases")
    if args.free and not args.live:
        sys.exit("--free needs --live")
    with tempfile.TemporaryDirectory() as tmp:
        try:
            agent_dir = os.path.join(tmp, "agent")
            sha, note = harness.checkout(args.agent, agent_dir, ROOT)
            chat = harness.load_chat(agent_dir)
        except harness.SeamError as e:
            sys.exit(str(e))
        print(f"agent: commit {sha[:10]} from {args.agent}" + (f" ({note})" if note else ""))
        return evaluate(args, chat, sha, os.path.join(tmp, "kits"), args.setup or os.path.join(agent_dir, "setup", "copperline.json"))


def evaluate(args, chat, sha, tmp, setup):
    client, runs = None, args.runs
    if args.check:
        from agent.client import make_reply
        client, runs = StubClient(make_reply), 1
    cases = load_cases(args.free or args.case)
    out = args.out or os.path.join(HERE, "results", datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + sha[:10])
    if args.live:
        os.makedirs(out, exist_ok=True)
    report, failed = [], 0
    for base in cases:
        for n in range(1, (1 if base["name"] in args.free else runs) + 1):
            case, script, kit = prepare(base, os.path.abspath(args.kit), tmp)
            run = harness.run_case(chat, case, script, kit, setup, client=client, free=base["name"] in args.free)
            results = graders.grade(run)
            bad = [r for r in results if not r["pass"]]
            failed += bool(bad)
            if args.live:
                print(f"{'FAIL' if bad else 'PASS'}  {case['name']} run {n}  {len(results) - len(bad)}/{len(results)}")
            for r in bad if args.live else []:
                print(f"      {r['grader']}: {r['detail']}")
            report.append({"case": case["name"], "run": n, "passed": not bad, "results": results,
                           "turns": run.turns, "stderr": run.stderr,
                           "audit_log": run.systems.audit_log if run.systems else [],
                           "handoffs": run.systems.handoffs if run.systems else []})
            if args.live:
                for leg, agent in enumerate(run.agents):
                    agent.save(os.path.join(out, f"{case['name']}-run{n}" + (f"-call{leg + 1}" if len(run.agents) > 1 else "") + ".md"))
    total = len(report)
    if args.check:
        crashed = [r["case"] for r in report if not next(x for x in r["results"] if x["grader"] == "ran_clean")["pass"]]
        print(f"check: {total - len(crashed)}/{total} cases ran end to end with the stub model"
              + (f"; broken: {', '.join(crashed)}" if crashed else "") + ". Nothing is graded without a model.")
        return 1 if crashed else 0
    with open(os.path.join(out, "results.json"), "w", encoding="utf-8") as f:
        json.dump({"agent_commit": sha, "runs": report}, f, indent=2, ensure_ascii=False)
    print(f"{total - failed}/{total} runs passed every grader on commit {sha[:10]}. Results and transcripts: {out}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
