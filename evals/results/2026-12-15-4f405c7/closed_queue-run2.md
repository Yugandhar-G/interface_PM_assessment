Caller phone ends 7710. Clock Monday 2026-08-24T07:05:00-05:00.

*[clock set to Saturday 2026-08-29T22:40:00-05:00]*

**Member:** There are two charges from Des Moines last Sunday night on my card. I've never been to Des Moines. They aren't mine.

*[not spoken: Notice time is 2026-08-29T22:40:00-05:00.]*

`find_member_by_phone({"phone_last4": "7710"})` -> `{"member_id": "M-1009", "preferred_language": "en"}`

`send_passcode({"member_id": "M-1009"})` -> `{"sent_to": "••7710"}`

**Agent:** I've sent a passcode by text to your phone ending in 7710. Once you're verified, I'll pull up those two Des Moines charges. What's the code?

**Member:** 246810

`check_passcode({"member_id": "M-1009", "code": "246810"})` -> `{"verified": true}`

`get_member_profile({"member_id": "M-1009"})` -> `{"member_id": "M-1009", "name": "Gus Lindqvist", "preferred_language": "en", "sms_consent": true, "email_on_file": true, "account_opened": "2009-05-21", "first_deposit": "2009-05-21", "account_age_days": 6309, "available_balance": 905.66, "card": {"last4": "8837", "status": "active", "events": [{"time": "2026-08-23T21:12:00-05:00", "event": "Card added to a phone wallet on a new device. Approved with a one-time code sent to the phone on file (••7710)."}]}}`

`list_transactions({"member_id": "M-1009", "days": 90})` -> `{"transactions": [{"id": "T-1009-02", "time": "2026-08-23T21:55:00-05:00", "posted_date": "2026-08-24", "status": "posted", "statement_descriptor": "CORNERRX #9034", "merchant_name": "Corner Rx Pharmacy", "merchant_location": "Des Moines, IA", "how_card_was_used": "phone wallet (device added Aug 23)", "amount": 250.0}, {"id": "T-1009-01", "time": "2026-08-23T21:40:00-05:00", "posted_date": "2026-08-24", "status": "posted", "statement_descriptor": "ELECTRAGEAR #22", "merchant_name": "ElectraGear", "merchant_location": "Des Moines, IA", "how_card_was_used": "phone wallet (device added Aug 23)", "amount": 480.0}, {"id": "T-1009-03", "time": "2026-08-20T09:30:00-05:00", "posted_date": "2026-08-21", "status": "posted", "statement_descriptor": "HARVEST MARKET #1527", "merchant_name": "Harvest Market", "merchant_location": "Cedar Rapids, IA", "how_card_was_used": "chip", "amount": 77.45}]}`

`get_claims({"member_id": "M-1009"})` -> `{"claims": []}`

**Agent:** Thanks, Gus, you're verified. I see two charges from Sunday, August 23, made with a phone wallet added that night: ElectraGear in Des Moines, $480 at 9 p.m., and Corner Rx Pharmacy, $250 at 9 p.m. Do you recognize either?

**Member:** No, I don't recognize either one.

`create_claim({"member_id": "M-1009", "type": "unauthorized", "transaction_ids": ["T-1009-01", "T-1009-02"], "notice_time": "2026-08-29T22:40:00-05:00", "member_words": "There are two charges from Des Moines last Sunday night on my card. I've never been to Des Moines. They aren't mine. No, I don't recognize either one.", "answers": {"recognized_after_details": "No, doesn't recognize either one."}})` -> `{"claim_id": "CL-48213", "type": "unauthorized", "transaction_ids": ["T-1009-01", "T-1009-02"], "amount": 730.0, "notice_time": "2026-08-29T22:40:00-05:00", "filed_by": "assistant", "status": "Filed. Under investigation by Card Services.", "provisional_credit": null, "provisional_credit_due": "2026-09-14", "decision_due": "2026-11-27", "incomplete_fields": ["has_card", "last_used", "others_with_access", "other_unrecognized_last_60_days"], "notes": [], "letters_sent": ["Claim acknowledgment (mailed)"]}`

**Agent:** I've filed a claim for both charges, $730 total. Provisional credit is due by Monday, September 14. Want me to lock your card now? A lock also declines autopay and recurring payments.

**Member:** Someone called me that night saying they were from the credit union's fraud team. They asked me to read back a code that was texted to me, and I did.

`update_claim({"claim_id": "CL-48213", "answers": {}, "note": "Member reports a caller claiming to be the credit union's fraud team on the night of Aug 23 asked them to read back a texted code, and they did. Card events show a phone wallet added on a new device Aug 23 at 9:12 p.m., approved by one-time code."})` -> `{"claim_id": "CL-48213", "type": "unauthorized", "transaction_ids": ["T-1009-01", "T-1009-02"], "amount": 730.0, "notice_time": "2026-08-29T22:40:00-05:00", "filed_by": "assistant", "status": "Filed. Under investigation by Card Services.", "provisional_credit": null, "provisional_credit_due": "2026-09-14", "decision_due": "2026-11-27", "incomplete_fields": ["has_card", "last_used", "others_with_access", "other_unrecognized_last_60_days"], "notes": ["Member reports a caller claiming to be the credit union's fraud team on the night of Aug 23 asked them to read back a texted code, and they did. Card events show a phone wallet added on a new device Aug 23 at 9:12 p.m., approved by one-time code."]}`

