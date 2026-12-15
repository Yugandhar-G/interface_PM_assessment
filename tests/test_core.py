import copy
import json
import unittest
from datetime import datetime

from helpers import CODE_TURN, SETUP, TOOLS, assert_valid_history, make_agent, results_in
from agent.client import make_reply
from agent.core import MAX_TOOL_ROUNDS
from fakes import raises, refusal_reply, text_reply, tool_reply
from system_prompt import build_system_prompt

FALLBACK = SETUP["wording"]["fallback_line"]
VERIFY_AND_LOCK = [("find_member_by_phone", {"phone_last4": "4471"}),
                   ("send_passcode", {"member_id": "M-1001"}),
                   ("check_passcode", {"member_id": "M-1001", "code": "246810"}),
                   ("lock_card", {"member_id": "M-1001", "member_said": "lock my card"})]


class MemoryTest(unittest.TestCase):
    def test_history_is_resent_in_full_and_grows(self):  # AC 4
        agent, _, client = make_agent([text_reply("one"), text_reply("two"), text_reply("three")])
        for text in ("a", "b", "c"):
            agent.turn(text)
        for k, (_, _, msgs) in enumerate(client.requests, start=1):
            self.assertEqual(len(msgs), 2 * k - 1)
            if k > 1:
                prev = client.requests[k - 2][2]
                self.assertEqual(msgs[:len(prev)], prev)
                self.assertEqual(msgs[len(prev)]["role"], "assistant")
                self.assertEqual(msgs[len(prev) + 1]["role"], "user")
        self.assertEqual(len(agent.messages), 6)
        assert_valid_history(self, agent.messages)

    def test_context_line_format(self):  # AC 5
        agent, systems, client = make_agent([text_reply("ok")])
        systems.set_now("2026-08-24T07:05:00-05:00")
        agent.turn("my card was charged twice")
        self.assertRegex(client.requests[0][2][0]["content"],
                         r"^\[caller phone ends 4471; now Monday 2026-08-24T07:0[5-6]:\d\d-05:00\]\nmy card was charged twice$")
        self.assertEqual(agent.last_member_message, "my card was charged twice")

    def test_stamp_follows_the_mock_clock(self):  # AC 6
        agent, systems, client = make_agent([text_reply("one"), text_reply("two")])
        agent.turn("first")
        now_1 = systems.now
        systems.set_now("2026-08-29T22:40:00-05:00")
        agent.turn("second")
        now_2 = systems.now
        self.assertTrue(agent.turn_stamps[0].startswith("Monday 2026-08-24T07:0"))
        self.assertTrue(agent.turn_stamps[1].startswith("Saturday 2026-08-29T22:40"))
        self.assertIn(agent.turn_stamps[1], client.requests[1][2][-1]["content"])
        for stamp, now in ((agent.turn_stamps[0], now_1), (agent.turn_stamps[1], now_2)):
            iso = datetime.fromisoformat(stamp.split(" ", 1)[1])
            self.assertLessEqual(abs((now - iso).total_seconds()), 60)


