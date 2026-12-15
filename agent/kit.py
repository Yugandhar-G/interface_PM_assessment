"""Load a kit (mock systems, tool definitions, data) from any folder, and a credit union setup."""
import importlib.util, json, os, sys

class KitError(Exception): pass
class SetupError(Exception): pass

def _kit_path(kit_dir, *parts):
    path = os.path.join(kit_dir, *parts)
    if not os.path.exists(path):
        raise KitError(f"kit file not found: {path}")
    return path

def load_systems(kit_dir, now=None):
    # By file path under a private name: this kit's copy wins over any importable `mock`. No bytecode in the kit.
    spec = importlib.util.spec_from_file_location("_kit_systems", _kit_path(kit_dir, "mock", "systems.py"))
    module, saved = importlib.util.module_from_spec(spec), sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = saved
    data_dir = _kit_path(kit_dir, "data")
    return module.Systems(data_dir=data_dir) if now is None else module.Systems(data_dir=data_dir, now=now)

def load_tools(kit_dir):
    with open(_kit_path(kit_dir, "mock", "tools.json"), encoding="utf-8") as f:
        return json.load(f)

def _value(setup, dotted, kind):  # the value at a dotted key; must be a non-empty `kind`, or a positive int
    v = setup
    for key in dotted.split("."):
        v = v.get(key) if isinstance(v, dict) else None
    if not isinstance(v, kind) or isinstance(v, bool) or not (v > 0 if kind is int else len(v) > 0):
        raise SetupError(f"setup {dotted} is missing or not a non-empty {kind.__name__}")
    return v

def load_setup(path):  # the only setup reader; checks every key the agent reads, SetupError names the bad one
    try:
        with open(path, encoding="utf-8") as f:
            setup = json.load(f)
    except (OSError, ValueError) as e:
        raise SetupError(f"cannot read setup {path}: {e}")
    _value(setup, "identity.name", str)
    _value(setup, "voice.max_words_per_turn", int)
    for lang in _value(setup, "identity.languages", list):
        _value(setup, f"wording.fallback_line.{lang}", str)
    for block in ("identity", "voice", "wording"):
        _value(setup, f"{block}.approved_by", str)
    return setup
