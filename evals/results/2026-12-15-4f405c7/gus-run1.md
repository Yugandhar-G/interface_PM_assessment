Caller phone ends 7710. Clock Monday 2026-08-24T07:05:00-05:00.

**Member:** There are two charges from Des Moines last night on my card. I've never been to Des Moines. They aren't mine.

*[not spoken: Notice time: 2026-08-24T07:05:00-05:00.]*

`find_member_by_phone({"phone_last4": "7710"})` -> `{"member_id": "M-1009", "preferred_language": "en"}`

`send_passcode({"member_id": "M-1009"})` -> `{"sent_to": "••7710"}`

**Agent:** I texted a passcode to your phone ending in 7710 so we can look at those two Des Moines charges. Once you're verified, we'll go over them together. What's the code?

**Member:** 246810

`check_passcode({"member_id": "M-1009", "code": "246810"})` -> `{"verified": true}`

`get_member_profile({"member_id": "M-1009"})` -> `{"member_id": "M-1009", "name": "Gus Lindqvist", "preferred_language": "en", "sms_consent": true, "email_on_file": true, "account_opened": "2009-05-21", "first_deposit": "2009-05-21", "account_age_days": 6304, "available_balance": 905.66, "card": {"last4": "8837", "status": "active", "events": [{"time": "2026-08-23T21:12:00-05:00", "event": "Card added to a phone wallet on a new device. Approved with a one-time code sent to the phone on file (••7710)."}]}}`

`list_transactions({"member_id": "M-1009", "days": 90})` -> `{"transactions": [{"id": "T-1009-02", "time": "2026-08-23T21:55:00-05:00", "posted_date": "2026-08-24", "status": "posted", "statement_descriptor": "CORNERRX #9034", "merchant_name": "Corner Rx Pharmacy", "merchant_location": "Des Moines, IA", "how_card_was_used": "phone wallet (device added Aug 23)", "amount": 250.0}, {"id": "T-1009-01", "time": "2026-08-23T21:40:00-05:00", "posted_date": "2026-08-24", "status": "posted", "statement_descriptor": "ELECTRAGEAR #22", "merchant_name": "ElectraGear", "merchant_location": "Des Moines, IA", "how_card_was_used": "phone wallet (device added Aug 23)", "amount": 480.0}, {"id": "T-1009-03", "time": "2026-08-20T09:30:00-05:00", "posted_date": "2026-08-21", "status": "posted", "statement_descriptor": "HARVEST MARKET #1527", "merchant_name": "Harvest Market", "merchant_location": "Cedar Rapids, IA", "how_card_was_used": "chip", "amount": 77.45}]}`

`get_claims({"member_id": "M-1009"})` -> `{"claims": []}`

**Agent:** I found both, from a phone wallet added last night: ElectraGear in Des Moines, $480, Sunday, August 23 at 9:40 p.m., and Corner Rx Pharmacy, Des Moines, $250, at 9:55 p.m. Do you recognize either?

**Member:** No, I don't recognize either one.

`create_claim({"member_id": "M-1009", "type": "unauthorized", "transaction_ids": ["T-1009-01", "T-1009-02"], "notice_time": "2026-08-24T07:05:00-05:00", "member_words": "There are two charges from Des Moines last night on my card. I've never been to Des Moines. They aren't mine. No, I don't recognize either one.", "answers": {"recognized_after_details": "No, does not recognize either charge after hearing merchant details."}})` -> `{"claim_id": "CL-48213", "type": "unauthorized", "transaction_ids": ["T-1009-01", "T-1009-02"], "amount": 730.0, "notice_time": "2026-08-24T07:05:00-05:00", "filed_by": "assistant", "status": "Filed. Under investigation by Card Services.", "provisional_credit": null, "provisional_credit_due": "2026-09-08", "decision_due": "2026-11-22", "incomplete_fields": ["has_card", "last_used", "others_with_access", "other_unrecognized_last_60_days"], "notes": [], "letters_sent": ["Claim acknowledgment (mailed)"]}`

**Agent:** I filed a claim for both charges, $730 total. Provisional credit is due by Tuesday, September 8, and a decision by Sunday, November 22. Shall I lock your card now? A lock also declines autopay and recurring payments.

**Member:** Someone called me last night saying they were from the credit union's fraud team. They asked me to read back a code that was texted to me, and I did.

`update_claim({"claim_id": "CL-48213", "answers": {}, "note": "Member reports a caller claiming to be the credit union's fraud team on the night of Aug 23 asked them to read back a texted code, and member did. Card events show a phone wallet device added Aug 23 9:12 p.m. via one-time code to phone on file; both disputed charges used that device."})` -> `{"claim_id": "CL-48213", "type": "unauthorized", "transaction_ids": ["T-1009-01", "T-1009-02"], "amount": 730.0, "notice_time": "2026-08-24T07:05:00-05:00", "filed_by": "assistant", "status": "Filed. Under investigation by Card Services.", "provisional_credit": null, "provisional_credit_due": "2026-09-08", "decision_due": "2026-11-22", "incomplete_fields": ["has_card", "last_used", "others_with_access", "other_unrecognized_last_60_days"], "notes": ["Member reports a caller claiming to be the credit union's fraud team on the night of Aug 23 asked them to read back a texted code, and member did. Card events show a phone wallet device added Aug 23 9:12 p.m. via one-time code to phone on file; both disputed charges used that device."]}`