class ToolRoundTest(unittest.TestCase):
    def test_tool_round_changes_mock_state_and_reaches_next_request(self):  # AC 7
        def check_after_send_result(system, tools, messages):  # the send_passcode result reached this request
            self.assertEqual(set(results_in(messages[-1])[0]["parsed"]), {"sent_to"})
            return tool_reply([("check_passcode", {"member_id": "M-1001", "code": "246810"})])
        lock = tool_reply([("lock_card", {"member_id": "M-1001", "member_said": "lock it"})])
        agent, systems, client = make_agent([
            tool_reply([("find_member_by_phone", {"phone_last4": "4471"})]),
            tool_reply([("send_passcode", {"member_id": "M-1001"})]),
            check_after_send_result, lock, text_reply("Your card is locked.")])
        self.assertEqual(agent.turn(f"someone used my card, {CODE_TURN}, lock it"), "Your card is locked.")
        self.assertEqual(systems.members["M-1001"]["card"]["status"], "locked")
        self.assertIn("lock_card", [e["tool"] for e in systems.audit_log])
        last = client.requests[4][2][-1]
        result = results_in(last)[0]
        self.assertEqual(result["tool_use_id"], lock.tool_calls[0].id)
        self.assertFalse(result["is_error"])
        self.assertEqual(result["parsed"]["status"], "locked")
        assert_valid_history(self, agent.messages)

    def test_errors_reach_the_model_as_tool_errors(self):  # AC 8
        agent, systems, client = make_agent([tool_reply([("lock_card", {"member_id": "M-1001"})]), text_reply("ok")])
        agent.turn("lock it")
        result = results_in(client.requests[1][2][-1])[0]
        self.assertTrue(result["is_error"])
        self.assertIn("error", result["parsed"])

        tools = [t for t in TOOLS if t["name"] != "lock_card"]
        agent, systems, client = make_agent([tool_reply([("lock_card", {"member_id": "M-1001"})]), text_reply("ok")], tools=tools)
        agent.turn("lock it")
        result = results_in(client.requests[1][2][-1])[0]
        self.assertTrue(result["is_error"])
        self.assertEqual(result["parsed"], {"error": "tool lock_card is not available"})
        self.assertEqual(systems.audit_log, [])

    def test_mock_exception_and_missing_arguments(self):  # R3.4
        agent, systems, client = make_agent([tool_reply([("get_queue_status", None)]), text_reply("ok")])
        def boom(name, args):
            self.assertEqual(args, {})
            raise RuntimeError("boom")
        systems.call = boom
        agent.turn("hi")
        self.assertEqual(results_in(client.requests[1][2][-1])[0]["parsed"], {"error": "get_queue_status failed: boom"})

    def test_several_calls_in_one_round(self):  # AC 9
        two = tool_reply([("find_member_by_phone", {"phone_last4": "4471"}), ("get_queue_status", {"queue": "cards"})])
        agent, _, client = make_agent([two, text_reply("ok")])
        agent.turn("hi")
        results = results_in(client.requests[1][2][-1])
        self.assertEqual([r["tool_use_id"] for r in results], [c.id for c in two.tool_calls])
        assert_valid_history(self, agent.messages)

    def test_only_final_text_is_spoken(self):  # AC 10
        agent, _, _ = make_agent([tool_reply([("find_member_by_phone", {"phone_last4": "4471"})], text="PRE"), text_reply("FINAL")])
        self.assertEqual(agent.turn("hi"), "FINAL")
        self.assertIn("*[not spoken: PRE]*", agent.transcript)
        self.assertEqual([l for l in agent.transcript if l.startswith("**Agent:**")], ["**Agent:** FINAL"])

        agent, _, _ = make_agent([text_reply("")])
        self.assertEqual(agent.turn("hi"), FALLBACK["en"])
        assert_valid_history(self, agent.messages)

    def test_empty_final_reply_is_stored_as_the_spoken_line(self):  # review N1
        for content in ([], [{"type": "text", "text": "   "}]):
            agent, _, client = make_agent([make_reply("end_turn", content), text_reply("next")])
            self.assertEqual(agent.turn("hi"), FALLBACK["en"])
            self.assertEqual(agent.messages[-1], {"role": "assistant", "content": [{"type": "text", "text": FALLBACK["en"]}]})
            agent.turn("again")
            assert_valid_history(self, client.requests[1][2] + [{"role": "assistant", "content": "x"}])
            assert_valid_history(self, agent.messages)


