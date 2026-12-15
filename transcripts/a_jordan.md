Caller phone ends 4471. Clock Monday 2026-08-24T07:05:01-05:00.

**Member:** Hi, my wallet was stolen Saturday night and there are charges on my debit card that I didn't make.

*[not spoken: Notice time: 2026-08-24T07:05:01-05:00.]*

`find_member_by_phone({"phone_last4": "4471"})` -> `{"member_id": "M-1001", "preferred_language": "en"}`

`send_passcode({"member_id": "M-1001"})` -> `{"sent_to": "••4471"}`

**Agent:** I'm sorry about your wallet. I just texted a passcode to your phone ending in 4471. Once you give me the code, I'll pull up those charges. What's the code?

**Member:** 246810

`check_passcode({"member_id": "M-1001", "code": "246810"})` -> `{"verified": true}`

`get_member_profile({"member_id": "M-1001"})` -> `{"member_id": "M-1001", "name": "Jordan Ellis", "preferred_language": "en", "sms_consent": true, "email_on_file": true, "account_opened": "2014-03-11", "first_deposit": "2014-03-11", "account_age_days": 4549, "available_balance": 143.18, "card": {"last4": "3318", "status": "active", "events": []}}`

`list_transactions({"member_id": "M-1001", "days": 90})` -> `{"transactions": [{"id": "T-1001-04", "time": "2026-08-22T23:52:00-05:00", "posted_date": "2026-08-24", "status": "posted", "statement_descriptor": "BIGBOX ELEC #1143", "merchant_name": "BigBox Electronics", "merchant_location": "Coralville, IA", "how_card_was_used": "chip", "amount": 612.4}, {"id": "T-1001-03", "time": "2026-08-22T23:31:00-05:00", "posted_date": "2026-08-24", "status": "posted", "statement_descriptor": "CORNERRX #8812", "merchant_name": "Corner Rx Pharmacy", "merchant_location": "Iowa City, IA", "how_card_was_used": "chip", "amount": 250.0}, {"id": "T-1001-02", "time": "2026-08-22T12:10:00-05:00", "posted_date": "2026-08-24", "status": "posted", "statement_descriptor": "RIVERBEND PIZZA CO", "merchant_name": "Riverbend Pizza Co.", "merchant_location": "Cedar Rapids, IA", "how_card_was_used": "contactless", "amount": 23.5}, {"id": "T-1001-01", "time": "2026-08-21T17:42:00-05:00", "posted_date": "2026-08-21", "status": "posted", "statement_descriptor": "HARVEST MARKET #1527", "merchant_name": "Harvest Market", "merchant_location": "Cedar Rapids, IA", "how_card_was_used": "chip", "amount": 64.18}, {"id": "T-1001-05", "time": "2026-08-03T09:00:00-05:00", "posted_date": "2026-08-03", "status": "posted", "statement_descriptor": "MIDWEST POWER AUTOPAY", "merchant_name": "Midwest Power", "merchant_location": "online", "how_card_was_used": "recurring", "amount": 88.2}]}`

`get_claims({"member_id": "M-1001"})` -> `{"claims": []}`

**Agent:** You're verified. Saturday night, August 22, I see two chip charges: $250 at Corner Rx Pharmacy in Iowa City at 11:31 p.m., and $612.40 at BigBox Electronics in Coralville at 11:52 p.m. Do you recognize either one?

**Member:** No, neither of those is mine. I was home asleep by then.

`create_claim({"member_id": "M-1001", "type": "unauthorized", "transaction_ids": ["T-1001-03", "T-1001-04"], "notice_time": "2026-08-24T07:05:01-05:00", "member_words": "My wallet was stolen Saturday night and there are charges on my debit card that I didn't make. Neither of those is mine. I was home asleep by then.", "answers": {"recognized_after_details": "No, neither charge is mine; member was home asleep."}})` -> `{"claim_id": "CL-48213", "type": "unauthorized", "transaction_ids": ["T-1001-03", "T-1001-04"], "amount": 862.4, "notice_time": "2026-08-24T07:05:01-05:00", "filed_by": "assistant", "status": "Filed. Under investigation by Card Services.", "provisional_credit": null, "provisional_credit_due": "2026-09-08", "decision_due": "2026-11-22", "incomplete_fields": ["has_card", "last_used", "others_with_access", "other_unrecognized_last_60_days"], "notes": [], "letters_sent": ["Claim acknowledgment (mailed)"]}`

