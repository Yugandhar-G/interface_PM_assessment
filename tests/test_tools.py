"""Tool list built from the setup (piece 2, R-C) and the mapping of the model's arguments back to the mock."""
import copy
import os
import unittest

from helpers import CODE_TURN, ROOT, SETUP, TOOLS, VERIFY, make_agent, results_in
from agent.tools import ALWAYS_ON, HANDOFFS, NOTE_FIELDS, SWITCHED, tools_for
from fakes import text_reply, tool_reply
from system_prompt import TOOL_FIELDS

KIT_NAMES = [t["name"] for t in TOOLS]
NOTE = {"do_this": "Ask Card Services for an early credit decision on the open claim.",
        "member_words": "I need that money for rent this week.",
        "member_was_told": "A card specialist will pick up and can ask for an early decision."}
EXPECTED_NOTE = (f"Do this: {NOTE['do_this']}\nMember's words: {NOTE['member_words']}\n"
                 f"Member was told: {NOTE['member_was_told']}")
CALLBACK_TIME = "2026-08-24T15:00:00-05:00"  # later the same day as the default mock clock, inside cards hours


def with_behaviors(**changes):
    setup = copy.deepcopy(SETUP)
    setup["behaviors"].update(changes)
    return setup


def names(setup, kit_tools=TOOLS):
    return [t["name"] for t in tools_for(setup, kit_tools)]


def offered(setup=SETUP, kit_tools=TOOLS):
    return {t["name"]: t for t in tools_for(setup, kit_tools)}


class ToolsForTest(unittest.TestCase):  # piece 2 AC 22
    def test_copperline_offers_every_kit_tool_in_kit_order(self):
        self.assertEqual(names(SETUP), KIT_NAMES)
        self.assertEqual(len(KIT_NAMES), 17)

    def test_every_switch_off_leaves_only_the_always_on_tools(self):
        switches = [k for k in SETUP["behaviors"] if k != "approved_by"]
        result = names(with_behaviors(**dict.fromkeys(switches, False)))
        self.assertEqual(result, [n for n in KIT_NAMES if n in ALWAYS_ON])
        self.assertEqual(result, ALWAYS_ON)
        self.assertNotIn("create_claim", result)

    def test_each_switch_removes_exactly_its_tool(self):
        for key in SWITCHED:
            self.assertEqual(names(with_behaviors(**{key: False})), [n for n in KIT_NAMES if n != key], key)

    def test_claim_type_switch_narrows_the_type_enum(self):
        tools = offered(with_behaviors(file_merchant_dispute=False))
        self.assertEqual(list(tools), KIT_NAMES)
        self.assertEqual(tools["create_claim"]["input_schema"]["properties"]["type"]["enum"],
                         ["unauthorized", "duplicate_or_wrong_amount"])

    def test_accept_earlier_notice_changes_nothing_in_the_list(self):
        base = tools_for(SETUP, TOOLS)
        for value in (True, False):
            self.assertEqual(tools_for(with_behaviors(accept_earlier_notice=value), TOOLS), base)

    def test_kit_tools_are_never_changed(self):
        before = copy.deepcopy(TOOLS)
        for setup in (SETUP, with_behaviors(file_merchant_dispute=False, lock_card=False)):
            result = tools_for(setup, TOOLS)
            result[0]["description"] = "changed"
            result[0]["input_schema"]["properties"].clear()
        self.assertEqual(TOOLS, before)


class ReshapeTest(unittest.TestCase):  # piece 2 AC 25
    def test_lock_card_gains_member_said(self):
        schema = offered()["lock_card"]["input_schema"]
        self.assertEqual(schema["properties"]["member_said"], {"type": "string", "description": TOOL_FIELDS["member_said"]})
        self.assertEqual(schema["required"], ["member_id", "member_said"])
        self.assertIn("member_id", schema["properties"])

    def test_handoffs_take_three_fields_instead_of_a_note(self):
        kit = {t["name"]: t for t in TOOLS}
        for name in HANDOFFS:
            tool = offered()[name]
            props, required = tool["input_schema"]["properties"], tool["input_schema"]["required"]
            self.assertNotIn("handoff_note", props)
            self.assertNotIn("handoff_note", required)
            for field in NOTE_FIELDS:
                self.assertEqual(props[field], {"type": "string", "description": TOOL_FIELDS[field]})
                self.assertIn(field, required)
            self.assertEqual(props["queue"], kit[name]["input_schema"]["properties"]["queue"])
            self.assertEqual(props["queue"]["enum"], ["cards", "general", "spanish"])
            self.assertTrue(tool["description"].endswith(TOOL_FIELDS["note"]))
        book = offered()["book_callback"]["input_schema"]
        self.assertIn("callback_time", book["properties"])
        self.assertIn("callback_time", book["required"])

    def test_reshaped_descriptions_start_with_the_kit_text(self):
        kit = copy.deepcopy(TOOLS)
        for tool in kit:
            if tool["name"] in ("lock_card",) + HANDOFFS:
                tool["description"] = "KIT-MARKER " + tool["description"]
        tools = offered(SETUP, kit)
        for tool in kit:
            if tool["name"] in ("lock_card",) + HANDOFFS:
                self.assertTrue(tools[tool["name"]]["description"].startswith(tool["description"]), tool["name"])

    def test_handoff_texts_do_not_point_at_a_hidden_field(self):  # round 1 item 8 (ux N1, N2)
        self.assertTrue(TOOL_FIELDS["note"].startswith("No handoff_note field here"))
        self.assertTrue(TOOL_FIELDS["do_this"].startswith("One line that starts with a verb"))
        self.assertIn("charge or claim", TOOL_FIELDS["do_this"])

    def test_added_field_text_lives_in_system_prompt(self):
        with open(os.path.join(ROOT, "system_prompt.py"), encoding="utf-8") as f:
            self.assertIn("member_was_told", f.read())
        with open(os.path.join(ROOT, "agent", "tools.py"), encoding="utf-8") as f:
            self.assertIn("from system_prompt import TOOL_FIELDS", f.read())


