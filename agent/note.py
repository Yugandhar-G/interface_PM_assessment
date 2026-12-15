"""Facts for the handoff note and the /save outcome block. Code reads them from the mock's audit log, so no
claim ID, date or action in them was typed by the model."""
import json

QUIET = {"find_member_by_phone", "send_passcode", "check_passcode", "get_member_profile", "list_transactions",
         "get_claims", "get_queue_status", "transfer_to_person", "book_callback"}  # reads and the handoff itself

def pairs(result):  # "key=value; ..." for the fields that hold something; a tool's own note is left out
    show = lambda v: v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
    return "; ".join(f"{k}={show(v)}" for k, v in result.items() if v not in (None, [], "") and k != "note")

def facts(agent):  # lines of fact about this conversation, oldest first
    verified, claims, done = False, {}, []
    for entry in agent.systems.audit_log:
        tool, out = entry["tool"], entry["result"]
        if not isinstance(out, dict) or "error" in out:
            continue
        verified = verified or (tool == "check_passcode" and out.get("verified") is True)
        found = out.get("claims", [out] if "claim_id" in out else [])
        claims.update({c["claim_id"]: c for c in found})  # the latest record of each claim wins
        if tool not in QUIET and not found:
            done.append(f"{tool} ({pairs(out)})")
    lines = [f"Member {agent.member_id or 'not found by phone'}; passcode verified: {'yes' if verified else 'no'}; "
             f"language: {agent.language}; first message at {agent.turn_stamps[0] if agent.turn_stamps else 'none'}"]
    lines += [f"Claim {pairs(c)}" for c in claims.values()] or ["Claims: none filed or on file"]
    return lines + [f"Done in this conversation: {', '.join(done) if done else 'nothing besides the above'}"]