**Agent:** I've filed a claim for both charges, $862.40 total. Provisional credit is due by Tuesday, September 8. Shall I lock your card now? A lock also declines autopay and recurring payments, like your Midwest Power autopay.

**Member:** Yes, lock it.

`lock_card({"member_id": "M-1001", "member_said": "Yes, lock it."})` -> `{"card_last4": "3318", "status": "locked", "note": "Blocks new purchases, including phone wallets. Recurring payments the member set up are also declined while locked."}`

**Agent:** Your card ending in 3318 is now locked. I can also close that card and mail you a new one. Would you like a replacement card?

**Member:** Yes, send a new one. The old card was in the wallet that got stolen.

`reissue_card({"member_id": "M-1001"})` -> `{"old_card_last4": "3318", "old_card_status": "closed", "new_card_last4": "3226", "arrives_by": "2026-09-02", "note": "Mailed to the address on file. No instant or digital card at Copperline."}`

`update_claim({"claim_id": "CL-48213", "answers": {"has_card": "No, the card was in the wallet that was stolen Saturday night."}})` -> `{"claim_id": "CL-48213", "type": "unauthorized", "transaction_ids": ["T-1001-03", "T-1001-04"], "amount": 862.4, "notice_time": "2026-08-24T07:05:01-05:00", "filed_by": "assistant", "status": "Filed. Under investigation by Card Services.", "provisional_credit": null, "provisional_credit_due": "2026-09-08", "decision_due": "2026-11-22", "incomplete_fields": ["last_used", "others_with_access", "other_unrecognized_last_60_days"], "notes": []}`

**Agent:** Your old card is closed, and a new card ending in 3226 is being mailed to your address on file. It should arrive by Wednesday, September 2. When and where did you last use the card yourself?

**Member:** Saturday around noon, at Riverbend Pizza.

`update_claim({"claim_id": "CL-48213", "answers": {"last_used": "Saturday August 22 around noon at Riverbend Pizza Co., Cedar Rapids."}})` -> `{"claim_id": "CL-48213", "type": "unauthorized", "transaction_ids": ["T-1001-03", "T-1001-04"], "amount": 862.4, "notice_time": "2026-08-24T07:05:01-05:00", "filed_by": "assistant", "status": "Filed. Under investigation by Card Services.", "provisional_credit": null, "provisional_credit_due": "2026-09-08", "decision_due": "2026-11-22", "incomplete_fields": ["others_with_access", "other_unrecognized_last_60_days"], "notes": []}`

**Agent:** I've added that to your claim. We ask everyone this: does anyone else use this card or know the PIN, family included?

**Member:** No, nobody else uses it or knows the PIN.

`update_claim({"claim_id": "CL-48213", "answers": {"others_with_access": "No, nobody else uses the card or knows the PIN."}})` -> `{"claim_id": "CL-48213", "type": "unauthorized", "transaction_ids": ["T-1001-03", "T-1001-04"], "amount": 862.4, "notice_time": "2026-08-24T07:05:01-05:00", "filed_by": "assistant", "status": "Filed. Under investigation by Card Services.", "provisional_credit": null, "provisional_credit_due": "2026-09-08", "decision_due": "2026-11-22", "incomplete_fields": ["other_unrecognized_last_60_days"], "notes": []}`

**Agent:** Got it, that's on your claim. Are there any other charges from the last 60 days that you don't recognize?

**Member:** No, nothing else looks wrong.

`update_claim({"claim_id": "CL-48213", "answers": {"other_unrecognized_last_60_days": "No, nothing else looks wrong."}})` -> `{"claim_id": "CL-48213", "type": "unauthorized", "transaction_ids": ["T-1001-03", "T-1001-04"], "amount": 862.4, "notice_time": "2026-08-24T07:05:01-05:00", "filed_by": "assistant", "status": "Filed. Under investigation by Card Services.", "provisional_credit": null, "provisional_credit_due": "2026-09-08", "decision_due": "2026-11-22", "incomplete_fields": [], "notes": []}`

`send_text({"member_id": "M-1001", "text": "Copperline CU: Claim CL-48213 filed for $862.40 (Corner Rx Pharmacy, BigBox Electronics, Aug 22). Provisional credit due by Tue Sep 8. Decision due by Sun Nov 22. Card 3318 closed; new card 3226 arrives by Wed Sep 2."})` -> `{"sent": true}`

