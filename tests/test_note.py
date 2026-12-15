"""Piece 4: handoff facts filled by code, the /save outcome block, and the handoff after two fallbacks in a row."""
import os
import tempfile
import unittest

from helpers import CODE_TURN, SETUP, VERIFY, assert_valid_history, make_agent
from fakes import text_reply, tool_reply

WORDING = SETUP["wording"]
NOTE = {"do_this": "Ask for an early decision on the claim.", "member_words": "rent is due",
        "member_was_told": "A specialist will ask today."}
LONG = text_reply("word " * 60)  # fails the reply check


def refusal(*_):
    raise RuntimeError("model down")


class HandoffFactsTest(unittest.TestCase):
    def filed(self, extra_steps):
        steps = [tool_reply(VERIFY), text_reply("Verified.")] + extra_steps
        agent, systems, client = make_agent(steps)
        agent.turn(f"there are charges I did not make. {CODE_TURN}")
        return agent, systems, client

    def test_note_holds_claim_facts_from_the_tool_results_not_from_the_model(self):
        agent, systems, _ = self.filed([])
        stamp = agent.turn_stamps[0].split(" ", 1)[1]
        claim = ("create_claim", {"member_id": "M-1001", "type": "unauthorized", "transaction_ids": ["T-1001-03"],
                                  "notice_time": stamp, "answers": {"has_card": "no"}, "member_words": "not mine"})
        lock = ("lock_card", {"member_id": "M-1001", "member_said": "lock it"})
        transfer = ("transfer_to_person", dict(NOTE, queue="cards", member_id="M-1001"))
        agent.client.steps += [tool_reply([claim, lock]), tool_reply([transfer]), text_reply("Connecting you.")]
        agent.turn("yes lock it, and I need the money sooner")
        note = systems.handoffs[-1]["handoff_note"]
        filed = next(e["result"] for e in systems.audit_log if e["tool"] == "create_claim")
        self.assertTrue(note.startswith("Do this: " + NOTE["do_this"]))
        for fact in (filed["claim_id"], filed["provisional_credit_due"], filed["decision_due"], stamp,
                     "passcode verified: yes", "language: en", "lock_card (card_last4=", "incomplete_fields="):
            self.assertIn(fact, note)

    def test_note_says_unverified_and_no_claims_when_nothing_was_done(self):
        agent, systems, _ = make_agent([
            tool_reply([("find_member_by_phone", {"phone_last4": "4471"})]),
            tool_reply([("transfer_to_person", dict(NOTE, queue="cards", member_id="M-1001"))]), text_reply("ok")])
        agent.turn("I can't get the code, I need a person")
        note = systems.handoffs[-1]["handoff_note"]
        self.assertIn("passcode verified: no", note)
        self.assertIn("Claims: none filed or on file", note)

    def test_save_writes_an_outcome_block(self):
        agent, systems, _ = self.filed([])
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "t.md")
            agent.save(path)
            with open(path, encoding="utf-8") as f:
                saved = f.read()
        self.assertIn("## Outcome\n\n- Member M-1001; passcode verified: yes", saved)
        self.assertLess(saved.index("## Outcome"), saved.index("## Texts, emails and handoffs"))


