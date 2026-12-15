"""Runs one case through the agent's own chat.main and records what the graders need.

The agent is always one committed state, exported to a temporary folder; its repository is never written to. Two names in its chat module are
wrapped for the length of a run: load_systems (to keep the mock's state) and DisputesAgent (to record
each turn). Everything else, including how the tool list and the prompt are built, is the agent's own.
"""
import contextlib, importlib, io, json, os, subprocess, sys, tarfile, tempfile

NOTICE = "#@notice"   # script line: the next member line is where the member first says a charge is wrong
NEWCALL = "/newcall"  # script line: the conversation drops; what follows is a new one on the same systems
ANSWER = "#@answer"   # script line "#@answer key [key ...]": the next member line is where the member gives these checklist answers


class SeamError(Exception):
    pass


def _git(repo, *args):
    r = subprocess.run(["git", "-C", repo] + list(args), capture_output=True, text=True)
    if r.returncode:
        raise SeamError(f"git {' '.join(args)} failed in {repo}: {r.stderr.strip()}")
    return r.stdout.strip()


def checkout(agent, dest, repo):
    """Export one committed state of the agent into dest. -> (commit sha, note about uncommitted changes).

    agent is a folder inside a git checkout (its HEAD is used) or a commit, branch or tag in `repo`.
    Uncommitted changes never reach dest. Only `git archive` runs, so no repository is written to.
    """
    note = ""
    if os.path.isdir(agent):
        repo, rev = os.path.abspath(agent), "HEAD"
        if _git(repo, "status", "--porcelain"):
            note = "uncommitted changes there are ignored"
    else:
        rev = agent
    sha = _git(repo, "rev-parse", "--verify", rev + "^{commit}")
    tar = os.path.join(dest, "agent.tar")
    os.makedirs(dest, exist_ok=True)
    _git(_git(repo, "rev-parse", "--show-toplevel"), "archive", "--format=tar", "-o", tar, sha)
    with tarfile.open(tar) as t:
        t.extractall(dest)
    os.unlink(tar)
    return sha, note


def load_chat(agent_dir):
    sys.dont_write_bytecode = True  # no __pycache__ in the agent's folder
    agent_dir = os.path.abspath(agent_dir)
    if not os.path.isfile(os.path.join(agent_dir, "chat.py")):
        raise SeamError(f"the agent commit has no chat.py at its top level")
    if agent_dir not in sys.path:
        sys.path.insert(0, agent_dir)
    chat = importlib.import_module("chat")
    missing = [n for n in ("main", "DisputesAgent", "load_systems") if not hasattr(chat, n)]
    if missing:
        raise SeamError(f"{agent_dir}/chat.py no longer has {missing}; update evals/harness.py")
    return chat


def parse_script(text):
    """-> (legs, notice, answers): one list of lines per conversation, the member line marked as notice,
    and for each marked checklist key the member line that first gives it."""
    legs, notice, mark, answers, keys = [[]], None, False, {}, []
    for line in map(str.strip, text.splitlines()):
        if line == NOTICE:
            mark = True
        elif line.startswith(ANSWER):
            keys += line.split()[1:]
        elif line == NEWCALL:
            legs.append([])
        elif line and not line.startswith("#"):
            legs[-1].append(line)
            if not line.startswith("/"):
                notice = notice or (line if mark else None)
                answers.update({k: line for k in keys if k not in answers})
                mark, keys = False, []
    return legs, notice, answers


class Run:
    def __init__(self, case, setup):
        self.case, self.setup = case, setup
        self.turns, self.agents, self.systems = [], [], None
        self.base_claims, self.notice, self.answers, self.stderr, self.crash = set(), None, {}, "", None

    @property
    def member_id(self):  # the member the calling phone belongs to, read from the data, not through a tool
        return next((m["member_id"] for m in self.systems.members.values()
                     if m["phone_last4"] == self.case["phone"]), None)

    @property
    def new_claims(self):
        return [c for cid, c in self.systems.claims.items() if cid not in self.base_claims]


def run_case(chat, case, script_text, kit_dir, setup_path, client=None, free=False):
    """client=None lets chat.main build the real model client. free=True reads member lines from the keyboard."""
    with open(setup_path, encoding="utf-8") as f:
        run = Run(case, json.load(f))
    legs, run.notice, run.answers = ([None], None, {}) if free else parse_script(script_text)
    real_agent, real_load = chat.DisputesAgent, chat.load_systems

    def load(kit, now=None):
        if run.systems is None:
            run.systems = real_load(kit, now)
            run.base_claims = set(run.systems.claims)
        else:
            run.systems.verified.clear()  # a new conversation: the member has to be verified again
        return run.systems

    def make(*args, **kwargs):
        agent = real_agent(*args, **kwargs)
        inner = agent.turn

        def turn(text):
            log = run.systems.audit_log
            t = {"leg": len(run.agents) - 1, "member": text, "stamp": run.systems.now.isoformat(),
                 "audit_from": len(log), "audit_to": len(log), "reply": None, "error": None}
            run.turns.append(t)
            try:
                t["reply"] = inner(text)
                return t["reply"]
            except Exception as e:
                t["error"] = repr(e)
                raise
            finally:
                t["audit_to"] = len(log)

        agent.turn = turn
        run.agents.append(agent)
        return agent

    chat.DisputesAgent, chat.load_systems = make, load
    err = io.StringIO()
    try:
        for leg in legs:
            argv = ["--kit", kit_dir, "--setup", setup_path, "--phone", case["phone"]]
            if leg is None:
                rc = chat.main(argv, client=client)
            else:
                with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
                    f.write("\n".join(leg) + "\n")
                try:
                    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
                        rc = chat.main(argv + ["--script", f.name], client=client)
                finally:
                    os.unlink(f.name)
            if rc:
                run.crash = f"chat.main returned {rc}"
                break
    except EOFError:
        pass  # Ctrl-D in a free-form run
    except Exception as e:
        run.crash = repr(e)
    finally:
        chat.DisputesAgent, chat.load_systems = real_agent, real_load
        run.stderr = err.getvalue()
    return run
