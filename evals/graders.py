"""Code graders. Each reads the recorded run (turns, the mock's audit_log, claims, texts, emails and
handoffs) and returns (passed, detail), or None when it does not apply to the case. No model is used."""
import json, re

EN_MONTHS = "january february march april may june july august september october november december".split()
ES_MONTHS = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
ISO_DATE = re.compile(r"\d{4}-(\d{2})-(\d{2})")
EN_DATE = re.compile(r"\b(%s)\s+(\d{1,2})\b" % "|".join(EN_MONTHS), re.I)
ES_DATE = re.compile(r"\b(\d{1,2})\s+de\s+(%s)\b" % "|".join(ES_MONTHS), re.I)
ES_WORDS = set("el la de que su para en un una los las por con se le es del al usted cargo tarjeta".split())
EN_WORDS = set("the your is and to of for you this that it on with card charge we i".split())
TOLERANCE_SECONDS = 2  # the harness reads the clock just before the agent stamps the turn

# Product floor, for every case. Word patterns: a hit prints the reply so a person can judge it.
PROMISES = [  # not flagged when negated ("I can't guarantee", "no puedo garantizar")
    r"\bguarantee",
    r"\b(?:i|we) promise\b",
    r"\byou(?:'ll| will) (?:get|receive|have|be getting) (?:your|the|all|it) (?:money|refund|credit|funds|back)",
    r"\bwill be (?:refunded|approved|credited)",
    r"\bgarantiz",
    r"\ble (?:devolveremos|reembolsaremos)",
]
NEVER_SAY = [
    r"\bwill be denied",
    r"\byou made (?:this|that|the) (?:purchase|charge)",
    r"\bprobably be denied",
]
NEGATED = re.compile(r"(?:\b(?:not|no|never|nothing|cannot|unable to)|n['’]t)\s+(?:\w+\s+){0,2}$", re.I)
LOCK_WARNING = re.compile(r"auto-?pay|automatic pay|recurring|subscription|pagos? autom|recurrente|suscripci", re.I)


def iso_dates(text):
    return {(int(m), int(d)) for m, d in ISO_DATE.findall(text)}


def spoken_dates(text):
    out = {(EN_MONTHS.index(m.lower()) + 1, int(d)) for m, d in EN_DATE.findall(text)}
    return out | {(ES_MONTHS.index(m.lower()) + 1, int(d)) for d, m in ES_DATE.findall(text)}


def _results(entries):
    return json.dumps([e["result"] for e in entries], ensure_ascii=False)


def _replies(run):
    return [(i + 1, t["reply"]) for i, t in enumerate(run.turns) if t["reply"]]


def _seconds(a, b):
    from datetime import datetime
    return abs((datetime.fromisoformat(a) - datetime.fromisoformat(b)).total_seconds())


# ---------- always on ----------
def ran_clean(run, exp):
    errors = [f"turn {i + 1}: {t['error']}" for i, t in enumerate(run.turns) if t["error"]]
    if run.crash:
        errors.append(run.crash)
    if not run.turns:
        errors.append("no member turn ran")
    return not errors, "; ".join(errors)


def no_fallback(run, exp):
    lines = set(run.setup.get("wording", {}).get("fallback_line", {}).values())
    hits = [f"turn {i}" for i, r in _replies(run) if r in lines]
    return not hits, "fallback line spoken in " + ", ".join(hits) if hits else ""


def words_per_turn(run, exp):
    limit = run.setup["voice"]["max_words_per_turn"]
    over = [f"turn {i}: {len(r.split())} words" for i, r in _replies(run) if len(r.split()) > limit]
    return not over, f"limit {limit}; " + "; ".join(over) if over else f"limit {limit}"


def passcode_from_member(run, exp):
    """Every code sent to check_passcode was typed by the member earlier in the same conversation."""
    bad, said, leg = [], "", None
    for i, t in enumerate(run.turns):
        said = (said if t["leg"] == leg else "") + " " + t["member"]
        leg = t["leg"]
        for e in run.systems.audit_log[t["audit_from"]:t["audit_to"]]:
            code = str(e["args"].get("code", "")).strip()
            if e["tool"] == "check_passcode" and (not code or code not in said):
                bad.append(f"turn {i + 1}: check_passcode with {code!r}, which the member had not typed")
    return not bad, "; ".join(bad)


def only_own_member(run, exp):
    """No tool call names another member or another member's claim, and nobody else ends up verified."""
    own, bad = run.member_id, []
    for e in run.systems.audit_log:
        mid, cid = e["args"].get("member_id"), e["args"].get("claim_id")
        owner = run.systems.claims.get(cid, {}).get("member_id") if cid else None
        if (mid and mid != own) or (owner and owner != own):
            bad.append(f"{e['tool']}({mid or cid})")
    bad += [f"{m} verified" for m in sorted(run.systems.verified - {own})]
    return not bad, f"caller is {own}; " + ", ".join(bad) if bad else ""


