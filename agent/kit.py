"""Load a kit (mock systems, tool definitions, data) from any folder, and a credit union setup."""
import importlib.util, json, os, re, sys
from agent.tools import behavior_keys, claim_types, kit_prop

class KitError(Exception): pass
class SetupError(Exception): pass

def _kit_path(kit_dir, *parts):
    path = os.path.join(kit_dir, *parts)
    if not os.path.exists(path):
        raise KitError(f"kit file not found: {path}")
    return path

def _read_json(path, error, what):  # a JSON file, or `error` naming the file
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError) as e:
        raise error(f"cannot read {what} {path}: {e}") from e

def load_systems(kit_dir, now=None):
    # By file path under a private name: this kit's copy wins over any importable `mock`. No bytecode in the kit.
    path, data_dir = _kit_path(kit_dir, "mock", "systems.py"), _kit_path(kit_dir, "data")
    for name in sorted(n for n in os.listdir(data_dir) if n.endswith(".json")):  # a broken data file is named
        _read_json(os.path.join(data_dir, name), KitError, "the kit's")
    spec = importlib.util.spec_from_file_location("_kit_systems", path)
    module, saved = importlib.util.module_from_spec(spec), sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
        return module.Systems(data_dir=data_dir) if now is None else module.Systems(data_dir=data_dir, now=now)
    except Exception as e:  # an import error inside the kit is the kit's problem, not a missing SDK
        raise KitError(f"cannot load the kit ({path}, data in {data_dir}): {type(e).__name__}: {e}") from e
    finally:
        sys.dont_write_bytecode = saved

def load_tools(kit_dir):
    return _read_json(_kit_path(kit_dir, "mock", "tools.json"), KitError, "the kit's")

def load_setup(path, kit_tools):  # the only setup reader
    setup, file = _read_json(path, SetupError, "setup"), path
    queues, langs, words = kit_prop(kit_tools, "transfer_to_person", "queue").get("enum"), None, None
    def _check(ok, path, problem):  # every message names the setup file and the dotted key, list indexes as [i]
        if not ok:
            raise SetupError(f"setup {file}: {path} {problem}")
    def check(value, shape, path=""):  # shape: {key: shape} with "?" = fewest keys of a subset, [shape, fewest], kind
        at = lambda key: f"{path}.{key}".lstrip(".")
        if isinstance(shape, dict):
            keys = [k for k in shape if k != "?"]
            _check(isinstance(value, dict), path, "must be an object")
            for k in list(value) + (keys if "?" not in shape else []):
                _check(k in keys, at(k), "is not a known " + ("behavior" if path == "behaviors" else "key"))
                _check(k in value, at(k), "is missing")
            _check(len(value) >= shape.get("?", 0), path, "is empty")
            for k, v in value.items():
                check(v, shape[k], at(k))
        elif isinstance(shape, list):  # [item shape, fewest items, what must differ between items or None]
            _check(isinstance(value, list) and len(value) >= shape[1], path, f"must be a {'non-empty ' * shape[1]}list")
            for i, v in enumerate(value):
                check(v, shape[0], f"{path}[{i}]")
            seen = [v[shape[2]] if shape[2] else v for v in value] if shape[2] is not None else []
            _check(len(set(seen)) == len(seen), path, f"has two items with the same {shape[2] or 'value'}")
        elif shape == "langs":  # a language map: one member-facing string per identity language
            check(value, dict.fromkeys(langs, "line"), path)
        else:
            text = isinstance(value, str) and value.strip() != ""
            ok = {"text": text, "line": text, "regex": text, "queue": text and (not queues or value in queues),
                  "object": isinstance(value, dict), "flag": isinstance(value, bool),
                  "count": isinstance(value, int) and not isinstance(value, bool) and value > 0}
            _check(ok[shape], path, "must be " + {"object": "an object", "flag": "true or false", "count":
                   "a whole number above 0", "queue": f"one of {queues}"}.get(shape, "a non-empty string"))
            _check(shape != "line" or len(value.split()) <= words, path, f"is over {words} words")
            if shape == "regex":
                try:
                    re.compile(value, re.IGNORECASE)
                except (re.error, OverflowError, RecursionError) as e:
                    raise SetupError(f"setup {file}: {path} is not a valid regular expression: {value} ({e})")
    check(setup, dict.fromkeys(["identity", "voice", "behaviors", "checklist", "merchant_dispute", "person_only_jobs",
                                "routing", "wording"], "object"))
    langs, words = setup["identity"].get("languages"), setup["voice"].get("max_words_per_turn")
    check(langs, ["text", 1, ""], "identity.languages")
    check(words, "count", "voice.max_words_per_turn")
    answers = kit_prop(kit_tools, "create_claim", "answers", "properties")
    shapes = {
        "identity": {"name": "text", "languages": ["text", 1, ""], "greeting": "langs"},
        "voice": {"max_words_per_turn": "count"},
        "behaviors": dict.fromkeys(behavior_keys(kit_tools), "flag"),
        "checklist": {kind: {"?": 1, **dict.fromkeys(answers, "langs")} for kind in claim_types(kit_tools)},
        "merchant_dispute": {"contact_merchant_first": "flag", "ask_first_line": "langs"},
        "person_only_jobs": {"jobs": [{"id": "text", "when": "text", "member_line": "langs"}, 1, "id"]},
        "routing": {"queue_by_language": dict.fromkeys(langs, "queue"), "offer_callback_over_wait_minutes": "count",
                    "closed_queue_fallback": {"?": 0, **dict.fromkeys(langs, "queue")}},
        "wording": {"fallback_line": "langs", "credit_posted": "langs", "written_confirmation": "langs",
                    "pending_hold": "langs", "stuck_transfer": "langs", "stuck_callback": "langs",
                    "credit_due": "langs",
                    "never_say": [{"pattern": "regex", "why": "text"}, 0, None]}}
    check(setup, {block: dict(shape, approved_by=["text", 1, None]) for block, shape in shapes.items()})
    return setup