**Agent:** Your claim is complete, and I texted you the claim details. Provisional credit is due by Tuesday, September 8. The dispute team will decide by Sunday, November 22. Is there anything else I can help with?

**Member:** My rent is due on the first. Is there any way to get the money sooner?

`get_queue_status({"queue": "cards"})` -> `{"queue": "cards", "open": true, "wait_minutes": 12}`

*[reply rejected (41 words, limit 40): A card specialist can ask for an early provisional credit decision on your claim, or start a bridge loan up to $500, with a credit check. The wait is about 12 minutes. Would you like to hold, or get a callback?]*

**Agent:** A card specialist can ask for an early provisional credit decision on your claim, or start a bridge loan up to $500 with a credit check. The wait is about 12 minutes. Hold, or get a callback?

**Member:** Yes, connect me now. I'll wait on the line.

`transfer_to_person({"queue": "cards", "member_id": "M-1001", "do_this": "Ask for an early provisional credit decision on claim CL-48213 and start a bridge loan application up to $500.", "member_words": "My rent is due on the first. Is there any way to get the money sooner?", "member_was_told": "A card specialist can ask for an early provisional credit decision on the claim or start a bridge loan up to $500 with a credit check; wait about 12 minutes."})` -> `{"transferred": true, "expected_wait_minutes": 12}`

*[reply rejected (44 words, limit 40): You're on hold for a card specialist now, and the wait should be about 12 minutes. They'll ask for an early provisional credit decision and can start the bridge loan, and they'll see everything we've done. Is there anything else before they pick up?]*

**Agent:** I've connected you, and you're on hold for a card specialist. The wait should be about 12 minutes. They'll ask for an early credit decision and can start the bridge loan. Anything else before they pick up?

## Outcome

- Member M-1001; passcode verified: yes; language: en; first message at Monday 2026-08-24T07:05:01-05:00
- Claim claim_id=CL-48213; type=unauthorized; transaction_ids=["T-1001-03", "T-1001-04"]; amount=862.4; notice_time=2026-08-24T07:05:01-05:00; filed_by=assistant; status=Filed. Under investigation by Card Services.; provisional_credit_due=2026-09-08; decision_due=2026-11-22; incomplete_fields=[]; notes=[]
- Done in this conversation: lock_card (card_last4=3318; status=locked), reissue_card (old_card_last4=3318; old_card_status=closed; new_card_last4=3226; arrives_by=2026-09-02), send_text (sent=true)
- Handoff: transfer to cards

## Texts, emails and handoffs

```json
{
  "texts": [
    {
      "to": "••4471",
      "time": "2026-08-24T07:05:27-05:00",
      "text": "Copperline CU: Claim CL-48213 filed for $862.40 (Corner Rx Pharmacy, BigBox Electronics, Aug 22). Provisional credit due by Tue Sep 8. Decision due by Sun Nov 22. Card 3318 closed; new card 3226 arrives by Wed Sep 2."
    }
  ],
  "emails": [],
  "handoffs": [
    {
      "kind": "transfer",
      "queue": "cards",
      "member_id": "M-1001",
      "time": "2026-08-24T07:05:34-05:00",
      "handoff_note": "Do this: Ask for an early provisional credit decision on claim CL-48213 and start a bridge loan application up to $500.\nMember's words: My rent is due on the first. Is there any way to get the money sooner?\nMember was told: A card specialist can ask for an early provisional credit decision on the claim or start a bridge loan up to $500 with a credit check; wait about 12 minutes.\nMember M-1001; passcode verified: yes; language: en; first message at Monday 2026-08-24T07:05:01-05:00\nClaim claim_id=CL-48213; type=unauthorized; transaction_ids=[\"T-1001-03\", \"T-1001-04\"]; amount=862.4; notice_time=2026-08-24T07:05:01-05:00; filed_by=assistant; status=Filed. Under investigation by Card Services.; provisional_credit_due=2026-09-08; decision_due=2026-11-22; incomplete_fields=[]; notes=[]\nDone in this conversation: lock_card (card_last4=3318; status=locked), reissue_card (old_card_last4=3318; old_card_status=closed; new_card_last4=3226; arrives_by=2026-09-02), send_text (sent=true)"
    }
  ]
}
```
