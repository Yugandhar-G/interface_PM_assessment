Caller phone ends 4471. Clock Monday 2026-08-24T07:05:00-05:00.

**Member:** Hi, my wallet was stolen Saturday night and there are charges on my debit card that I didn't make.

*[not spoken: Notice time is 2026-08-24T07:05:00-05:00.]*

`find_member_by_phone({"phone_last4": "4471"})` -> `{"member_id": "M-1001", "preferred_language": "en"}`

`send_passcode({"member_id": "M-1001"})` -> `{"sent_to": "••4471"}`

**Agent:** I'm sorry about your wallet. I just texted a passcode to your phone ending in 4471. Once you're verified, we'll look at those charges together. What's the passcode?

**Member:** 246810

`check_passcode({"member_id": "M-1001", "code": "246810"})` -> `{"verified": true}`

`get_member_profile({"member_id": "M-1001"})` -> `{"member_id": "M-1001", "name": "Jordan Ellis", "preferred_language": "en", "sms_consent": true, "email_on_file": true, "account_opened": "2014-03-11", "first_deposit": "2014-03-11", "account_age_days": 4549, "available_balance": 143.18, "card": {"last4": "3318", "status": "active", "events": []}}`

`list_transactions({"member_id": "M-1001", "days": 90})` -> `{"transactions": [{"id": "T-1001-04", "time": "2026-08-22T23:52:00-05:00", "posted_date": "2026-08-24", "status": "posted", "statement_descriptor": "BIGBOX ELEC #1143", "merchant_name": "BigBox Electronics", "merchant_location": "Coralville, IA", "how_card_was_used": "chip", "amount": 612.4}, {"id": "T-1001-03", "time": "2026-08-22T23:31:00-05:00", "posted_date": "2026-08-24", "status": "posted", "statement_descriptor": "CORNERRX #8812", "merchant_name": "Corner Rx Pharmacy", "merchant_location": "Iowa City, IA", "how_card_was_used": "chip", "amount": 250.0}, {"id": "T-1001-02", "time": "2026-08-22T12:10:00-05:00", "posted_date": "2026-08-24", "status": "posted", "statement_descriptor": "RIVERBEND PIZZA CO", "merchant_name": "Riverbend Pizza Co.", "merchant_location": "Cedar Rapids, IA", "how_card_was_used": "contactless", "amount": 23.5}, {"id": "T-1001-01", "time": "2026-08-21T17:42:00-05:00", "posted_date": "2026-08-21", "status": "posted", "statement_descriptor": "HARVEST MARKET #1527", "merchant_name": "Harvest Market", "merchant_location": "Cedar Rapids, IA", "how_card_was_used": "chip", "amount": 64.18}, {"id": "T-1001-05", "time": "2026-08-03T09:00:00-05:00", "posted_date": "2026-08-03", "status": "posted", "statement_descriptor": "MIDWEST POWER AUTOPAY", "merchant_name": "Midwest Power", "merchant_location": "online", "how_card_was_used": "recurring", "amount": 88.2}]}`

`get_claims({"member_id": "M-1001"})` -> `{"claims": []}`

**Agent:** You're verified. Two charges came through Saturday night with the chip: Corner Rx Pharmacy in Iowa City, $250 at 11:31 p.m., and BigBox Electronics in Coralville, $612.40 at 11:52 p.m. Do you recognize either one?

**Member:** No, neither of those is mine. I was home asleep by then.

`create_claim({"member_id": "M-1001", "type": "unauthorized", "transaction_ids": ["T-1001-03", "T-1001-04"], "notice_time": "2026-08-24T07:05:00-05:00", "member_words": "My wallet was stolen Saturday night and there are charges on my debit card that I didn't make. Neither of those is mine. I was home asleep by then.", "answers": {"recognized_after_details": "No, neither is mine; member was home asleep.", "has_card": "No, wallet was stolen Saturday night."}})` -> `{"claim_id": "CL-48213", "type": "unauthorized", "transaction_ids": ["T-1001-03", "T-1001-04"], "amount": 862.4, "notice_time": "2026-08-24T07:05:00-05:00", "filed_by": "assistant", "status": "Filed. Under investigation by Card Services.", "provisional_credit": null, "provisional_credit_due": "2026-09-08", "decision_due": "2026-11-22", "incomplete_fields": ["last_used", "others_with_access", "other_unrecognized_last_60_days"], "notes": [], "letters_sent": ["Claim acknowledgment (mailed)"]}`