class DispatchMappingTest(unittest.TestCase):
    def test_switched_off_claim_type_is_refused(self):  # piece 2 AC 24
        claim = lambda *a: tool_reply(VERIFY + [("create_claim", {  # notice_time: this turn's stamp (piece 3 R2)
            "member_id": "M-1001", "type": "merchant_dispute", "transaction_ids": ["T-0001"],
            "notice_time": agent.turn_stamps[-1], "answers": {}})])
        agent, systems, client = make_agent([claim, text_reply("ok")], setup=with_behaviors(file_merchant_dispute=False))
        agent.turn(f"the store never sent my order, {CODE_TURN}")
        result = results_in(client.requests[1][2][-1])[3]
        self.assertTrue(result["is_error"])
        self.assertEqual(result["parsed"], {"error": "create_claim type merchant_dispute is not available"})
        self.assertNotIn("create_claim", [e["tool"] for e in systems.audit_log])
        self.assertEqual(results_in(client.requests[1][2][-1])[2]["parsed"], {"verified": True})

    def test_lock_card_drops_member_said_before_the_mock(self):  # piece 2 AC 26
        lock = ("lock_card", {"member_id": "M-1001", "member_said": "yes, lock it"})
        agent, systems, _ = make_agent([tool_reply(VERIFY), tool_reply([lock]), text_reply("Locked.")])
        agent.turn(f"{CODE_TURN}. yes, lock it")
        self.assertEqual(systems.members["M-1001"]["card"]["status"], "locked")
        entries = [e for e in systems.audit_log if e["tool"] == "lock_card"]
        self.assertEqual([e["args"] for e in entries], [{"member_id": "M-1001"}])
        line = next(l for l in agent.transcript if l.startswith("`lock_card("))
        self.assertIn("member_said", line)

    def check_handoff(self, name, extra):
        args = dict(queue="cards", member_id="M-1001", handoff_note="IGNORED", **extra, **NOTE)
        agent, systems, client = make_agent([tool_reply([(name, args)]), text_reply("ok")])
        agent.member_id = "M-1001"  # found from the caller's phone (piece 3 R4.2)
        agent.turn("I need someone to help with the money")
        self.assertFalse(results_in(client.requests[1][2][-1])[0]["is_error"])
        self.assertTrue(systems.handoffs[-1]["handoff_note"].startswith(EXPECTED_NOTE + "\nMember M-1001; "))
        self.assertNotIn("IGNORED", systems.handoffs[-1]["handoff_note"])
        self.assertEqual(set(systems.audit_log[-1]["args"]), {"queue", "member_id", "handoff_note"} | set(extra))
        return systems

    def test_transfer_gets_the_note_built_from_three_fields(self):  # piece 2 AC 27
        self.check_handoff("transfer_to_person", {})

    def test_callback_gets_the_note_and_keeps_its_time(self):  # piece 2 AC 27
        systems = self.check_handoff("book_callback", {"callback_time": CALLBACK_TIME})
        self.assertEqual(systems.audit_log[-1]["args"]["callback_time"], CALLBACK_TIME)

    def test_missing_or_blank_field_is_refused(self):  # piece 2 AC 27
        for name, extra in (("transfer_to_person", {}), ("book_callback", {"callback_time": CALLBACK_TIME})):
            for broken in ({k: v for k, v in NOTE.items() if k != "member_was_told"}, dict(NOTE, member_was_told="  ")):
                args = dict(queue="cards", member_id="M-1001", **extra, **broken)
                agent, systems, client = make_agent([tool_reply([(name, args)]), text_reply("ok")])
                agent.member_id = "M-1001"  # found from the caller's phone (piece 3 R4.2)
                agent.turn("please get me a person")
                result = results_in(client.requests[1][2][-1])[0]
                self.assertTrue(result["is_error"])
                self.assertEqual(result["parsed"], {"error": f"{name} needs do_this, member_words and member_was_told"})
                self.assertEqual(systems.audit_log, [])
                self.assertEqual(systems.handoffs, [])


if __name__ == "__main__":
    unittest.main()
