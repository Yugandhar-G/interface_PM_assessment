"""Shared test helpers: paths, a fresh agent on the real mock, and a history validity check."""
import copy
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from agent.core import DisputesAgent  # noqa: E402
from agent.kit import load_setup, load_systems, load_tools  # noqa: E402
from fakes import ScriptedClient  # noqa: E402

SETUP_PATH = os.path.join(ROOT, "setup", "copperline.json")
SETUP = load_setup(SETUP_PATH)
TOOLS = load_tools(ROOT)


def make_agent(steps, phone="4471", setup=None, tools=None, now=None):
    systems = load_systems(ROOT, now)
    client = ScriptedClient(steps)
    agent = DisputesAgent(systems, copy.deepcopy(setup or SETUP), phone, client, TOOLS if tools is None else tools)
    return agent, systems, client


def block(b, key):
    return b[key] if isinstance(b, dict) else getattr(b, key)


def assert_valid_history(test, messages):
    """Roles alternate from user; every tool_use is answered in the next user message and nothing
    else is; no message is empty; the history ends on the assistant."""
    test.assertTrue(messages, "history is empty")
    for i, m in enumerate(messages):
        test.assertEqual(m["role"], "user" if i % 2 == 0 else "assistant", f"message {i} role")
        test.assertTrue(m["content"], f"message {i} is empty")
        if m["role"] == "assistant" and not isinstance(m["content"], str):
            for b in m["content"]:
                if block(b, "type") == "text":
                    test.assertTrue(block(b, "text").strip(), f"message {i} has an empty text block")
    test.assertEqual(messages[-1]["role"], "assistant")
    for i, m in enumerate(messages):
        if m["role"] != "assistant" or isinstance(m["content"], str):
            continue
        use_ids = [block(b, "id") for b in m["content"] if block(b, "type") == "tool_use"]
        nxt = messages[i + 1]["content"] if i + 1 < len(messages) else ""
        result_ids = [b["tool_use_id"] for b in nxt if isinstance(b, dict) and b.get("type") == "tool_result"] \
            if isinstance(nxt, list) else []
        test.assertEqual(use_ids, result_ids, f"tool ids after message {i}")
    first = messages[0]["content"]
    test.assertFalse(isinstance(first, list) and any(b.get("type") == "tool_result" for b in first))


def results_in(message):
    """tool_result blocks of a user message, with content parsed from JSON."""
    return [dict(b, parsed=json.loads(b["content"])) for b in message["content"]
            if isinstance(b, dict) and b.get("type") == "tool_result"]
