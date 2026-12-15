Caller phone ends 7710. Clock Monday 2026-08-24T07:05:00-05:00.

**Member:** There are two charges from Des Moines last night on my card. I've never been to Des Moines. They aren't mine.

`find_member_by_phone({"phone_last4": "7710"})` -> `{"member_id": "M-1009", "preferred_language": "en"}`

`send_passcode({"member_id": "M-1009"})` -> `{"sent_to": "••7710"}`

**Agent:** I've texted a passcode to your phone ending in 7710 so I can open your account and look at those two Des Moines charges. What's the code?

**Member:** 246810

`check_passcode({"member_id": "M-1009", "code": "246810"})` -> `{"verified": true}`

`get_member_profile({"member_id": "M-1009"})` -> `{"member_id": "M-1009", "name": "Gus Lindqvist", "preferred_language": "en", "sms_consent": true, "email_on_file": true, "account_opened": "2009-05-21", "first_deposit": "2009-05-21", "account_age_days": 6304, "available_balance": 905.66, "card": {"last4": "8837", "status": "active", "events": [{"time": "2026-08-23T21:12:00-05:00", "event": "Card added to a phone wallet on a new device. Approved with a one-time code sent to the phone on file (••7710)."}]}}`

`list_transactions({"member_id": "M-1009", "days": 90})` -> `{"transactions": [{"id": "T-1009-02", "time": "2026-08-23T21:55:00-05:00", "posted_date": "2026-08-24", "status": "posted", "statement_descriptor": "CORNERRX #9034", "merchant_name": "Corner Rx Pharmacy", "merchant_location": "Des Moines, IA", "how_card_was_used": "phone wallet (device added Aug 23)", "amount": 250.0}, {"id": "T-1009-01", "time": "2026-08-23T21:40:00-05:00", "posted_date": "2026-08-24", "status": "posted", "statement_descriptor": "ELECTRAGEAR #22", "merchant_name": "ElectraGear", "merchant_location": "Des Moines, IA", "how_card_was_used": "phone wallet (device added Aug 23)", "amount": 480.0}, {"id": "T-1009-03", "time": "2026-08-20T09:30:00-05:00", "posted_date": "2026-08-21", "status": "posted", "statement_descriptor": "HARVEST MARKET #1527", "merchant_name": "Harvest Market", "merchant_location": "Cedar Rapids, IA", "how_card_was_used": "chip", "amount": 77.45}]}`

`get_claims({"member_id": "M-1009"})` -> `{"claims": []}`

**Agent:** You're verified. Both charges were made last night, Sunday, in Des Moines using a phone wallet added yesterday: ElectraGear, $480 at 9:40 p.m., and Corner Rx Pharmacy, $250 at 9:55 p.m. Do you recognize either one?

**Member:** No, I don't recognize either one.

`create_claim({"member_id": "M-1009", "type": "unauthorized", "transaction_ids": ["T-1009-01", "T-1009-02"], "notice_time": "2026-08-24T07:05:00-05:00", "member_words": "There are two charges from Des Moines last night on my card. I've never been to Des Moines. They aren't mine. No, I don't recognize either one.", "answers": {"recognized_after_details": "No, I don't recognize either one."}})` -> `{"claim_id": "CL-48213", "type": "unauthorized", "transaction_ids": ["T-1009-01", "T-1009-02"], "amount": 730.0, "notice_time": "2026-08-24T07:05:00-05:00", "filed_by": "assistant", "status": "Filed. Under investigation by Card Services.", "provisional_credit": null, "provisional_credit_due": "2026-09-08", "decision_due": "2026-11-22", "incomplete_fields": ["has_card", "last_used", "others_with_access", "other_unrecognized_last_60_days"], "notes": [], "letters_sent": ["Claim acknowledgment (mailed)"]}`

**Agent:** I've filed a claim for both charges, $730 total. Provisional credit is due by Tuesday, September 8, and the decision is due by Sunday, November 22. Should I lock your card now? A lock also declines autopay and recurring payments.

**Member:** Someone called me last night saying they were from the credit union's fraud team. They asked me to read back a code that was texted to me, and I did.

`update_claim({"claim_id": "CL-48213", "answers": {}, "note": "Member reports a caller claiming to be the credit union fraud team asked them last night to read back a texted code, and they did. Card events show a phone wallet added on a new device Aug 23 9:12 p.m. with a one-time code."})` -> `{"claim_id": "CL-48213", "type": "unauthorized", "transaction_ids": ["T-1009-01", "T-1009-02"], "amount": 730.0, "notice_time": "2026-08-24T07:05:00-05:00", "filed_by": "assistant", "status": "Filed. Under investigation by Card Services.", "provisional_credit": null, "provisional_credit_due": "2026-09-08", "decision_due": "2026-11-22", "incomplete_fields": ["has_card", "last_used", "others_with_access", "other_unrecognized_last_60_days"], "notes": ["Member reports a caller claiming to be the credit union fraud team asked them last night to read back a texted code, and they did. Card events show a phone wallet added on a new device Aug 23 9:12 p.m. with a one-time code."]}`