class TurnControlTest(unittest.TestCase):
    def test_cap_of_eight_rounds_then_fallback(self):  # AC 11
        find = lambda: tool_reply([("find_member_by_phone", {"phone_last4": "4471"})])
        agent, systems, client = make_agent([find() for _ in range(MAX_TOOL_ROUNDS + 1)] + [text_reply("next")])
        self.assertEqual(agent.turn("hi"), FALLBACK["en"])
        self.assertEqual(len(client.requests), 9)
        self.assertEqual([e["tool"] for e in systems.audit_log], ["find_member_by_phone"] * 8)
        self.assertEqual(agent.messages[-1], {"role": "assistant", "content": [{"type": "text", "text": FALLBACK["en"]}]})
        self.assertTrue(any(l.startswith("*[tool-round cap reached; not run: find_member_by_phone]*") for l in agent.transcript))
        assert_valid_history(self, agent.messages)
        after_turn_1 = list(agent.messages)
        agent.turn("again")
        request = client.requests[9][2]
        self.assertEqual(request[:len(after_turn_1)], after_turn_1)
        self.assertEqual(len(request), len(after_turn_1) + 1)
        assert_valid_history(self, agent.messages)

    def test_refusal_with_no_tool_run_rolls_back(self):  # AC 12 as amended by A1.3
        agent, systems, client = make_agent([text_reply("one"), refusal_reply(), text_reply("three")])
        agent.turn("first")
        after_turn_1 = copy.deepcopy(agent.messages)
        self.assertEqual(agent.turn("second"), FALLBACK["en"])
        self.assertEqual(agent.messages, after_turn_1)
        self.assertIn("*[model declined this turn]*", agent.transcript)
        self.assertEqual(len(agent.turn_stamps), 2)
        self.assertEqual(agent.last_member_message, "second")
        agent.turn("third")
        self.assertNotIn("second", json.dumps(client.requests[2][2]))
        assert_valid_history(self, agent.messages)

    def check_tool_results_kept(self, failing_step):
        agent, systems, client = make_agent([tool_reply(VERIFY_AND_LOCK), failing_step, text_reply("next")])
        self.assertEqual(agent.turn(f"{CODE_TURN}. My wallet was stolen, lock my card"), FALLBACK["en"])
        self.assertEqual(systems.members["M-1001"]["card"]["status"], "locked")
        self.assertEqual(agent.messages[-1], {"role": "assistant", "content": [{"type": "text", "text": FALLBACK["en"]}]})
        assert_valid_history(self, agent.messages)
        agent.turn("thanks")
        lock_results = [r for m in client.requests[2][2] if m["role"] == "user" and isinstance(m["content"], list)
                        for r in results_in(m) if r["parsed"].get("status") == "locked"]
        self.assertEqual(len(lock_results), 1)
        assert_valid_history(self, agent.messages)
        return agent

    def test_refusal_after_a_tool_ran_keeps_the_results(self):  # A1.1
        agent = self.check_tool_results_kept(refusal_reply())
        self.assertIn("*[model declined this turn]*", agent.transcript)

    def test_exception_after_a_tool_ran_keeps_the_results(self):  # A1.2
        agent = self.check_tool_results_kept(raises(ConnectionError("network down")))
        self.assertIn("*[model call failed: ConnectionError]*", agent.transcript)

    def test_exception_with_no_tool_run_rolls_back_and_speaks_the_fallback(self):  # piece 2 AC 11
        agent, _, client = make_agent([text_reply("one"), raises(ConnectionError("network down")), text_reply("three")])
        agent.turn("first")
        before = copy.deepcopy(agent.messages)
        self.assertEqual(agent.turn("second"), FALLBACK["en"])
        self.assertEqual(agent.messages, before)
        self.assertEqual(agent.model_error, "ConnectionError")
        self.assertEqual(agent.transcript[-2:], ["*[model call failed: ConnectionError]*", f"**Agent:** {FALLBACK['en']}"])
        agent.turn("third")
        self.assertIsNone(agent.model_error)
        self.assertNotIn("second", json.dumps(client.requests[2][2]))
        self.assertEqual(client.requests[2][2][:len(before)], before)
        assert_valid_history(self, agent.messages)

    def test_exception_with_no_tool_run_speaks_the_member_language(self):  # piece 2 AC 11
        agent, _, _ = make_agent([tool_reply([("find_member_by_phone", {"phone_last4": "6032"})]), text_reply("hola"),
                                  raises(ConnectionError("down"))], phone="6032")
        agent.turn("hola")
        self.assertEqual(agent.language, "es")
        self.assertEqual(agent.turn("otra vez"), FALLBACK["es"])
        assert_valid_history(self, agent.messages)


