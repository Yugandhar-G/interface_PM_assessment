"""Guards in code: general rules on what the model says and sends. Called only from DisputesAgent.dispatch
and from the final-text branch of DisputesAgent.turn. Every refusal is {"error": ...}, sent as a tool error."""
import re
from datetime import datetime

LOCK_ERROR = "member_said must be the member's own words from their last message"

def reply_problems(text, setup):  # reasons a final reply may not be spoken; [] when it passes
    count, limit = len(text.split()), setup["voice"]["max_words_per_turn"]
    out = [f"{count} words, limit {limit}"] if count > limit else []
    return out + [f"never_say: {e['why']}" for e in setup["wording"].get("never_say", [])
                  if re.search(e["pattern"], text, re.IGNORECASE)]

def trim(text, limit):  # drop the one shortest middle sentence that makes it fit, else keep leading sentences; a closing question always stays
    sentences = re.split(r"(?<=[.?!])\s+(?=[A-ZÁÉÍÓÚÑ¿¡])", text.strip())
    if len(text.split()) <= limit:
        return text.strip()
    middle = range(1, len(sentences) - sentences[-1].endswith("?"))  # never the first sentence (what was done) or the question
    for i in sorted(middle, key=lambda i: len(sentences[i].split())):
        rest = sentences[:i] + sentences[i + 1:]
        if len(" ".join(rest).split()) <= limit:
            return " ".join(rest)
    question = [sentences.pop()] if sentences[-1].endswith("?") else []
    kept = []
    for sentence in sentences:
        if len(" ".join(kept + [sentence] + question).split()) > limit:
            break
        kept.append(sentence)
    return " ".join(kept + question) if len(" ".join(question).split()) <= limit else ""

def moment(value):  # an aware datetime from an ISO time or a turn stamp; None when naive or unreadable
    if not isinstance(value, str):
        return None
    value = re.sub(r"^(Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day ", "", value)
    try:
        when = datetime.fromisoformat(value[:-1] + "+00:00" if value.endswith("Z") else value)
    except ValueError:
        return None
    return when if when.utcoffset() is not None else None

def notice(value, stamps, accept_earlier):  # (ISO for the mock, None) or (None, error)
    when, valid = moment(value), [moment(s) for s in stamps]
    if when is not None and (when in valid or (accept_earlier and valid and when <= valid[-1])):
        return next((s for s in valid if s == when), when).isoformat(), None
    listed = ", ".join(s.isoformat() for s in valid)
    return None, {"error": f"notice_time must be the time of one of the member's messages: {listed}"}

def tokens(text):
    return re.findall(r"\w+", text.casefold())

def said_in(said, last):  # the member's words, as a contiguous run of word tokens in their last message
    said, heard = tokens(said) if isinstance(said, str) else [], tokens(last or "")
    return len("".join(said)) >= 2 and any(heard[i:i + len(said)] == said for i in range(len(heard) - len(said) + 1))

def typed_codes(texts):  # every word, and every digit group with its spaces and hyphens removed
    found = set()
    for text in texts:
        found |= set(re.findall(r"\w+", text)) | {re.sub(r"[\s-]", "", g) for g in re.findall(r"\d[\d\s-]*\d", text)}
    return found

def identity(agent, name, args):  # R4.1 to R4.3: the caller's own phone, member and typed code
    if name == "find_member_by_phone" and str(args.get("phone_last4")).strip() != agent.phone:
        return {"error": "lookups are only for the caller's own phone"}
    if "member_id" in args and args["member_id"] != agent.member_id:
        if agent.member_id is None:
            return {"error": "find the member from the caller's phone first"}
        return {"error": "member_id must be the member found from the caller's phone"}
    code = str(args.get("code") or "").strip() if name == "check_passcode" else None
    if code is not None and not (code and code in typed_codes(agent.member_texts)):
        return {"error": "code must be one the member typed in this chat"}

def check_call(agent, name, args):  # (arguments for to_mock, None) or (None, error); first refusal wins
    error = identity(agent, name, args)
    if error:
        return None, error
    if name == "create_claim":
        earlier = agent.setup["behaviors"].get("accept_earlier_notice")
        iso, error = notice(args.get("notice_time"), agent.turn_stamps, earlier)
        return (None, error) if error else (dict(args, notice_time=iso), None)
    if name == "lock_card" and not said_in(args.get("member_said"), agent.last_member_message):
        return None, {"error": LOCK_ERROR}
    return args, None

def screen_result(agent, name, out):  # R4.4 and the member found from the caller's phone
    if name == "send_passcode" and isinstance(out, dict):
        out = {k: v for k, v in out.items() if k in ("sent_to", "error")}
    if name == "find_member_by_phone" and isinstance(out, dict) and out.get("member_id"):
        agent.member_id = out["member_id"]
    return out