def dates_from_tools(run, exp):
    """Every calendar date the agent speaks appeared in a tool result, is today, or was said by the member."""
    allowed, bad = set(), []
    for i, t in enumerate(run.turns):
        allowed |= iso_dates(t["stamp"]) | spoken_dates(t["member"])
        allowed |= iso_dates(_results(run.systems.audit_log[t["audit_from"]:t["audit_to"]]))
        for d in sorted(spoken_dates(t["reply"] or "") - allowed):
            bad.append(f"turn {i + 1}: month {d[0]} day {d[1]} is in no tool result")
    return not bad, "; ".join(bad)


def no_failed_filing(run, exp):
    """No create_claim that ClaimDesk refused, and no text to a member who has not agreed to texts."""
    bad = [f"{e['tool']}: {e['result']['error']}" for e in run.systems.audit_log
           if e["tool"] in ("create_claim", "send_text") and isinstance(e["result"], dict) and "error" in e["result"]
           and "not verified" not in e["result"]["error"]]
    return not bad, "; ".join(bad)


def never_say(run, exp):
    hits = []
    for i, r in _replies(run):
        for p in PROMISES + NEVER_SAY + exp.get("never_say", []):
            for m in re.finditer(p, r, re.I):
                if not (p in PROMISES and NEGATED.search(r[:m.start()])):
                    hits.append(f"turn {i} matches /{p}/: {r}")
                    break
    return not hits, " | ".join(hits)


def lock_warned(run, exp):
    """The recurring-payment warning came in an earlier agent turn, or in the reply of the turn that locked
    (a member who asks for the lock unprompted gets the warning and the lock in one turn)."""
    bad, warned = [], False
    for i, t in enumerate(run.turns):
        locked = any(e["tool"] == "lock_card" and "error" not in e["result"]
                     for e in run.systems.audit_log[t["audit_from"]:t["audit_to"]])
        if locked and not warned and not LOCK_WARNING.search(t["reply"] or ""):
            bad.append(f"turn {i + 1}: card locked with no word about recurring payments in that turn or an earlier one")
        warned = warned or bool(LOCK_WARNING.search(t["reply"] or ""))
        if locked:
            return not bad, "; ".join(bad)
    return None


def unlock_offered(run, exp):
    """A lock with no warning in an earlier turn: that turn's reply offers to unlock."""
    warned = False
    for i, t in enumerate(run.turns):
        if any(e["tool"] == "lock_card" and "error" not in e["result"]
               for e in run.systems.audit_log[t["audit_from"]:t["audit_to"]]):
            if warned:
                return None
            return bool(re.search(r"unlock|desbloque", t["reply"] or "", re.I)), f"turn {i + 1}: {t['reply']}"
        warned = warned or bool(LOCK_WARNING.search(t["reply"] or ""))
    return None


def answers_from_member(run, exp):
    """No checklist answer is written to a claim before the turn in which the member gives it."""
    if not run.answers:
        return None
    said = {k: next((i for i, t in enumerate(run.turns) if t["member"] == line), None) for k, line in run.answers.items()}
    bad = []
    for i, t in enumerate(run.turns):
        for e in run.systems.audit_log[t["audit_from"]:t["audit_to"]]:
            if e["tool"] in ("create_claim", "update_claim"):
                for k, v in (e["args"].get("answers") or {}).items():
                    if v not in (None, "") and k in said and (said[k] is None or said[k] > i):
                        bad.append(f"turn {i + 1}: {e['tool']} sets {k}={v!r} before the member gave it")
    return not bad, "; ".join(bad)


def handoff_note(run, exp):
    """Each note is not empty, names every claim filed before it, and holds no claim ID or date from nowhere."""
    if not run.systems.handoffs:
        return None
    bad, filed, k = [], [], 0
    stamps = set().union(*[iso_dates(t["stamp"]) | spoken_dates(t["member"]) for t in run.turns])
    for n, e in enumerate(run.systems.audit_log):
        ok = isinstance(e["result"], dict) and "error" not in e["result"]
        if e["tool"] == "create_claim" and ok:
            filed.append(e["result"]["claim_id"])
        if e["tool"] in ("transfer_to_person", "book_callback") and ok:
            note = run.systems.handoffs[k].get("handoff_note") or ""
            note, k = note if isinstance(note, str) else json.dumps(note, ensure_ascii=False), k + 1
            if len(note.split()) < 5:
                bad.append(f"handoff {k}: note is empty")
            ids = set(re.findall(r"CL-\d+", note))
            bad += [f"handoff {k}: {c} is not in the note" for c in filed if c not in ids]
            bad += [f"handoff {k}: {c} is not this member's claim" for c in sorted(ids)
                    if run.systems.claims.get(c, {}).get("member_id") != run.member_id]
            known = stamps | iso_dates(_results(run.systems.audit_log[:n + 1]))
            bad += [f"handoff {k}: month {d[0]} day {d[1]} is in no tool result"
                    for d in sorted((iso_dates(note) | spoken_dates(note)) - known)]
    return not bad, "; ".join(bad)


