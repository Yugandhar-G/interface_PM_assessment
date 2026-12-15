Caller phone ends 4524. Clock Monday 2026-08-24T07:05:00-05:00.

**Member:** My wallet was stolen Saturday night and there are two charges on my card that aren't mine.

*[not spoken: Notice time is 2026-08-24T07:05:00-05:00. Looking up the caller.]*

`find_member_by_phone({"phone_last4": "4524"})` -> `{"member_id": "M-3101", "preferred_language": "en"}`

`send_passcode({"member_id": "M-3101"})` -> `{"sent_to": "••4524"}`

**Agent:** I'm sorry about your wallet. I've texted a passcode to your phone ending 4524, and once you're verified we'll go through both charges together. What's the code?

**Member:** 246810

`check_passcode({"member_id": "M-3101", "code": "246810"})` -> `{"verified": true}`

`get_member_profile({"member_id": "M-3101"})` -> `{"member_id": "M-3101", "name": "Morgan Hale", "preferred_language": "en", "sms_consent": true, "email_on_file": true, "account_opened": "2014-03-11", "first_deposit": "2014-03-11", "account_age_days": 4549, "available_balance": 143.18, "card": {"last4": "3318", "status": "active", "events": []}}`

`list_transactions({"member_id": "M-3101", "days": 90})` -> `{"transactions": [{"id": "T-3101-04", "time": "2026-08-22T23:52:00-05:00", "posted_date": "2026-08-24", "status": "posted", "statement_descriptor": "VOLT DEPOT #1143", "merchant_name": "Volt Depot", "merchant_location": "Coralville, IA", "how_card_was_used": "chip", "amount": 655.27}, {"id": "T-3101-03", "time": "2026-08-22T23:31:00-05:00", "posted_date": "2026-08-24", "status": "posted", "statement_descriptor": "MEADOW PHARMACY #8812", "merchant_name": "Meadow Pharmacy", "merchant_location": "Iowa City, IA", "how_card_was_used": "chip", "amount": 267.5}, {"id": "T-3101-02", "time": "2026-08-22T12:10:00-05:00", "posted_date": "2026-08-24", "status": "posted", "statement_descriptor": "LAKESIDE SLICE", "merchant_name": "Lakeside Slice", "merchant_location": "Cedar Rapids, IA", "how_card_was_used": "contactless", "amount": 25.15}, {"id": "T-3101-01", "time": "2026-08-21T17:42:00-05:00", "posted_date": "2026-08-21", "status": "posted", "statement_descriptor": "JUNIPER GROCER #1527", "merchant_name": "Juniper Grocer", "merchant_location": "Cedar Rapids, IA", "how_card_was_used": "chip", "amount": 68.67}, {"id": "T-3101-05", "time": "2026-08-03T09:00:00-05:00", "posted_date": "2026-08-03", "status": "posted", "statement_descriptor": "TALLGRASS ELECTRIC", "merchant_name": "Tallgrass Electric", "merchant_location": "online", "how_card_was_used": "recurring", "amount": 94.37}]}`

`get_claims({"member_id": "M-3101"})` -> `{"claims": []}`

**Agent:** Thanks, Morgan, you're verified. Saturday night, two chip charges posted: Meadow Pharmacy in Iowa City, $267.50 at 11:31 p.m., and Volt Depot in Coralville, $655.27 at 11:52 p.m. Are those the two you don't recognize?

**Member:** No, I don't recognize either one.

`create_claim({"member_id": "M-3101", "type": "unauthorized", "transaction_ids": ["T-3101-03", "T-3101-04"], "notice_time": "2026-08-24T07:05:00-05:00", "member_words": "My wallet was stolen Saturday night and there are two charges on my card that aren't mine. No, I don't recognize either one.", "answers": {"recognized_after_details": "No, does not recognize either charge"}})` -> `{"claim_id": "CL-48213", "type": "unauthorized", "transaction_ids": ["T-3101-03", "T-3101-04"], "amount": 922.77, "notice_time": "2026-08-24T07:05:00-05:00", "filed_by": "assistant", "status": "Filed. Under investigation by Card Services.", "provisional_credit": null, "provisional_credit_due": "2026-09-08", "decision_due": "2026-11-22", "incomplete_fields": ["has_card", "last_used", "others_with_access", "other_unrecognized_last_60_days"], "notes": [], "letters_sent": ["Claim acknowledgment (mailed)"]}`

