"""Agent code, prompt and setup hold no scenario data, keep prompt text in system_prompt.py, and
follow the prose rules."""
import glob
import json
import os
import re
import unicodedata
import unittest

from helpers import ROOT

PASSCODE = "246810"


def scanned_files():
    files = glob.glob(os.path.join(ROOT, "agent", "**", "*.py"), recursive=True)
    files += [os.path.join(ROOT, "chat.py"), os.path.join(ROOT, "system_prompt.py")]
    files += glob.glob(os.path.join(ROOT, "setup", "**", "*.json"), recursive=True)
    return files


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def plain(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def forbidden():
    """(value, case_sensitive) pairs built from the kit's data files."""
    data = os.path.join(ROOT, "data")
    members = json.loads(read(os.path.join(data, "members.json")))
    claims = json.loads(read(os.path.join(data, "claims.json")))
    exact, loose = {PASSCODE}, set()
    for m in members:
        for name in [m["name"]] + m["name"].split():
            exact |= {name, plain(name)}
        exact |= {m["member_id"], m["phone_last4"], m["card"]["last4"]}
        for t in m["transactions"]:
            exact.add(t["id"])
            loose |= {t["merchant_name"], t["statement_descriptor"]}
            if t["merchant_location"] != "online":
                loose.add(t["merchant_location"])
    for c in claims:
        exact.add(c["claim_id"])
        exact.update(c["transaction_ids"])
    for path in glob.glob(os.path.join(data, "*.json")):
        exact.update(re.findall(r"\d{4}-\d{2}-\d{2}", read(path)))
    return [(v, True) for v in exact] + [(v, False) for v in loose]


class NoScenarioDataTest(unittest.TestCase):
    def test_no_data_values_in_agent_prompt_or_setup(self):  # AC 24
        values = forbidden()
        self.assertGreater(len(values), 100)
        hits = []
        for path in scanned_files():
            text = read(path)
            for value, case_sensitive in values:
                pattern = r"(?<!\w)" + re.escape(value) + r"(?!\w)"
                if re.search(pattern, text, 0 if case_sensitive else re.IGNORECASE):
                    hits.append(f"{os.path.relpath(path, ROOT)}: {value}")
        self.assertEqual(hits, [])


FACT_KEYS = {"hours", "wait_minutes", "holidays", "timezone", "auto_provisional_credit", "requires_written_confirmation",
             "max_amount", "over_amount", "min_account_age_days", "arrives_by", "next_open", "due"}


def setup_strings(value, path=""):
    """(path, string) for every string value in a setup, skipping identity.name and approved_by entries."""
    if isinstance(value, dict):
        for key, v in value.items():
            if key != "approved_by" and f"{path}.{key}" != ".identity.name":
                yield from setup_strings(v, f"{path}.{key}")
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from setup_strings(v, f"{path}[{i}]")
    elif isinstance(value, str):
        yield path, value


def setup_keys(value):
    if isinstance(value, dict):
        for key, v in value.items():
            yield key
            yield from setup_keys(v)
    elif isinstance(value, list):
        for v in value:
            yield from setup_keys(v)


class LayerTest(unittest.TestCase):
    def test_setup_holds_policy_not_system_facts(self):  # piece 2 AC 18
        values = forbidden()
        paths = glob.glob(os.path.join(ROOT, "setup", "*.json"))
        self.assertTrue(paths)
        for path in paths:
            setup = json.loads(read(path))
            name = setup["identity"]["name"]
            people = [a.split(",")[0] for block in setup.values() for a in block.get("approved_by", [])]
            self.assertIn("Grace Holloway", people)
            walked = list(setup_strings(setup))
            self.assertGreater(len(walked), 50)
            for where, text in walked:
                for value, case_sensitive in values:
                    pattern = r"(?<!\w)" + re.escape(value) + r"(?!\w)"
                    self.assertIsNone(re.search(pattern, text, 0 if case_sensitive else re.IGNORECASE), (where, value))
                for word in (name, name.split()[0]):
                    self.assertNotIn(word.lower(), text.lower(), where)
                for person in people:
                    self.assertNotIn(person, text, where)
                self.assertIsNone(re.search(r"\d{1,2}:\d{2}", text), where)
                self.assertIsNone(re.search(r"\d+ business days?", text, re.IGNORECASE), where)
            self.assertEqual(FACT_KEYS & set(setup_keys(setup)), set())


class PromptTextLocationTest(unittest.TestCase):
    def test_prompt_text_lives_in_system_prompt(self):  # AC 21
        core = read(os.path.join(ROOT, "agent", "core.py"))
        self.assertIn("from system_prompt import build_system_prompt, context_line", core)
        for path in glob.glob(os.path.join(ROOT, "agent", "*.py")) + [os.path.join(ROOT, "chat.py")]:
            self.assertNotIn("caller phone ends", read(path), path)
        for path in glob.glob(os.path.join(ROOT, "agent", "*.py")) + [os.path.join(ROOT, "system_prompt.py")]:
            self.assertNotIn("copperline", read(path).lower(), path)
        # R6 makes setup/copperline.json the --setup default; that file name is the only mention allowed in chat.py.
        chat_hits = [l.strip() for l in read(os.path.join(ROOT, "chat.py")).splitlines() if "copperline" in l.lower()]
        self.assertEqual(len(chat_hits), 1)
        self.assertIn('os.path.join(HERE, "setup", "copperline.json")', chat_hits[0])

    def test_prose_rules(self):  # AC 22: no en or em dashes, no curly quotes
        for path in scanned_files():
            self.assertIsNone(re.search("[–—‘’“”]", read(path)), path)


if __name__ == "__main__":
    unittest.main()
