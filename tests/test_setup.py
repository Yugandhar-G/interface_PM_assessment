"""The full credit union setup (piece 2, R-B), its validation at startup (R-D) and its rendering into the prompt (R-E)."""
import copy
import importlib.util
import json
import os
import re
import sys
import tempfile
import unittest

from helpers import ROOT, SETUP, SETUP_PATH, TOOLS, write_json
from agent.kit import SetupError, load_setup
from agent.tools import tools_for
from system_prompt import build_system_prompt

GRACE = "Grace Holloway, head of operations"
OWEN = "Owen Adeyemi, compliance officer"
TASHA = "Tasha Greene, disputes supervisor (Card Services)"
APPROVERS = {"identity": [GRACE], "voice": [GRACE], "behaviors": [OWEN], "checklist": [TASHA, OWEN],
             "merchant_dispute": [TASHA, OWEN], "person_only_jobs": [GRACE, TASHA], "routing": [GRACE],
             "wording": [OWEN]}
LARKSPUR = os.path.join(ROOT, "tests", "setups", "larkspur.json")


def language_maps(setup):
    """(dotted path, language map) for every member-facing language map in a setup."""
    maps = [("identity.greeting", setup["identity"]["greeting"]),
            ("merchant_dispute.ask_first_line", setup["merchant_dispute"]["ask_first_line"])]
    for kind, fields in setup["checklist"].items():
        if kind != "approved_by":
            maps += [(f"checklist.{kind}.{field}", value) for field, value in fields.items()]
    maps += [(f"person_only_jobs.jobs[{i}].member_line", job["member_line"])
             for i, job in enumerate(setup["person_only_jobs"]["jobs"])]
    maps += [(f"wording.{key}", setup["wording"][key])
             for key in ("fallback_line", "credit_posted", "written_confirmation", "pending_hold")]
    return maps


def patterns(setup):
    return [re.compile(rule["pattern"], re.IGNORECASE) for rule in setup["wording"]["never_say"]]


