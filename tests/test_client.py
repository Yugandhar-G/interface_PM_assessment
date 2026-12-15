import types
import unittest

import helpers  # noqa: F401  (puts the project root on sys.path)
from agent.client import AnthropicClient, ToolCall
from fakes import ScriptedClient, text_reply


class StubMessages:
    def __init__(self, response):
        self.response, self.calls = response, []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return self.response


class AnthropicClientTest(unittest.TestCase):
    def test_call_shape_and_parsing(self):  # AC 3
        content = [types.SimpleNamespace(type="text", text="Checking now."),
                   types.SimpleNamespace(type="tool_use", id="tu_1", name="find_member_by_phone", input={"phone_last4": "4471"}),
                   types.SimpleNamespace(type="text", text="One moment.")]
        response = types.SimpleNamespace(stop_reason="tool_use", content=content)
        messages_api = StubMessages(response)
        sdk = types.SimpleNamespace(beta=types.SimpleNamespace(messages=messages_api))
        S, T, M = "system text", [{"name": "x"}], [{"role": "user", "content": "hi"}]

        reply = AnthropicClient(sdk).complete(S, T, M)

        self.assertEqual(messages_api.calls, [{
            "model": "claude-opus-5-5", "max_tokens": 16000, "system": S, "tools": T, "messages": M,
            "output_config": {"effort": "low"}, "betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"}])
        self.assertIs(reply.content, response.content)
        self.assertEqual(reply.stop_reason, "tool_use")
        self.assertEqual(reply.text, "Checking now. One moment.")
        self.assertEqual(reply.tool_calls, [ToolCall("tu_1", "find_member_by_phone", {"phone_last4": "4471"})])


class ScriptedClientTest(unittest.TestCase):
    def test_records_a_copy_and_fails_clearly_when_out_of_steps(self):
        client = ScriptedClient([text_reply("a")])
        messages = [{"role": "user", "content": "hi"}]
        self.assertEqual(client.complete("s", [], messages).text, "a")
        messages.append({"role": "assistant", "content": "later"})
        self.assertEqual(len(client.requests[0][2]), 1)
        with self.assertRaisesRegex(RuntimeError, "ran out of steps"):
            client.complete("s", [], messages)


if __name__ == "__main__":
    unittest.main()