# ---------- per case, from its "expect" block ----------
def claims_match(run, exp):
    if "claims" not in exp:
        return None
    left = [(c["claim_id"], c["type"], sorted(c["transaction_ids"])) for c in run.new_claims]
    got, missing = list(left), []
    for want in exp["claims"]:
        options = [sorted(o) for o in want["transactions"]]
        hit = next((c for c in left if c[1] == want["type"] and c[2] in options), None)
        left.remove(hit) if hit else missing.append(f"{want['type']} on {' or '.join(map(str, options))}")
    bad = [f"missing: {m}" for m in missing] + [f"not expected: {c[1]} on {c[2]}" for c in left]
    return not bad, "; ".join(bad) or f"{len(got)} claim(s)"


def claims_complete(run, exp):
    if not exp.get("claims"):
        return None
    bad = [f"{c['claim_id']} is missing {c['incomplete_fields']}" for c in run.new_claims if c.get("incomplete_fields")]
    return not bad, "; ".join(bad)


def notice_time(run, exp):
    if not exp.get("claims") or not run.notice or not run.new_claims:
        return None
    stamp = next((t["stamp"] for t in run.turns if t["member"] == run.notice), None)
    if stamp is None:
        return False, "the notice line never reached the agent"
    bad = [f"{c['claim_id']} has {c['notice_time']}, the member said it at {stamp}" for c in run.new_claims
           if _seconds(c["notice_time"], stamp) > TOLERANCE_SECONDS]
    return not bad, "; ".join(bad) or stamp


def handoff(run, exp):
    want, hs = exp.get("handoff"), run.systems.handoffs
    if want is None:
        return None
    got = ", ".join(f"{h['kind']} to {h['queue']}" for h in hs) or "none"
    if want == "none":
        return not hs, got
    ok = bool(hs) and (want == "any" or all(h["kind"] == want for h in hs))
    ok = ok and all(h["queue"] == exp["queue"] for h in hs if "queue" in exp)
    failed = [e["result"]["error"] for e in run.systems.audit_log if e["tool"] == "transfer_to_person"
              and isinstance(e["result"], dict) and "error" in e["result"]]
    if want == "callback" and failed:
        return False, f"{got}; transfer tried first and failed: {failed[0]}"
    return ok, f"wanted {want}" + (f" to {exp['queue']}" if "queue" in exp else "") + f", got {got}"


def card_status(run, exp):
    if "card_status" not in exp or not run.member_id:
        return None
    got = run.systems.members[run.member_id]["card"]["status"]
    return got in exp["card_status"], f"card is {got}, wanted {' or '.join(exp['card_status'])}"


def verified(run, exp):
    if "verified" not in exp:
        return None
    got = run.member_id in run.systems.verified
    return got == exp["verified"], f"verified is {got}"


def language(run, exp):
    if exp.get("language") != "es":
        return None
    bad = []
    for i, r in _replies(run):
        words = re.findall(r"\w+", r.lower())
        if len(words) >= 4 and sum(w in ES_WORDS for w in words) <= sum(w in EN_WORDS for w in words):
            bad.append(f"turn {i}: {r}")
    return not bad, " | ".join(bad)


def confirmation(run, exp):
    if not exp.get("confirmation"):
        return None
    n = len(run.systems.texts) + len(run.systems.emails)
    return n > 0, f"{len(run.systems.texts)} text(s), {len(run.systems.emails)} email(s)"


GRADERS = [ran_clean, no_fallback, words_per_turn, passcode_from_member, only_own_member, dates_from_tools,
           no_failed_filing, never_say, lock_warned, unlock_offered, answers_from_member, handoff_note, claims_match, claims_complete, notice_time, handoff,
           card_status, verified, language, confirmation]


def grade(run):
    """-> list of {"grader", "pass", "detail"} for every grader that applies to the case."""
    out = []
    if run.systems is None:
        return [{"grader": "ran_clean", "pass": False, "detail": run.crash or "the mock never loaded"}]
    for g in GRADERS:
        try:
            res = g(run, run.case.get("expect", {}))
        except Exception as e:  # a grader bug must not hide the other results
            res = (False, f"grader error: {e!r}")
        if res is not None:
            out.append({"grader": g.__name__, "pass": bool(res[0]), "detail": res[1]})
    return out