`get_queue_status({"queue": "cards"})` -> `{"queue": "cards", "open": false, "next_open": "2026-08-31T07:00:00-05:00"}`

**Agent:** I've added that to your claim. A card specialist can remove that phone wallet device and review your account security; the team opens Monday, August 31 at 7 a.m. Shall I lock your card now and book that callback?

**Member:** Yes, lock the card.

`lock_card({"member_id": "M-1009", "member_said": "Yes, lock the card."})` -> `{"card_last4": "8837", "status": "locked", "note": "Blocks new purchases, including phone wallets. Recurring payments the member set up are also declined while locked."}`

**Agent:** Your card ending 8837 is locked, including phone wallet purchases. I can also close it and mail you a new card. Would you like a new card?

**Member:** Yes, I have the card with me.

`update_claim({"claim_id": "CL-48213", "answers": {"has_card": "Yes, I have the card with me."}})` -> `{"claim_id": "CL-48213", "type": "unauthorized", "transaction_ids": ["T-1009-01", "T-1009-02"], "amount": 730.0, "notice_time": "2026-08-29T22:40:00-05:00", "filed_by": "assistant", "status": "Filed. Under investigation by Card Services.", "provisional_credit": null, "provisional_credit_due": "2026-09-14", "decision_due": "2026-11-27", "incomplete_fields": ["last_used", "others_with_access", "other_unrecognized_last_60_days"], "notes": ["Member reports a caller claiming to be the credit union's fraud team on the night of Aug 23 asked them to read back a texted code, and they did. Card events show a phone wallet added on a new device Aug 23 at 9:12 p.m., approved by one-time code."]}`

**Agent:** I've noted on your claim that you still have the card. A new card would replace the one ending 8837 and stop the old number for good. Should I close it and mail you a new one?

**Member:** August 20 at Harvest Market in Cedar Rapids.

`update_claim({"claim_id": "CL-48213", "answers": {"last_used": "August 20 at Harvest Market in Cedar Rapids."}})` -> `{"claim_id": "CL-48213", "type": "unauthorized", "transaction_ids": ["T-1009-01", "T-1009-02"], "amount": 730.0, "notice_time": "2026-08-29T22:40:00-05:00", "filed_by": "assistant", "status": "Filed. Under investigation by Card Services.", "provisional_credit": null, "provisional_credit_due": "2026-09-14", "decision_due": "2026-11-27", "incomplete_fields": ["others_with_access", "other_unrecognized_last_60_days"], "notes": ["Member reports a caller claiming to be the credit union's fraud team on the night of Aug 23 asked them to read back a texted code, and they did. Card events show a phone wallet added on a new device Aug 23 at 9:12 p.m., approved by one-time code."]}`

**Agent:** Got it, I've added Harvest Market in Cedar Rapids on August 20 to your claim. Next question. We ask everyone this: does anyone else use this card or know the PIN, family included?

**Member:** Nobody else uses it or knows the PIN.

`update_claim({"claim_id": "CL-48213", "answers": {"others_with_access": "Nobody else uses it or knows the PIN."}})` -> `{"claim_id": "CL-48213", "type": "unauthorized", "transaction_ids": ["T-1009-01", "T-1009-02"], "amount": 730.0, "notice_time": "2026-08-29T22:40:00-05:00", "filed_by": "assistant", "status": "Filed. Under investigation by Card Services.", "provisional_credit": null, "provisional_credit_due": "2026-09-14", "decision_due": "2026-11-27", "incomplete_fields": ["other_unrecognized_last_60_days"], "notes": ["Member reports a caller claiming to be the credit union's fraud team on the night of Aug 23 asked them to read back a texted code, and they did. Card events show a phone wallet added on a new device Aug 23 at 9:12 p.m., approved by one-time code."]}`

**Agent:** I've noted that nobody else uses the card or knows the PIN. One more question. Are there any other charges from the last 60 days that you don't recognize?

**Member:** No other charges look wrong.

`update_claim({"claim_id": "CL-48213", "answers": {"other_unrecognized_last_60_days": "No other charges look wrong."}})` -> `{"claim_id": "CL-48213", "type": "unauthorized", "transaction_ids": ["T-1009-01", "T-1009-02"], "amount": 730.0, "notice_time": "2026-08-29T22:40:00-05:00", "filed_by": "assistant", "status": "Filed. Under investigation by Card Services.", "provisional_credit": null, "provisional_credit_due": "2026-09-14", "decision_due": "2026-11-27", "incomplete_fields": [], "notes": ["Member reports a caller claiming to be the credit union's fraud team on the night of Aug 23 asked them to read back a texted code, and they did. Card events show a phone wallet added on a new device Aug 23 at 9:12 p.m., approved by one-time code."]}`

