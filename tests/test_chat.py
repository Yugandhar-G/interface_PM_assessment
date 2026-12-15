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

from helpers import (ROOT, SETUP, SETUP_PATH, TOOLS, VERIFY, copy_kit, results_in, run_chat,  # noqa: F401
                     write_json)
import chat
from agent.kit import load_setup
from agent.tools import tools_for
from fakes import ScriptedClient, raises, refusal_reply, text_reply, tool_reply
from system_prompt import build_system_prompt

FALLBACK = SETUP["wording"]["fallback_line"]
LARKSPUR = os.path.join(ROOT, "tests", "setups", "larkspur.json")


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

    def test_model_error_is_printed_and_the_script_goes_on(self):  # AC 14 (chat part), piece 2 AC 11
        client = ScriptedClient([raises(RuntimeError("model down")), text_reply("back")])
        code, out, err = run_chat(["first", "second"], client)
        self.assertEqual(code, 0)
        self.assertEqual([l for l in out.splitlines() if l.startswith("agent>")],
                         [f"agent> {FALLBACK['en']}", "agent> back"])
        self.assertIn("error: model call failed: RuntimeError", err.splitlines())
        self.assertNotIn("model down", err)

    def test_known_model_error_is_one_plain_line(self):
        down = type("APIConnectionError", (Exception,), {})("Connection error.")
        code, out, err = run_chat(["first"], ScriptedClient([raises(down)]))
        self.assertEqual(code, 0)
        self.assertEqual(err.splitlines(), ["error: model call failed: cannot reach the Anthropic API; check the network connection"])
        self.assertNotIn("Traceback", out + err)

    def test_command_errors_do_not_end_the_session_or_reach_the_model(self):  # piece 2 AC 7
        client = ScriptedClient([text_reply("hi there")])
        with tempfile.TemporaryDirectory() as tmp:
            ok = os.path.join(tmp, "ok.md")
            code, out, err = run_chat(["/time tomorrow", "/time", "/save", f"/save {tmp}/no_such_dir/x.md", "/foo",
                                       "/help", "hello", f"/save {ok}"], client)
            with open(ok, encoding="utf-8") as f:
                saved = f.read()
        self.assertEqual(code, 0, err)
        self.assertEqual(len(client.requests), 1)
        messages = client.requests[0][2]
        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0]["role"], "user")
        self.assertTrue(messages[0]["content"].endswith("hello"))
        errors = [l for l in err.splitlines() if l.startswith("error:")]
        self.assertEqual(len(errors), 6, err)
        self.assertEqual(errors[:4], [  # round 1 item 7: what was wrong and the expected form, no Python error text
            "error: /time needs an ISO time like YYYY-MM-DDTHH:MM, not tomorrow",
            "error: /time needs an ISO time like YYYY-MM-DDTHH:MM",
            "error: /save needs a file name it can write, like run1.md",
            f"error: /save needs a file name it can write, like run1.md, not {tmp}/no_such_dir/x.md"])
        for line, typed in zip(errors[4:], ("/foo", "/help")):
            self.assertTrue(line.startswith("error: unknown command"), line)
            self.assertIn(typed, line)
            for known in ("/time", "/log", "/out", "/save", "/quit"):
                self.assertIn(known, line)
        self.assertEqual([l for l in saved.splitlines() if l.startswith("**Member:**")], ["**Member:** hello"])
        self.assertNotIn("clock set to", saved)

    def test_time_leaves_a_transcript_line(self):  # piece 2 AC 8
        client = ScriptedClient([text_reply("first reply"), text_reply("second reply")])
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "t.md")
            code, out, err = run_chat(["hello", "/time 2026-08-31T09:00:00-05:00", "again", f"/save {path}"], client)
            with open(path, encoding="utf-8") as f:
                saved = f.read().splitlines()
        self.assertEqual(code, 0, err)
        self.assertIn("clock: 2026-08-31T09:00", out)
        clock = [i for i, l in enumerate(saved) if l.startswith("*[clock set to Monday 2026-08-31T09:00")]
        self.assertEqual(len(clock), 1)
        first_agent = next(i for i, l in enumerate(saved) if l.startswith("**Agent:**"))
        self.assertLess(first_agent, clock[0])
        self.assertLess(clock[0], saved.index("**Member:** again"))
        self.assertTrue(saved[clock[0]].endswith("]*"))
        self.assertEqual(saved[1], "")  # round 1, ux N10: one blank line after the header, not three
        self.assertTrue(saved[2].startswith("**Member:**"))

    def test_out_of_range_time_keeps_the_session(self):  # round 1 item 4 (code N1)
        client = ScriptedClient([text_reply("ok")])
        code, out, err = run_chat(["/time 0001-01-01T00:00:00+05:00", "hello"], client)
        self.assertEqual(code, 0, err)
        self.assertEqual(err.splitlines(), ["error: /time needs an ISO time like YYYY-MM-DDTHH:MM, "
                                            "not 0001-01-01T00:00:00+05:00"])
        self.assertIn("agent> ok", out)

    def test_unexpected_failure_inside_a_turn_keeps_the_session(self):  # round 1 item 3b (ux N11, code N5)
        broken = lambda system, tools, messages: None  # noqa: E731  (a reply with no fields: turn() raises)
        client = ScriptedClient([broken, text_reply("back")])
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "t.md")
            code, out, err = run_chat(["first", "second", f"/save {path}"], client)
            with open(path, encoding="utf-8") as f:
                saved = f.read()
        self.assertEqual(code, 0, err)
        self.assertEqual(err.splitlines(), ["error: turn failed: AttributeError"])
        self.assertEqual([l for l in out.splitlines() if l.startswith("agent>")],
                         [f"agent> {FALLBACK['en']}", "agent> back"])
        self.assertEqual(len(client.requests[1][2]), 1)  # the failed turn was rolled back
        self.assertIn("*[turn failed: AttributeError]*", saved)
        self.assertIn("**Member:** second", saved)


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
            code, _, err = run_chat(["hello"], client, ["--kit", tmp, "--setup", SETUP_PATH, "--phone", "0000"])
            self.assertFalse(os.path.exists(os.path.join(tmp, "mock", "__pycache__")))
        self.assertEqual(code, 0, err)
        result = results_in(client.requests[1][2][-1])[0]["parsed"]
        self.assertIn("member_id", result)
        self.assertIn("KIT-COPY-MARKER", json.dumps(client.requests[0][1]))
        self.assertEqual(before, (tree_hash(os.path.join(ROOT, "data")), tree_hash(os.path.join(ROOT, "mock"))))

    def test_bad_setup_stops_startup(self):  # AC 19 (chat part), piece 2 AC 20 (chat part)
        setup = copy.deepcopy(SETUP)
        del setup["wording"]["fallback_line"]["es"]
        client = ScriptedClient([])
        with tempfile.TemporaryDirectory() as tmp:
            path = write_json(tmp, "setup.json", setup)
            code, _, err = run_chat(["hello"], client, ["--setup", path])
        self.assertNotEqual(code, 0)
        self.assertEqual(err.strip(), f"error: setup {path}: wording.fallback_line.es is missing")  # round 1 N5
        self.assertEqual(client.requests, [])

    def test_out_of_range_pattern_stops_startup(self):  # round 1 item 4 (code N1)
        setup = copy.deepcopy(SETUP)
        setup["wording"]["never_say"][0]["pattern"] = "a{4294967296}"
        with tempfile.TemporaryDirectory() as tmp:
            code, _, err = run_chat(["hello"], ScriptedClient([]), ["--setup", write_json(tmp, "setup.json", setup)])
        self.assertNotEqual(code, 0)
        self.assertEqual(len(err.strip().splitlines()), 1)
        self.assertIn("wording.never_say[0].pattern is not a valid regular expression", err)

    def test_bad_regular_expression_stops_startup(self):  # piece 2 AC 21 (chat part)
        setup = copy.deepcopy(SETUP)
        setup["wording"]["never_say"][2]["pattern"] = "(unclosed"
        client = ScriptedClient([])
        with tempfile.TemporaryDirectory() as tmp:
            code, _, err = run_chat(["hello"], client, ["--setup", write_json(tmp, "setup.json", setup)])
        self.assertNotEqual(code, 0)
        self.assertIn("wording.never_say[2]", err)
        self.assertEqual(client.requests, [])

    def test_bad_now_stops_startup(self):  # piece 2 AC 9
        client = ScriptedClient([])
        code, _, err = run_chat(["hello"], client, ["--now", "tomorrow"])
        self.assertNotEqual(code, 0)
        self.assertIn("--now", err)
        self.assertIn("tomorrow", err)
        self.assertEqual(len(err.strip().splitlines()), 1)
        self.assertEqual(client.requests, [])
        code, _, err = run_chat(["hello"], client, ["--now", "0001-01-01T00:00:00+05:00"])  # round 1 item 4
        self.assertNotEqual(code, 0)
        self.assertTrue(err.startswith("error: --now 0001-01-01T00:00:00+05:00 is not an ISO time"), err)
        self.assertEqual(client.requests, [])

    def test_broken_kit_data_names_the_data_file(self):  # piece 2 AC 9, round 1 item 2 (ux B2)
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(copy_kit(tmp), "data", "claims.json"), "w", encoding="utf-8") as f:
                f.write("{ not json")
            code, _, err = run_chat(["hello"], ScriptedClient([]), ["--kit", tmp, "--now", "2026-08-24T07:05:00-05:00"])
        self.assertNotEqual(code, 0)
        self.assertNotIn("--now", err)
        self.assertNotIn("systems.py", err)
        self.assertEqual(len(err.strip().splitlines()), 1)
        self.assertTrue(err.startswith(f"error: cannot read the kit's {os.path.join(tmp, 'data', 'claims.json')}: "), err)

    def test_missing_kit_data_file_names_the_data_folder(self):  # round 1 item 2 (ux B2)
        with tempfile.TemporaryDirectory() as tmp:
            os.remove(os.path.join(copy_kit(tmp), "data", "queues.json"))
            code, _, err = run_chat(["hello"], ScriptedClient([]), ["--kit", tmp])
        self.assertNotEqual(code, 0)
        self.assertEqual(len(err.strip().splitlines()), 1)
        self.assertIn(f"data in {os.path.join(tmp, 'data')}", err)
        self.assertIn(os.path.join(tmp, "data", "queues.json"), err)

    def test_broken_kit_tools_file_is_one_error_line(self):  # round 1 item 1 (ux B1)
        with tempfile.TemporaryDirectory() as tmp:
            tools_path = os.path.join(copy_kit(tmp), "mock", "tools.json")
            with open(tools_path, encoding="utf-8") as f:
                text = f.read()
            with open(tools_path, "w", encoding="utf-8") as f:
                f.write(text.replace("[", "[,", 1))
            client = ScriptedClient([])
            code, _, err = run_chat(["hello"], client, ["--kit", tmp])
        self.assertNotEqual(code, 0)
        self.assertEqual(len(err.strip().splitlines()), 1)
        self.assertTrue(err.startswith(f"error: cannot read the kit's {tools_path}: "), err)
        self.assertEqual(client.requests, [])

    def test_missing_script_file_is_one_error_line(self):  # round 1 item 5 (ux N7)
        client = ScriptedClient([])
        with tempfile.TemporaryDirectory() as tmp:
            missing = os.path.join(tmp, "nope.txt")
            out, err = io.StringIO(), io.StringIO()
            with mock.patch("builtins.input", side_effect=AssertionError("asked for input")), \
                    contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = chat.main(["--script", missing], client=client)
        self.assertEqual(code, 1)
        self.assertEqual(len(err.getvalue().strip().splitlines()), 1)
        self.assertTrue(err.getvalue().startswith("error: cannot read --script"), err.getvalue())
        self.assertIn(missing, err.getvalue())
        self.assertEqual(client.requests, [])

    def test_ctrl_d_and_ctrl_c_end_the_chat(self):  # piece 2 AC 10, round 1 item 5 (ux N8)
        for argv, key in ((["--phone", "4471"], EOFError), ([], EOFError), (["--phone", "4471"], KeyboardInterrupt),
                          ([], KeyboardInterrupt)):
            client = ScriptedClient([])
            out, err = io.StringIO(), io.StringIO()
            with mock.patch("builtins.input", side_effect=key), contextlib.redirect_stdout(out), \
                    contextlib.redirect_stderr(err):
                code = chat.main(argv, client=client)
            self.assertEqual(code, 0, (argv, key))
            self.assertEqual(client.requests, [])
            self.assertEqual(err.getvalue(), "")

    def test_broken_kit_import_is_not_reported_as_a_missing_sdk(self):  # piece 2 AC 12
        for first_line in ("import no_such_module_for_test", "def broken(:"):
            with tempfile.TemporaryDirectory() as tmp:
                path = os.path.join(copy_kit(tmp), "mock", "systems.py")
                with open(path, encoding="utf-8") as f:
                    code_text = f.read()
                with open(path, "w", encoding="utf-8") as f:
                    f.write(first_line + "\n" + code_text)
                client = ScriptedClient([])
                code, _, err = run_chat(["hello"], client, ["--kit", tmp])
            self.assertNotEqual(code, 0)
            self.assertIn(path, err)
            self.assertNotIn("anthropic", err)
            self.assertTrue(err.startswith("error: "), err)  # round 1 N5
            self.assertEqual(client.requests, [])
            if first_line.startswith("import"):
                self.assertIn("no_such_module_for_test", err)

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
        for text in ("/time", "/log", "/out", "/save", "/quit", "ANTHROPIC_API_KEY", "copperline.json"):  # piece 2 AC 13
            self.assertIn(text, run.stdout)
        self.assertNotRegex(run.stdout, r"\d{4}-\d{2}-\d{2}")
        code = ("import sys, agent.client, agent.core, agent.kit, agent.tools, system_prompt, chat; "
                "print('anthropic' in sys.modules)")
        run = subprocess.run([sys.executable, "-B", "-c", code], cwd=ROOT, env=env, capture_output=True, text=True)
        self.assertEqual(run.stdout.strip(), "False", run.stderr)