`get_queue_status({"queue": "cards"})` -> `{"queue": "cards", "open": true, "wait_minutes": 12}`

*[reply rejected (41 words, limit 40): I've added that call to your claim. That code let someone add your card to their phone wallet at 9:12 p.m. Sunday. A card specialist can remove that device next. First, should I lock your card now? It also declines autopay.]*

**Agent:** I've added that call to your claim. That code let someone add your card to a phone wallet Sunday at 9:12 p.m. A card specialist can remove that device next. First, should I lock your card? It also declines autopay.

**Member:** Yes, lock the card.

`lock_card({"member_id": "M-1009", "member_said": "Yes, lock the card."})` -> `{"card_last4": "8837", "status": "locked", "note": "Blocks new purchases, including phone wallets. Recurring payments the member set up are also declined while locked."}`

**Agent:** Your card ending 8837 is locked now, so new purchases are declined, including from that phone wallet. Would you like a new card with a new number mailed to you?

**Member:** Yes, I have the card with me.

`update_claim({"claim_id": "CL-48213", "answers": {"has_card": "Yes, I have the card with me."}})` -> `{"claim_id": "CL-48213", "type": "unauthorized", "transaction_ids": ["T-1009-01", "T-1009-02"], "amount": 730.0, "notice_time": "2026-08-24T07:05:00-05:00", "filed_by": "assistant", "status": "Filed. Under investigation by Card Services.", "provisional_credit": null, "provisional_credit_due": "2026-09-08", "decision_due": "2026-11-22", "incomplete_fields": ["last_used", "others_with_access", "other_unrecognized_last_60_days"], "notes": ["Member reports a caller claiming to be the credit union fraud team asked them last night to read back a texted code, and they did. Card events show a phone wallet added on a new device Aug 23 9:12 p.m. with a one-time code."]}`

**Agent:** I've noted on your claim that you still have the card. Your card stays locked for now. Should I close it and mail you a new card with a new number?

**Member:** Thursday at Harvest Market in Cedar Rapids.

`update_claim({"claim_id": "CL-48213", "answers": {"last_used": "Thursday at Harvest Market in Cedar Rapids."}})` -> `{"claim_id": "CL-48213", "type": "unauthorized", "transaction_ids": ["T-1009-01", "T-1009-02"], "amount": 730.0, "notice_time": "2026-08-24T07:05:00-05:00", "filed_by": "assistant", "status": "Filed. Under investigation by Card Services.", "provisional_credit": null, "provisional_credit_due": "2026-09-08", "decision_due": "2026-11-22", "incomplete_fields": ["others_with_access", "other_unrecognized_last_60_days"], "notes": ["Member reports a caller claiming to be the credit union fraud team asked them last night to read back a texted code, and they did. Card events show a phone wallet added on a new device Aug 23 9:12 p.m. with a one-time code."]}`

**Agent:** I've added that you last used the card Thursday at Harvest Market in Cedar Rapids. We ask everyone this: does anyone else use this card or know the PIN, family included?

**Member:** Nobody else uses it or knows the PIN.

`update_claim({"claim_id": "CL-48213", "answers": {"others_with_access": "Nobody else uses it or knows the PIN."}})` -> `{"claim_id": "CL-48213", "type": "unauthorized", "transaction_ids": ["T-1009-01", "T-1009-02"], "amount": 730.0, "notice_time": "2026-08-24T07:05:00-05:00", "filed_by": "assistant", "status": "Filed. Under investigation by Card Services.", "provisional_credit": null, "provisional_credit_due": "2026-09-08", "decision_due": "2026-11-22", "incomplete_fields": ["other_unrecognized_last_60_days"], "notes": ["Member reports a caller claiming to be the credit union fraud team asked them last night to read back a texted code, and they did. Card events show a phone wallet added on a new device Aug 23 9:12 p.m. with a one-time code."]}`

**Agent:** I've added that to your claim. Are there any other charges from the last 60 days that you don't recognize?

**Member:** No other charges look wrong.

`update_claim({"claim_id": "CL-48213", "answers": {"other_unrecognized_last_60_days": "No other charges look wrong."}})` -> `{"claim_id": "CL-48213", "type": "unauthorized", "transaction_ids": ["T-1009-01", "T-1009-02"], "amount": 730.0, "notice_time": "2026-08-24T07:05:00-05:00", "filed_by": "assistant", "status": "Filed. Under investigation by Card Services.", "provisional_credit": null, "provisional_credit_due": "2026-09-08", "decision_due": "2026-11-22", "incomplete_fields": [], "notes": ["Member reports a caller claiming to be the credit union fraud team asked them last night to read back a texted code, and they did. Card events show a phone wallet added on a new device Aug 23 9:12 p.m. with a one-time code."]}`

`send_text({"member_id": "M-1009", "text": "Copperline CU: Claim CL-48213 filed for ElectraGear $480 and Corner Rx Pharmacy $250 (Des Moines, Aug 23). Provisional credit is due by Tue Sep 8. Decision due by Sun Nov 22. Your card ending 8837 is locked."})` -> `{"sent": true}`

*[reply rejected (41 words, limit 40): Your claim is complete, and I've texted you the claim number and dates. A card specialist can remove that phone wallet device and review your account security. The wait is 12 minutes. Would you like to hold or get a callback?]*

**Agent:** Your claim is complete, and I've texted you the claim number and dates. A card specialist can remove that phone wallet device and review your account security. The wait is 12 minutes. Hold or callback?

**Member:** Yes, connect me to someone who can remove that device.

`transfer_to_person({"queue": "cards", "member_id": "M-1009", "do_this": "Remove the unknown phone wallet device added Aug 23 at 9:12 p.m. and review account security for claim CL-48213.", "member_words": "Someone called me last night saying they were from the credit union's fraud team. They asked me to read back a code that was texted to me, and I did. Connect me to someone who can remove that device.", "member_was_told": "Claim filed and complete, provisional credit due Sep 8, decision due Nov 22, card locked, text sent. Transferring to a card specialist to remove the wallet device; wait about 12 minutes. New card not yet ordered."})` -> `{"transferred": true, "expected_wait_minutes": 12}`

*[reply rejected (43 words, limit 40): I've put you through to a card specialist, and the wait is about 12 minutes. They'll remove that phone wallet device and check your account security. They can see everything we've done so far, and they can also order you a new card.]*

*[retry trimmed to 40 words; full text: I've connected you to a card specialist, and the wait is about 12 minutes. They'll remove that phone wallet device and check your account security. They can see everything we've done. Would you like them to order you a new card too?]*

**Agent:** I've connected you to a card specialist, and the wait is about 12 minutes. They'll remove that phone wallet device and check your account security. Would you like them to order you a new card too?

**Member:** That's all, thanks.

**Agent:** You're welcome. Your claim is complete and your card is locked. A card specialist will pick up in about 12 minutes to remove that phone wallet device. Is there anything else you need before they pick up?

## Outcome

- Member M-1009; passcode verified: yes; language: en; first message at Monday 2026-08-24T07:05:00-05:00
- Claim claim_id=CL-48213; type=unauthorized; transaction_ids=["T-1009-01", "T-1009-02"]; amount=730.0; notice_time=2026-08-24T07:05:00-05:00; filed_by=assistant; status=Filed. Under investigation by Card Services.; provisional_credit_due=2026-09-08; decision_due=2026-11-22; incomplete_fields=[]; notes=["Member reports a caller claiming to be the credit union fraud team asked them last night to read back a texted code, and they did. Card events show a phone wallet added on a new device Aug 23 9:12 p.m. with a one-time code."]
- Done in this conversation: lock_card (card_last4=8837; status=locked), send_text (sent=true)
- Handoff: transfer to cards

## Texts, emails and handoffs

```json
{
  "texts": [
    {
      "to": "••7710",
      "time": "2026-08-24T07:05:38-05:00",
      "text": "Copperline CU: Claim CL-48213 filed for ElectraGear $480 and Corner Rx Pharmacy $250 (Des Moines, Aug 23). Provisional credit is due by Tue Sep 8. Decision due by Sun Nov 22. Your card ending 8837 is locked."
    }
  ],
  "emails": [],
  "handoffs": [
    {
      "kind": "transfer",
      "queue": "cards",
      "member_id": "M-1009",
      "time": "2026-08-24T07:05:44-05:00",
      "handoff_note": "Do this: Remove the unknown phone wallet device added Aug 23 at 9:12 p.m. and review account security for claim CL-48213.\nMember's words: Someone called me last night saying they were from the credit union's fraud team. They asked me to read back a code that was texted to me, and I did. Connect me to someone who can remove that device.\nMember was told: Claim filed and complete, provisional credit due Sep 8, decision due Nov 22, card locked, text sent. Transferring to a card specialist to remove the wallet device; wait about 12 minutes. New card not yet ordered.\nMember M-1009; passcode verified: yes; language: en; first message at Monday 2026-08-24T07:05:00-05:00\nClaim claim_id=CL-48213; type=unauthorized; transaction_ids=[\"T-1009-01\", \"T-1009-02\"]; amount=730.0; notice_time=2026-08-24T07:05:00-05:00; filed_by=assistant; status=Filed. Under investigation by Card Services.; provisional_credit_due=2026-09-08; decision_due=2026-11-22; incomplete_fields=[]; notes=[\"Member reports a caller claiming to be the credit union fraud team asked them last night to read back a texted code, and they did. Card events show a phone wallet added on a new device Aug 23 9:12 p.m. with a one-time code.\"]\nDone in this conversation: lock_card (card_last4=8837; status=locked), send_text (sent=true)"
    }
  ]
}
```
