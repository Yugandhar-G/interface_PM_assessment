"""DisputesAgent: the tool loop. It owns the conversation memory (resent in full on every call), the
state code keeps (turn stamps, last member message, language), dispatch (the only path to the mock)
and turn control (at most 8 tool rounds, one spoken reply per turn)."""
import json
from system_prompt import build_system_prompt, context_line

MAX_TOOL_ROUNDS = 8
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]  # not locale-dependent

def stamp(moment):
    return f"{WEEKDAYS[moment.weekday()]} {moment.isoformat()}"  # Monday 2026-08-24T07:05:00-05:00

class DisputesAgent:
    def __init__(self, systems, setup, phone, client, tools):
        self.systems, self.setup, self.phone, self.client, self.tools = systems, setup, phone, client, tools
        self.system = build_system_prompt(setup)
        self.messages, self.turn_stamps, self.last_member_message = [], [], None
        self.language = setup["identity"]["languages"][0]
        self.transcript = [f"Caller phone ends {phone}. Clock {stamp(systems.now)}.", ""]

    def fallback_line(self):
        return self.setup["wording"]["fallback_line"][self.language]

    def turn(self, text):  # one member turn; returns the one reply the member hears
        now = stamp(self.systems.now)
        self.turn_stamps.append(now)
        self.last_member_message = text
        self.transcript.append(f"**Member:** {text}")
        turn_start, rounds = len(self.messages), 0
        self.messages.append({"role": "user", "content": context_line(self.phone, now) + "\n" + text})
        while True:
            try:
                reply = self.client.complete(self.system, self.tools, self.messages)
            except Exception as e:
                self.transcript.append(f"*[model call failed: {type(e).__name__}]*")
                if rounds:  # tools ran: keep their results so nothing is done twice
                    return self._end_on_fallback()
                del self.messages[turn_start:]
                raise
            if reply.stop_reason == "refusal":
                self.transcript.append("*[model declined this turn]*")
                if rounds:
                    return self._end_on_fallback()
                del self.messages[turn_start:]
                return self._say(self.fallback_line())
            if not reply.tool_calls:
                spoken = self.spoken_text(reply)  # an empty assistant message is invalid, so store what was said
                self.messages.append({"role": "assistant", "content": reply.content if reply.text else [{"type": "text", "text": spoken}]})
                return self._say(spoken)
            if reply.text:
                self.transcript.append(f"*[not spoken: {reply.text}]*")
            if rounds == MAX_TOOL_ROUNDS:
                self.transcript.append(f"*[tool-round cap reached; not run: {', '.join(c.name for c in reply.tool_calls)}]*")
                return self._end_on_fallback()
            self._run_tools(reply)
            rounds += 1

    def dispatch(self, name, args):  # the only path to the mock; every problem comes back as {"error": ...}
        if name not in [t["name"] for t in self.tools]:
            return {"error": f"tool {name} is not available"}
        try:
            return self.systems.call(name, args)
        except Exception as e:
            return {"error": f"{name} failed: {e}"}

    def spoken_text(self, reply):  # chooses what the member hears from a final reply
        return reply.text or self.fallback_line()

    def save(self, path):
        out = json.dumps({"texts": self.systems.texts, "emails": self.systems.emails, "handoffs": self.systems.handoffs}, indent=2, ensure_ascii=False)
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n\n".join(self.transcript) + "\n\n## Texts, emails and handoffs\n\n```json\n" + out + "\n```\n")

    def _run_tools(self, reply):
        self.messages.append({"role": "assistant", "content": reply.content})
        results = []
        for call in reply.tool_calls:
            args = call.input or {}
            out = self.dispatch(call.name, args)
            if isinstance(out, dict) and out.get("preferred_language") in self.setup["identity"]["languages"]:
                self.language = out["preferred_language"]
            self.transcript.append(f"`{call.name}({json.dumps(args, ensure_ascii=False)})` -> `{json.dumps(out, ensure_ascii=False)}`")
            results.append({"type": "tool_result", "tool_use_id": call.id, "content": json.dumps(out), "is_error": "error" in out})
        self.messages.append({"role": "user", "content": results})

    def _end_on_fallback(self):  # stored as the assistant's message so the history stays valid
        self.messages.append({"role": "assistant", "content": [{"type": "text", "text": self.fallback_line()}]})
        return self._say(self.fallback_line())

    def _say(self, spoken):
        self.transcript.append(f"**Agent:** {spoken}")
        return spoken