class TrimTest(unittest.TestCase):
    def test_retry_that_is_only_too_long_is_cut_to_whole_sentences(self):
        long_retry = text_reply("Your claim is filed. Then " + "word " * 39 + "end. Anything else?")
        agent, _, _ = make_agent([LONG, long_retry])
        self.assertEqual(agent.turn("hi"), "Your claim is filed. Anything else?")  # the question is never dropped
        self.assertEqual(agent.messages[-1]["content"][0]["text"], "Your claim is filed. Anything else?")
        self.assertIn("stay under 40 words", str(agent.client.requests[1][2][-1]["content"]))
        self.assertTrue(any("retry trimmed" in line for line in agent.transcript))
        assert_valid_history(self, agent.messages)

    def test_trim_keeps_the_question_and_drops_middle_sentences(self):
        from agent.guards import trim
        text = "Done. " + "Word " * 38 + "end. Next step is Tuesday. ¿Algo más?"
        self.assertEqual(trim(text, 40), "Done. Next step is Tuesday. ¿Algo más?")  # one long sentence goes, the rest stay
        self.assertEqual(trim("One. Two. Three.", 2), "One. Three.")
        self.assertEqual(trim("One two. Three four. Five six. Seven?", 3), "One two. Seven?")  # no single cut fits: leading sentences
        offer = ("Your claim is complete and the details are sent. A specialist can do the job you asked about today. "
                 "The wait is twelve minutes. Would you like to hold or get a callback?")
        self.assertEqual(trim(offer, 28), offer.replace("The wait is twelve minutes. ", ""))  # the offer the question is about stays
        self.assertEqual(trim("Is " + "this " * 50 + "ok?", 40), "")
        self.assertEqual(trim("Short one?", 40), "Short one?")
        self.assertEqual(trim("One two. Three four. Five?", 40), "One two. Three four. Five?")  # a text that fits is never cut

    def test_a_retry_that_fits_is_spoken_whole(self):
        agent, _, _ = make_agent([LONG, text_reply("Your claim is filed. Anything else?")])
        self.assertEqual(agent.turn("hi"), "Your claim is filed. Anything else?")
        self.assertFalse(any("retry trimmed" in line for line in agent.transcript))

    def test_trimmed_text_is_still_checked_against_never_say(self):
        bad = text_reply("We guarantee it. Then " + "word " * 45 + "end.")
        agent, _, _ = make_agent([LONG, bad])
        self.assertEqual(agent.turn("hi"), WORDING["fallback_line"]["en"])


class SecondFallbackTest(unittest.TestCase):
    def test_second_fallback_in_a_row_transfers_when_the_queue_is_open(self):
        agent, systems, _ = make_agent([tool_reply(VERIFY), LONG, LONG, LONG, LONG])
        self.assertEqual(agent.turn(f"help. {CODE_TURN}"), WORDING["fallback_line"]["en"])
        self.assertEqual(systems.handoffs, [])
        self.assertEqual(agent.turn("I said my card was stolen"), WORDING["stuck_transfer"]["en"])
        self.assertEqual([h["kind"] for h in systems.handoffs], ["transfer"])
        note = systems.handoffs[0]["handoff_note"]
        self.assertIn("Member's words: I said my card was stolen", note)
        self.assertIn("passcode verified: yes", note)
        assert_valid_history(self, agent.messages)

    def test_closed_queue_books_a_callback_at_the_time_the_queue_tool_gives(self):
        agent, systems, _ = make_agent([tool_reply(VERIFY), LONG, LONG, LONG, LONG], now="2026-08-29T22:40:00-05:00")
        agent.turn(f"help. {CODE_TURN}")
        self.assertEqual(agent.turn("still need help"), WORDING["stuck_callback"]["en"])
        status = next(e["result"] for e in systems.audit_log if e["tool"] == "get_queue_status")
        self.assertEqual(systems.handoffs[0]["kind"], "callback")
        self.assertEqual(systems.handoffs[0]["callback_time"], status["next_open"])

    def test_a_good_reply_between_two_fallbacks_resets_the_count(self):
        agent, systems, _ = make_agent([LONG, LONG, text_reply("What happened?"), LONG, LONG])
        agent.turn("hi")
        agent.turn("hello")
        self.assertEqual(agent.turn("hmm"), WORDING["fallback_line"]["en"])
        self.assertEqual(systems.handoffs, [])

    def test_unknown_member_gets_the_fallback_again_not_a_handoff(self):
        agent, systems, _ = make_agent([refusal, refusal])
        agent.turn("hi")
        self.assertEqual(agent.turn("hi again"), WORDING["fallback_line"]["en"])
        self.assertEqual(systems.handoffs, [])


if __name__ == "__main__":
    unittest.main()