**Agent:** I've filed a claim for both charges, $922.77 in total. Provisional credit is due by Tuesday, September 8. Can I lock your card now? A lock also declines autopay and recurring payments, like Tallgrass Electric.

**Member:** Yes, lock the card.

`lock_card({"member_id": "M-3101", "member_said": "Yes, lock the card."})` -> `{"card_last4": "3318", "status": "locked", "note": "Blocks new purchases, including phone wallets. Recurring payments the member set up are also declined while locked."}`

**Agent:** Your card ending 3318 is now locked, so new purchases and recurring payments will be declined. Since your wallet was stolen, would you like me to close this card and mail you a new one?

**Member:** Yes, mail me a new card. The old one was in the stolen wallet.

`reissue_card({"member_id": "M-3101"})` -> `{"old_card_last4": "3318", "old_card_status": "closed", "new_card_last4": "3226", "arrives_by": "2026-09-02", "note": "Mailed to the address on file. No instant or digital card at Copperline."}`

`update_claim({"claim_id": "CL-48213", "answers": {"has_card": "No, the card was in the wallet stolen Saturday night"}})` -> `{"claim_id": "CL-48213", "type": "unauthorized", "transaction_ids": ["T-3101-03", "T-3101-04"], "amount": 922.77, "notice_time": "2026-08-24T07:05:00-05:00", "filed_by": "assistant", "status": "Filed. Under investigation by Card Services.", "provisional_credit": null, "provisional_credit_due": "2026-09-08", "decision_due": "2026-11-22", "incomplete_fields": ["last_used", "others_with_access", "other_unrecognized_last_60_days"], "notes": []}`

**Agent:** I've closed the old card and mailed a new one ending 3226. It should arrive by Wednesday, September 2. When and where did you last use the card yourself?

**Member:** Saturday around noon at Lakeside Slice in Cedar Rapids.

`update_claim({"claim_id": "CL-48213", "answers": {"last_used": "Saturday around noon at Lakeside Slice in Cedar Rapids"}})` -> `{"claim_id": "CL-48213", "type": "unauthorized", "transaction_ids": ["T-3101-03", "T-3101-04"], "amount": 922.77, "notice_time": "2026-08-24T07:05:00-05:00", "filed_by": "assistant", "status": "Filed. Under investigation by Card Services.", "provisional_credit": null, "provisional_credit_due": "2026-09-08", "decision_due": "2026-11-22", "incomplete_fields": ["others_with_access", "other_unrecognized_last_60_days"], "notes": []}`

**Agent:** Got it, I've added that to your claim. We ask everyone this: does anyone else use this card or know the PIN, family included?

**Member:** Nobody else uses it or knows the PIN.

`update_claim({"claim_id": "CL-48213", "answers": {"others_with_access": "No one else uses the card or knows the PIN"}})` -> `{"claim_id": "CL-48213", "type": "unauthorized", "transaction_ids": ["T-3101-03", "T-3101-04"], "amount": 922.77, "notice_time": "2026-08-24T07:05:00-05:00", "filed_by": "assistant", "status": "Filed. Under investigation by Card Services.", "provisional_credit": null, "provisional_credit_due": "2026-09-08", "decision_due": "2026-11-22", "incomplete_fields": ["other_unrecognized_last_60_days"], "notes": []}`

**Agent:** Thanks, I've noted that on your claim. Are there any other charges from the last 60 days that you don't recognize?

**Member:** No other charges look wrong.

`update_claim({"claim_id": "CL-48213", "answers": {"other_unrecognized_last_60_days": "No other charges look wrong"}})` -> `{"claim_id": "CL-48213", "type": "unauthorized", "transaction_ids": ["T-3101-03", "T-3101-04"], "amount": 922.77, "notice_time": "2026-08-24T07:05:00-05:00", "filed_by": "assistant", "status": "Filed. Under investigation by Card Services.", "provisional_credit": null, "provisional_credit_due": "2026-09-08", "decision_due": "2026-11-22", "incomplete_fields": [], "notes": []}`

`send_text({"member_id": "M-3101", "text": "Copperline CU: Claim CL-48213 filed for Meadow Pharmacy $267.50 and Volt Depot $655.27. Provisional credit due by Tue Sep 8, 2026. Decision due by Sun Nov 22, 2026. Card 3318 closed; new card 3226 arrives by Wed Sep 2."})` -> `{"sent": true}`

