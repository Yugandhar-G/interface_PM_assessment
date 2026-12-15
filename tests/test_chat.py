import contextlib
import copy
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from helpers import ROOT, SETUP, SETUP_PATH, results_in
import chat
from fakes import ScriptedClient, raises, text_reply, tool_reply


def run_chat(lines, client, extra_args=()):
    """Run chat.main on a script file; return (exit code, stdout, stderr)."""
    with tempfile.TemporaryDirectory() as tmp:
        script = os.path.join(tmp, "script.txt")
        with open(script, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = chat.main(["--phone", "4471", "--script", script, *extra_args], client=client)
    return code, out.getvalue(), err.getvalue()


def tree_hash(folder):
    h = hashlib.sha256()
    for base, _, files in sorted(os.walk(folder)):
        for name in sorted(files):
            with open(os.path.join(base, name), "rb") as f:
                h.update(name.encode() + f.read())
    return h.hexdigest()


class ChatCommandsTest(unittest.TestCase):
    def test_flags_commands_and_script_rules(self):  # AC 17
        client = ScriptedClient([tool_reply([("find_member_by_phone", {"phone_last4": "4471"})]), text_reply("first reply"),
                                 text_reply("second reply")])
        with tempfile.TemporaryDirectory() as tmp:
            saved = os.path.join(tmp, "out.md")
            code, out, _ = run_chat(["# a comment", "", "hello", "/time 2026-08-31T09:00:00-05:00", "again",
                                     "/log", "/out", f"/save {saved}", "/quit", "never run"],
                                    client, ["--now", "2026-08-29T22:40:00-05:00"])
            with open(saved, encoding="utf-8") as f:
                text = f.read()
        self.assertEqual(code, 0)
        self.assertIn("now Saturday 2026-08-29T22:40", client.requests[0][2][0]["content"])
        self.assertIn("clock: 2026-08-31T09:00", out)
        self.assertIn("now Monday 2026-08-31T09:0", client.requests[2][2][-1]["content"])
        self.assertIn('"tool": "find_member_by_phone"', out)
        for key in ('"texts"', '"emails"', '"handoffs"'):
            self.assertIn(key, out)
        self.assertIn(f"saved {saved}", out)
        printed = out.splitlines()
        self.assertEqual([l for l in printed if l.startswith("member> ")], ["member> hello", "member> again"])
        self.assertEqual([l for l in printed if l.startswith("agent> ")], ["agent> first reply", "agent> second reply"])
        self.assertEqual(len(client.requests), 3)  # nothing after /quit, no turn for comments or blank lines
        for part in ("**Member:** hello", "**Agent:** first reply", "`find_member_by_phone(",
                     "## Texts, emails and handoffs\n\n```json\n"):
            self.assertIn(part, text)

    def test_model_error_is_printed_and_the_script_goes_on(self):  # AC 14 (chat part)
        client = ScriptedClient([raises(RuntimeError("model down")), text_reply("back")])
        code, out, err = run_chat(["first", "second"], client)
        self.assertEqual(code, 0)
        self.assertIn("error: model down", err)
        self.assertIn("agent> back", out)


class ChatStartupTest(unittest.TestCase):
    def test_copied_kit_is_used(self):  # AC 15
        before = tree_hash(os.path.join(ROOT, "data")), tree_hash(os.path.join(ROOT, "mock"))
        with tempfile.TemporaryDirectory() as tmp:
            for part in ("mock", "data"):
                shutil.copytree(os.path.join(ROOT, part), os.path.join(tmp, part))
            members_path, tools_path = os.path.join(tmp, "data", "members.json"), os.path.join(tmp, "mock", "tools.json")
            with open(members_path, encoding="utf-8") as f:
                members = json.load(f)
            members[0]["phone_last4"] = "0000"
            with open(members_path, "w", encoding="utf-8") as f:
                json.dump(members, f)
            with open(tools_path, encoding="utf-8") as f:
                tools = json.load(f)
            tools[0]["description"] += " KIT-COPY-MARKER"
            with open(tools_path, "w", encoding="utf-8") as f:
                json.dump(tools, f)
            client = ScriptedClient([tool_reply([("find_member_by_phone", {"phone_last4": "0000"})]), text_reply("ok")])
            code, _, err = run_chat(["hello"], client, ["--kit", tmp, "--setup", SETUP_PATH])
            self.assertFalse(os.path.exists(os.path.join(tmp, "mock", "__pycache__")))
        self.assertEqual(code, 0, err)
        result = results_in(client.requests[1][2][-1])[0]["parsed"]
        self.assertIn("member_id", result)
        self.assertIn("KIT-COPY-MARKER", json.dumps(client.requests[0][1]))
        self.assertEqual(before, (tree_hash(os.path.join(ROOT, "data")), tree_hash(os.path.join(ROOT, "mock"))))

    def test_bad_setup_stops_startup(self):  # AC 19 (chat part)
        setup = copy.deepcopy(SETUP)
        del setup["wording"]["fallback_line"]["es"]
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "setup.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(setup, f)
            code, _, err = run_chat(["hello"], ScriptedClient([]), ["--setup", path])
        self.assertNotEqual(code, 0)
        self.assertIn("wording.fallback_line.es", err)

    def test_missing_kit_stops_startup(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, _, err = run_chat(["hello"], ScriptedClient([]), ["--kit", tmp])
        self.assertNotEqual(code, 0)
        self.assertIn(os.path.join(tmp, "mock", "systems.py"), err)

    def test_missing_sdk_gives_install_guidance(self):
        with mock.patch.dict(sys.modules, {"anthropic": None}):
            code, _, err = run_chat(["hello"], None)
        self.assertNotEqual(code, 0)
        self.assertIn("pip install -U anthropic", err)

    def test_help_and_imports_work_without_the_sdk(self):  # AC 18 and AC 2
        env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}
        run = subprocess.run([sys.executable, "-B", "chat.py", "--help"], cwd=ROOT, env=env, capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        for flag in ("--kit", "--setup", "--phone", "--now", "--script"):
            self.assertIn(flag, run.stdout)
        code = "import sys, agent.client, agent.core, agent.kit, system_prompt, chat; print('anthropic' in sys.modules)"
        run = subprocess.run([sys.executable, "-B", "-c", code], cwd=ROOT, env=env, capture_output=True, text=True)
        self.assertEqual(run.stdout.strip(), "False", run.stderr)


if __name__ == "__main__":
    unittest.main()
