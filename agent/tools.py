"""The tools offered to the model, built from the kit and the setup, and their mapping back to the mock."""
import copy, functools
from system_prompt import TOOL_FIELDS

ALWAYS_ON = ["find_member_by_phone", "send_passcode", "check_passcode",  # verification gates every member tool
             "get_member_profile", "list_transactions", "get_claims", "get_queue_status",  # reads change nothing
             "transfer_to_person", "book_callback"]  # doing less hands more to people, so the way to one stays
SWITCHED = ["lock_card", "unlock_card", "reissue_card", "update_claim", "withdraw_claim", "send_text", "send_email"]
HANDOFFS, NOTE_FIELDS = ("transfer_to_person", "book_callback"), ("do_this", "member_words", "member_was_told")

def kit_prop(kit_tools, tool, *path):  # part of a kit tool's input properties; {} when the kit has none
    props = next((t.get("input_schema", {}) for t in kit_tools if t["name"] == tool), {}).get("properties", {})
    return functools.reduce(lambda value, key: value.get(key, {}), path, props)

def claim_types(kit_tools):
    return kit_prop(kit_tools, "create_claim", "type").get("enum", [])

def behavior_keys(kit_tools):  # every switch a setup sets; accept_earlier_notice has no tool (piece 3 reads it)
    return SWITCHED + [f"file_{t}" for t in claim_types(kit_tools)] + ["accept_earlier_notice"]

def unswitched(kit_tools):  # kit tools with no switch are never offered: rule 9 needs every behavior switchable
    return [t["name"] for t in kit_tools if t["name"] not in ALWAYS_ON + SWITCHED + ["create_claim"]]

def tools_for(setup, kit_tools):  # new dicts in kit order; kit_tools is not changed
    on, offered = setup["behaviors"], []
    types = [t for t in claim_types(kit_tools) if on.get(f"file_{t}")]
    for tool in copy.deepcopy(kit_tools):
        name = tool["name"]
        if name == "create_claim" and types:
            tool["input_schema"]["properties"]["type"]["enum"] = types
        elif name not in ALWAYS_ON and not (name in SWITCHED and on.get(name)):
            continue
        schema = tool["input_schema"]  # lock_card gains member_said; a handoff's note is built by code from 3 fields
        if name in HANDOFFS:
            schema.setdefault("properties", {}).pop("handoff_note", None)
            schema["required"] = [r for r in schema.get("required", []) if r != "handoff_note"]
            tool["description"] = tool.get("description", "") + " " + TOOL_FIELDS["note"]
        for field in ["member_said"] if name == "lock_card" else NOTE_FIELDS if name in HANDOFFS else []:
            schema.setdefault("properties", {})[field] = {"type": "string", "description": TOOL_FIELDS[field]}
            schema.setdefault("required", []).append(field)
        offered.append(tool)
    return offered

def to_mock(name, args, offered):  # (the mock's arguments, None) or (None, error); args itself is not changed
    args = {k: v for k, v in args.items() if (name, k) != ("lock_card", "member_said")}  # piece 3 checks it first
    if name == "create_claim" and args.get("type") not in kit_prop([offered], name, "type").get("enum", []):
        return None, {"error": f"create_claim type {args.get('type')} is not available"}
    if name in HANDOFFS:
        fields = [args.pop(f, None) for f in NOTE_FIELDS]
        if not all(isinstance(f, str) and f.strip() for f in fields):
            return None, {"error": f"{name} needs do_this, member_words and member_was_told"}
        args["handoff_note"] = handoff_note(*fields)
    return args, None

def handoff_note(do_this, member_words, member_was_told):  # interim note; piece 4 replaces this body
    return f"Do this: {do_this}\nMember's words: {member_words}\nMember was told: {member_was_told}"