class SetupAndToolsThroughChatTest(unittest.TestCase):
    def test_one_switch_in_a_setup_copy_takes_the_tool_away(self):  # piece 2 AC 23
        setup = copy.deepcopy(SETUP)
        setup["behaviors"]["reissue_card"] = False
        client = ScriptedClient([tool_reply(VERIFY), tool_reply([("reissue_card", {"member_id": "M-1001"})]),
                                 text_reply("ok")])
        with tempfile.TemporaryDirectory() as tmp:
            code, out, err = run_chat(["my card is damaged, my code is 246810", "/log"], client,
                                      ["--setup", write_json(tmp, "setup.json", setup)])
        self.assertEqual(code, 0, err)
        names = [t["name"] for t in client.requests[0][1]]
        self.assertEqual(names, [t["name"] for t in TOOLS if t["name"] != "reissue_card"])
        self.assertEqual(len(names), 16)
        self.assertEqual(results_in(client.requests[1][2][-1])[2]["parsed"], {"verified": True})
        self.assertEqual(results_in(client.requests[2][2][-1])[0]["parsed"], {"error": "tool reissue_card is not available"})
        log = json.loads(out[out.index("["):out.rindex("]") + 1])
        self.assertEqual([e["tool"] for e in log], ["find_member_by_phone", "send_passcode", "check_passcode"])

    def test_kit_tool_with_no_switch_is_not_offered(self):  # piece 2 AC 28
        with tempfile.TemporaryDirectory() as tmp:
            tools_path = os.path.join(copy_kit(tmp), "mock", "tools.json")
            with open(tools_path, encoding="utf-8") as f:
                tools = json.load(f)
            tools.append({"name": "extra_tool", "description": "An extra kit tool.",
                          "input_schema": {"type": "object", "properties": {}}})
            with open(tools_path, "w", encoding="utf-8") as f:
                json.dump(tools, f)
            client = ScriptedClient([tool_reply([("extra_tool", {})]), text_reply("ok")])
            code, _, err = run_chat(["hello"], client, ["--kit", tmp])
        self.assertEqual(code, 0, err)
        self.assertNotIn("extra_tool", [t["name"] for t in client.requests[0][1]])
        self.assertEqual(len(client.requests[0][1]), 17)
        self.assertIn("note: not offered (no behaviors switch): extra_tool", err.splitlines())
        self.assertEqual(results_in(client.requests[1][2][-1])[0]["parsed"], {"error": "tool extra_tool is not available"})

    def test_second_credit_union_runs_with_no_code_edit(self):  # piece 2 AC 30 (chat part)
        larkspur = load_setup(LARKSPUR, TOOLS)
        client = ScriptedClient([refusal_reply()])
        code, out, err = run_chat(["hello"], client, ["--setup", LARKSPUR])
        self.assertEqual(code, 0, err)
        self.assertEqual(len(client.requests), 1)
        system, tools, _ = client.requests[0]
        self.assertEqual(system, build_system_prompt(larkspur))
        self.assertEqual(tools, tools_for(larkspur, TOOLS))
        self.assertIn(f"agent> {larkspur['wording']['fallback_line']['en']}", out.splitlines())


if __name__ == "__main__":
    unittest.main()
