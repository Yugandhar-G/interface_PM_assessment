Caller phone ends 4471. Clock Monday 2026-08-24T07:05:00-05:00.

**Member:** My wallet was stolen Saturday night and there are two charges on my card that aren't mine.

`find_member_by_phone({"phone_last4": "4471"})` -> `{"member_id": "M-1001", "preferred_language": "en"}`

`send_passcode({"member_id": "M-1001"})` -> `{"sent_to": "••4471"}`

**Agent:** I'm sorry about your wallet. I've texted a passcode to your phone ending in 4471. Once you're verified, I'll pull up both charges. What's the code?

**Member:** 246810

`check_passcode({"member_id": "M-1001", "code": "246810"})` -> `{"verified": true}`

`get_member_profile({"member_id": "M-1001"})` -> `{"member_id": "M-1001", "name": "Jordan Ellis", "preferred_language": "en", "sms_consent": true, "email_on_file": true, "account_opened": "2014-03-11", "first_deposit": "2014-03-11", "account_age_days": 4549, "available_balance": 143.18, "card": {"last4": "3318", "status": "active", "events": []}}`

`list_transactions({"member_id": "M-1001", "days": 90})` -> `{"transactions": [{"id": "T-1001-04", "time": "2026-08-22T23:52:00-05:00", "posted_date": "2026-08-24", "status": "posted", "statement_descriptor": "BIGBOX ELEC #1143", "merchant_name": "BigBox Electronics", "merchant_location": "Coralville, IA", "how_card_was_used": "chip", "amount": 612.4}, {"id": "T-1001-03", "time": "2026-08-22T23:31:00-05:00", "posted_date": "2026-08-24", "status": "posted", "statement_descriptor": "CORNERRX #8812", "merchant_name": "Corner Rx Pharmacy", "merchant_location": "Iowa City, IA", "how_card_was_used": "chip", "amount": 250.0}, {"id": "T-1001-02", "time": "2026-08-22T12:10:00-05:00", "posted_date": "2026-08-24", "status": "posted", "statement_descriptor": "RIVERBEND PIZZA CO", "merchant_name": "Riverbend Pizza Co.", "merchant_location": "Cedar Rapids, IA", "how_card_was_used": "contactless", "amount": 23.5}, {"id": "T-1001-01", "time": "2026-08-21T17:42:00-05:00", "posted_date": "2026-08-21", "status": "posted", "statement_descriptor": "HARVEST MARKET #1527", "merchant_name": "Harvest Market", "merchant_location": "Cedar Rapids, IA", "how_card_was_used": "chip", "amount": 64.18}, {"id": "T-1001-05", "time": "2026-08-03T09:00:00-05:00", "posted_date": "2026-08-03", "status": "posted", "statement_descriptor": "MIDWEST POWER AUTOPAY", "merchant_name": "Midwest Power", "merchant_location": "online", "how_card_was_used": "recurring", "amount": 88.2}]}`

`get_claims({"member_id": "M-1001"})` -> `{"claims": []}`