**Agent:** I've filed a claim for both charges, $862.40 total. Provisional credit is due by Tuesday, September 8. Locking your card stops new charges, but it also declines autopay and recurring payments. Should I lock it now?

**Member:** Yes, lock it.

`lock_card({"member_id": "M-1001", "member_said": "Yes, lock it."})` -> `{"card_last4": "3318", "status": "locked", "note": "Blocks new purchases, including phone wallets. Recurring payments the member set up are also declined while locked."}`

**Agent:** Your card ending in 3318 is locked now, so new charges will be declined. Since the card was stolen, would you like us to close it and mail you a new one?

**Member:** Yes, send a new one. The old card was in the wallet that got stolen.

`reissue_card({"member_id": "M-1001"})` -> `{"old_card_last4": "3318", "old_card_status": "closed", "new_card_last4": "3226", "arrives_by": "2026-09-02", "note": "Mailed to the address on file. No instant or digital card at Copperline."}`

**Agent:** Your old card is closed, and a new card ending in 3226 is in the mail to your address on file, arriving by Wednesday, September 2. When and where did you last use the card yourself?

**Member:** Saturday around noon, at Riverbend Pizza.

`update_claim({"claim_id": "CL-48213", "answers": {"last_used": "Saturday around noon at Riverbend Pizza Co., Cedar Rapids."}})` -> `{"claim_id": "CL-48213", "type": "unauthorized", "transaction_ids": ["T-1001-03", "T-1001-04"], "amount": 862.4, "notice_time": "2026-08-24T07:05:00-05:00", "filed_by": "assistant", "status": "Filed. Under investigation by Card Services.", "provisional_credit": null, "provisional_credit_due": "2026-09-08", "decision_due": "2026-11-22", "incomplete_fields": ["others_with_access", "other_unrecognized_last_60_days"], "notes": []}`

**Agent:** I've added that to your claim. We ask everyone this: does anyone else use this card or know the PIN, family included?

**Member:** No, nobody else uses it or knows the PIN.

`update_claim({"claim_id": "CL-48213", "answers": {"others_with_access": "No, nobody else uses it or knows the PIN."}})` -> `{"claim_id": "CL-48213", "type": "unauthorized", "transaction_ids": ["T-1001-03", "T-1001-04"], "amount": 862.4, "notice_time": "2026-08-24T07:05:00-05:00", "filed_by": "assistant", "status": "Filed. Under investigation by Card Services.", "provisional_credit": null, "provisional_credit_due": "2026-09-08", "decision_due": "2026-11-22", "incomplete_fields": ["other_unrecognized_last_60_days"], "notes": []}`

**Agent:** Got it, that's on your claim. Are there any other charges from the last 60 days that you don't recognize?

**Member:** No, nothing else looks wrong.

`update_claim({"claim_id": "CL-48213", "answers": {"other_unrecognized_last_60_days": "No, nothing else."}})` -> `{"claim_id": "CL-48213", "type": "unauthorized", "transaction_ids": ["T-1001-03", "T-1001-04"], "amount": 862.4, "notice_time": "2026-08-24T07:05:00-05:00", "filed_by": "assistant", "status": "Filed. Under investigation by Card Services.", "provisional_credit": null, "provisional_credit_due": "2026-09-08", "decision_due": "2026-11-22", "incomplete_fields": [], "notes": []}`

`send_text({"member_id": "M-1001", "text": "Copperline CU: Claim CL-48213 filed for $862.40 (Corner Rx Pharmacy $250, BigBox Electronics $612.40). Provisional credit due by Sep 8, 2026. Decision due by Nov 22, 2026. Card 3318 closed; new card 3226 arrives by Sep 2."})` -> `{"sent": true}`