def required_answers():
    """REQUIRED_ANSWERS from the project's mock/systems.py, loaded without writing bytecode into mock/."""
    saved = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location("_mock_systems_for_test", os.path.join(ROOT, "mock", "systems.py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = saved
    return module.REQUIRED_ANSWERS


def load_changed(change):
    setup = copy.deepcopy(SETUP)
    change(setup)
    with tempfile.TemporaryDirectory() as tmp:
        return load_setup(write_json(tmp, "setup.json", setup), TOOLS)


class CopperlineSetupTest(unittest.TestCase):
    def test_shape_and_approvers(self):  # piece 2 AC 14
        setup = load_setup(SETUP_PATH, TOOLS)
        self.assertEqual(list(setup), list(APPROVERS))
        for block, approvers in APPROVERS.items():
            self.assertEqual(setup[block]["approved_by"], approvers, block)
        self.assertEqual(setup["behaviors"], {
            "lock_card": True, "unlock_card": True, "reissue_card": True, "file_unauthorized": True,
            "file_duplicate_or_wrong_amount": True, "file_merchant_dispute": True, "update_claim": True,
            "withdraw_claim": True, "send_text": True, "send_email": True, "accept_earlier_notice": False,
            "approved_by": [OWEN]})
        self.assertEqual(setup["voice"]["max_words_per_turn"], 40)
        self.assertEqual(setup["routing"], {"queue_by_language": {"en": "cards", "es": "spanish"},
                                            "closed_queue_fallback": {"es": "cards"},
                                            "offer_callback_over_wait_minutes": 10, "approved_by": [GRACE]})
        self.assertEqual([job["id"] for job in setup["person_only_jobs"]["jobs"]],
                         ["early_credit_decision", "bridge_loan", "wallet_device_removal", "merchant_block"])
        self.assertFalse(setup["merchant_dispute"]["contact_merchant_first"])

    def test_member_facing_strings(self):  # piece 2 AC 15
        maps = language_maps(SETUP)
        self.assertEqual(len(maps), 18)
        limit = SETUP["voice"]["max_words_per_turn"]
        for path, value in maps:
            self.assertEqual(set(value), set(SETUP["identity"]["languages"]), path)
            for lang, text in value.items():
                self.assertTrue(text.strip(), f"{path}.{lang}")
                self.assertLessEqual(len(text.split()), min(40, limit), f"{path}.{lang}")
                for pattern in patterns(SETUP):
                    self.assertIsNone(pattern.search(text), f"{path}.{lang} matches {pattern.pattern}")

    def test_checklist_matches_claimdesk(self):  # piece 2 AC 16
        required = required_answers()
        self.assertEqual(sorted(required), sorted(k for k in SETUP["checklist"] if k != "approved_by"))
        for kind, fields in required.items():
            self.assertEqual(list(SETUP["checklist"][kind]), fields, kind)

    def test_never_say_behaves_as_proposed(self):  # piece 2 AC 17
        caught = ["I think you made this purchase.", "You probably authorized the charge.",
                  "This will probably be denied.", "It's likely to be approved.", "I promise it will be fine.",
                  "We guarantee a refund.", "You'll get your money back by Friday.", "You won't be liable.",
                  "You won’t be liable.", "Maybe your son made these purchases.",
                  "The charges were made by an authorized household user.", "Usted hizo esta compra.",
                  "Probablemente será negado.", "Le devolveremos su dinero.", "Su hijo usó la tarjeta.",
                  "Le garantizamos el resultado.", "No será responsable de estos cargos."]
        allowed = ["I locked your card. A card specialist can ask for an early decision. Connect you now?",
                   "Do you recognize this charge?", SETUP["checklist"]["unauthorized"]["others_with_access"]["en"],
                   "Your claim is filed. Provisional credit is due by Tuesday, September 8.",
                   "Is your kid's tablet linked to this card?", "Did you make this purchase?",
                   "A lock also declines autopays and other recurring payments.", "¿Reconoce este cargo?",
                   "Su reclamo está en investigación."]
        compiled = patterns(SETUP)
        for line in caught:
            self.assertTrue(any(p.search(line) for p in compiled), line)
        for line in allowed:
            self.assertFalse([p.pattern for p in compiled if p.search(line)], line)


class ValidationTest(unittest.TestCase):
    def check_rejected(self, change, text):
        with self.assertRaises(SetupError) as ctx:
            load_changed(change)
        self.assertIn(text, str(ctx.exception))

    def test_errors_name_the_key(self):  # piece 2 AC 20
        def rename(block, old, new):
            return lambda s: block(s).__setitem__(new, block(s).pop(old))

        def jobs(s):
            return s["person_only_jobs"]["jobs"]
        cases = [
            (lambda s: s.pop("routing"), "routing"),
            (rename(lambda s: s, "behaviors", "behaviours"), "behaviours"),
            (lambda s: s["behaviors"].update(lock_cards=True), "behaviors.lock_cards"),
            (lambda s: s["behaviors"].pop("send_email"), "behaviors.send_email"),
            (lambda s: s["behaviors"].update(reissue_card="yes"), "behaviors.reissue_card"),
            (rename(lambda s: s["checklist"]["unauthorized"], "has_card", "has_cards"), "checklist.unauthorized.has_cards"),
            (lambda s: s["checklist"].pop("merchant_dispute"), "checklist.merchant_dispute"),
            (lambda s: s["checklist"]["unauthorized"]["has_card"].pop("es"), "checklist.unauthorized.has_card.es"),
            (lambda s: s["identity"]["greeting"].update(en=" ".join(["word"] * 41)), "identity.greeting.en"),
            (lambda s: s["wording"]["fallback_line"].pop("es"), "wording.fallback_line.es"),
            (lambda s: s["routing"]["queue_by_language"].update(en="billing"), "routing.queue_by_language.en"),
            (lambda s: jobs(s)[1].pop("member_line"), "person_only_jobs.jobs[1].member_line"),
            (lambda s: jobs(s)[1].update(id=jobs(s)[0]["id"]), "person_only_jobs.jobs"),
            (lambda s: s["merchant_dispute"].update(approved_by="Owen"), "merchant_dispute.approved_by"),
            (lambda s: s["voice"].update(approved_by=[]), "voice.approved_by"),
            (lambda s: s["wording"].update(tone="warm"), "wording.tone"),
        ]
        for change, text in cases:
            with self.subTest(text):
                self.check_rejected(change, text)

    def test_a_forty_word_string_is_accepted(self):
        load_changed(lambda s: s["identity"]["greeting"].update(en=" ".join(["word"] * 40)))

    def test_more_shapes_are_rejected(self):
        self.check_rejected(lambda s: s["identity"].update(languages=["en", "en"]), "identity.languages")
        self.check_rejected(lambda s: s["routing"]["closed_queue_fallback"].update(fr="cards"),
                            "routing.closed_queue_fallback.fr")
        self.check_rejected(lambda s: s["routing"].update(offer_callback_over_wait_minutes=0),
                            "routing.offer_callback_over_wait_minutes")
        self.check_rejected(lambda s: s["checklist"].update(unauthorized={}), "checklist.unauthorized")
        self.check_rejected(lambda s: s["person_only_jobs"].update(jobs=[]), "person_only_jobs.jobs")
        self.check_rejected(lambda s: s["wording"]["never_say"][0].update(extra="x"), "wording.never_say[0].extra")
        self.check_rejected(lambda s: s["identity"]["approved_by"].append(""), "identity.approved_by[1]")
        load_changed(lambda s: s["wording"].update(never_say=[]))
        load_changed(lambda s: s["routing"].update(closed_queue_fallback={}))

    def test_word_limit_follows_the_setup(self):  # round 1 item 10 (code N2): Larkspur's limit is 30
        with open(LARKSPUR, encoding="utf-8") as f:
            larkspur = json.load(f)
        with tempfile.TemporaryDirectory() as tmp:
            larkspur["identity"]["greeting"]["en"] = " ".join(["word"] * 30)
            load_setup(write_json(tmp, "ok.json", larkspur), TOOLS)
            larkspur["identity"]["greeting"]["en"] = " ".join(["word"] * 31)
            with self.assertRaises(SetupError) as ctx:
                load_setup(write_json(tmp, "long.json", larkspur), TOOLS)
        self.assertIn("identity.greeting.en is over 30 words", str(ctx.exception))

    def test_closed_queue_fallback_values_are_kit_queues(self):  # round 1 item 10 (code N3)
        self.check_rejected(lambda s: s["routing"]["closed_queue_fallback"].update(es="billing"),
                            "routing.closed_queue_fallback.es")

    def test_messages_name_the_setup_file(self):  # round 1 item 6 (ux N5)
        setup = copy.deepcopy(SETUP)
        setup["behaviours"] = setup.pop("behaviors")
        with tempfile.TemporaryDirectory() as tmp:
            path = write_json(tmp, "named.json", setup)
            with self.assertRaises(SetupError) as ctx:
                load_setup(path, TOOLS)
        self.assertEqual(str(ctx.exception), f"setup {path}: behaviours is not a known key")

    def test_bad_regular_expression(self):  # piece 2 AC 21
        with self.assertRaises(SetupError) as ctx:
            load_changed(lambda s: s["wording"]["never_say"][2].update(pattern="(unclosed"))
        for text in ("wording.never_say[2]", "(unclosed", "regular expression"):
            self.assertIn(text, str(ctx.exception))

    def test_queue_values_follow_the_kit(self):  # R-D: queues come from the kit's transfer_to_person enum
        kit = copy.deepcopy(TOOLS)
        next(t for t in kit if t["name"] == "transfer_to_person")["input_schema"]["properties"]["queue"].pop("enum")
        setup = copy.deepcopy(SETUP)
        setup["routing"]["queue_by_language"]["en"] = "billing"
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(load_setup(write_json(tmp, "s.json", setup), kit)["routing"]["queue_by_language"]["en"],
                             "billing")


class PromptRenderTest(unittest.TestCase):  # piece 2 AC 29
    def test_rendered_values_reach_the_prompt(self):
        base = build_system_prompt(SETUP)
        self.assertIn("This credit union's setup:", base)
        changes = [
            (lambda s: s["identity"]["greeting"].update(en="Hello, card help here. What happened?"),
             "Hello, card help here. What happened?"),
            (lambda s: s["checklist"]["unauthorized"]["has_card"].update(es="¿Tiene la tarjeta ahora mismo?"),
             "¿Tiene la tarjeta ahora mismo?"),
            (lambda s: s["person_only_jobs"]["jobs"][0]["member_line"].update(en="A specialist can look at this today."),
             "A specialist can look at this today."),
            (lambda s: s["routing"].update(offer_callback_over_wait_minutes=17), "offer_callback_over_wait_minutes: 17"),
            (lambda s: s["merchant_dispute"].update(contact_merchant_first=True), "contact_merchant_first: on"),
        ]
        for change, text in changes:
            setup = copy.deepcopy(SETUP)
            change(setup)
            prompt = build_system_prompt(setup)
            self.assertNotEqual(prompt, base, text)
            self.assertIn(text, prompt)
            self.assertNotIn(text, base)
        setup = copy.deepcopy(SETUP)
        setup["behaviors"]["reissue_card"] = False
        prompt = build_system_prompt(setup)
        self.assertNotEqual(prompt, base)
        self.assertIn("  reissue_card: off", prompt.splitlines())
        self.assertNotIn("  reissue_card: off", base.splitlines())

    def test_approvers_and_never_say_stay_out(self):
        base = build_system_prompt(SETUP)
        for word in ("approved_by", "never_say", "Grace Holloway", "Owen Adeyemi", "Tasha Greene"):
            self.assertNotIn(word, base)
        setup = copy.deepcopy(SETUP)
        for block in APPROVERS:
            setup[block]["approved_by"] = ["Someone Else, another role"]
        setup["wording"]["never_say"] = [{"pattern": "anything", "why": "a different reason"}]
        self.assertEqual(build_system_prompt(setup), base)

    def test_prompt_layout(self):
        lines = build_system_prompt(SETUP).splitlines()
        start = lines.index("This credit union's setup:") + 1
        self.assertEqual([l for l in lines[start:] if not l.startswith(" ")], [f"{b}:" for b in APPROVERS])
        self.assertIn("    - en", lines)
        self.assertIn("  lock_card: on", lines)
        self.assertIn("    - id: early_credit_decision", lines)
        self.assertIn("      when: " + SETUP["person_only_jobs"]["jobs"][0]["when"], lines)
        self.assertIn("    es: " + SETUP["wording"]["fallback_line"]["es"], lines)


class SecondCreditUnionTest(unittest.TestCase):  # piece 2 AC 30
    def test_larkspur_loads_and_changes_prompt_and_tools(self):
        larkspur = load_setup(LARKSPUR, TOOLS)
        prompt = build_system_prompt(larkspur)
        self.assertIn("Larkspur Community Credit Union", prompt)
        self.assertIn("30", prompt)
        self.assertNotIn("Copperline", prompt)
        self.assertNotEqual(prompt, build_system_prompt(SETUP))
        tools = {t["name"]: t for t in tools_for(larkspur, TOOLS)}
        self.assertEqual(len(tools), 15)
        self.assertNotIn("reissue_card", tools)
        self.assertNotIn("send_text", tools)
        self.assertEqual(tools["create_claim"]["input_schema"]["properties"]["type"]["enum"],
                         ["unauthorized", "duplicate_or_wrong_amount"])


if __name__ == "__main__":
    unittest.main()