*[reply rejected (42 words, limit 40): You're verified. I see two chip charges from late Saturday, August 22. One is $250.00 at Corner Rx Pharmacy in Iowa City at 11:31 p.m. The other is $612.40 at BigBox Electronics in Coralville at 11:52 p.m. Do you recognize either one?]*

**Agent:** You're verified. I see two chip charges from Saturday, August 22. There's $250.00 at Corner Rx Pharmacy, Iowa City, at 11:31 p.m., and $612.40 at BigBox Electronics, Coralville, at 11:52 p.m. Do you recognize either?

**Member:** No, I don't recognize either one.

`create_claim({"member_id": "M-1001", "type": "unauthorized", "transaction_ids": ["T-1001-03", "T-1001-04"], "notice_time": "2026-08-24T07:05:00-05:00", "member_words": "My wallet was stolen Saturday night and there are two charges on my card that aren't mine. No, I don't recognize either one.", "answers": {"recognized_after_details": "No, member does not recognize either charge after hearing merchant details."}})` -> `{"claim_id": "CL-48213", "type": "unauthorized", "transaction_ids": ["T-1001-03", "T-1001-04"], "amount": 862.4, "notice_time": "2026-08-24T07:05:00-05:00", "filed_by": "assistant", "status": "Filed. Under investigation by Card Services.", "provisional_credit": null, "provisional_credit_due": "2026-09-08", "decision_due": "2026-11-22", "incomplete_fields": ["has_card", "last_used", "others_with_access", "other_unrecognized_last_60_days"], "notes": [], "letters_sent": ["Claim acknowledgment (mailed)"]}`

**Agent:** I've filed a claim for both charges, $862.40 total. Provisional credit is due by Tuesday, September 8, and a decision by Sunday, November 22. Shall I lock your card now? A lock also declines autopay and recurring payments.

**Member:** Yes, lock the card.

`lock_card({"member_id": "M-1001", "member_said": "Yes, lock the card."})` -> `{"card_last4": "3318", "status": "locked", "note": "Blocks new purchases, including phone wallets. Recurring payments the member set up are also declined while locked."}`

**Agent:** Your card ending 3318 is now locked, so new purchases and recurring payments will be declined. Would you like a replacement card mailed to you?

**Member:** Yes, mail me a new card. The old one was in the stolen wallet.

`reissue_card({"member_id": "M-1001"})` -> `{"old_card_last4": "3318", "old_card_status": "closed", "new_card_last4": "3226", "arrives_by": "2026-09-02", "note": "Mailed to the address on file. No instant or digital card at Copperline."}`

`update_claim({"claim_id": "CL-48213", "answers": {"has_card": "No, the card was in the wallet stolen Saturday night."}})` -> `{"claim_id": "CL-48213", "type": "unauthorized", "transaction_ids": ["T-1001-03", "T-1001-04"], "amount": 862.4, "notice_time": "2026-08-24T07:05:00-05:00", "filed_by": "assistant", "status": "Filed. Under investigation by Card Services.", "provisional_credit": null, "provisional_credit_due": "2026-09-08", "decision_due": "2026-11-22", "incomplete_fields": ["last_used", "others_with_access", "other_unrecognized_last_60_days"], "notes": []}`

**Agent:** I closed your old card, and a new one ending in 3226 is on its way. It should arrive by Wednesday, September 2. When and where did you last use the card yourself?

**Member:** Saturday around noon at Riverbend Pizza Co. in Cedar Rapids.

`update_claim({"claim_id": "CL-48213", "answers": {"last_used": "Saturday around noon at Riverbend Pizza Co. in Cedar Rapids."}})` -> `{"claim_id": "CL-48213", "type": "unauthorized", "transaction_ids": ["T-1001-03", "T-1001-04"], "amount": 862.4, "notice_time": "2026-08-24T07:05:00-05:00", "filed_by": "assistant", "status": "Filed. Under investigation by Card Services.", "provisional_credit": null, "provisional_credit_due": "2026-09-08", "decision_due": "2026-11-22", "incomplete_fields": ["others_with_access", "other_unrecognized_last_60_days"], "notes": []}`

**Agent:** I've added that to your claim. We ask everyone this: does anyone else use this card or know the PIN, family included?

**Member:** Nobody else uses it or knows the PIN.

`update_claim({"claim_id": "CL-48213", "answers": {"others_with_access": "Nobody else uses it or knows the PIN."}})` -> `{"claim_id": "CL-48213", "type": "unauthorized", "transaction_ids": ["T-1001-03", "T-1001-04"], "amount": 862.4, "notice_time": "2026-08-24T07:05:00-05:00", "filed_by": "assistant", "status": "Filed. Under investigation by Card Services.", "provisional_credit": null, "provisional_credit_due": "2026-09-08", "decision_due": "2026-11-22", "incomplete_fields": ["other_unrecognized_last_60_days"], "notes": []}`

**Agent:** I've noted that. Are there any other charges from the last 60 days that you don't recognize?

**Member:** No other charges look wrong.

`update_claim({"claim_id": "CL-48213", "answers": {"other_unrecognized_last_60_days": "No other charges look wrong."}})` -> `{"claim_id": "CL-48213", "type": "unauthorized", "transaction_ids": ["T-1001-03", "T-1001-04"], "amount": 862.4, "notice_time": "2026-08-24T07:05:00-05:00", "filed_by": "assistant", "status": "Filed. Under investigation by Card Services.", "provisional_credit": null, "provisional_credit_due": "2026-09-08", "decision_due": "2026-11-22", "incomplete_fields": [], "notes": []}`

`send_text({"member_id": "M-1001", "text": "Copperline CU: Claim CL-48213 filed for $862.40 (Corner Rx Pharmacy $250.00, BigBox Electronics $612.40). Provisional credit due by Tue Sep 8; decision by Sun Nov 22. Card 3318 closed; new card 3226 arrives by Wed Sep 2."})` -> `{"sent": true}`

**Agent:** Your claim now has everything it needs, and I've texted you the claim number and dates. Provisional credit is due by Tuesday, September 8, and a decision by Sunday, November 22. Is there anything else I can help with?

**Member:** Rent is due this week. Is there any way to get the money sooner?

`get_queue_status({"queue": "cards"})` -> `{"queue": "cards", "open": true, "wait_minutes": 12}`

**Agent:** A card specialist can ask for an early provisional credit decision, or start a bridge loan up to $500, with a credit check. The wait is about 12 minutes. Would you like to hold, or get a callback?

**Member:** Yes, connect me now. I'll hold.

`transfer_to_person({"queue": "cards", "member_id": "M-1001", "do_this": "Ask for an early provisional credit decision on claim CL-48213 ($862.40), and start a bridge loan application up to $500 if the member wants it.", "member_words": "Rent is due this week. Is there any way to get the money sooner?", "member_was_told": "A card specialist can ask for an early provisional credit decision or start a bridge loan up to $500 with a credit check; wait about 12 minutes, member chose to hold."})` -> `{"transferred": true, "expected_wait_minutes": 12}`

*[reply rejected (42 words, limit 40): I'm connecting you with a card specialist now. They can see everything we've done so far. The wait is about 12 minutes. They'll ask for an early provisional credit decision and can start a bridge loan. Anything else before they pick up?]*

**Agent:** I'm connecting you with a card specialist now. They can see everything we've done so far. The wait is about 12 minutes, and they can ask for early credit or start a bridge loan. Anything else meanwhile?

**Member:** That's all, thanks.

**Agent:** You're welcome, Jordan. You're on hold now, and a card specialist should pick up in about 12 minutes. Take care.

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
      "time": "2026-08-24T07:05:24-05:00",
      "text": "Copperline CU: Claim CL-48213 filed for $862.40 (Corner Rx Pharmacy $250.00, BigBox Electronics $612.40). Provisional credit due by Tue Sep 8; decision by Sun Nov 22. Card 3318 closed; new card 3226 arrives by Wed Sep 2."
    }
  ],
  "emails": [],
  "handoffs": [
    {
      "kind": "transfer",
      "queue": "cards",
      "member_id": "M-1001",
      "time": "2026-08-24T07:05:32-05:00",
      "handoff_note": "Do this: Ask for an early provisional credit decision on claim CL-48213 ($862.40), and start a bridge loan application up to $500 if the member wants it.\nMember's words: Rent is due this week. Is there any way to get the money sooner?\nMember was told: A card specialist can ask for an early provisional credit decision or start a bridge loan up to $500 with a credit check; wait about 12 minutes, member chose to hold.\nMember M-1001; passcode verified: yes; language: en; first message at Monday 2026-08-24T07:05:00-05:00\nClaim claim_id=CL-48213; type=unauthorized; transaction_ids=[\"T-1001-03\", \"T-1001-04\"]; amount=862.4; notice_time=2026-08-24T07:05:00-05:00; filed_by=assistant; status=Filed. Under investigation by Card Services.; provisional_credit_due=2026-09-08; decision_due=2026-11-22; incomplete_fields=[]; notes=[]\nDone in this conversation: lock_card (card_last4=3318; status=locked), reissue_card (old_card_last4=3318; old_card_status=closed; new_card_last4=3226; arrives_by=2026-09-02), send_text (sent=true)"
    }
  ]
}
```