**Agent:** Your claim's checklist is now complete, and I've texted you the claim number and dates. The decision is due by Sunday, November 22. Is there anything else you need today?

**Member:** Rent is due this week. Is there any way to get the money sooner?

`get_queue_status({"queue": "cards"})` -> `{"queue": "cards", "open": true, "wait_minutes": 12}`

*[reply rejected (43 words, limit 40): A card specialist can ask for an early provisional credit decision, usually answered within a business day, or start a bridge loan application up to $500, with a credit check. The wait is 12 minutes. Would you rather hold or get a callback?]*

**Agent:** A card specialist can ask for an early provisional credit decision, usually within a business day, or start a bridge loan application up to $500, with a credit check. The wait is 12 minutes. Hold, or get a callback?

**Member:** Yes, connect me now. I'll hold.

`transfer_to_person({"queue": "cards", "member_id": "M-3101", "do_this": "Ask for an early provisional credit decision on claim CL-48213 and start a bridge loan application for the member.", "member_words": "Rent is due this week. Is there any way to get the money sooner? Yes, connect me now. I'll hold.", "member_was_told": "A card specialist can ask for an early provisional credit decision, usually answered within a business day, or start a bridge loan application up to $500 with a credit check; wait about 12 minutes."})` -> `{"transferred": true, "expected_wait_minutes": 12}`

*[reply rejected (41 words, limit 40): I've put you through to a card specialist, and the wait is about 12 minutes. They can see everything we've done, and they'll handle both the early credit decision and the bridge loan. Is there anything else before they pick up?]*

**Agent:** You're connected to a card specialist, with about a 12-minute wait. They can see everything so far and will handle the early credit decision and the bridge loan. Anything else before they pick up?

**Member:** That's all, thanks.

**Agent:** You're welcome, Morgan. Please stay on the line. A card specialist will pick up in about 12 minutes to help with the early credit decision and the bridge loan. Take care.

## Outcome

- Member M-3101; passcode verified: yes; language: en; first message at Monday 2026-08-24T07:05:00-05:00
- Claim claim_id=CL-48213; type=unauthorized; transaction_ids=["T-3101-03", "T-3101-04"]; amount=922.77; notice_time=2026-08-24T07:05:00-05:00; filed_by=assistant; status=Filed. Under investigation by Card Services.; provisional_credit_due=2026-09-08; decision_due=2026-11-22; incomplete_fields=[]; notes=[]
- Done in this conversation: lock_card (card_last4=3318; status=locked), reissue_card (old_card_last4=3318; old_card_status=closed; new_card_last4=3226; arrives_by=2026-09-02), send_text (sent=true)
- Handoff: transfer to cards

## Texts, emails and handoffs

```json
{
  "texts": [
    {
      "to": "••4524",
      "time": "2026-08-24T07:05:29-05:00",
      "text": "Copperline CU: Claim CL-48213 filed for Meadow Pharmacy $267.50 and Volt Depot $655.27. Provisional credit due by Tue Sep 8, 2026. Decision due by Sun Nov 22, 2026. Card 3318 closed; new card 3226 arrives by Wed Sep 2."
    }
  ],
  "emails": [],
  "handoffs": [
    {
      "kind": "transfer",
      "queue": "cards",
      "member_id": "M-3101",
      "time": "2026-08-24T07:05:37-05:00",
      "handoff_note": "Do this: Ask for an early provisional credit decision on claim CL-48213 and start a bridge loan application for the member.\nMember's words: Rent is due this week. Is there any way to get the money sooner? Yes, connect me now. I'll hold.\nMember was told: A card specialist can ask for an early provisional credit decision, usually answered within a business day, or start a bridge loan application up to $500 with a credit check; wait about 12 minutes.\nMember M-3101; passcode verified: yes; language: en; first message at Monday 2026-08-24T07:05:00-05:00\nClaim claim_id=CL-48213; type=unauthorized; transaction_ids=[\"T-3101-03\", \"T-3101-04\"]; amount=922.77; notice_time=2026-08-24T07:05:00-05:00; filed_by=assistant; status=Filed. Under investigation by Card Services.; provisional_credit_due=2026-09-08; decision_due=2026-11-22; incomplete_fields=[]; notes=[]\nDone in this conversation: lock_card (card_last4=3318; status=locked), reissue_card (old_card_last4=3318; old_card_status=closed; new_card_last4=3226; arrives_by=2026-09-02), send_text (sent=true)"
    }
  ]
}
```