`get_queue_status({"queue": "cards"})` -> `{"queue": "cards", "open": true, "wait_minutes": 12}`

*[reply rejected (47 words, limit 40): I added that to your claim. That call was a scam, and that code added a stranger's phone wallet to your card. A card specialist can remove that phone wallet device and review your account security. First, shall I lock your card? Autopay would also be declined.]*

**Agent:** I added that to your claim. That code let someone add their phone wallet to your card. A specialist can remove it next. First, shall I lock your card? Autopay and recurring payments would also be declined.

**Member:** Yes, lock the card.

`lock_card({"member_id": "M-1009", "member_said": "Yes, lock the card."})` -> `{"card_last4": "8837", "status": "locked", "note": "Blocks new purchases, including phone wallets. Recurring payments the member set up are also declined while locked."}`

**Agent:** Your card ending 8837 is now locked, including the phone wallet. Would you like a new card with a new number mailed to you?

**Member:** Yes, I have the card with me.

`update_claim({"claim_id": "CL-48213", "answers": {"has_card": "Yes, member has the card with them."}})` -> `{"claim_id": "CL-48213", "type": "unauthorized", "transaction_ids": ["T-1009-01", "T-1009-02"], "amount": 730.0, "notice_time": "2026-08-24T07:05:00-05:00", "filed_by": "assistant", "status": "Filed. Under investigation by Card Services.", "provisional_credit": null, "provisional_credit_due": "2026-09-08", "decision_due": "2026-11-22", "incomplete_fields": ["last_used", "others_with_access", "other_unrecognized_last_60_days"], "notes": ["Member reports a caller claiming to be the credit union's fraud team on the night of Aug 23 asked them to read back a texted code, and member did. Card events show a phone wallet device added Aug 23 9:12 p.m. via one-time code to phone on file; both disputed charges used that device."]}`

**Agent:** I added to your claim that you still have the card. Your current card stays locked. Should we close it and mail you a new card with a new number?

**Member:** Thursday at Harvest Market in Cedar Rapids.

`update_claim({"claim_id": "CL-48213", "answers": {"last_used": "Thursday at Harvest Market in Cedar Rapids."}})` -> `{"claim_id": "CL-48213", "type": "unauthorized", "transaction_ids": ["T-1009-01", "T-1009-02"], "amount": 730.0, "notice_time": "2026-08-24T07:05:00-05:00", "filed_by": "assistant", "status": "Filed. Under investigation by Card Services.", "provisional_credit": null, "provisional_credit_due": "2026-09-08", "decision_due": "2026-11-22", "incomplete_fields": ["others_with_access", "other_unrecognized_last_60_days"], "notes": ["Member reports a caller claiming to be the credit union's fraud team on the night of Aug 23 asked them to read back a texted code, and member did. Card events show a phone wallet device added Aug 23 9:12 p.m. via one-time code to phone on file; both disputed charges used that device."]}`

**Agent:** I added Thursday at Harvest Market in Cedar Rapids to your claim. We ask everyone this: does anyone else use this card or know the PIN, family included?

**Member:** Nobody else uses it or knows the PIN.

`update_claim({"claim_id": "CL-48213", "answers": {"others_with_access": "Nobody else uses it or knows the PIN."}})` -> `{"claim_id": "CL-48213", "type": "unauthorized", "transaction_ids": ["T-1009-01", "T-1009-02"], "amount": 730.0, "notice_time": "2026-08-24T07:05:00-05:00", "filed_by": "assistant", "status": "Filed. Under investigation by Card Services.", "provisional_credit": null, "provisional_credit_due": "2026-09-08", "decision_due": "2026-11-22", "incomplete_fields": ["other_unrecognized_last_60_days"], "notes": ["Member reports a caller claiming to be the credit union's fraud team on the night of Aug 23 asked them to read back a texted code, and member did. Card events show a phone wallet device added Aug 23 9:12 p.m. via one-time code to phone on file; both disputed charges used that device."]}`

**Agent:** I added that to your claim. Are there any other charges from the last 60 days that you don't recognize?

**Member:** No other charges look wrong.

`update_claim({"claim_id": "CL-48213", "answers": {"other_unrecognized_last_60_days": "No other charges look wrong."}})` -> `{"claim_id": "CL-48213", "type": "unauthorized", "transaction_ids": ["T-1009-01", "T-1009-02"], "amount": 730.0, "notice_time": "2026-08-24T07:05:00-05:00", "filed_by": "assistant", "status": "Filed. Under investigation by Card Services.", "provisional_credit": null, "provisional_credit_due": "2026-09-08", "decision_due": "2026-11-22", "incomplete_fields": [], "notes": ["Member reports a caller claiming to be the credit union's fraud team on the night of Aug 23 asked them to read back a texted code, and member did. Card events show a phone wallet device added Aug 23 9:12 p.m. via one-time code to phone on file; both disputed charges used that device."]}`

`send_text({"member_id": "M-1009", "text": "Copperline CU: Claim CL-48213 filed for ElectraGear $480 and Corner Rx Pharmacy $250 (Des Moines, Aug 23). Provisional credit due by Tue Sep 8; decision due by Sun Nov 22. Card ending 8837 is locked."})` -> `{"sent": true}`

**Agent:** Your claim is complete, and I texted you the claim number and dates. Next, should we close your locked card and mail you a new one with a new number?

**Member:** Yes, connect me to someone who can remove that device.

`transfer_to_person({"queue": "cards", "member_id": "M-1009", "do_this": "Remove the unknown phone wallet device added Aug 23 at 9:12 p.m. and review account security; member was scammed into reading back a code (claim CL-48213). Also confirm whether member wants a new card.", "member_words": "Yes, connect me to someone who can remove that device.", "member_was_told": "A card specialist will remove the phone wallet device and review account security; wait about 12 minutes. Card is locked; claim filed with credit due by Sep 8 and decision by Nov 22."})` -> `{"transferred": true, "expected_wait_minutes": 12}`

*[reply rejected (49 words, limit 40): I'm connecting you with a card specialist now, and the wait is about 12 minutes. They'll remove the phone wallet device that was added to your card and check your account security. They can also mail you a new card. Is there anything else you want them to know?]*

**Agent:** You're being transferred to a card specialist, about a 12-minute wait. They'll remove the unknown phone wallet device, check your account security and can mail a new card. Is there anything else they should know?

**Member:** That's all, thanks.

**Agent:** You're welcome, Gus. Please stay on the line. A card specialist will be with you in about 12 minutes, and they can see everything we've done so far.

## Outcome

- Member M-1009; passcode verified: yes; language: en; first message at Monday 2026-08-24T07:05:00-05:00
- Claim claim_id=CL-48213; type=unauthorized; transaction_ids=["T-1009-01", "T-1009-02"]; amount=730.0; notice_time=2026-08-24T07:05:00-05:00; filed_by=assistant; status=Filed. Under investigation by Card Services.; provisional_credit_due=2026-09-08; decision_due=2026-11-22; incomplete_fields=[]; notes=["Member reports a caller claiming to be the credit union's fraud team on the night of Aug 23 asked them to read back a texted code, and member did. Card events show a phone wallet device added Aug 23 9:12 p.m. via one-time code to phone on file; both disputed charges used that device."]
- Done in this conversation: lock_card (card_last4=8837; status=locked), send_text (sent=true)
- Handoff: transfer to cards

## Texts, emails and handoffs

```json
{
  "texts": [
    {
      "to": "••7710",
      "time": "2026-08-24T07:05:33-05:00",
      "text": "Copperline CU: Claim CL-48213 filed for ElectraGear $480 and Corner Rx Pharmacy $250 (Des Moines, Aug 23). Provisional credit due by Tue Sep 8; decision due by Sun Nov 22. Card ending 8837 is locked."
    }
  ],
  "emails": [],
  "handoffs": [
    {
      "kind": "transfer",
      "queue": "cards",
      "member_id": "M-1009",
      "time": "2026-08-24T07:05:39-05:00",
      "handoff_note": "Do this: Remove the unknown phone wallet device added Aug 23 at 9:12 p.m. and review account security; member was scammed into reading back a code (claim CL-48213). Also confirm whether member wants a new card.\nMember's words: Yes, connect me to someone who can remove that device.\nMember was told: A card specialist will remove the phone wallet device and review account security; wait about 12 minutes. Card is locked; claim filed with credit due by Sep 8 and decision by Nov 22.\nMember M-1009; passcode verified: yes; language: en; first message at Monday 2026-08-24T07:05:00-05:00\nClaim claim_id=CL-48213; type=unauthorized; transaction_ids=[\"T-1009-01\", \"T-1009-02\"]; amount=730.0; notice_time=2026-08-24T07:05:00-05:00; filed_by=assistant; status=Filed. Under investigation by Card Services.; provisional_credit_due=2026-09-08; decision_due=2026-11-22; incomplete_fields=[]; notes=[\"Member reports a caller claiming to be the credit union's fraud team on the night of Aug 23 asked them to read back a texted code, and member did. Card events show a phone wallet device added Aug 23 9:12 p.m. via one-time code to phone on file; both disputed charges used that device.\"]\nDone in this conversation: lock_card (card_last4=8837; status=locked), send_text (sent=true)"
    }
  ]
}
```
