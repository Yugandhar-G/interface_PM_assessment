import types
import unittest

import helpers  # noqa: F401  (puts the project root on sys.path)
from agent.client import MODEL, AnthropicClient, ToolCall, explain
from fakes import ScriptedClient, text_reply


class StubMessages:
    def __init__(self, response):
        self.response, self.calls = response, []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return self.response


def error(name, text="", base=Exception):  # an exception of the SDK's class name, without the SDK
    return type(name, (base,), {})(text)


class ExplainTest(unittest.TestCase):  # one plain line per failure the operator can fix
    def test_no_auth_found(self):
        e = TypeError("Could not resolve authentication method. Expected one of api_key, auth_token, or credentials to be set.")
        self.assertEqual(explain(e), "no API key or login found; run `ant auth login` or set ANTHROPIC_API_KEY")
        self.assertEqual(explain(error("CredentialsError")), explain(e))

    def test_invalid_key(self):
        self.assertEqual(explain(error("AuthenticationError", "Error code: 401 - invalid x-api-key")),
                         "the API key or login was rejected; run `ant auth login` or set a valid ANTHROPIC_API_KEY")

    def test_usage_limit_says_when_access_returns(self):
        e = error("BadRequestError", "Error code: 400 - {'message': 'You have reached your specified API usage limits. "
                  "You will regain access on 2027-01-01 at 00:00 UTC.'}")
        self.assertEqual(explain(e), "API usage limit reached; access returns on 2027-01-01 at 00:00 UTC")
        self.assertEqual(explain(error("EnforcedSpendLimitReachedError")), "API usage limit reached; raise it in the Console")

    def test_model_not_found(self):
        self.assertEqual(explain(error("NotFoundError", "Error code: 404 - model: x")),
                         f"model {MODEL} was not found for this account")

    def test_network_down(self):
        timeout = type("APITimeoutError", (type(error("APIConnectionError")),), {})("Request timed out.")
        for e in (error("APIConnectionError", "Connection error."), timeout):
            self.assertEqual(explain(e), "cannot reach the Anthropic API; check the network connection")

    def test_other_errors_are_only_their_class_name(self):
        self.assertEqual(explain(RuntimeError("secret detail")), "RuntimeError")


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
