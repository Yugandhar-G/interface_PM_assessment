"""Scripted fake model client and reply builders for offline tests."""
import itertools

from agent.client import make_reply


class ScriptedClient:
    """Each step is a Reply or a callable (system, tools, messages) -> Reply. A callable may raise."""

    def __init__(self, steps):
        self.steps, self.requests = list(steps), []

    def complete(self, system, tools, messages):
        self.requests.append((system, tools, list(messages)))  # a copy: later appends don't change it
        if len(self.requests) > len(self.steps):
            raise RuntimeError(f"ScriptedClient ran out of steps after {len(self.steps)} calls")
        step = self.steps[len(self.requests) - 1]
        return step(system, tools, messages) if callable(step) else step


_ids = itertools.count(1)


def text_reply(text):
    return make_reply("end_turn", [{"type": "text", "text": text}])


def refusal_reply():
    return make_reply("refusal", [])


def tool_reply(calls, text=""):
    """calls: list of (name, input) pairs; each gets a fresh tool_use id."""
    content = [{"type": "text", "text": text}] if text else []
    content += [{"type": "tool_use", "id": f"toolu_fake_{next(_ids)}", "name": n, "input": a} for n, a in calls]
    return make_reply("tool_use", content)


def raises(exc):
    def step(system, tools, messages):
        raise exc
    return step
