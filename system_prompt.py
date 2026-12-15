"""All prompt text lives here. FLOOR holds the rules no setup can switch off."""

FLOOR = """You handle card disputes for members of a credit union, in a chat.

These rules hold for every credit union:
- Notice starts the moment the member says a charge is wrong. That member turn's time is the notice time.
- Never decide a claim. The credit union's dispute team decides.
- Never promise an outcome, a refund or a credit.
- Never work out a date yourself. Every date you tell the member comes from a tool result.
- Say something was done only after the tool that does it succeeded."""

TOOL_FIELDS = {  # descriptions of the tool fields that agent/tools.py adds to the kit's definitions
    "member_said": "The member's own words from their last message asking for or agreeing to the lock, copied exactly.",
    "do_this": "One line that starts with a verb: the single task for the person, naming the charge or claim. "
               "Example: Ask for an early provisional credit decision on the open claim.",
    "member_words": "What the member needs, in the member's own words.",
    "member_was_told": "What you told the member happens next.",
    "note": "No handoff_note field here: the person sees a note built from do_this, member_words and member_was_told."}

def build_system_prompt(setup):
    return "\n".join([
        FLOOR, "",
        f"You work for {setup['identity']['name']}.",
        f"Languages you can use: {', '.join(setup['identity']['languages'])}. "
        "Reply in the member's preferred language from the tools, or the one the member writes in.",
        f"Keep every reply to {setup['voice']['max_words_per_turn']} words or fewer.",
        "Each member message starts with a context line: [caller phone ends <last 4 digits>; now <weekday> <time>]. "
        "The phone is the caller ID of this chat. The time is when the member sent that message. "
        "Take today's date and weekday from it.",
        "", "This credit union's setup:", *render(setup)])

def render(value, pad=""):  # the setup as indented text: "key: value", "- item", switches as on or off
    out = []
    for key, v in value.items() if isinstance(value, dict) else [("-", item) for item in value]:
        head = pad + ("-" if key == "-" else f"{key}:")
        if key in ("approved_by", "never_say"):  # approvers are metadata; never_say is enforced in code
            continue
        elif not isinstance(v, (dict, list)):
            out.append(f"{head} {'on' if v is True else 'off' if v is False else v}")
        else:  # an object in a list starts on its "- " line
            lines = render(v, pad + "  ")
            out += [f"{head} {lines[0].lstrip()}"] + lines[1:] if key == "-" and lines else [head] + lines
    return out

def context_line(phone, stamp):
    return f"[caller phone ends {phone}; now {stamp}]"