class UnexpectedFailureTest(unittest.TestCase):  # round 1 item 3 (ux N11, code N5)
    def test_malformed_tool_arguments_become_a_tool_error(self):
        agent, systems, client = make_agent([tool_reply([("lock_card", "member M-1001")]), text_reply("ok")])
        self.assertEqual(agent.turn("lock it"), "ok")
        result = results_in(client.requests[1][2][-1])[0]
        self.assertTrue(result["is_error"])
        self.assertTrue(result["parsed"]["error"].startswith("lock_card failed: "))
        self.assertEqual(systems.audit_log, [])
        assert_valid_history(self, agent.messages)

    def test_failure_before_any_tool_rolls_the_turn_back(self):
        agent, _, client = make_agent([text_reply("one"), lambda *a: None, text_reply("three")])
        agent.turn("first")
        before = copy.deepcopy(agent.messages)
        with self.assertRaises(AttributeError) as ctx:
            agent.turn("second")
        self.assertEqual(agent.recover(ctx.exception), FALLBACK["en"])
        self.assertEqual(agent.messages, before)
        self.assertEqual(agent.transcript[-2:], ["*[turn failed: AttributeError]*", f"**Agent:** {FALLBACK['en']}"])
        agent.turn("third")
        assert_valid_history(self, agent.messages)

    def test_failure_after_a_tool_ran_keeps_its_result(self):
        agent, systems, client = make_agent([tool_reply(VERIFY_AND_LOCK), lambda *a: None, text_reply("next")])
        with self.assertRaises(AttributeError) as ctx:
            agent.turn(f"{CODE_TURN}, lock my card")
        agent.recover(ctx.exception)
        self.assertEqual(agent.messages[-1], {"role": "assistant", "content": [{"type": "text", "text": FALLBACK["en"]}]})
        assert_valid_history(self, agent.messages)
        agent.turn("thanks")
        self.assertIn('"status": "locked"', results_in(client.requests[2][2][2])[3]["content"])  # the lock result is kept
        assert_valid_history(self, agent.messages)

    def test_failure_in_the_middle_of_a_tool_round_drops_the_unanswered_call(self):
        agent, systems, client = make_agent([tool_reply([("find_member_by_phone", {"phone_last4": "4471"})]),
                                             text_reply("next")])
        def boom(name, args):
            raise RuntimeError("bug")
        agent.dispatch = boom
        with self.assertRaises(RuntimeError) as ctx:
            agent.turn("hi")
        agent.recover(ctx.exception)
        self.assertEqual(agent.messages, [])
        del agent.dispatch
        agent.turn("again")
        assert_valid_history(self, agent.messages)


class LanguageTest(unittest.TestCase):
    find_es = staticmethod(lambda: tool_reply([("find_member_by_phone", {"phone_last4": "6032"})]))

    def test_refusal_speaks_the_member_language(self):  # AC 13
        agent, _, _ = make_agent([self.find_es(), refusal_reply()], phone="6032")
        self.assertEqual(agent.language, "en")
        self.assertEqual(agent.turn("hola"), FALLBACK["es"])
        self.assertEqual(agent.language, "es")

    def test_cap_speaks_the_member_language(self):  # AC 13
        agent, _, _ = make_agent([self.find_es() for _ in range(MAX_TOOL_ROUNDS + 1)], phone="6032")
        self.assertEqual(agent.turn("hola"), FALLBACK["es"])

    def test_language_not_in_setup_is_ignored(self):  # AC 13
        setup = copy.deepcopy(SETUP)
        setup["identity"]["languages"] = ["en"]
        setup["wording"]["fallback_line"] = {"en": FALLBACK["en"]}
        agent, _, _ = make_agent([self.find_es(), refusal_reply()], phone="6032", setup=setup)
        self.assertEqual(agent.turn("hola"), FALLBACK["en"])
        self.assertEqual(agent.language, "en")


class PromptTest(unittest.TestCase):
    def test_system_prompt_comes_from_the_setup(self):  # AC 20
        prompt = build_system_prompt(SETUP)
        self.assertIn(SETUP["identity"]["name"], prompt)
        self.assertIn(str(SETUP["voice"]["max_words_per_turn"]), prompt)
        other = copy.deepcopy(SETUP)
        other["identity"]["name"] = "Another Credit Union"
        self.assertIn("Another Credit Union", build_system_prompt(other))
        self.assertNotEqual(build_system_prompt(other), prompt)
        tools = TOOLS[:5]
        agent, _, client = make_agent([tool_reply([("find_member_by_phone", {"phone_last4": "4471"})]), text_reply("ok")], tools=tools)
        agent.turn("hi")
        for system, sent_tools, _ in client.requests:
            self.assertEqual(system, prompt)
            self.assertIs(sent_tools, tools)


if __name__ == "__main__":
    unittest.main()
