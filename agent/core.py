"""DisputesAgent: the tool loop. It owns the conversation memory (resent in full on every call), the
state code keeps (turn stamps, last member message, language), dispatch (the only path to the mock)
and turn control (at most 8 tool rounds, one spoken reply per turn)."""
import json
from agent import guards
from agent.tools import to_mock
from system_prompt import build_system_prompt, context_line, RETRY_NOTE

MAX_TOOL_ROUNDS = 8
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]  # not locale-dependent

def stamp(moment):
    return f"{WEEKDAYS[moment.weekday()]} {moment.isoformat()}"  # <Weekday> <ISO time>

class DisputesAgent:
    def __init__(self, systems, setup, phone, client, tools):
        self.systems, self.setup, self.phone, self.client, self.tools = systems, setup, phone, client, tools
        self.system = build_system_prompt(setup)
        self.messages, self.turn_stamps, self.last_member_message, self.model_error = [], [], None, None
        self.member_texts, self.member_id = [], None  # every member turn's raw text; the caller phone's member
        self.language = setup["identity"]["languages"][0]
        self.transcript = [f"Caller phone ends {phone}. Clock {stamp(systems.now)}."]

    def turn(self, text):  # one member turn; returns the one reply the member hears
        self.turn_start = turn_start = len(self.messages)  # recover() rolls back to here
        now, rounds = stamp(self.systems.now), 0
        self.turn_stamps.append(now)
        self.last_member_message, self.model_error = text, None  # model_error: a failed call's class, for the operator
        self.member_texts.append(text)
        self.transcript.append(f"**Member:** {text}")
        safe = text.replace("[", "(").replace("]", ")")  # only the context line is bracketed
        self.messages.append({"role": "user", "content": context_line(self.phone, now) + "\n" + safe})
        while True:
            try:
                reply = self.client.complete(self.system, self.tools, self.messages)
            except Exception as e:
                self.model_error = type(e).__name__
                self.transcript.append(f"*[model call failed: {self.model_error}]*")
                return self._fallback(None if rounds else turn_start)  # tools ran: keep their results
            if reply.stop_reason == "refusal":
                self.transcript.append("*[model declined this turn]*")
                return self._fallback(None if rounds else turn_start)
            if not reply.tool_calls:
                if not reply.text:  # an empty assistant message is invalid, so the fallback is stored instead
                    return self._fallback()
                problems = guards.reply_problems(reply.text, self.setup)
                if problems:
                    return self._retry(reply, problems)
                self.messages.append({"role": "assistant", "content": reply.content})
                return self._say(reply.text)
            if reply.text:
                self.transcript.append(f"*[not spoken: {reply.text}]*")
            if rounds == MAX_TOOL_ROUNDS:
                self.transcript.append(f"*[tool-round cap reached; not run: {', '.join(c.name for c in reply.tool_calls)}]*")
                return self._fallback()
            self._run_tools(reply)
            rounds += 1

    def dispatch(self, name, args):  # the only path to the mock; every problem comes back as {"error": ...}
        offered = next((t for t in self.tools if t["name"] == name), None)
        if offered is None:
            return {"error": f"tool {name} is not available"}
        try:  # any failure, even on malformed model arguments, is a tool error, so every tool call gets its result
            args, error = guards.check_call(self, name, args)  # on the model's own arguments
            sent, error = (None, error) if error else to_mock(name, args, offered)
            return error or guards.screen_result(self, name, self.systems.call(name, sent))
        except Exception as e:
            return {"error": f"{name} failed: {e}"}

    def save(self, path):
        out = json.dumps({"texts": self.systems.texts, "emails": self.systems.emails, "handoffs": self.systems.handoffs}, indent=2, ensure_ascii=False)
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n\n".join(self.transcript) + "\n\n## Texts, emails and handoffs\n\n```json\n" + out + "\n```\n")

    def recover(self, error):  # after an exception inside turn(): drop an unanswered tool call, speak the fallback
        self.transcript.append(f"*[turn failed: {type(error).__name__}]*")
        if self.messages[self.turn_start:] and self.messages[-1]["role"] == "assistant":
            self.messages.pop()
        return self._fallback(None if len(self.messages) > self.turn_start + 1 else self.turn_start)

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

    def _retry(self, reply, problems):  # one more request; the rejected pair is sent once, never stored
        self.transcript.append(f"*[reply rejected ({'; '.join(problems)}): {reply.text}]*")
        note = RETRY_NOTE.format(reasons="; ".join(problems), limit=self.setup["voice"]["max_words_per_turn"])
        try:
            again = self.client.complete(self.system, self.tools, self.messages + [
                {"role": "assistant", "content": reply.content}, {"role": "user", "content": note}])
        except Exception as e:
            again, self.model_error = None, type(e).__name__
        text, calls = getattr(again, "text", ""), getattr(again, "tool_calls", [])
        problems = ["refusal"] * (getattr(again, "stop_reason", "") == "refusal") + ["tool call"] * bool(calls)
        problems += guards.reply_problems(text, self.setup) if text else []
        if text and not problems:  # a retry's tool calls are never run
            self.messages.append({"role": "assistant", "content": again.content})
            return self._say(text)
        self.transcript.append(f"*[reply rejected ({'; '.join(problems)}): {text}]*" if text
                               else "*[reply rejected (retry gave no spoken text)]*")
        return self._fallback()

    def _fallback(self, roll_back_to=None):  # every fallback line is spoken here (piece 4 counts them)
        line = self.setup["wording"]["fallback_line"][self.language]
        if roll_back_to is None:  # stored as the assistant's message so the history stays valid
            self.messages.append({"role": "assistant", "content": [{"type": "text", "text": line}]})
        else:  # nothing ran this turn: drop the turn's messages
            del self.messages[roll_back_to:]
        return self._say(line)

    def _say(self, spoken):
        self.transcript.append(f"**Agent:** {spoken}")
        return spoken
