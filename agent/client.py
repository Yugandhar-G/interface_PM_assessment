"""The model client: complete(system, tools, messages) -> Reply. Tests swap in tests/fakes.py."""
import re
from collections import namedtuple

MODEL = "claude-opus-5-5"
ToolCall = namedtuple("ToolCall", "id name input")
Reply = namedtuple("Reply", "stop_reason content text tool_calls")  # content goes back into history as is

def make_reply(stop_reason, content):
    get = lambda b, k: b[k] if isinstance(b, dict) else getattr(b, k)  # SDK object or plain dict
    text = " ".join(get(b, "text") for b in content if get(b, "type") == "text").strip()
    calls = [ToolCall(get(b, "id"), get(b, "name"), get(b, "input")) for b in content if get(b, "type") == "tool_use"]
    return Reply(stop_reason, content, text, calls)

def explain(e):  # one plain line for the operator; an error not listed here is only its class name
    kinds, text = {c.__name__ for c in type(e).__mro__}, str(e)
    back = re.search(r"regain access on ([^.\"']+)", text)
    if "usage limit" in text or any(k.endswith("SpendLimitReachedError") for k in kinds):
        return "API usage limit reached" + (f"; access returns on {back.group(1).strip()}" if back else "; raise it in the Console")
    if "AuthenticationError" in kinds:
        return "the API key or login was rejected; run `ant auth login` or set a valid ANTHROPIC_API_KEY"
    if "CredentialsError" in kinds or "authentication method" in text:
        return "no API key or login found; run `ant auth login` or set ANTHROPIC_API_KEY"
    if "NotFoundError" in kinds:
        return f"model {MODEL} was not found for this account"
    if "APIConnectionError" in kinds:
        return "cannot reach the Anthropic API; check the network connection"
    return type(e).__name__

class AnthropicClient:
    def __init__(self, sdk=None):
        if sdk is None:
            import anthropic  # imported here so tests and --help run without the SDK
            sdk = anthropic.Anthropic()  # uses `ant auth login` or ANTHROPIC_API_KEY
        self.sdk = sdk

    def complete(self, system, tools, messages):
        r = self.sdk.beta.messages.create(
            model=MODEL, max_tokens=16000, system=system, tools=tools, messages=messages,
            output_config={"effort": "low"}, betas=["server-side-fallback-2026-07-01"], fallbacks="default")
        return make_reply(r.stop_reason, r.content)
