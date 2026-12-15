import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from helpers import ROOT, SETUP, SETUP_PATH, TOOLS
from agent.kit import KitError, SetupError, load_setup, load_systems


class KitLoaderTest(unittest.TestCase):
    def test_missing_systems_file_names_the_path(self):  # AC 15 (loader part)
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(KitError) as ctx:
                load_systems(tmp)
            self.assertIn(os.path.join(tmp, "mock", "systems.py"), str(ctx.exception))

    def test_broken_kit_code_is_a_kit_error(self):  # piece 2 AC 12 (loader part)
        for first_line in ("import no_such_module_for_test", "def broken(:"):
            with tempfile.TemporaryDirectory() as tmp:
                for part in ("mock", "data"):
                    shutil.copytree(os.path.join(ROOT, part), os.path.join(tmp, part))
                path = os.path.join(tmp, "mock", "systems.py")
                with open(path, encoding="utf-8") as f:
                    code = f.read()
                with open(path, "w", encoding="utf-8") as f:
                    f.write(first_line + "\n" + code)
                with self.assertRaises(KitError) as ctx:
                    load_systems(tmp)
                self.assertIn(path, str(ctx.exception))
                self.assertFalse(os.path.exists(os.path.join(tmp, "mock", "__pycache__")))

    def test_loader_writes_no_bytecode_into_the_kit(self):  # AC 16
        with tempfile.TemporaryDirectory() as tmp:
            # Copy the agent package too, so the bytecode Python writes for it lands in tmp, not in the project.
            shutil.copytree(os.path.join(ROOT, "agent"), os.path.join(tmp, "agent"))
            shutil.copy(os.path.join(ROOT, "system_prompt.py"), tmp)
            kit = os.path.join(tmp, "kit")
            for part in ("mock", "data"):
                shutil.copytree(os.path.join(ROOT, part), os.path.join(kit, part))
            env = {k: v for k, v in os.environ.items() if k not in ("PYTHONDONTWRITEBYTECODE", "PYTHONPYCACHEPREFIX")}
            # Apple's Python sets sys.pycache_prefix, which would hide the bytecode; clear it so files land beside sources.
            code = f"import sys; sys.pycache_prefix = None; from agent.kit import load_systems; load_systems({kit!r})"
            run = subprocess.run([sys.executable, "-c", code], cwd=tmp, env=env, capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertTrue(os.path.isdir(os.path.join(tmp, "agent", "__pycache__")), "bytecode writing was off")
            self.assertFalse(os.path.exists(os.path.join(kit, "mock", "__pycache__")))


class SetupTest(unittest.TestCase):
    def test_copperline_setup(self):  # AC 19
        setup = load_setup(SETUP_PATH, TOOLS)
        self.assertTrue(setup["identity"]["name"])
        self.assertEqual(setup["identity"]["languages"], ["en", "es"])
        self.assertEqual(setup["voice"]["max_words_per_turn"], 40)
        for block in ("identity", "voice", "wording"):
            self.assertTrue(setup[block]["approved_by"])
        for lang in setup["identity"]["languages"]:
            self.assertLessEqual(len(setup["wording"]["fallback_line"][lang].split()), setup["voice"]["max_words_per_turn"])

    def check_rejected(self, change, key):
        setup = copy.deepcopy(SETUP)
        change(setup)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "setup.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(setup, f)
            with self.assertRaises(SetupError) as ctx:
                load_setup(path, TOOLS)
        self.assertIn(key, str(ctx.exception))

    def test_bad_setups_name_the_key(self):  # AC 19
        self.check_rejected(lambda s: s["wording"]["fallback_line"].pop("es"), "wording.fallback_line.es")
        self.check_rejected(lambda s: s["voice"].update(max_words_per_turn=0), "voice.max_words_per_turn")
        self.check_rejected(lambda s: s["voice"].update(max_words_per_turn=True), "voice.max_words_per_turn")
        self.check_rejected(lambda s: s["identity"].update(languages=[]), "identity.languages")
        self.check_rejected(lambda s: s["identity"].pop("name"), "identity.name")
        self.check_rejected(lambda s: s["wording"].pop("approved_by"), "wording.approved_by")

    def test_unreadable_setup(self):
        with self.assertRaises(SetupError):
            load_setup(os.path.join(ROOT, "no-such-setup.json"), TOOLS)


if __name__ == "__main__":
    unittest.main()