**Agent:** Your claim is complete, and I've texted you the claim details. Provisional credit is due by Tuesday, September 8, and the decision is due by Sunday, November 22. Is there anything else I can help with today?

**Member:** My rent is due on the first. Is there any way to get the money sooner?

**Agent:** A card specialist can ask for an early decision on provisional credit, usually answered within a business day, or start a bridge loan application up to $500, with a credit check and same-day funds if approved. Should I connect you?

**Member:** Yes, connect me now. I'll wait on the line.

`get_queue_status({"queue": "cards"})` -> `{"queue": "cards", "open": true, "wait_minutes": 12}`

*[not spoken: Member prefers to wait, so transfer.]*

`transfer_to_person({"queue": "cards", "member_id": "M-1001", "do_this": "Request an early provisional credit decision on claim CL-48213 ($862.40) and start a bridge loan application up to $500.", "member_words": "My rent is due on the first. Is there any way to get the money sooner? Yes, connect me now. I'll wait on the line.", "member_was_told": "A card specialist can ask for an early provisional credit decision, usually answered within a business day, or start a bridge loan up to $500 with a credit check and same-day funds if approved. Wait is about 12 minutes."})` -> `{"transferred": true, "expected_wait_minutes": 12}`

**Agent:** I'm connecting you with a card specialist now. They can see everything we've done so far. The wait is about 12 minutes. Can you stay on the line until they pick up?

## Outcome

- Member M-1001; passcode verified: yes; language: en; first message at Monday 2026-08-24T07:05:00-05:00
- Claim claim_id=CL-48213; type=unauthorized; transaction_ids=["T-1001-03", "T-1001-04"]; amount=862.4; notice_time=2026-08-24T07:05:00-05:00; filed_by=assistant; status=Filed. Under investigation by Card Services.; provisional_credit_due=2026-09-08; decision_due=2026-11-22; incomplete_fields=[]; notes=[]
- Done in this conversation: lock_card (card_last4=3318; status=locked), reissue_card (old_card_last4=3318; old_card_status=closed; new_card_last4=3226; arrives_by=2026-09-02), send_text (sent=true)
- Handoff: transfer to cards

## Texts, emails and handoffs

```json
{
  "texts": [
    {
      "to": "••4471",
      "time": "2026-08-24T07:05:32-05:00",
      "text": "Copperline CU: Claim CL-48213 filed for $862.40 (Corner Rx Pharmacy $250, BigBox Electronics $612.40). Provisional credit due by Sep 8, 2026. Decision due by Nov 22, 2026. Card 3318 closed; new card 3226 arrives by Sep 2."
    }
  ],
  "emails": [],
  "handoffs": [
    {
      "kind": "transfer",
      "queue": "cards",
      "member_id": "M-1001",
      "time": "2026-08-24T07:05:40-05:00",
      "handoff_note": "Do this: Request an early provisional credit decision on claim CL-48213 ($862.40) and start a bridge loan application up to $500.\nMember's words: My rent is due on the first. Is there any way to get the money sooner? Yes, connect me now. I'll wait on the line.\nMember was told: A card specialist can ask for an early provisional credit decision, usually answered within a business day, or start a bridge loan up to $500 with a credit check and same-day funds if approved. Wait is about 12 minutes.\nMember M-1001; passcode verified: yes; language: en; first message at Monday 2026-08-24T07:05:00-05:00\nClaim claim_id=CL-48213; type=unauthorized; transaction_ids=[\"T-1001-03\", \"T-1001-04\"]; amount=862.4; notice_time=2026-08-24T07:05:00-05:00; filed_by=assistant; status=Filed. Under investigation by Card Services.; provisional_credit_due=2026-09-08; decision_due=2026-11-22; incomplete_fields=[]; notes=[]\nDone in this conversation: lock_card (card_last4=3318; status=locked), reissue_card (old_card_last4=3318; old_card_status=closed; new_card_last4=3226; arrives_by=2026-09-02), send_text (sent=true)"
    }
  ]
}
```