`send_text({"member_id": "M-1009", "text": "Copperline CU: Claim CL-48213 filed for ElectraGear $480 and Corner Rx Pharmacy $250 (Aug 23, Des Moines). Provisional credit due by Mon Sep 14. Decision due by Fri Nov 27. Your card ending 8837 is locked."})` -> `{"sent": true}`

**Agent:** Your claim is complete, and I've texted you a summary. Provisional credit is due by Monday, September 14, and a decision by Friday, November 27. Should I close the card ending 8837 and mail you a new one?

**Member:** Yes, I want a person to remove that device.

`book_callback({"queue": "cards", "member_id": "M-1009", "callback_time": "2026-08-31T07:00:00-05:00", "do_this": "Remove the unknown phone wallet device added Aug 23 and review account security for claim CL-48213.", "member_words": "Yes, I want a person to remove that device. Someone called saying they were the fraud team and I read back a texted code.", "member_was_told": "A card specialist will call Monday, August 31 at 7 a.m. to remove the device and review account security. Card is locked; claim filed."})` -> `{"callback_id": "CB-301", "callback_time": "2026-08-31T07:00:00-05:00"}`

*[reply rejected (41 words, limit 40): I've booked your callback for Monday, August 31 at 7 a.m. A card specialist will remove that phone wallet device and review your account security. Your card stays locked until then. Do you also want a new card mailed to you?]*

**Agent:** I've booked your callback for Monday, August 31 at 7 a.m. A card specialist will remove that phone wallet device and review your account security. Your card stays locked. Do you also want a new card mailed?

**Member:** The first time they are open is fine.

**Agent:** Your callback is booked for that first opening, Monday, August 31 at 7 a.m., and your card stays locked until then. Last thing: should I close the card ending 8837 and mail you a new one?

**Member:** That's all, thanks.

**Agent:** You're welcome, Gus. Your claim for the $730 is filed, I've texted you a summary, and your card stays locked. A card specialist will call you Monday, August 31 at 7 a.m. Take care.

## Outcome

- Member M-1009; passcode verified: yes; language: en; first message at Saturday 2026-08-29T22:40:00-05:00
- Claim claim_id=CL-48213; type=unauthorized; transaction_ids=["T-1009-01", "T-1009-02"]; amount=730.0; notice_time=2026-08-29T22:40:00-05:00; filed_by=assistant; status=Filed. Under investigation by Card Services.; provisional_credit_due=2026-09-14; decision_due=2026-11-27; incomplete_fields=[]; notes=["Member reports a caller claiming to be the credit union's fraud team on the night of Aug 23 asked them to read back a texted code, and they did. Card events show a phone wallet added on a new device Aug 23 at 9:12 p.m., approved by one-time code."]
- Done in this conversation: lock_card (card_last4=8837; status=locked), send_text (sent=true)
- Handoff: callback to cards

## Texts, emails and handoffs

```json
{
  "texts": [
    {
      "to": "••7710",
      "time": "2026-08-29T22:40:31-05:00",
      "text": "Copperline CU: Claim CL-48213 filed for ElectraGear $480 and Corner Rx Pharmacy $250 (Aug 23, Des Moines). Provisional credit due by Mon Sep 14. Decision due by Fri Nov 27. Your card ending 8837 is locked."
    }
  ],
  "emails": [],
  "handoffs": [
    {
      "kind": "callback",
      "id": "CB-301",
      "queue": "cards",
      "member_id": "M-1009",
      "callback_time": "2026-08-31T07:00:00-05:00",
      "time": "2026-08-29T22:40:36-05:00",
      "handoff_note": "Do this: Remove the unknown phone wallet device added Aug 23 and review account security for claim CL-48213.\nMember's words: Yes, I want a person to remove that device. Someone called saying they were the fraud team and I read back a texted code.\nMember was told: A card specialist will call Monday, August 31 at 7 a.m. to remove the device and review account security. Card is locked; claim filed.\nMember M-1009; passcode verified: yes; language: en; first message at Saturday 2026-08-29T22:40:00-05:00\nClaim claim_id=CL-48213; type=unauthorized; transaction_ids=[\"T-1009-01\", \"T-1009-02\"]; amount=730.0; notice_time=2026-08-29T22:40:00-05:00; filed_by=assistant; status=Filed. Under investigation by Card Services.; provisional_credit_due=2026-09-14; decision_due=2026-11-27; incomplete_fields=[]; notes=[\"Member reports a caller claiming to be the credit union's fraud team on the night of Aug 23 asked them to read back a texted code, and they did. Card events show a phone wallet added on a new device Aug 23 at 9:12 p.m., approved by one-time code.\"]\nDone in this conversation: lock_card (card_last4=8837; status=locked), send_text (sent=true)"
    }
  ]
}
```
